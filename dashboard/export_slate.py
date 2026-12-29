#!/usr/bin/env python3
"""export_slate.py - build dashboard/data/slate.json for the Football IQ dashboard (football-only; NO betting/line data).

Reads OUR frozen projections (DuckDB `predictions` view: floor / prediction / ceiling / anytime-TD prob per player line)
and OUR graded history (`prediction_grades`), and writes one JSON file the static dashboard loads.

Model probability per stat (walk-forward: only weeks BEFORE the exported week are used, no look-ahead):
  p_floor = share of graded lines with actual >= floor        (prediction_grades.floor_hit)
  p_pred  = share with actual >= prediction                   (prediction_grades.pred_hit)
  p_ceil  = share with actual >  ceiling                      (prediction_grades.above_ceiling)
Stats with fewer than --min-graded graded lines fall back to DEFAULTS (design targets of the published numbers).
The dashboard turns these three anchors into P(actual >= any number) - see probability() in app.js.

Usage (box):
  /usr/bin/python3 dashboard/export_slate.py                       # latest week with frozen lines, default DB ($FDB)
  /usr/bin/python3 dashboard/export_slate.py --week 11 --season 2026 --out dashboard/data/slate.json
Exit: 0 ok, 1 error (no lines, banned key, DB missing).

export_version 2026.12.18-p2 (P2 item 6): each game also carries team_lines (team points, field goals, sacks, total yards,
floor / prediction / ceiling, each with its write-up) and game_props (half / quarter leaders and yes / no calls), display only."""
import argparse, datetime as dt, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football-db"))
from no_market_guard import banned  # noqa: E402

# Fallback anchors when a stat has too few graded lines. Floor = published conservative number (built to hit most of
# the time); prediction = model median; ceiling = tau .85 coverage (triplet_lib.py) -> ~15% land above it.
DEFAULTS = {"p_floor": 0.80, "p_pred": 0.50, "p_ceil": 0.15}
PLAYER_STATS = ["pass att", "completions", "pass yds", "pass TD", "INT", "rush att", "rush yds",
                "receptions", "rec yds", "rush+rec yds", "anytime TD"]


def keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from keys(v)


def calibration(con, season, week, min_graded):
    """Per-stat hit shares from graded live player lines in weeks before (season, week).
    Counts one frozen version per game (prefer *_post_inactives, else the latest freeze) so a
    pre- and post-inactives grade of the same game is not averaged twice (096 / 095 change 5)."""
    try:
        rows = con.execute(
            """with versions as (
                 select g.game_id, g.model_version,
                        max(f.created_at_et) as created_at_et,
                        cast(g.model_version like '%_post_inactives' as integer) as pri
                 from prediction_grades g
                 left join predictions_frozen f on f.pred_id = g.pred_id
                 where g.kind = 'line' and not coalesce(g.is_test, false) and g.player is not null
                   and g.floor_hit is not null and (g.season < ? or (g.season = ? and g.week < ?))
                 group by g.game_id, g.model_version
               ), keep as (
                 select game_id, model_version
                 from versions
                 qualify row_number() over (partition by game_id order by pri desc, created_at_et desc nulls last) = 1
               )
               select g.stat, count(*) n, avg(g.floor_hit::double) pf, avg(g.pred_hit::double) pp, avg(g.above_ceiling::double) pc,
                      count(case when g.prediction > 0 then 1 end) n_pos,
                      avg(case when g.prediction > 0 then g.pred_hit::double end) pp_pos
               from prediction_grades g
               join keep k on k.game_id = g.game_id and k.model_version = g.model_version
               where g.kind = 'line' and not coalesce(g.is_test, false) and g.player is not null
                 and g.floor_hit is not null and (g.season < ? or (g.season = ? and g.week < ?))
               group by g.stat""", [season, season, week, season, season, week]).fetchall()
    except Exception as e:  # table missing on a fresh DB -> defaults everywhere
        print(f"WARN calibration: {e}", file=sys.stderr)
        rows = []
    cal = {}
    for st in PLAYER_STATS:
        cal[st] = dict(DEFAULTS, n=0, source="default")
    for st, n, pf, pp, pc, n_pos, pp_pos in rows:
        if st not in cal or n < min_graded or pf is None:
            continue
        # Dec 21 2026 (cal v2, Week 15 INT legs): a line whose prediction is 0 always "hits" (actual >= 0), so pooling it
        # into p_pred inflated the chance at every positive prediction. INT: 44 lines predicted 0 hit 100%, 69 predicted 1
        # hit 52%, pooled p_pred 0.8367 was used for "1+ INT" on every QB (Kalshi ~50%, Week 15 hit 47%). p_pred now uses
        # only lines with prediction > 0 when there are min_graded of them. Walk-forward (test weeks 12-15, train on earlier
        # weeks): INT Brier 0.3366 -> 0.2816, all stats 0.2467 -> 0.2451 (backtest/CAL_V2_ZERO_PREDICTION_20261221.md).
        # p_floor keeps every line: the same cut on floors scored worse (0.1245 -> 0.1262), so it is not used.
        if n_pos is not None and n_pos >= min_graded and pp_pos is not None:
            pp = pp_pos
        # keep anchors ordered and away from 0/1 so the curve stays monotone and finite
        pf = min(max(pf, 0.55), 0.98)
        pp = min(max(pp if pp is not None else 0.5, 0.20), pf - 0.02)
        pc = min(max(pc if pc is not None else 0.15, 0.02), pp - 0.02)
        cal[st] = {"p_floor": round(pf, 4), "p_pred": round(pp, 4), "p_ceil": round(pc, 4), "n": int(n), "source": "graded"}
    return cal


def iso(v):
    return v.isoformat() if hasattr(v, "isoformat") else v


def add_published(a, now, sched, games, lines):
    """Add games with no freeze yet from the newest PUBLISHED.json made before kickoff. Returns games added."""
    import math
    import pred_lib as P
    n = 0
    files = P.pub_files(a.week, a.published)
    for gid, (at, ht, gd, gt) in sorted(sched.items(), key=lambda kv: (kv[1][2] or "", kv[1][3] or "", kv[0])):
        if gid in games or not gd or not gt:
            continue
        ko = P.kickoff_dt(gd, gt)
        # t168 (James Nov 22 2026, "Only if a game is over do you stop showing games"): a game that kicked off before it
        # froze stays on the slate (its newest pre-kickoff numbers, asof < ko below). The page hides it once it is final;
        # sending stays pregame-only (slips.mjs, trade bot).
        cands = []
        for path, pulled, gset, d in files:
            if gset is not None and f"{at}@{ht}" not in gset:
                continue
            if not any(i.get("a") == at and i.get("h") == ht for i in d.get("items", [])):
                continue
            asof = pulled or dt.datetime.fromtimestamp(os.path.getmtime(path)).replace(microsecond=0)
            if asof < ko:
                cands.append((asof, path, d))
        if not cands:
            continue
        asof, path, d = max(cands, key=lambda c: c[0])
        g, pl = P.parse_game(d, at, ht)
        if g is None:
            continue
        mv = "published-" + P.sha(path)
        pw = None if g["pred_winner"] in (None, "TIE") or g["pred_margin"] is None else \
            round(0.5 * (1 + math.erf(g["pred_margin"] / P.P_WIN_SD / math.sqrt(2))), 3)
        games[gid] = {"game_id": gid, "away": at, "home": ht, "kickoff_et": iso(ko), "model_version": mv, "frozen": False,
                      "frozen_at_et": None, "published_at_et": iso(asof), "winner": g["pred_winner"], "margin": g["pred_margin"],
                      "total_pts": g["pred_total"], "p_win": pw}
        games[gid]["team_lines"] = team_lines_from(pl)
        games[gid]["game_props"] = list(g.get("game_props") or [])
        added = 0
        for i, l in enumerate(pl):  # index over ALL lines, same numbering as predict.py's line_id
            if l["player"] is None or l["stat"] not in PLAYER_STATS:
                continue
            lines.append({"line_id": f"{gid}|{mv}|{i:03d}", "game_id": gid, "team": l["team"], "player": l["player"],
                          "stat": l["stat"], "floor": l["floor"], "prediction": l["prediction"], "ceiling": l["ceiling"],
                          "td_prob": l["td_prob"], "lower_prob": bool(l["lower_prob_flag"])})
            added += 1
        if added:
            n += 1
        else:
            del games[gid]
    return n


EXPORT_VERSION = "2026.12.28-stakes1"   # games[].stakes: both teams' playoff stakes (football/playoff_stakes.py 1.0) for Quick slips (autoslip 2.2); was 2026.12.22-chance22: chance v2.2: spread from R23 every-week history; chance v2: per-line chance_at (dashboard/chance_v2.py); was 2026.12.21-cal2 (cal v2: p_pred from lines with prediction > 0 (was 2026.12.18-p2.1)   # P2 item 6: games[].team_lines (with why) and games[].game_props
TEAM_STATS = ["team points", "team FGs", "team sacks", "team total yards"]


def team_lines_from(lines):
    """P2 item 6 (Dec 18 2026): team lines (points, field goals, sacks, total yards) as published, display only."""
    out = []
    for l in lines or []:
        if l.get("player") is None and l.get("stat") in TEAM_STATS:
            out.append({"team": l["team"], "stat": l["stat"], "floor": l.get("floor"), "prediction": l.get("prediction"),
                        "ceiling": l.get("ceiling")})
    out.sort(key=lambda x: (x["team"] or "", TEAM_STATS.index(x["stat"])))
    return out


def add_team_lines_frozen(con, season, week, games):
    """Team lines and game props (half / quarter leaders, yes / no props from THRESHOLDS.md) for frozen games, from the same
    freeze the player lines came from. Fail-soft: a missing table leaves the game without them."""
    try:
        for gid, mv, team, stat, fl, pr, ce in con.execute(
                """select l.game_id, l.model_version, l.team, l.stat, l.floor, l.prediction, l.ceiling
                   from predictions_frozen_lines l join predictions_frozen f using (pred_id)
                   where f.season = ? and f.week = ? and not coalesce(f.is_test, false) and l.player is null""",
                [season, week]).fetchall():
            g = games.get(gid)
            if g is None or g.get("model_version") != mv or stat not in TEAM_STATS:
                continue
            g.setdefault("team_lines", []).append({"team": team, "stat": stat, "floor": fl, "prediction": pr, "ceiling": ce})
        for gid, mv, props in con.execute(
                "select game_id, model_version, game_props_json from predictions_frozen where season = ? and week = ? and not coalesce(is_test, false)",
                [season, week]).fetchall():
            g = games.get(gid)
            if g is None or g.get("model_version") != mv:
                continue
            try:
                g["game_props"] = [str(x) for x in json.loads(props or "[]")]
            except Exception:
                g["game_props"] = []
        for g in games.values():
            g.setdefault("team_lines", []).sort(key=lambda x: (x["team"] or "", TEAM_STATS.index(x["stat"])))
            g.setdefault("game_props", [])
    except Exception as e:
        print(f"WARN team lines: {e}", file=sys.stderr)


TEAM_LAB = {"team points": "points", "team FGs": "field goals", "team sacks": "sacks by its defense", "team total yards": "total yards"}
LAST_LEAKS = []   # (team, stat, reason, matched text) for build write-ups held back by attach_team_why; read by the audit


def attach_team_why(games, records):
    """Each team line gets the write-up of the build record with the same team, stat and numbers (WHY.json); a line with
    no matching record gets a plain write-up from its own numbers. Never a write-up from a build with other numbers."""
    try:
        sys.path.insert(0, os.path.join(HERE, "..", "football"))
        import explain as _EX
        import plain_words as _PW
    except Exception:
        _EX = _PW = None
    del LAST_LEAKS[:]
    n = 0
    for g in games.values():
        for tl in g.get("team_lines") or []:
            rec = None
            for r in records or []:
                if r.get("kind") == "game" or r.get("stat") != tl["stat"] or r.get("team") != tl["team"]:
                    continue
                if r.get("away") not in (None, g.get("away")) or r.get("home") not in (None, g.get("home")):
                    continue
                if _EX is not None and _EX._numbers_match(r, tl):
                    rec = r
                    break
            text = None
            if rec is not None:
                try:
                    text = _EX.slim_text(rec)
                except Exception:
                    text = None
                # A build write-up with internal words never reaches the dashboard: the plain write-up is used instead.
                bad = _PW.find_leaks(text) if (text and _PW is not None) else []
                if bad:
                    LAST_LEAKS.extend((tl["team"], tl["stat"], why, hit) for why, hit in bad)
                    text, rec = None, None
            if not text:
                lab = TEAM_LAB.get(tl["stat"], tl["stat"].replace("team ", ""))
                text = (f"{tl['team']} {lab}: floor {tl['floor']:g} / prediction {tl['prediction']:g} / ceiling {tl['ceiling']:g}. "
                        "The floor and ceiling are the 10th and 90th percentile of the model's range for this team; "
                        "the prediction is the model's middle number. No step-by-step record was saved for this line in this build."
                        if None not in (tl.get("floor"), tl.get("prediction"), tl.get("ceiling")) else
                        f"{tl['team']} {lab}: prediction {tl.get('prediction')}. No step-by-step record was saved for this line in this build.")
            else:
                n += 1
            tl["why"] = {"text": text, "asof": (rec or {}).get("asof")}
    return n


def _why_sources(a):
    """(paths, records) for this week's WHY.json files, newest first. Fail-soft: ([], [])."""
    try:
        sys.path.insert(0, os.path.join(HERE, "..", "football"))
        import explain as _EX
        roots = [os.environ.get("FOOTBALL_ROOT") or "", "/workspace/football",
                 os.path.join(HERE, "..", "football"), os.path.dirname(a.published or "") if a.published else ""]
        # Prefer the WHY.json written next to the PUBLISHED.json this export read, so text and numbers come from one build.
        side = [os.path.join(os.path.dirname(p_), "WHY.json") for p_ in sorted(glob.glob(a.published))] if a.published else []
        side = [p_ for p_ in side if os.path.exists(p_)]
        # All of this week's WHY.json files (full publish + every post-inactives window), newest first; a window build only
        # covers its own games, so earlier windows' write-ups must stay attachable. attach_to_slate keeps only records whose
        # floor / prediction / ceiling equal the line's.
        if os.environ.get("WHY_JSON"):
            paths = [os.environ["WHY_JSON"]]
        else:
            paths = sorted(side, key=os.path.getmtime, reverse=True) + [p_ for p_ in _EX.find_whys(a.week, [r for r in roots if r]) if p_ not in side]
        return paths, (_EX.load_whys(paths) if paths else [])
    except Exception as e:
        print(f"WARN why sources: {e}", file=sys.stderr)
        return [], []


def game_sd_context(con, season, week, why_recs):
    """{game_id: {dome, wind_mph, wind_source}} for the per-game total SD. Roof from the schedule; wind from the model's
    own pre-kickoff forecast in the newest WHY.json game record (the same forecast the projection used). Unknown wind
    stays None (treated as under 15 mph and flagged in the write-up)."""
    ctx = {}
    try:
        for gid, roof in con.execute("select game_id, roof from games where season = ? and week = ?", [season, week]).fetchall():
            ctx[gid] = {"dome": str(roof or "").lower() in ("dome", "closed"), "wind_mph": None, "wind_source": None}
    except Exception as e:
        print(f"WARN game sd context: {e}", file=sys.stderr)
    seen = set()
    for rec in why_recs or []:   # newest file first: keep the first record per game
        if rec.get("kind") != "game":
            continue
        gid = rec.get("game_id") or (f"{season}_{int(week):02d}_{rec.get('away')}_{rec.get('home')}" if rec.get("away") else None)
        if not gid or gid in seen:
            continue
        seen.add(gid)
        w = rec.get("weather") or {}
        c = ctx.setdefault(gid, {"dome": False, "wind_mph": None, "wind_source": None})
        if w.get("indoors"):
            c["dome"] = True
        if w.get("found") and w.get("wind") is not None:
            c["wind_mph"] = int(w["wind"])
            c["wind_source"] = "model forecast" + (f" pulled {w['pulled']}" if w.get("pulled") else "")
    return ctx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("FDB", "/workspace/football-db/football.duckdb"))
    ap.add_argument("--season", type=int)
    ap.add_argument("--week", type=int)
    ap.add_argument("--out", default=os.path.join(HERE, "data", "slate.json"))
    ap.add_argument("--min-graded", type=int, default=30)
    ap.add_argument("--published", help="PUBLISHED.json glob for not-yet-frozen games (default football/week{N}/PUBLISHED.json)")
    ap.add_argument("--no-published", action="store_true", help="frozen games only")
    ap.add_argument("--no-listed-strikes", action="store_true", help="model strike grid only (skip the Kalshi strike-value list)")
    a = ap.parse_args()
    if not os.path.exists(a.db):
        print(f"EXPORT ERROR: DB not found: {a.db}", file=sys.stderr)
        return 1
    import duckdb
    con = duckdb.connect(a.db, read_only=True)

    now = dt.datetime.now()  # box clock is America/New_York (pred_lib.now_et)
    if a.season is None or a.week is None:
        r = None
        try:  # the week of the next game that has not kicked off
            r = con.execute("""select season, week from games
                               where strptime(gameday || ' ' || gametime, '%Y-%m-%d %H:%M') > ?
                               order by gameday, gametime limit 1""", [now]).fetchone()
        except Exception:
            pass
        r = r or con.execute("select season, week from predictions order by season desc, week desc limit 1").fetchone()
        if not r:
            print("EXPORT ERROR: no upcoming games and no frozen predictions", file=sys.stderr)
            return 1
        a.season = a.season or r[0]
        a.week = a.week or r[1]

    # 1) frozen: latest freeze per game (a post-inactives re-freeze supersedes the first freeze)
    rows = con.execute(
        """with latest as (
             select game_id, arg_max(model_version, frozen_at_et) mv from predictions
             where season = ? and week = ? group by game_id)
           select p.line_id, p.game_id, p.model_version, p.frozen_at_et, p.kickoff_et, p.team, p.player, p.stat,
                  p.floor, p.prediction, p.ceiling, p.td_prob, p.lower_prob_flag, p.winner, p.margin, p.total, p.p_win
           from predictions p join latest l on p.game_id = l.game_id and p.model_version = l.mv
           where p.player is not null
           order by p.kickoff_et, p.game_id, p.team, p.player, p.stat""", [a.season, a.week]).fetchall()

    sched = {}
    try:
        for gid, at, ht, gd, gt in con.execute(
                "select game_id, away_team, home_team, gameday, gametime from games where season = ? and week = ?",
                [a.season, a.week]).fetchall():
            sched[gid] = (at, ht, gd, gt)
    except Exception:
        pass

    games, lines = {}, []
    for (line_id, gid, mv, frozen, ko, team, player, stat, fl, pr, ce, tdp, lpf, win, mar, tot, pw) in rows:
        if stat not in PLAYER_STATS:
            continue
        if gid not in games:
            parts = gid.split("_")  # game_id = SEASON_WK_AWAY_HOME
            at, ht = sched[gid][:2] if gid in sched else ((parts[2], parts[3]) if len(parts) >= 4 else ("", ""))
            games[gid] = {"game_id": gid, "away": at, "home": ht, "kickoff_et": iso(ko), "model_version": mv, "frozen": True,
                          "frozen_at_et": iso(frozen), "winner": win, "margin": mar, "total_pts": tot, "p_win": pw}
        lines.append({"line_id": line_id, "game_id": gid, "team": team, "player": player, "stat": stat,
                      "floor": fl, "prediction": pr, "ceiling": ce, "td_prob": tdp, "lower_prob": bool(lpf)})

    try:
        for gid, note in con.execute(
                """select game_id, arg_max(note, created_at_et) from predictions_frozen
                   where season = ? and week = ? and not coalesce(is_test, false) and note like 'revision:%'
                   group by game_id""", [a.season, a.week]).fetchall():
            if gid in games and note:
                games[gid]["revision_note"] = note
    except Exception as e:
        print(f"WARN revision notes: {e}", file=sys.stderr)

    add_team_lines_frozen(con, a.season, a.week, games)

    # 2) not frozen yet: newest published projection (same parser and source rules as predict.py), so picks open
    #    as soon as the model publishes. Tagged model_version "published-<sha12>"; numbers can change at the freeze.
    n_pub = 0
    if not a.no_published:
        n_pub = add_published(a, now, sched, games, lines)

    if not lines:
        print(f"EXPORT ERROR: no player lines for {a.season} week {a.week}", file=sys.stderr)
        return 1

    # Game winner / spread / total from OUR margin and total only (dashboard/game_bets.py). Never copied from a book.
    # FIB-33: per-game total SD (football inputs: projected total, dome, wind 15+, projected margin) + every listed Kalshi
    # strike VALUE (threshold only, no prices) + a wide model grid.
    sys.path.insert(0, HERE)
    from game_bets import attach_game_bets, total_sd_from_grades
    total_sd, n_tot = total_sd_from_grades(con, a.season, a.week)
    why_paths, why_recs = _why_sources(a)
    ctx = game_sd_context(con, a.season, a.week, why_recs)
    n_tw = attach_team_why(games, why_recs)
    print(f"TEAM LINES: {sum(len(g.get('team_lines') or []) for g in games.values())} team lines ({n_tw} with a build write-up), "
          f"{sum(len(g.get('game_props') or []) for g in games.values())} game props on {len(games)} games")
    listed, strike_note = {}, "listed strikes skipped (--no-listed-strikes)"
    if not a.no_listed_strikes:
        from kalshi_game_strikes import listed_strikes
        listed, strike_note = listed_strikes(list(games.values()))
    print(f"GAME LINES: {strike_note}")
    attach_game_bets(games, total_sd=total_sd, total_sd_n=n_tot, ctx=ctx, listed=listed)
    try:   # game-line write-ups with the per-game SD arithmetic; fail-soft (the page has a plain fallback)
        sys.path.insert(0, os.path.join(HERE, "..", "football"))
        import line_why as _LW
        for g in games.values():
            g["bets_why"] = {key: _LW.render_game_bet(g, st, total_sd=total_sd)
                             for key, st in (("winner", "game winner"), ("margin", "spread"), ("total", "total pts"))}
    except Exception as e:
        print(f"WARN game-line write-ups: {e}", file=sys.stderr)

    # Chance v2 (Dec 21 2026): per-line Over/Under chances from the prediction blended with the player's recent games and
    # our graded misses (dashboard/chance_v2.py). Fail-soft: without it the page keeps the calibration curve below.
    # Off switch: FIQ_CHANCE_V2=0.
    n_chance = 0
    if os.environ.get("FIQ_CHANCE_V2", "1") != "0":
        try:
            import chance_v2 as _CV
            hist = _CV.fetch_history(a.season, cache_dir=os.environ.get("FIQ_NFL_CACHE"))
            n_chance = _CV.attach(lines, _CV.graded_from_db(con, a.season, a.week), hist, a.season, a.week, r23=_CV.load_r23_residuals())
        except Exception as e:
            print(f"WARN chance v2 (page keeps the old curve): {e}", file=sys.stderr)

    # Playoff stakes (Dec 28 2026, James): each game carries both teams' stakes entering this week (football/playoff_stakes.py,
    # from the games table's final scores only). Quick slips (autoslip.js 2.2) use them; fail-soft; off: FIQ_PLAYOFF_STAKES=0.
    stakes_note = "off"
    if os.environ.get("FIQ_PLAYOFF_STAKES", "1") != "0":
        try:
            sys.path.insert(0, os.path.join(HERE, "..", "football"))
            import playoff_stakes as _PS
            n_st = _PS.attach_to_games(games.values(), _PS.load_games_db(con, a.season), a.week)
            stakes_note = f"playoff_stakes {_PS.VERSION} on {n_st} games"
        except Exception as e:
            stakes_note = f"skipped: {str(e)[:120]}"
            print(f"WARN playoff stakes (slips keep every leg): {e}", file=sys.stderr)
    print(f"PLAYOFF STAKES: {stakes_note}")

    out = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "export_version": EXPORT_VERSION,
        "season": a.season, "week": a.week,
        "source": "frozen: football.duckdb predictions view (latest freeze per game); not frozen yet: newest PUBLISHED.json",
        "rule": "Football metrics only. Probabilities come from our graded history, never from prices.",
        "total_sd": total_sd, "total_sd_n": n_tot,
        "calibration": calibration(con, a.season, a.week, a.min_graded),
        "chance_model": f"v2 on {n_chance} lines" if n_chance else "calibration curve",
        "playoff_stakes": stakes_note,
        "games": sorted(games.values(), key=lambda g: (g["kickoff_et"] or "", g["game_id"])),
        "lines": lines,
    }
    # Deterministic why-records (templates, no LLM). Fail-soft: a missing WHY.json never fails the export.
    try:
        sys.path.insert(0, os.path.join(HERE, "..", "football"))
        import explain as _EX
        paths, recs = why_paths, why_recs
        wp = ", ".join(paths)
        if paths:
            trial = json.loads(json.dumps(out))  # attach on a copy; adopt only if clean
            _EX.attach_to_slate(trial, recs)
            bad = sorted({k for o in (trial["lines"] + trial["games"]) if o.get("why") for k in keys(o["why"]) if banned(k)})
            if bad:
                print(f"EXPLAIN SKIPPED (export continues): banned keys in why records {bad}")
            else:
                for src, dst in zip(trial["lines"], out["lines"]):
                    if src.get("why"):
                        dst["why"] = src["why"]
                for src, dst in zip(trial["games"], out["games"]):
                    if src.get("why"):
                        dst["why"] = src["why"]
                    if src.get("bets_why"):   # FIB-33: the game-line write-ups were built on the copy but never copied back
                        dst["bets_why"] = src["bets_why"]
                print(f"EXPLAIN: attached why on {sum(1 for l in out['lines'] if l.get('why'))}/{len(out['lines'])} lines and {sum(1 for g in out['games'] if g.get('why'))} games from {wp}")
    except Exception as e:
        print(f"EXPLAIN SKIPPED (export continues): {e}")

    hit = sorted({k for k in keys(out) if banned(k)})
    if hit:
        print(f"EXPORT ERROR: banned keys {hit}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1, default=lambda v: v.isoformat() if hasattr(v, "isoformat") else str(v))
    os.replace(tmp, a.out)
    print(f"EXPORT OK: {a.season} wk{a.week} {len(out['games'])} games ({n_pub} not frozen yet), {len(lines)} player lines, {sum(len(g.get('bets') or []) for g in out['games'])} game bets -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
