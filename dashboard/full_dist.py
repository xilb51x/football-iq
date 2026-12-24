#!/usr/bin/env python3
"""Separate export of the model's full prediction distribution for the dashboard.

Reads VOLUME_ALL.md (floor / median / ceiling for every volume row) and US.pkl
(expected TDs) saved with the frozen model run. Does not change thresholds.py,
the published pick list, or any freeze, and never recomputes post-freeze.

Usage:
  python3 dashboard/full_dist.py --season 2026 --week 11 --out /tmp/full_dist.json

The weekly publish job uploads the export to Netlify Blobs (store football, key
full_dist.json) via dashboard/football-deploy-box/publish_full_dist_blob.py.
Do not write it under dashboard/web/; the dashboard reads the blob at runtime.

Dec 18 2026 (P1 holds v1.0): players the same build's PUBLISHED.json holds blank (Questionable, Doubtful/Out,
no practice, unconfirmed role) get no line and no anytime-TD price here; they are listed under "held".
"""
from __future__ import annotations
import argparse, datetime as dt, json, math, os, pickle, re, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
try:   # per-line write-ups are optional: a missing/broken engine never blocks the export (the dashboard builds a plain fallback)
    sys.path.insert(0, os.path.join(_HERE, "..", "football"))
    import explain as _EX            # noqa: E402
    import line_why as _LW           # noqa: E402
    import td_share as _TS           # noqa: E402
except Exception:                    # pragma: no cover
    _EX = _LW = _TS = None

PLAYER_STATS = ["pass att", "completions", "pass yds", "pass TD", "INT", "rush att", "rush yds",
                "receptions", "rec yds", "rush+rec yds", "anytime TD"]
GAME_HDR = re.compile(r"^##\s+([A-Z]{2,3})\s+@\s+([A-Z]{2,3})\b")
ROW = re.compile(
    r"^\|\s*(?P<player>[^|]+?)\s*\|\s*(?P<stat>[^|]+?)\s*\|\s*(?P<floor>[-0-9.]+)\s*\|\s*"
    r"(?P<pred>[-0-9.]+)\s*\|\s*(?P<ceil>[-0-9.]+)\s*\|"
)
WINDOWS = ("tnf", "1pm", "early", "late", "snf", "mnf")


def norm_name(s):
    if not s:
        return ""
    s = re.sub(r"[.'`’]", "", str(s).lower().strip())
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", s)
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", norm_name(s)).strip("-") or "player"


def p_td(etd):
    if etd is None or not math.isfinite(etd) or etd < 0:
        return None
    return min(0.99, max(0.0, 1.0 - math.exp(-float(etd))))


def parse_volume_all(text):
    """Parse VOLUME_ALL.md tables into volume rows. Ignores narrative, not a recompute."""
    away = home = team = None
    rows = []
    for line in text.splitlines():
        m = GAME_HDR.match(line)
        if m:
            away, home = m.group(1), m.group(2)
            team = None
            continue
        if away and re.match(r"^\*\*%s\*\*" % re.escape(away), line):
            team = away
            continue
        if home and re.match(r"^\*\*%s\*\*" % re.escape(home), line):
            team = home
            continue
        m = ROW.match(line)
        if not m or not away or not team:
            continue
        player, stat = m.group("player").strip(), m.group("stat").strip()
        if player.lower() == "player" or stat not in PLAYER_STATS:
            continue
        try:
            fl, pr, ce = float(m.group("floor")), float(m.group("pred")), float(m.group("ceil"))
        except ValueError:
            continue
        fl, ce = band_p10_p90(stat, fl, pr, ce)
        rows.append({"away": away, "home": home, "team": team, "player_raw": player,
                     "stat": stat, "floor": fl, "prediction": pr, "ceiling": ce})
    return rows


Z_BAND = 0.84                 # VOLUME_ALL floor/ceiling = median -/+ 0.84 SD (the volume model's 20th/80th percentile)
Z_P10 = 1.2815515655446004    # published lines (football/model_range.py) use the 10th/90th percentile = median -/+ 1.2816 SD
YARD_STATS = {"pass yds", "rush yds", "rec yds", "rush+rec yds"}


def band_p10_p90(stat, fl, pr, ce):
    """Fix C (Dec 5 2026): full-distribution lines used to show the volume model's 20th/80th percentile as 'floor' and
    'ceiling', a band about 34% narrower than the 10th/90th that published lines use, under the same labels and the same
    probability curve. Read the 20/80 band as a normal (same rule as model_range.normal_band) and widen it to 10/90.
    A floor clipped at 0 stays 0. Yards round to whole yards, counts to 0.1 (the file's existing precision)."""
    nd = 0 if stat in YARD_STATS else 1
    f10 = 0.0 if fl <= 0 or pr <= 0 else max(0.0, pr - Z_P10 * (pr - fl) / Z_BAND)
    c10 = pr + Z_P10 * max(0.0, ce - pr) / Z_BAND
    f10, c10 = round(min(f10, pr), nd), round(max(c10, pr), nd)
    return (int(f10) if nd == 0 else f10), (int(c10) if nd == 0 else c10)


def name_map_from_published(data):
    """(team, norm(raw or full)) -> display full name, from a PUBLISHED.json dict."""
    out = {}
    for i in (data or {}).get("items") or []:
        team, raw, full = i.get("team"), i.get("name"), i.get("full") or i.get("name")
        if not team or not (raw or full):
            continue
        display = full or raw
        for key in (raw, full, display):
            if key:
                out[(team, norm_name(key))] = display
    return out


# P1 (Dec 18 2026): players the published build held back (Questionable, Doubtful/Out, no practice all week,
# unconfirmed role) must not get a full projection or an anytime-TD price on the dashboard either.
_HOLD_RE = re.compile(r":\s*blank,\s*(.*(?:questionable|doubtful|\bout\b|injured reserve|did not practice|unconfirmed role|pending official inactives|held until).*)$", re.I)


def held_from_published(data):
    """(team, norm(name)) -> reason, for players whose published lines are blank for an injury or role hold."""
    out = {}
    for i in (data or {}).get("items") or []:
        team = i.get("team")
        if not team or not (i.get("name") or i.get("full")):
            continue
        for ln in i.get("lines") or []:
            m = _HOLD_RE.search(str(ln))
            if m:
                for key in (i.get("name"), i.get("full")):
                    if key:
                        out[(team, norm_name(key))] = m.group(1).strip()
                break
    return out


def etd_map(us):
    """(team, norm_name) -> etd from a loaded US.pkl dict."""
    out = {}
    for key, e in (us or {}).get("etd", {}).items():
        if not isinstance(key, (list, tuple)) or len(key) < 2:
            continue
        team, name = key[0], key[1]
        if team and name is not None:
            out[(team, norm_name(name))] = e
    return out


def etd_why_map(us):
    """(team, norm_name) -> the inputs of that etd, recorded by football/user_stats.py (absent in older builds)."""
    out = {}
    for key, e in (us or {}).get("etd_why", {}).items():
        if isinstance(key, (list, tuple)) and len(key) >= 2 and isinstance(e, dict):
            out[(key[0], norm_name(key[1]))] = e
    return out


def _team_points(path_dir, away, home):
    """{team: projected points} from the game markdown in a run folder (None when absent)."""
    out = {}
    fn = os.path.join(path_dir or "", f"{away}_at_{home}.md")
    try:
        t = open(fn, encoding="utf-8", errors="replace").read()
    except OSError:
        return out
    m = re.search(r"Projected score: \*\*(\w+) ([\d.]+) [–-] (\w+) ([\d.]+)\*\*", t)
    if m:
        out[m.group(1)] = float(m.group(2))
        out[m.group(3)] = float(m.group(4))
    return out


def _why_ctx(vol_path, pub_path):
    """Rich volume rows + METRICS_APPLIED lines for write-ups; ({}, {}, {}) when the engine is unavailable."""
    if _EX is None or _LW is None:
        return {}, {}
    try:
        rows = _EX.parse_volume_all(open(vol_path, encoding="utf-8", errors="replace").read())
    except Exception:
        return {}, {}
    layers = {}
    ml_path = os.path.join(os.path.dirname(pub_path or vol_path), "METRICS_APPLIED.json")
    try:
        ml = json.load(open(ml_path, encoding="utf-8")) if os.path.isfile(ml_path) else {}
        for ln in (ml.get("lines") or []):
            layers[(ln.get("team"), _LW._last(ln.get("name")), ln.get("stat"))] = ln
    except Exception:
        layers = {}
    return _LW.index_volume(rows), layers


def resolve_player(team, raw, names):
    return names.get((team, norm_name(raw))) or raw


def line_id(gid, team, player, stat):
    return f"{gid}|dist|{team}|{slug(player)}|{stat}"


def game_id(season, week, away, home):
    return f"{int(season)}_{int(week):02d}_{away}_{home}" if False else f"{season}_{week}_{away}_{home}"


def _asof(path):
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(path)).replace(microsecond=0)
    except OSError:
        return None


def discover_volume_files(season, week, football_root, postinact_root):
    """VOLUME_ALL.md files from frozen-run folders, window-specific first, then the week folder."""
    found = []
    week_dir = os.path.join(football_root, f"week{week}")
    post = os.path.join(week_dir, "post_inactives")
    if os.path.isdir(post):
        for w in WINDOWS:
            p = os.path.join(post, w, "VOLUME_ALL.md")
            if os.path.isfile(p):
                found.append(("post_inactives/" + w, p, os.path.join(os.path.dirname(p), "PUBLISHED.json"),
                              _us_near(os.path.dirname(p),
                                       os.path.join(postinact_root, f"{season}w{week}_{w}"),
                                       os.path.join(postinact_root, f"{season}w{week}_{w}", "build"))))
    tag = f"{season}w{week}"
    if os.path.isdir(postinact_root):
        for w in WINDOWS:
            base = os.path.join(postinact_root, f"{tag}_{w}")
            for sub in ("build", "merged", ""):
                d = os.path.join(base, sub) if sub else base
                p = os.path.join(d, "VOLUME_ALL.md")
                if os.path.isfile(p):
                    pub = os.path.join(d, "PUBLISHED.json")
                    if not os.path.isfile(pub):
                        pub = os.path.join(base, "build", "PUBLISHED.json") if os.path.isfile(os.path.join(base, "build", "PUBLISHED.json")) else pub
                    found.append((f"postinact/{tag}_{w}/{sub or 'root'}", p, pub, _us_near(d, base)))
                    break
    p = os.path.join(week_dir, "VOLUME_ALL.md")
    if os.path.isfile(p):
        found.append(("week", p, os.path.join(week_dir, "PUBLISHED.json"),
                      _us_near(week_dir, football_root)))
    return found


def _us_near(*dirs):
    """Return US.pkl only from a run folder itself, never from that folder's parent."""
    for d in dirs:
        if not d:
            continue
        cand = os.path.join(d, "US.pkl")
        if os.path.isfile(cand):
            return cand
    return None


def _load_us(path):
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, "rb") as f:
            obj = pickle.load(f)
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def _load_published(path):
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _factor_text(row, ln):
    """FIX G (Dec 5 2026): the football-factor section for a full-distribution line, from its own metric-layer record
    (thresholds.py dist pass). Says plainly when the layer did not run for this line, never hides it."""
    if _EX is None:
        return None
    stat = row.get("stat")
    if not ln or not ln.get("dist"):
        return ("## Football factors\nThe football-factor layer (opposing defense, line health, fronts and boxes, referees, situational spots) "
                "did not run for this display-only line in this build, so none of it is in these numbers.\n")
    try:
        parts = str(row.get("game_id") or "").split("_")
        opp = (parts[3] if row.get("team") == parts[2] else parts[2]) if len(parts) >= 4 else None
        unit = _EX.PW.UNIT.get(stat, "")
        L = _EX.factor_section(ln, stat, unit, opp, float(ln.get("pred_in")), None, name=row.get("player"))
        return "\n".join(L).strip() + "\n"
    except Exception:
        return None


def _stat_why(row, vidx, layers, asof):
    """Per-line write-up for a full-distribution stat line (floor/ceiling are the 10th/90th percentile since Fix C, Dec 5 2026)."""
    if _LW is None or not vidx:
        return None
    try:
        key = (row["team"], _LW._last(row["player"]), row["stat"])
        vol = vidx.get(key)
        if not vol:
            return None
        sib = _LW.siblings_for(vidx, row["team"], row["player"])
        w = _LW.render_stat(row, vol=vol, layer=None, sibling=sib, band="10th/90th", published=False,
                            asof=asof.isoformat() if asof else None)
        text = w["text"]
        fx = _factor_text(row, layers.get(key))
        if fx:
            tail = "\n> Football data only"
            k = text.rfind(tail)
            text = (text[:k] + "\n" + fx + text[k:]) if k >= 0 else (text + "\n" + fx)
        return {"text": text, "math": w["math"], "asof": asof.isoformat() if asof else None}
    except Exception:
        return None


def _td_why(row, etd_why, gid, vol_path, asof):
    if _LW is None:
        return None
    try:
        parts = gid.split("_")
        away, home = (parts[2], parts[3]) if len(parts) >= 4 else (None, None)
        pts = _team_points(os.path.dirname(vol_path), away, home).get(row["team"])
        w = _LW.render_td(row, team_pts=(etd_why or {}).get("pts") or pts, etd_why=etd_why,
                          asof=asof.isoformat() if asof else None)
        return {"text": w["text"], "math": w["math"], "asof": asof.isoformat() if asof else None}
    except Exception:
        return None


def resolve_total_sd(season, week, explicit=None):
    """(sd, n_graded, source) for the TD range: --total-sd / FIQ_TOTAL_SD, else the model's graded game-total SD
    (same function export_slate.py uses for slate.total_sd), else the 13.7 default."""
    default = getattr(_TS, "TOTAL_SD_DEFAULT", 13.7) if _TS is not None else 13.7
    v = explicit if explicit is not None else os.environ.get("FIQ_TOTAL_SD")
    if v not in (None, ""):
        return float(v), None, "given"
    try:
        import duckdb
        from game_bets import total_sd_from_grades
        for p in (os.environ.get("FOOTBALL_DB"), "/workspace/football-db/football.duckdb"):
            if p and os.path.exists(p):
                con = duckdb.connect(p, read_only=True)
                sd, n = total_sd_from_grades(con, int(season), int(week))
                con.close()
                return float(sd), int(n), ("graded games" if n else "default")
    except Exception:
        pass
    return float(default), None, "default"


def _td_range_row(row, etd_why, total_sd):
    """Attach the display-only 10th/90th range to an anytime-TD line (no change to td_prob)."""
    if _TS is None:
        return
    try:
        r = _TS.p_range(etd_why, total_sd)
    except Exception:
        r = None
    if not r:
        return
    row["td_floor"] = round(r["lo"], 4)
    row["td_ceiling"] = round(r["hi"], 4)
    row["band"] = "p10_p90"
    row["td_range"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ("lo_step", "hi_step")}
    row["td_range"]["lo_step"] = {k: round(v, 4) for k, v in r["lo_step"].items()}
    row["td_range"]["hi_step"] = {k: round(v, 4) for k, v in r["hi_step"].items()}


def build_full_dist(season, week, football_root, postinact_root, kickoffs=None, total_sd=None):
    """Build the full-distribution payload from frozen-run artifacts only."""
    kickoffs = kickoffs or {}
    tsd, tsd_n, tsd_src = resolve_total_sd(season, week, total_sd)
    per_game = {}  # gid -> (priority, asof, source, rows, names, etd, us_path)
    # Lower index in discover list is more specific (window) and should win over the week file
    # if the file actually contains that game and is not after kickoff.
    files = discover_volume_files(season, week, football_root, postinact_root)
    for pri, (label, vol_path, pub_path, us_path) in enumerate(files):
        asof = _asof(vol_path)
        try:
            with open(vol_path, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        rows = parse_volume_all(text)
        _pubd = _load_published(pub_path)
        names = name_map_from_published(_pubd)
        held = held_from_published(_pubd)
        _us = _load_us(us_path)
        etd = etd_map(_us)
        etd_w = etd_why_map(_us)
        vidx, layers = _why_ctx(vol_path, pub_path)
        games = {}
        for r in rows:
            games.setdefault((r["away"], r["home"]), []).append(r)
        for (away, home), grows in games.items():
            # week field in game_id is unpadded in this project (2026_11_MIN_SF)
            gid = f"{season}_{week}_{away}_{home}"
            ko = kickoffs.get(gid)
            if ko is not None and asof is not None:
                ko_dt = ko if isinstance(ko, dt.datetime) else None
                if ko_dt is not None and asof >= ko_dt:
                    continue  # do not use a file written at/after kickoff
            cur = per_game.get(gid)
            if cur is not None and cur[0] <= pri:
                continue  # keep the earlier (more specific) source
            per_game[gid] = (pri, asof, label, grows, names, etd, us_path, vol_path, etd_w, vidx, layers, pub_path, held)

    lines = []
    sources = []
    held_out = []
    for gid, (pri, asof, label, grows, names, etd, us_path, vol_path, etd_w, vidx, layers, pub_path, held) in sorted(per_game.items()):
        sources.append({"game_id": gid, "source": label, "volume_all": vol_path,
                        "us_pkl": us_path, "asof_et": asof.isoformat() if asof else None})
        seen = set()
        team_players = {}
        for r in grows:
            player = resolve_player(r["team"], r["player_raw"], names)
            _hr = held.get((r["team"], norm_name(player))) or held.get((r["team"], norm_name(r["player_raw"])))
            if _hr:
                if (gid, r["team"], player) not in {(h["game_id"], h["team"], h["player"]) for h in held_out}:
                    held_out.append({"game_id": gid, "team": r["team"], "player": player, "reason": _hr})
                continue
            key = (r["team"], norm_name(player), r["stat"])
            if key in seen:
                continue
            seen.add(key)
            team_players.setdefault(r["team"], set()).add((norm_name(player), player, r["player_raw"]))
            row = {
                "line_id": line_id(gid, r["team"], player, r["stat"]),
                "game_id": gid, "team": r["team"], "player": player, "stat": r["stat"],
                "floor": r["floor"], "prediction": r["prediction"], "ceiling": r["ceiling"],
                "td_prob": None, "lower_prob": False, "published": False, "kind": "player", "band": "p10_p90",
            }
            _ln = layers.get((row["team"], _LW._last(row["player"]), row["stat"])) if _LW is not None else None
            if _ln and _ln.get("dist") and _ln.get("dist_apply") and _ln.get("mult"):
                # FIX G: the factor layer moves the whole display band by its multiplier (same rule as published lines)
                _m = float(_ln["mult"])
                for _k in ("floor", "prediction", "ceiling"):
                    if row.get(_k) is not None:
                        row[_k] = round(float(row[_k]) * _m, 1) if row["stat"] in ("receptions", "rush att") else round(float(row[_k]) * _m)
                row["factor_mult"] = _m
            w = _stat_why(row, vidx, layers, asof)
            if w:
                row["why"] = w
            lines.append(row)
        # Anytime TD for every player the model stored an expected-TD for in this run.
        used_etd = set()
        for team, plist in team_players.items():
            for nrm, display, raw in plist:
                e = etd.get((team, nrm))
                if e is None:
                    e = etd.get((team, norm_name(raw)))
                if e is None:
                    continue
                p = p_td(e)
                if p is None:
                    continue
                used_etd.add((team, nrm))
                used_etd.add((team, norm_name(raw)))
                row = {
                    "line_id": line_id(gid, team, display, "anytime TD"),
                    "game_id": gid, "team": team, "player": display, "stat": "anytime TD",
                    "floor": None, "prediction": None, "ceiling": None,
                    "td_prob": round(p, 4), "lower_prob": False, "published": False, "kind": "player",
                }
                _td_range_row(row, etd_w.get((team, nrm)) or etd_w.get((team, norm_name(raw))), tsd)
                if row.get("td_range"):
                    row["td_range"].update(total_sd_n=tsd_n, total_sd_source=tsd_src)
                w = _td_why(row, etd_w.get((team, nrm)) or etd_w.get((team, norm_name(raw))), gid, vol_path, asof)
                if w:
                    row["why"] = w
                lines.append(row)
        # etd entries that didn't already attach to a volume player (still from this run)
        parts = gid.split("_")
        away, home = (parts[2], parts[3]) if len(parts) >= 4 else (None, None)
        for (team, nrm), e in etd.items():
            if team not in (away, home) or (team, nrm) in used_etd or (team, nrm) in held:
                continue
            display = names.get((team, nrm)) or nrm
            p = p_td(e)
            if p is None:
                continue
            row = {
                "line_id": line_id(gid, team, display, "anytime TD"),
                "game_id": gid, "team": team, "player": display if names.get((team, nrm)) else display,
                "stat": "anytime TD", "floor": None, "prediction": None, "ceiling": None,
                "td_prob": round(p, 4), "lower_prob": False, "published": False, "kind": "player",
            }
            _td_range_row(row, etd_w.get((team, nrm)), tsd)
            if row.get("td_range"):
                row["td_range"].update(total_sd_n=tsd_n, total_sd_source=tsd_src)
            w = _td_why(row, etd_w.get((team, nrm)), gid, vol_path, asof)
            if w:
                row["why"] = w
            lines.append(row)
    return {
        "schema_version": 1,
        "season": int(season) if str(season).isdigit() else season,
        "week": int(week) if str(week).isdigit() else week,
        "source": "frozen-run VOLUME_ALL.md + US.pkl (full model distribution; not the published pick list)",
        "generated_at_et": dt.datetime.now().replace(microsecond=0).isoformat(),
        "sources": sources,
        "lines": lines,
        "held": held_out,
    }


def merge_full_dist(slate, dist):
    """Add unpublished full-distribution lines to a slate. Existing published lines win and are not changed."""
    if not slate or not dist:
        return slate
    if dist.get("season") is not None and slate.get("season") is not None and int(dist["season"]) != int(slate["season"]):
        return slate
    if dist.get("week") is not None and slate.get("week") is not None and int(dist["week"]) != int(slate["week"]):
        return slate
    def key(l):
        return (l.get("game_id"), l.get("team"), norm_name(l.get("player")), l.get("stat"))
    def player_key(l):
        return (l.get("game_id"), l.get("team"), norm_name(l.get("player")))
    published = set()
    for l in slate.get("lines") or []:
        lid = str(l.get("line_id") or "")
        if "|dist|" in lid or l.get("kind") == "game":
            continue
        published.add(player_key(l))
    have = {key(l) for l in slate.get("lines") or []}
    extra = []
    for l in dist.get("lines") or []:
        k = key(l)
        if k in have:
            continue
        have.add(k)
        sendable = player_key(l) in published
        row = dict(l)
        row["sendable"] = sendable
        row["role_uncertain"] = not sendable
        extra.append(row)
    slate.setdefault("lines", []).extend(extra)
    slate["full_dist"] = True
    slate["full_dist_added"] = len(extra)
    return slate


def attach_chance_v2(dist, season, week, db):
    """Dec 21 2026: same per-line chance_at as the slate export (dashboard/chance_v2.py). Fail-soft, off with FIQ_CHANCE_V2=0."""
    if os.environ.get("FIQ_CHANCE_V2", "1") == "0" or not db or not os.path.exists(db):
        print("CHANCE v2: skipped for full_dist (off or no football db); the page keeps the old curve")
        return 0
    try:
        import duckdb
        sys.path.insert(0, _HERE)
        import chance_v2 as CV
        con = duckdb.connect(db, read_only=True)
        hist = CV.fetch_history(season, cache_dir=os.environ.get("FIQ_NFL_CACHE"))
        return CV.attach(dist.get("lines") or [], CV.graded_from_db(con, season, week), hist, season, week, r23=CV.load_r23_residuals())
    except Exception as e:
        print(f"WARN chance v2 for full_dist (page keeps the old curve): {e}", file=sys.stderr)
        return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Export the model's full prediction distribution for the dashboard.")
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--week", type=int, default=11)
    ap.add_argument("--football-root", default=os.environ.get("FOOTBALL_ROOT", "/workspace/football"))
    ap.add_argument("--postinact-root", default=os.environ.get("FOOTBALL_POSTINACT", "/workspace/football_postinact"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "full_dist.json"))
    ap.add_argument("--db", default=os.environ.get("FDB", "/workspace/football-db/football.duckdb"),
                    help="football db with prediction_grades, for chance v2 (skipped when missing)")
    ap.add_argument("--total-sd", type=float, default=None, help="game-total SD for the anytime-TD range (default: graded SD from the football db, else 13.7)")
    a = ap.parse_args(argv)
    dist = build_full_dist(a.season, a.week, a.football_root, a.postinact_root, total_sd=a.total_sd)
    attach_chance_v2(dist, a.season, a.week, a.db)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(dist, f, indent=1)
        f.write("\n")
    n = len(dist["lines"])
    games = len({l["game_id"] for l in dist["lines"]})
    atd = sum(1 for l in dist["lines"] if l["stat"] == "anytime TD")
    atr = sum(1 for l in dist["lines"] if l["stat"] == "anytime TD" and l.get("td_range"))
    print(f"FULL DIST OK: {a.season} wk{a.week} {games} games, {n} lines ({atd} anytime TD, {atr} with a 10th/90th range) -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
