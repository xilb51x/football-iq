"""
Football market-activity flags (Linemate prediction-market lists) - Notte function. DISPLAY ONLY.

What it does: reads the five public Linemate Prediction Market Hub lists (Most Volume, Largest Trades, Biggest Movers,
Markets Split, Most Activity; Kalshi / Polymarket / Novig), labels lines that show High volume, a Large trade, a Big mover,
Exchanges disagree, or Heavy activity, and writes ONE small JSON blob (Netlify Blobs store "market-flags", key
"market_flags.json") that the dashboard panel reads through GET /api/market-flags.

Hard rules (James Oct 27 2026; Board/CEO Oct 29 2026):
  * This output is a warning label for the person looking at the dashboard. It never feeds projections, floors, ceilings,
    scores, picks, grading or backtests. This function never reads or writes the slate, the football NCB instance, a
    football table, or any model file. The only thing it reads from the football side is the game list and kickoff times
    (slate.json games[].game_id / away / home / kickoff_et) so it can match games and freeze them at kickoff.
  * It runs on Notte only (never on the Grok box). Public GET, no login, no cookies, no browser.
  * Thresholds live in code/notte/_shared/market_flags_config.json (pasted below by build.py); change them there.
Cadence (decided inside the function; the schedule fires every 5 minutes and most runs return "not due"):
  every 30 min midweek, every 15 min on a game day, every 5 min from 90 min before a game's kickoff. Each game freezes at its
  kickoff (its last pre-kickoff flags are kept and marked frozen). If a pull fails the previous flags stay and the panel shows
  a stale banner once they are too old.
Run inputs (names only): netlify_token, mode (auto | dry | force), now_override, time_budget_s.
"""

VERSION = "football-market-flags v1.0 2026-12-03"

#@@HELPERS@@

CONFIG = json.loads(r'''#@@MFCONFIG@@''')

NETLIFY_API = "https://api.netlify.com/api/v1"
SITE_ID = "36d4d633-e8b6-411c-a9a6-5f492192dba4"          # football-iq-dash (Tea Daddy); not a secret
LINEMATE_API = "https://api.linemate.io/api/nfl/v1/prediction/trends"
OUT_STORE = "site:market-flags"
OUT_KEY = "market_flags.json"
SLATE_STORE = "site:football"
SLATE_KEY = "slate.json"
LABEL_ORDER = ["high_volume", "large_trade", "big_mover", "exchanges_disagree", "heavy_activity"]
EX_NAME = {"kalshi": "Kalshi", "polymarket": "Polymarket", "novig": "Novig"}
LM_TEAM = {"WSH": "WAS", "LAR": "LA", "JAC": "JAX", "ARZ": "ARI", "BLT": "BAL", "CLV": "CLE", "HST": "HOU", "SD": "LAC", "OAK": "LV"}
DISCLAIMER = ("Market activity from Linemate (Kalshi, Polymarket, Novig). Warnings only: these labels do not change our "
              "projections, floors, ceilings, picks or scores.")


# ---------------- small formatting helpers ----------------
def money(v) -> str:
    v = float(v or 0)
    if v >= 1e6:
        return f"${v / 1e6:.1f}M"
    if v >= 1e5:
        return f"${v / 1e3:.0f}K"
    if v >= 1e3:
        return f"${v / 1e3:.1f}K"
    return f"${v:.0f}"


def pct(p) -> str:
    return f"{round(float(p) * 100)}%"


def fnum(x) -> str:
    x = float(x)
    return str(int(x)) if x == int(x) else f"{x:g}"


def signed(x) -> str:
    x = float(x)
    return ("+" if x > 0 else "") + fnum(x)


def team_code(c) -> str:
    c = str(c or "").upper()
    return LM_TEAM.get(c, c)


def when_et(ts: str) -> str:
    try:
        d = datetime.fromisoformat(str(ts).replace("Z", "+00:00")).astimezone(ET)
        return d.strftime("%a %-I:%M %p ET")
    except Exception:
        return ""


# ---------------- Linemate entry -> slim record ----------------
def slim(e: dict) -> dict:
    """Only the fields we label on. Drops the sportsbook odds blob (`books`) so memory stays small."""
    m = e.get("market") or {}
    team = (m.get("team") or {}).get("code")
    opp = (m.get("opposingTeam") or {}).get("code")
    pl = m.get("player") or {}
    pname = pl.get("name") or " ".join(x for x in [pl.get("firstName"), pl.get("lastName")] if x) or None
    agg = e.get("aggregateTradeMetrics") or {}
    exs = {}
    for name, v in (e.get("exchangeTradeMetrics") or {}).items():
        if not isinstance(v, dict):
            continue
        pts = v.get("priceMovementPoints") or []
        exs[str(name).lower()] = {
            "prob": v.get("probability"), "vol": v.get("volume") or 0, "trades": v.get("tradeCount") or 0,
            "lt": v.get("largestTrade") or 0, "move": v.get("priceMovement"),
            "first_ts": (pts[0] or {}).get("timestamp") if pts else None,
            "split": v.get("marketSplit"),
        }
    return {"sid": e.get("selectionId"), "gid": m.get("gameId"), "team": team_code(team), "opp": team_code(opp),
            "player": pname, "market": m.get("name"), "level": m.get("level"), "outcome": e.get("outcome"),
            "line": e.get("line"),
            "agg": {"vol": agg.get("volume") or 0, "trades": agg.get("tradeCount") or 0, "lt": agg.get("largestTrade") or 0},
            "ex": exs}


def split_gid(gid: str):
    """'20261206-CIN-CLE' -> ('2026-12-06', 'CIN', 'CLE') (away first, home second)."""
    parts = str(gid or "").split("-")
    if len(parts) != 3 or len(parts[0]) != 8:
        return None
    return (f"{parts[0][:4]}-{parts[0][4:6]}-{parts[0][6:]}", team_code(parts[1]), team_code(parts[2]))


def klass(rec: dict) -> str:
    return "prop" if rec.get("level") == "player" else "game_line"


STAT_WORDS = {"RECEIVING_YARDS": "receiving yards", "RUSHING_YARDS": "rushing yards", "RECEPTIONS": "receptions",
              "PASSING_YARDS": "passing yards", "PASSING_TOUCHDOWNS": "passing TDs", "PASSING_ATTEMPTS": "pass attempts",
              "PASSING_COMPLETIONS": "completions", "RUSHING_ATTEMPTS": "rush attempts", "INTERCEPTIONS": "interceptions",
              "RUSHING_PLUS_RECEIVING_YARDS": "rush+rec yards"}


def subject(rec: dict) -> str:
    mk = str(rec.get("market") or "")
    base, period = mk, ""
    for suf, txt in (("_1H", " (1st half)"), ("_1Q", " (1st quarter)"), ("_2H", " (2nd half)")):
        if mk.endswith(suf):
            base, period = mk[: -len(suf)], txt
    team, line, side = rec.get("team") or "", rec.get("line"), str(rec.get("outcome") or "").capitalize()
    if base == "MONEY_LINE":
        return f"{team} to win{period}"
    if base == "SPREAD":
        return f"{team} {signed(line)} spread{period}" if line is not None else f"{team} spread{period}"
    if base == "GAME_TOTAL":
        return f"{side} {fnum(line)} total points{period}" if line is not None else f"Total points{period}"
    if base == "TEAM_TOTAL":
        return f"{team} {side} {fnum(line)} team points{period}"
    if base == "ANYTIME_TOUCHDOWN":
        return f"{rec.get('player') or team} anytime touchdown"
    words = STAT_WORDS.get(base, base.replace("_", " ").lower())
    who = rec.get("player") or team
    return f"{who} {side} {fnum(line)} {words}" if line is not None else f"{who} {words}"


def decided(rec: dict) -> bool:
    lo, hi = CONFIG["ignore_decided_markets"]["low"], CONFIG["ignore_decided_markets"]["high"]
    ps = [x["prob"] for x in rec["ex"].values() if x.get("prob") is not None and (x.get("vol") or 0) > 0]
    return bool(ps) and all(p <= lo or p >= hi for p in ps)


def breakdown(rec: dict, key: str, fmt) -> str:
    items = sorted(((n, x.get(key) or 0) for n, x in rec["ex"].items()), key=_by_value_desc)
    return " · ".join(f"{EX_NAME.get(n, n)} {fmt(v)}" for n, v in items if v)


def _by_value_desc(item):
    return -item[1]


def _by_ratio_desc(c):
    return -c["ratio"]


def mk_flag(label: str, rec: dict, value_text: str, detail: str, value: float, threshold_text: str, ratio: float, strong_at: float,
            exchange=None) -> dict:
    return {"label": label, "title": CONFIG["labels"][label]["title"], "subject": subject(rec), "market": rec.get("market"),
            "line": rec.get("line"), "outcome": rec.get("outcome"), "team": rec.get("team"), "player": rec.get("player"),
            "value": round(float(value), 4), "value_text": value_text, "detail": detail, "threshold_text": threshold_text,
            "strength": "strong" if ratio >= strong_at else "notable", "exchange": exchange, "ratio": round(ratio, 3)}


def eval_flags(rec: dict) -> list:
    """All label candidates for one selection (pure; thresholds from CONFIG)."""
    if decided(rec):
        return []
    k = klass(rec)
    L = CONFIG["labels"]
    out = []
    agg = rec["agg"]
    # High volume
    t = L["high_volume"][k]
    if agg["vol"] >= t["min_volume"]:
        out.append(mk_flag("high_volume", rec, f"{money(agg['vol'])} traded", breakdown(rec, "vol", money), agg["vol"],
                           f"flag at {money(t['min_volume'])}+", agg["vol"] / t["min_volume"], t["strong_at"] / t["min_volume"]))
    # Large trade
    t = L["large_trade"][k]
    if agg["lt"] >= t["min_trade"] and agg["vol"] >= t["min_market_volume"]:
        best = sorted(rec["ex"].items(), key=_ex_lt_desc)
        exn = best[0][0] if best else None
        out.append(mk_flag("large_trade", rec, f"{money(agg['lt'])} single trade", f"on {EX_NAME.get(exn, exn)}; market total {money(agg['vol'])}" if exn else "",
                           agg["lt"], f"flag at {money(t['min_trade'])}+", agg["lt"] / t["min_trade"], t["strong_at"] / t["min_trade"], exn))
    # Big mover (per exchange; the biggest qualifying move)
    t = L["big_mover"][k]
    movers = []
    for n, x in rec["ex"].items():
        mv = x.get("move")
        if mv is None or abs(mv) < t["min_move"] or x["vol"] < t["min_exchange_volume"] or x["trades"] < t["min_exchange_trades"]:
            continue
        movers.append((abs(mv), n, x))
    if movers:
        movers.sort(key=_by_first_desc)
        a, n, x = movers[0]
        end = x.get("prob")
        start = (end - x["move"]) if end is not None else None
        since = when_et(x.get("first_ts")) if x.get("first_ts") else ""
        det = f"{EX_NAME.get(n, n)}: {pct(start)} to {pct(end)}" if start is not None and end is not None else EX_NAME.get(n, n)
        if since:
            det += f", since {since}"
        out.append(mk_flag("big_mover", rec, f"{signed(round(x['move'] * 100))} pts", det, a,
                           f"flag at {round(t['min_move'] * 100)}+ pts", a / t["min_move"], t["strong_at"] / t["min_move"], n))
    # Exchanges disagree (needs real money on both sides of the gap)
    t = L["exchanges_disagree"][k]
    q = [(n, x["prob"]) for n, x in rec["ex"].items() if x.get("prob") is not None and x["vol"] >= t["min_exchange_volume"]]
    if len(q) >= L["exchanges_disagree"]["min_exchanges"]:
        q.sort(key=_by_second_desc)
        hi, lo = q[0], q[-1]
        gap = hi[1] - lo[1]
        if gap >= t["min_gap"] - 1e-9:
            out.append(mk_flag("exchanges_disagree", rec, f"{round(gap * 100)} pts apart",
                               f"{EX_NAME.get(hi[0], hi[0])} {pct(hi[1])} vs {EX_NAME.get(lo[0], lo[0])} {pct(lo[1])}", gap,
                               f"flag at {round(t['min_gap'] * 100)}+ pts", gap / t["min_gap"], t["strong_at"] / t["min_gap"]))
    # Heavy activity
    t = L["heavy_activity"][k]
    if agg["trades"] >= t["min_trades"] and agg["vol"] >= t["min_market_volume"]:
        out.append(mk_flag("heavy_activity", rec, f"{int(agg['trades']):,} trades", breakdown(rec, "trades", _int_fmt), agg["trades"],
                           f"flag at {t['min_trades']:,}+ trades", agg["trades"] / t["min_trades"], t["strong_at"] / t["min_trades"]))
    return out


def _ex_lt_desc(item):
    return -(item[1].get("lt") or 0)


def _by_first_desc(item):
    return -item[0]


def _by_second_desc(item):
    return -item[1]


def _int_fmt(v) -> str:
    return f"{int(v):,}"


# ---------------- game matching, cadence, freeze ----------------
def parse_ko(ko):
    if not ko:
        return None
    try:
        d = datetime.fromisoformat(str(ko).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.replace(tzinfo=ET) if d.tzinfo is None else d.astimezone(ET)


def slate_games(slate: dict) -> list:
    out = []
    for g in slate.get("games") or []:
        out.append({"game_id": g.get("game_id"), "away": team_code(g.get("away")), "home": team_code(g.get("home")),
                    "kickoff_et": g.get("kickoff_et"), "kickoff": parse_ko(g.get("kickoff_et"))})
    return out


def cadence(now: datetime, games: list):
    """(seconds, name) for how often to pull right now (pure)."""
    cad = CONFIG["cadence_s"]
    win = timedelta(minutes=CONFIG["kickoff_window_min"])
    up = [g for g in games if g.get("kickoff") and g["kickoff"] > now]
    if any(g["kickoff"] - now <= win for g in up):
        return cad["kickoff_window"], "kickoff_window"
    if any(g["kickoff"].date() == now.date() for g in up):
        return cad["game_day"], "game_day"
    return cad["midweek"], "midweek"


def is_due(now: datetime, prev: dict, cad_s: int) -> bool:
    fa = (prev or {}).get("fetched_at")
    if not fa:
        return True
    try:
        last = datetime.fromisoformat(fa).astimezone(ET)
    except Exception:
        return True
    return (now - last).total_seconds() >= cad_s - CONFIG["due_tolerance_s"]


def build_blob(prev: dict, now: datetime, games: list, recs: list, lists_meta: dict, cad_s: int, cad_name: str, error, season, week) -> dict:
    """Merge a fresh pull (recs; None if the pull failed) into the previous blob. Games at/after kickoff are frozen."""
    prev_games = (prev or {}).get("games") or {}
    by_pair = {}
    for g in games:
        by_pair[(g["away"], g["home"])] = g
    per_game = {}
    seen = set()
    for r in recs or []:
        key = r["sid"]
        if key in seen:
            continue
        seen.add(key)
        sg = split_gid(r["gid"])
        if not sg:
            continue
        g = by_pair.get((sg[1], sg[2]))
        if not g:
            continue
        per_game.setdefault(g["game_id"], []).append(r)
    fetched = iso_et(now) if recs is not None else (prev or {}).get("fetched_at")
    out_games = {}
    for g in games:
        gid = g["game_id"]
        kicked = bool(g.get("kickoff") and g["kickoff"] <= now)
        old = prev_games.get(gid)
        base = {"game_id": gid, "away": g["away"], "home": g["home"], "kickoff_et": g["kickoff_et"]}
        if kicked:
            if old:
                e = dict(old)
                e.update(base)
                e["frozen"] = True
                e["frozen_at"] = old.get("frozen_at") or old.get("as_of") or (prev or {}).get("fetched_at")
            else:
                e = dict(base)
                e.update({"frozen": True, "frozen_at": None, "flags": [], "counts": {}, "tracked": 0,
                          "note": "No market data was captured before kickoff."})
            out_games[gid] = e
            continue
        if recs is None:
            e = dict(old) if old else dict(base)
            e.update(base)
            e.setdefault("frozen", False)
            e.setdefault("flags", [])
            e.setdefault("counts", {})
            e.setdefault("tracked", 0)
            out_games[gid] = e
            continue
        rs = per_game.get(gid, [])
        cands = {}
        for r in rs:
            for f in eval_flags(r):
                cands.setdefault(f["label"], []).append(f)
        flags, counts = [], {}
        cap = CONFIG["max_per_label_per_game"]
        for lab in LABEL_ORDER:
            fl = sorted(cands.get(lab, []), key=_by_ratio_desc)
            counts[lab] = len(fl)
            flags.extend(fl[:cap])
        note = "" if rs else "Linemate lists no markets for this game yet."
        out_games[gid] = dict(base, frozen=False, frozen_at=None, as_of=fetched, flags=flags, counts=counts, tracked=len(rs), note=note)
    stale_s = max(CONFIG["stale_min_s"], int(cad_s * CONFIG["stale_after_factor"]))
    return {"schema": 1, "display_only": True, "disclaimer": DISCLAIMER, "source": CONFIG["source"], "version": VERSION,
            "season": season, "week": week, "generated_at": iso_et(now), "fetched_at": fetched, "cadence_s": cad_s,
            "cadence_name": cad_name, "stale_after_s": stale_s, "last_error": error, "lists": lists_meta,
            "config": CONFIG, "games": out_games}


# ---------------- network (thin wrappers; tests replace these) ----------------
def fetch_list(sort_by: str, limit: int) -> list:
    last = None
    for attempt in range(2):
        try:
            r = requests.get(LINEMATE_API, params={"limit": limit, "sortBy": sort_by}, timeout=60,
                             headers={"Origin": "https://linemate.io", "Referer": "https://linemate.io/", "User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, list):
                    return [slim(e) for e in data]
                last = "unexpected payload"
            else:
                last = f"HTTP {r.status_code}"
        except Exception as exc:
            last = str(exc)[:120]
        time.sleep(3)
    raise RuntimeError(f"linemate {sort_by}: {last}")


def _signed(method: str, token: str, store: str, key: str):
    r = requests.request(method, f"{NETLIFY_API}/blobs/{SITE_ID}/{store}/{key}", timeout=30,
                         headers={"Authorization": f"Bearer {token}", "Accept": "application/json;type=signed-url"})
    return r


def blob_get(token: str, store: str, key: str):
    r = _signed("GET", token, store, key)
    if r.status_code == 404:
        return None
    if r.status_code >= 400:
        raise RuntimeError(f"blob get {store}/{key} {r.status_code}")
    r2 = requests.get(r.json()["url"], timeout=60)
    if r2.status_code == 404:
        return None
    if r2.status_code >= 400:
        raise RuntimeError(f"blob download {store}/{key} {r2.status_code}")
    return r2.text


def blob_put(token: str, store: str, key: str, text: str):
    r = _signed("PUT", token, store, key)
    if r.status_code >= 400:
        raise RuntimeError(f"blob put {store}/{key} {r.status_code}")
    r2 = requests.put(r.json()["url"], data=text.encode("utf-8"), timeout=60, headers={"Content-Type": "application/json"})
    if r2.status_code >= 400:
        raise RuntimeError(f"blob upload {store}/{key} {r2.status_code}")


# ---------------- entry point ----------------
def run(netlify_token: str = "", mode: str = "dry", now_override: str = "", time_budget_s: int = 240):
    out = {"version": VERSION, "mode": mode, "ok": True, "wrote": False}
    started = time.time()
    try:
        tok = netlify_token.strip()
        if mode in ("auto", "force") and not tok:
            raise RuntimeError("netlify_token run input is empty")
        now = datetime.fromisoformat(now_override).astimezone(ET) if now_override else now_et()
        out["now_et"] = iso_et(now)
        raw = blob_get(tok, SLATE_STORE, SLATE_KEY) if tok else None
        if raw is None:
            raise RuntimeError("slate not readable (game list and kickoff times come from the published slate)")
        slate = json.loads(raw)
        games = slate_games(slate)
        out["games"] = len(games)
        prev = None
        praw = blob_get(tok, OUT_STORE, OUT_KEY)
        if praw:
            try:
                prev = json.loads(praw)
            except Exception:
                prev = None
        if prev and (prev.get("season"), prev.get("week")) != (slate.get("season"), slate.get("week")):
            prev = None
        cad_s, cad_name = cadence(now, games)
        out["cadence"] = {"seconds": cad_s, "name": cad_name}
        live = [g for g in games if g.get("kickoff") and g["kickoff"] > now]
        newly_kicked = prev is not None and any(g["game_id"] in (prev.get("games") or {}) and not prev["games"][g["game_id"]].get("frozen")
                                                   and g.get("kickoff") and g["kickoff"] <= now for g in games)
        if mode != "force" and not newly_kicked and (not live or not is_due(now, prev, cad_s)):
            out["skipped"] = "nothing live to track" if not live else "not due yet"
            return out
        recs, meta, err = [], {}, None
        if live:
            for sort_by, title in CONFIG["lists"].items():
                if time.time() - started > time_budget_s - 70:
                    err = f"time budget reached before {title}"
                    break
                try:
                    rows = fetch_list(sort_by, CONFIG["list_limit"])
                    recs.extend(rows)
                    meta[title] = {"entries": len(rows)}
                except Exception as exc:
                    err = str(exc)[:200]
                    _err("fetch", exc)
                time.sleep(1.5)
            if not recs:
                recs = None
        else:
            recs = None
        error = {"at": iso_et(now), "message": err} if err else None
        if recs is None and not error:
            error = None
        blob = build_blob(prev, now, games, recs, meta, cad_s, cad_name, error, slate.get("season"), slate.get("week"))
        out["summary"] = {gid: {"frozen": e.get("frozen"), "flags": len(e.get("flags") or []), "counts": e.get("counts")}
                          for gid, e in blob["games"].items()}
        out["last_error"] = error
        if mode == "dry":
            return out
        blob_put(tok, OUT_STORE, OUT_KEY, json.dumps(blob, separators=(",", ":")))
        out["wrote"] = True
    except Exception as exc:
        _err("run", exc)
        out["ok"] = False
    out["errors"] = ERRORS
    return out
