"""
Football weekly review — Notte function (Mondays 12:00 PM ET; DISABLED until James approves).

Deterministic (no LLM) version of the numbers part of football-db/review.py, read from NCB
`prediction_grades` (live rows only, is_test = 0):
  - by week: games, winner right, margin MAE vs the 10.62 baseline, total MAE vs 10.82
  - by stat: floor hit rate and prediction hit rate (information only: no target, never a gate; James t236u Nov 30 2026)
  - by model_version: the same headline numbers
  - worst game misses (margin error) and the floor misses count by stat
Output: markdown returned in the run result AND stored in NCB `load_log`
(tbl = report:weekly-review, one row per ET date matched on ts_et; no row_key), cut to the TEXT limit.
box/pull_reports.py writes it to /workspace/knowledge/weekly-review/<date>/Football IQ Bot.md
(file out; no messages). The OPEN TASKS / NEEDS / IDEAS sections of the old Grok routine are
judgment work and stay with the bot (see docs/ROUTINES.md).
Modes: auto, dry (no writes).  Keys are run inputs; never printed.
"""

VERSION = "football-weekly-review v1.2 2026-11-30"
BASE_MARGIN_MAE, BASE_TOTAL_MAE = 10.62, 10.82

#@@HELPERS@@


def _rate(xs):
    xs = [int(float(x)) for x in xs if x not in (None, "", "None")]
    return "-" if not xs else f"{sum(xs) / len(xs):.1%} (n={len(xs)})"


def _mean(xs):
    xs = [float(x) for x in xs if x not in (None, "", "None")]
    return None if not xs else sum(xs) / len(xs)


def _group(rows, key):
    g = {}
    for r in rows:
        g.setdefault(str(r.get(key)), []).append(r)
    return g


def render(rows: list, season: int, n: datetime) -> str:
    live = [r for r in rows if str(r.get("is_test")) in ("0", "False", "false", "None", "")]
    games = [r for r in live if r.get("kind") == "game"]
    lines = [r for r in live if r.get("kind") == "line"]
    o = [f"# Football IQ weekly review (deterministic) - season {season}",
         f"Generated {n:%Y-%m-%d %I:%M %p} ET by {VERSION}. LIVE rows only. Football data only (no betting or line data).", ""]
    if not live:
        o.append("Nothing graded yet.")
        return "\n".join(o)
    o += ["## By week", "| week | games | winner right | margin MAE (vs 10.62) | total MAE (vs 10.82) | floor hit | prediction hit |",
          "|---|---|---|---|---|---|---|"]
    gw, lw = _group(games, "week"), _group(lines, "week")
    for wk in sorted(set(gw) | set(lw), key=_wkey):
        g, ln = gw.get(wk, []), lw.get(wk, [])
        mm, tm = _mean([r.get("margin_abs_err") for r in g]), _mean([r.get("total_abs_err") for r in g])
        wr = sum(int(float(r.get("winner_right") or 0)) for r in g)
        o.append(f"| {wk} | {len(g)} | {wr}/{len(g)} | {_fmt(mm, BASE_MARGIN_MAE)} | {_fmt(tm, BASE_TOTAL_MAE)} | "
                 f"{_rate([r.get('floor_hit') for r in ln])} | {_rate([r.get('pred_hit') for r in ln])} |")
    o += ["", "## By stat (information only, no target)", "| stat | floor hit | prediction hit | floor misses |", "|---|---|---|---|"]
    for st, ln in sorted(_group(lines, "stat").items()):
        miss = sum(1 for r in ln if str(r.get("floor_hit")) in ("0", "False", "false"))
        o.append(f"| {st} | {_rate([r.get('floor_hit') for r in ln])} | {_rate([r.get('pred_hit') for r in ln])} | {miss} |")
    o += ["", "## By model version", "| model_version | games | winner right | margin MAE | total MAE | floor hit |", "|---|---|---|---|---|---|"]
    gv, lv = _group(games, "model_version"), _group(lines, "model_version")
    for mv in sorted(set(gv) | set(lv)):
        g = gv.get(mv, [])
        wr = sum(int(float(r.get("winner_right") or 0)) for r in g)
        o.append(f"| {mv} | {len(g)} | {wr}/{len(g)} | {_fmt(_mean([r.get('margin_abs_err') for r in g]), BASE_MARGIN_MAE)} | "
                 f"{_fmt(_mean([r.get('total_abs_err') for r in g]), BASE_TOTAL_MAE)} | {_rate([r.get('floor_hit') for r in lv.get(mv, [])])} |")
    worst = sorted([r for r in games if r.get("margin_abs_err") not in (None, "")],
                   key=_margin_key, reverse=True)[:15]
    o += ["", "## Worst game misses (margin error)", "| game | pred winner / actual | margin err | total err | cause |", "|---|---|---|---|---|"]
    for r in worst:
        o.append(f"| {r.get('game_id')} | {r.get('pred_winner')}/{r.get('actual_winner')} | {float(r['margin_abs_err']):.1f} | "
                 f"{_num(r.get('total_abs_err'))} | {str(r.get('cause_summary') or '')[:120]} |")
    return "\n".join(o)


def _wkey(w):
    try:
        return int(float(w))
    except (TypeError, ValueError):
        return 99


def _margin_key(r):
    return float(r["margin_abs_err"])


def _num(v):
    try:
        return f"{float(v):.1f}"
    except (TypeError, ValueError):
        return "-"


def _fmt(v, base):
    return "-" if v is None else f"{v:.2f} ({v - base:+.2f})"


def run(ncb_api_key: str = "", ncb_instance: str = "", mode: str = "auto", season: int = 2026):
    KEYS.update({"ncb": ncb_api_key.strip(), "ncb_instance": ncb_instance.strip()})
    started = time.time()
    dry = mode != "auto"
    out = {"version": VERSION, "mode": mode}
    try:
        n = now_et()
        rows = ncb_read_all("prediction_grades", {"season": int(season)})
        md = render(rows, int(season), n)
        out.update({"rows": len(rows), "markdown": md[:TEXT_MAX]})
        log_row("report:weekly-review", mode, len(rows), md, dry, key_suffix=n.strftime("%Y-%m-%d"))
    except Exception as exc:
        _err("run", exc)
    out.update({"errors": ERRORS, **STATS, "seconds": round(time.time() - started)})
    return out
