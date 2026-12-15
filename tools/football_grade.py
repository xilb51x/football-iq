#!/usr/bin/env python3
"""football_grade.py - post-game grader driver for GitHub Actions (.github/workflows/football-grade.yml).
Football metrics only. NO betting/line data is read, written or reported. Runs ONLY on the Actions runner, never on the Grok box.

What it does (one call per workflow run, subcommands below):
  weeks   print the NFL weeks to refresh/grade (explicit --week, else the newest kicked-off week + the previous week while it is recent)
  grade   for each week: decide which games are FINAL (score + player/team stats loaded by nflverse), find the published projections
          that existed BEFORE kickoff, grade them with football-db/grade.py (floor / prediction / ceiling / winner / margin / total /
          anytime TD, football cause flags), tag wide misses with a root cause, report the receiving-yards floor hit rate by floor
          variant (A2 per-player floor vs the old k-formula, baseline ~80%), write files for football/results/weekNN/, and (optionally)
          push the grade rows to NCB.  Games that are not final stay PENDING and are never graded.
  merge-status  (football-results branch) keep every graded game in weekNN/summary.json and write results/grades_status.json
  alert   write a FOOTBALL ALERT row to the NCB load_log (used by the workflow's failure step; keys from env only, never printed)

No look-ahead / no retro-freeze: projections come from (1) rows already in predictions_frozen (frozen before kickoff by the normal
pipeline) or (2) football-publish run artifacts (PUBLISHED.json) whose as-of time is before the game's kickoff. A source as-of at or after
kickoff is never used. Grading happens in the runner's scratch copy of football.duckdb which is NOT saved back (football-db.yml stays the
only writer of the cloud-owned state), so nothing is frozen, force-frozen or marked late by this tool.
Exit: 0 ok (pending games are fine), 1 error, 3 coverage gap (a final game had no pre-kickoff published projection, or stayed pending > 40 h).
"""
import argparse, collections, csv, datetime as dt, glob, json, math, os, pathlib, re, subprocess, sys
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
HERE = pathlib.Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
FDB_DIR = os.environ.get("FDB_DIR", "/workspace/football-db")
DB = os.environ.get("FDB", f"{FDB_DIR}/football.duckdb")
os.environ["FDB"] = DB
BASELINE_REC = 0.80          # old receiving-yards floor hit rate (~80%)
MIN_N_REC = 30               # below this the A2 verdict is "watch", not "slipping"
GAP_ALERT_H = 72             # a "no pre-kickoff projection" gap alerts for 72 h after kickoff, then stays in the report only
STALE_PENDING_H = 40         # a kicked-off game still not final/loaded this long after kickoff is a gap
WIDE_SHORT = 0.35            # floor miss: actual below floor by >= 35% of floor
WIDE_CEIL = 0.50             # actual above ceiling by >= 50% of ceiling
STAT_VOLUME = {"pass yds": "pass att", "rush yds": "rush att", "rec yds": "receptions", "rush+rec yds": None}
VOLUME_STATS = {"pass att", "completions", "rush att", "receptions"}
TAG_ORDER = ["missed_inactive", "stale_role", "game_script", "volume", "efficiency", "weather", "turnovers", "randomness"]


# ----------------------------------------------------------------------------- pure helpers (unit-tested, no DB / network)
def et_naive(utc_iso):
    d = dt.datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
    return d.astimezone(ET).replace(tzinfo=None)


def now_et():
    return dt.datetime.now(ET).replace(tzinfo=None, microsecond=0)


def _isna(x):
    return x is None or (isinstance(x, float) and math.isnan(x)) or type(x).__name__ == "NAType"


def _s(x, default=""):
    return default if _isna(x) or x == "" else str(x)


def rate(vals):
    v = [bool(x) for x in vals if not _isna(x)]
    return (sum(v) / len(v), len(v)) if v else (None, 0)


def wilson(k, n, z=1.645):
    if not n:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def pct(r):
    return "-" if r is None else f"{100 * r:.1f}%"


def fmt_rate(rn):
    return "-" if rn[0] is None else f"{pct(rn[0])} (n={rn[1]})"


def rec_verdict(n, hit):
    """Receiving-yards floor verdict for one floor variant vs the ~80% baseline."""
    if not n:
        return "NO DATA"
    if hit >= BASELINE_REC:
        return "OK (at or above ~80%)" if n >= MIN_N_REC else f"OK so far (n={n} < {MIN_N_REC}, watch)"
    return "SLIPPING (below ~80%)" if n >= MIN_N_REC else f"BELOW ~80% but small n={n} (< {MIN_N_REC}), watch"


def game_final(score_home, n_player_rows):
    """A game is gradable only when nflverse has the final score AND the player stat rows. Team lines (team points/FGs/sacks/yards) need
    play-by-play (team_game); until pbp is published those lines stay ungraded ('no_team_game') and the next run regrades the game."""
    if score_home is None:
        return False, "score not final in nflverse yet"
    if n_player_rows < 20:
        return False, f"final score in but player stats not loaded yet (player rows {n_player_rows})"
    return True, "final"


def pick_candidate(cands, away, home, kickoff):
    """cands: dicts {asof, kind, games(set|None), data, run, variant}. Latest pre-kickoff source containing the game; ties prefer post_inactives."""
    ok = []
    for c in cands:
        if c["games"] is not None and f"{away}@{home}" not in c["games"]:
            continue
        if not any(i.get("a") == away and i.get("h") == home for i in c["data"].get("items", [])):
            continue
        if c["asof"] >= kickoff:
            continue                      # as-of at/after kickoff: never (no look-ahead)
        ok.append(c)
    if not ok:
        return None
    return max(ok, key=lambda c: (c["asof"], c["kind"] == "post_inactives"))


def root_cause_tags(row, companion):
    """row: grade line dict (stat, actual, prediction, status, cause_*); companion: {'prediction','actual'} of the volume line or None.
    Returns tags in TAG_ORDER; 'randomness' only when nothing else explains the miss."""
    t = set()
    summ = (row.get("cause_summary") or "")
    if row.get("status") == "dnp_or_unmatched" or "did not play" in summ or "inactives list" in summ:
        t.add("missed_inactive")
    if row.get("cause_role"):
        t.add("stale_role")
    if row.get("cause_script"):
        t.add("game_script")
    if row.get("cause_weather"):
        t.add("weather")
    if row.get("cause_turnovers"):
        t.add("turnovers")
    st = row.get("stat")
    if st in VOLUME_STATS:
        t.add("volume")
    elif companion and companion.get("prediction") and companion.get("actual") is not None:
        if companion["actual"] < 0.8 * companion["prediction"]:
            t.add("volume")
        else:
            t.add("efficiency")
    if not t:
        t.add("randomness")
    return [x for x in TAG_ORDER if x in t]


def wide_miss(row):
    fl, ce, pr, ac = row.get("floor"), row.get("ceiling"), row.get("prediction"), row.get("actual")
    if row.get("status") not in (None, "ok") or ac is None or (isinstance(ac, float) and math.isnan(ac)):
        return False                       # DNP / team-stat-pending lines are not "wide misses" (DNP is counted under missed_inactive)
    if row.get("stat") == "anytime TD":
        return False
    if fl is not None and not (isinstance(fl, float) and math.isnan(fl)) and fl > 0 and ac < fl and (fl - ac) / max(fl, 1) >= WIDE_SHORT:
        return True
    if ce is not None and not (isinstance(ce, float) and math.isnan(ce)) and ce > 0 and ac > ce and (ac - ce) / max(ce, 1) >= WIDE_CEIL:
        return True
    return False


# ----------------------------------------------------------------------------- subprocess helpers
def sh(*args, check=True, timeout=1800):
    r = subprocess.run(list(args), capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"{args[0]} {' '.join(args[1:3])} rc={r.returncode}: {(r.stderr or r.stdout)[-500:]}")
    return r.stdout


def gh(*args, check=True):
    return sh("gh", *args, check=check)


def git_show(sha, path):
    r = subprocess.run(["git", "-C", str(REPO_ROOT), "show", f"{sha}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


_VAR = {}


def floor_variant(sha):
    """Which rec-yds floor the code at this commit publishes: 'A2' (per-player quantile, on) / 'old' / 'unknown' (commit not in the clone)."""
    if sha in _VAR:
        return _VAR[sha]
    thr = git_show(sha, "football/thresholds.py")
    if thr is None:
        v = "unknown"
    elif "_RYF=" not in thr.replace(" ", ""):
        v = "old"
    else:
        v = "A2"
        for p in ("football/config/model_flags.json", "football/rules/flags_override.json"):
            txt = git_show(sha, p)
            if txt:
                try:
                    en = (json.loads(txt).get("rec_yds_player_floor") or {}).get("enabled")
                    if en is False:
                        v = "old"
                except Exception:
                    pass
    _VAR[sha] = v
    return v


# ----------------------------------------------------------------------------- published projection sources (artifacts)
def collect_published(repo, kmin, kmax, cache):
    """Successful football-publish runs -> candidate PUBLISHED.json files (full runs: root file; window runs: post_inactives/*/ files)."""
    cands = []
    runs = json.loads(gh("run", "list", "-R", repo, "-w", "football-publish.yml", "--status", "success", "-L", "200",
                         "--json", "databaseId,createdAt,updatedAt,headSha,event"))
    lo, hi = kmin - dt.timedelta(days=8), kmax
    for r in runs:
        upd = et_naive(r["updatedAt"])
        if upd < lo or upd > hi:
            continue
        rid = r["databaseId"]
        try:
            arts = json.loads(gh("api", f"repos/{repo}/actions/runs/{rid}/artifacts"))["artifacts"]
        except Exception as e:
            print(f"WARN artifacts list run {rid}: {e}")
            continue
        for a in arts:
            nm = a["name"]
            if a.get("expired") or a["size_in_bytes"] < 2000 or not (nm.startswith("football-publish-full-") or nm.startswith("football-publish-window-")):
                continue
            d = pathlib.Path(cache) / nm
            if not d.exists():
                try:
                    gh("run", "download", str(rid), "-R", repo, "-n", nm, "-D", str(d))
                except Exception as e:
                    print(f"WARN download {nm}: {e}")
                    continue
            is_full = nm.startswith("football-publish-full-")
            for p in sorted(d.rglob("PUBLISHED.json")):
                post = "post_inactives" in p.relative_to(d).parts
                if (is_full and post) or (not is_full and not post):
                    continue        # a window run's root file is the merged week (inherits older builds); only its window files are new builds
                try:
                    data = json.load(open(p))
                except Exception:
                    continue
                w = data.get("window") or {}
                asof = upd
                if w.get("pulled"):
                    try:
                        asof = dt.datetime.strptime(w["pulled"], "%Y-%m-%d %H:%M")
                    except Exception:
                        pass
                games = {f"{a_}@{h_}" for a_, h_ in w.get("games", [])} if w.get("games") else None
                cands.append(dict(asof=asof, kind="post_inactives" if post else "full", games=games, data=data, run=rid,
                                  variant=floor_variant(r["headSha"]), sha=r["headSha"][:7], artifact=nm, path=str(p)))
    return cands


# ----------------------------------------------------------------------------- weeks
def cmd_weeks(a):
    import duckdb
    con = duckdb.connect(DB, read_only=True)
    now = now_et()
    if a.week:
        wk = [int(x) for x in re.split(r"[ ,]+", a.week.strip()) if x]
    else:
        rows = con.execute("select week, gameday, gametime from games where season=? and game_type='REG'", [a.season]).fetchall()
        k = collections.defaultdict(list)
        for w, d, t in rows:
            try:
                k[w].append(dt.datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M"))
            except Exception:
                pass
        started = sorted(w for w, ks in k.items() if min(ks) < now)
        wk = []
        if started:
            wk = [started[-1]]
            if len(started) > 1:
                prev = started[-2]
                if max(k[prev]) > now - dt.timedelta(hours=72):
                    wk.insert(0, prev)
    print(" ".join(str(w) for w in wk))


# ----------------------------------------------------------------------------- grade
def _phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def insert_published(con, P, g_row, cand, season):
    gid, wk, away, home, ko = g_row["game_id"], g_row["week"], g_row["away"], g_row["home"], g_row["ko"]
    g, lines = P.parse_game(cand["data"], away, home)
    if g is None or g["pred_winner"] is None or g["pred_total"] is None:
        raise ValueError(f"{gid}: winner/margin/total not found in {cand['artifact']}")
    mv = f"published-{cand['run']}" + ("_post_inactives" if cand["kind"] == "post_inactives" else "")
    pid = f"{gid}|{mv}"
    pw = None if g["pred_winner"] == "TIE" else round(_phi(g["pred_margin"] / P.P_WIN_SD), 3)
    note = f"variant={cand['variant']}; source_run={cand['run']}; sha={cand['sha']}; kind={cand['kind']}; asof={cand['asof']:%Y-%m-%d %H:%M} ET"
    row = dict(pred_id=pid, game_id=gid, season=season, week=wk, model_version=mv, created_at_et=cand["asof"], kickoff_et=ko,
               source_file=cand["artifact"], source_sha=cand["sha"], source_asof_et=cand["asof"], away_team=away, home_team=home,
               pred_winner=g["pred_winner"], pred_margin=g["pred_margin"], pred_home_margin=g["pred_home_margin"], pred_total=g["pred_total"],
               p_win=pw, winner_lower_prob_flag=g["winner_lower_prob_flag"], line_form=g["line_form"], n_lines=len(lines),
               game_props_json=json.dumps(g["game_props"]), late=False, is_test=False, note=note)
    con.execute("delete from predictions_frozen_lines where pred_id=?", [pid])
    con.execute("delete from predictions_frozen where pred_id=?", [pid])
    con.execute(f"insert into predictions_frozen ({','.join(row)}) values ({','.join('?' * len(row))})", list(row.values()))
    L = [[f"{pid}|{i:03d}", pid, gid, season, wk, mv, l["team"], l["player"], l["stat"], l["floor"], l["prediction"], l["ceiling"],
          l["td_prob"], l["lower_prob_flag"], l["line_text"], False, False] for i, l in enumerate(lines)]
    if L:
        con.executemany("insert into predictions_frozen_lines values (" + ",".join("?" * 17) + ")", L)
    return pid, mv, len(lines)


def cmd_grade(a):
    import duckdb
    import pandas as pd
    sys.path.insert(0, FDB_DIR)
    import pred_lib as P
    now = now_et()
    out_root = pathlib.Path(a.out)
    weeks = [int(x) for x in re.split(r"[ ,]+", a.week.strip()) if x]
    only = {g.strip().upper() for g in re.split(r"[ ,]+", a.games.strip()) if g.strip()} if a.games else set()
    summaries, gaps, errors = [], [], []
    cands_cache = None
    for week in weeks:
        con = duckdb.connect(DB)
        P.ensure(con)
        gm = con.execute("select game_id,away_team,home_team,gameday,gametime,home_score,away_score from games where season=? and week=? and game_type='REG' order by gameday,gametime,game_id", [a.season, week]).df()
        games, pending, final = [], [], []
        for r in gm.itertuples():
            try:
                ko = dt.datetime.strptime(f"{r.gameday} {r.gametime}", "%Y-%m-%d %H:%M")
            except Exception:
                errors.append(f"{r.game_id}: kickoff time unreadable ({r.gameday} {r.gametime})")
                continue
            key = f"{r.away_team}@{r.home_team}"
            if only and key not in only and r.game_id.upper() not in only:
                continue
            games.append(r.game_id)
            if ko > now:
                pending.append(dict(game_id=r.game_id, reason=f"not played yet (kickoff {ko:%a %m-%d %H:%M} ET)", stale=False))
                continue
            npw = con.execute("select count(*) from player_week where game_id=?", [r.game_id]).fetchone()[0]
            ntg = con.execute("select count(*) from team_game where game_id=?", [r.game_id]).fetchone()[0]
            hs = None if pd.isna(r.home_score) else r.home_score
            ok, why = game_final(hs, npw)
            if not ok:
                age_h = (now - ko).total_seconds() / 3600
                pending.append(dict(game_id=r.game_id, reason=why, stale=age_h > STALE_PENDING_H))
                continue
            final.append(dict(game_id=r.game_id, week=week, away=r.away_team, home=r.home_team, ko=ko))
        # which finals have a real pre-kickoff frozen row already?
        real = {}
        for gid, mv, created, ko_, late in con.execute("select game_id,model_version,created_at_et,kickoff_et,late from predictions_frozen where season=? and week=? and not is_test", [a.season, week]).fetchall():
            if late or (created is not None and ko_ is not None and created >= ko_):
                continue                   # a late / post-kickoff freeze is never graded as a prediction
            real.setdefault(gid, []).append(mv)
        need = [g for g in final if g["game_id"] not in real]
        meta = {}
        if need:
            if cands_cache is None:
                kos = [g["ko"] for g in need]
                cands_cache = collect_published(a.repo, min(kos), max(kos), a.cache)
                print(f"published candidates: {len(cands_cache)} file(s) from {len({c['run'] for c in cands_cache})} football-publish run(s)")
            for g in need:
                c = pick_candidate(cands_cache, g["away"], g["home"], g["ko"])
                if c is None:
                    age_h = (now - g["ko"]).total_seconds() / 3600
                    gaps.append(dict(game_id=g["game_id"], alert=age_h <= GAP_ALERT_H, age_h=round(age_h, 1),
                                     reason="final game with no pre-kickoff frozen row and no pre-kickoff published projection found"
                                            + ("" if age_h <= GAP_ALERT_H else " (older than %dh: reported, no longer alerts)" % GAP_ALERT_H)))
                    continue
                try:
                    pid, mv, n = insert_published(con, P, g, c, a.season)
                    meta[g["game_id"]] = dict(source="football-publish artifact", run=c["run"], artifact=c["artifact"], kind=c["kind"], variant=c["variant"],
                                              asof_et=f"{c['asof']:%Y-%m-%d %H:%M}", kickoff_et=f"{g['ko']:%Y-%m-%d %H:%M}", model_version=mv, lines=n, sha=c["sha"])
                    real.setdefault(g["game_id"], []).append(mv)
                except Exception as e:
                    errors.append(f"{g['game_id']}: insert published projection failed: {e}")
        for g in final:
            if g["game_id"] in real and g["game_id"] not in meta:
                meta[g["game_id"]] = dict(source="predictions_frozen (frozen before kickoff)", variant="db-frozen", model_version=",".join(real[g["game_id"]]),
                                          kickoff_et=f"{g['ko']:%Y-%m-%d %H:%M}")
        gradable = [g["game_id"] for g in final if g["game_id"] in real]
        con.close()
        for p in pending:
            if p["stale"]:
                gaps.append(dict(game_id=p["game_id"], alert=True, reason="still pending long after kickoff: " + p["reason"]))
        if gradable:
            cmd = [sys.executable, f"{FDB_DIR}/grade.py", "--week", str(week), "--season", str(a.season)]
            for gid in gradable:
                cmd += ["--game", gid]
            r = subprocess.run(cmd, capture_output=True, text=True, cwd=FDB_DIR)
            print((r.stdout or "")[-1500:])
            if r.returncode != 0:
                errors.append(f"grade.py week {week} rc={r.returncode}: {(r.stderr or r.stdout)[-400:]}")
        con = duckdb.connect(DB, read_only=True)
        s = build_week(con, a, week, gradable, meta, pending, gaps, now, out_root)
        con.close()
        summaries.append(s)
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    (out_root / "football" / "results").mkdir(parents=True, exist_ok=True)
    (out_root / "football" / "results" / "latest.json").write_text(json.dumps(dict(generated_at_et=f"{now:%Y-%m-%d %H:%M}", weeks=summaries, gaps=gaps, errors=errors), indent=1))
    rc = 1 if errors else (3 if any(g.get("alert") for g in gaps) else 0)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"rc={rc}\ngraded={sum(s['games_graded'] for s in summaries)}\n")
    for e in errors:
        print("ERROR", e)
    for g in gaps:
        print("GAP", g)
    print(f"football-grade done weeks={weeks} graded={sum(s['games_graded'] for s in summaries)} pending={sum(len(s['pending']) for s in summaries)} gaps={len(gaps)} errors={len(errors)}")
    sys.exit(rc)


def build_week(con, a, week, gradable, meta, pending, gaps, now, out_root):
    import pandas as pd
    wd = out_root / "football" / "results" / f"week{week:02d}"
    wd.mkdir(parents=True, exist_ok=True)
    summ = dict(season=a.season, week=week, generated_at_et=f"{now:%Y-%m-%d %H:%M}", games_graded=0, pending=pending,
                gaps=[g for g in gaps if g["game_id"].split("_")[1] == f"{week:02d}"], rec_yds={}, baseline_rec_yds=BASELINE_REC)
    if not gradable:
        (wd / "REPORT.md").write_text(f"# Week {week} results (football-grade)\n\nGenerated {now:%Y-%m-%d %H:%M} ET. No game is final and graded yet.\n\n"
                                      + "".join(f"- PENDING {p['game_id']}: {p['reason']}\n" for p in pending))
        (wd / "summary.json").write_text(json.dumps(summ, indent=1))
        return summ
    ph = ",".join("?" * len(gradable))
    F = con.execute(f"select pred_id,game_id,model_version,created_at_et,note from predictions_frozen where season=? and week=? and not is_test and game_id in ({ph})", [a.season, week] + gradable).df()
    keep = []
    for gid, X in F.groupby("game_id"):          # one version per game: *_post_inactives first, else the latest freeze
        X = X.assign(post=X.model_version.str.endswith("_post_inactives")).sort_values(["post", "created_at_et"], ascending=[False, False])
        keep.append(X.iloc[0].pred_id)
    D = con.execute(f"select * from prediction_grades where season=? and week=? and pred_id in ({','.join('?' * len(keep))})", [a.season, week] + keep).df()
    if D.empty:
        summ["note"] = "no grade rows"
        (wd / "summary.json").write_text(json.dumps(summ, indent=1))
        return summ
    D["variant"] = D.game_id.map(lambda g: meta.get(g, {}).get("variant", "db-frozen"))
    G = D[D.kind == "game"].copy()
    L = D[D.kind == "line"].copy()
    summ["games_graded"] = int(len(G))
    summ["graded_game_ids"] = sorted(G.game_id.tolist())
    # companion volume lookup for volume vs efficiency
    comp = {}
    for r in L.itertuples():
        if r.player:
            comp[(r.pred_id, r.player, r.team, r.stat)] = dict(prediction=None if pd.isna(r.prediction) else float(r.prediction), actual=None if pd.isna(r.actual) else float(r.actual))
    rows = []
    for r in L.to_dict("records"):
        fh, ph_ = r.get("floor_hit"), r.get("pred_hit")
        hit_miss = (not _isna(fh) and not bool(fh)) or (_isna(r.get("floor")) and not _isna(ph_) and not bool(ph_) and r["stat"] != "anytime TD") or r.get("status") == "dnp_or_unmatched"
        wm = wide_miss(r)
        tags = []
        if hit_miss or wm:
            cmp_ = None
            vs = STAT_VOLUME.get(r["stat"])
            if vs and r.get("player"):
                cmp_ = comp.get((r["pred_id"], r["player"], r["team"], vs))
            tags = root_cause_tags({k: (None if (isinstance(v, float) and math.isnan(v)) else v) for k, v in r.items()}, cmp_)
        r["wide_miss"] = bool(wm)
        r["tags"] = "|".join(tags)
        rows.append(r)
    LL = pd.DataFrame(rows)
    keepc = ["game_id", "team", "player", "stat", "floor", "prediction", "ceiling", "actual", "status", "floor_hit", "pred_hit", "within_range", "above_ceiling",
             "td_hit", "wide_miss", "tags", "cause_summary", "variant", "model_version"]
    LL[keepc].to_csv(wd / "grades_lines.csv", index=False)
    G[["game_id", "model_version", "variant", "pred_winner", "actual_winner", "winner_right", "pred_home_margin", "actual_home_margin", "margin_abs_err",
       "pred_total", "actual_total", "total_abs_err", "cause_summary"]].to_csv(wd / "grades_games.csv", index=False)
    (wd / "sources.json").write_text(json.dumps(meta, indent=1))

    def rn(df, col):
        return rate(df[col].tolist()) if len(df) else (None, 0)
    totals = dict(winner_right=f"{int(G.winner_right.sum())}/{len(G)}", margin_mae=round(float(G.margin_abs_err.mean()), 2), total_mae=round(float(G.total_abs_err.mean()), 2),
                  floor_hit=rn(LL, "floor_hit"), pred_hit=rn(LL, "pred_hit"), within_range=rn(LL, "within_range"), above_ceiling=rn(LL, "above_ceiling"), td_hit=rn(LL, "td_hit"))
    summ["totals"] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in totals.items()}
    # receiving-yards floor by variant
    R = LL[(LL.stat == "rec yds") & LL.floor_hit.notna()]
    for var, X in R.groupby("variant"):
        k, n = int(X.floor_hit.astype(bool).sum()), len(X)
        summ["rec_yds"][var] = dict(n=n, floor_hit=round(k / n, 4) if n else None, ci90=list(wilson(k, n)), verdict=rec_verdict(n, k / n if n else 0),
                                    games=sorted(X.game_id.unique().tolist()))
    if "A2" not in summ["rec_yds"]:
        summ["rec_yds"]["A2"] = dict(n=0, floor_hit=None, ci90=[None, None], verdict="NO DATA: no graded game this week was published with the A2 floor", games=[])
    summ["rec_yds_flag"] = summ["rec_yds"]["A2"]["verdict"]
    write_game_records(wd, G, LL, meta, now)
    # report
    o = [f"# Week {week} results (football-grade)\n", f"Generated {now:%Y-%m-%d %H:%M} ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.",
         "Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.\n",
         f"Games graded: {len(G)} of {len(gradable) + len(pending)} listed; pending: {len(pending)}; coverage gaps: {len(summ['gaps'])}.\n",
         "## Headline\n", f"- Winner right {totals['winner_right']}; margin MAE {totals['margin_mae']} (baseline 10.62); total MAE {totals['total_mae']} (baseline 10.82)",
         f"- Floor hit {fmt_rate(totals['floor_hit'])}; prediction hit {fmt_rate(totals['pred_hit'])}; within floor-ceiling {fmt_rate(totals['within_range'])}; above ceiling {fmt_rate(totals['above_ceiling'])}; anytime TD hit {fmt_rate(totals['td_hit'])}\n",
         "## Receiving-yards floor: new per-player floor (A2) vs the old ~80%\n",
         "| floor variant | n lines | floor hit | 90% interval | verdict |", "|---|---|---|---|---|"]
    for var, v in sorted(summ["rec_yds"].items()):
        o.append(f"| {var} | {v['n']} | {pct(v['floor_hit'])} | {v['ci90'][0] if v['ci90'][0] is not None else '-'} to {v['ci90'][1] if v['ci90'][1] is not None else '-'} | {v['verdict']} |")
    o.append("\nVariant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).\n")
    o.append("## By game\n")
    o.append("| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |")
    o.append("|---|---|---|---|---|---|---|---|")
    for g in G.sort_values("game_id").itertuples():
        X = LL[LL.game_id == g.game_id]
        m = meta.get(g.game_id, {})
        src = f"{m.get('run', 'db')} / {m.get('kind', 'frozen')} / {m.get('variant', '-')} / {m.get('asof_et', '-')}"
        ry = X[(X.stat == "rec yds") & X.floor_hit.notna()]
        o.append(f"| {g.game_id} | {src} | {g.pred_winner}/{g.actual_winner} {'OK' if g.winner_right else 'MISS'} | {g.margin_abs_err:.1f} | {g.total_abs_err:.1f} | {fmt_rate(rn(X, 'floor_hit'))} | {fmt_rate(rn(X, 'pred_hit'))} | {fmt_rate(rn(ry, 'floor_hit'))} |")
    o.append("\n## By stat\n")
    o.append("| stat | floor hit | prediction hit | within range | above ceiling |")
    o.append("|---|---|---|---|---|")
    for st, X in LL.groupby("stat"):
        if st == "anytime TD":
            o.append(f"| {st} | - | TD hit {fmt_rate(rn(X, 'td_hit'))} | - | - |")
        else:
            o.append(f"| {st} | {fmt_rate(rn(X, 'floor_hit'))} | {fmt_rate(rn(X, 'pred_hit'))} | {fmt_rate(rn(X, 'within_range'))} | {fmt_rate(rn(X, 'above_ceiling'))} |")
    W = LL[LL.wide_miss]
    tagc = collections.Counter(t for s in W.tags for t in s.split("|") if t)
    o.append(f"\n## Wide misses ({len(W)}): floor missed by >= {int(WIDE_SHORT * 100)}% of the floor, or above the ceiling by >= {int(WIDE_CEIL * 100)}%\n")
    o.append("Root-cause tags (a miss can carry several): " + (", ".join(f"{k} {v}" for k, v in tagc.most_common()) or "none") + "\n")
    o.append("| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |")
    o.append("|---|---|---|---|---|---|---|")

    def n_(v):
        return "-" if pd.isna(v) else f"{v:g}"
    if len(W):
        W = W.assign(short=W.apply(lambda r: (r.floor - r.actual) / max(r.floor, 1) if pd.notna(r.floor) else -((r.actual - r.ceiling) / max(r.ceiling, 1)), axis=1)).sort_values("short", ascending=False)
    for r in W.head(40).itertuples():
        o.append(f"| {r.game_id} | {_s(r.player) or (_s(r.team) + ' (team)')} | {r.stat} | {n_(r.floor)} / {n_(r.prediction)} / {n_(r.ceiling)} | {n_(r.actual)} | {_s(r.tags)} | {_s(r.cause_summary)[:120]} |")
    gm = G[(~G.winner_right.astype(bool)) | (G.margin_abs_err >= 14)]
    o.append(f"\n## Games the winner or margin missed ({len(gm)})\n")
    if len(gm):
        o.append("| game | predicted | actual | margin err | total err | why |")
        o.append("|---|---|---|---|---|---|")
        for g in gm.itertuples():
            o.append(f"| {g.game_id} | {g.pred_winner} by {abs(g.pred_home_margin):.1f}, total {g.pred_total:.0f} | {g.actual_winner} ({g.actual_home_margin:+.0f} home), total {g.actual_total:.0f} | {g.margin_abs_err:.1f} | {g.total_abs_err:.1f} | {_s(g.cause_summary, 'winner wrong in a close projected game')} |")
    if pending:
        o.append("\n## Pending (not graded; checked again on the next run)\n")
        o += [f"- {p['game_id']}: {p['reason']}" for p in pending]
    if summ["gaps"]:
        o.append("\n## COVERAGE GAPS (alert)\n")
        o += [f"- {g['game_id']}: {g['reason']}" for g in summ["gaps"]]
    (wd / "REPORT.md").write_text("\n".join(o) + "\n")
    (wd / "summary.json").write_text(json.dumps(summ, indent=1, default=str))
    return summ


def _num(v, nd=2):
    return None if _isna(v) else round(float(v), nd)


def write_game_records(wd, G, LL, meta, now):
    """One small JSON per graded game: weekNN/games/<game_id>.json. Each run only writes the games it graded, so on the
    football-results branch these files pile up across runs and `merge-status` can see every game graded so far."""
    gd = wd / "games"
    gd.mkdir(parents=True, exist_ok=True)
    for g in G.itertuples():
        X = LL[LL.game_id == g.game_id]
        rec = dict(game_id=g.game_id, graded_at_et=f"{now:%Y-%m-%d %H:%M}", model_version=_s(g.model_version),
                   source=meta.get(g.game_id, {}).get("kind") or meta.get(g.game_id, {}).get("source", ""),
                   pred_winner=_s(g.pred_winner), actual_winner=_s(g.actual_winner), winner_right=bool(g.winner_right),
                   margin_abs_err=_num(g.margin_abs_err, 1), total_abs_err=_num(g.total_abs_err, 1), n_lines=int(len(X)))
        for col in ("floor_hit", "pred_hit", "within_range", "td_hit"):
            r_, n_ = rate(X[col].tolist()) if len(X) and col in X else (None, 0)
            rec[col] = dict(rate=None if r_ is None else round(r_, 4), n=int(n_))
        (gd / f"{g.game_id}.json").write_text(json.dumps(rec, indent=1))


def merge_status(results_dir, now=None):
    """Run on the football-results branch after a run's files are copied in. For each week dir: summary.json
    graded_game_ids = every game graded so far (games/*.json + the ids already listed), so grade_catchup never re-dispatches
    a game just because a later run graded other games. Writes results/grades_status.json (newest week first) for the dashboard."""
    now = now or now_et()
    root = pathlib.Path(results_dir)
    weeks = []
    for wd in sorted(root.glob("week[0-9][0-9]"), reverse=True):
        sp = wd / "summary.json"
        summ = json.loads(sp.read_text()) if sp.exists() and sp.stat().st_size else {}
        games = {}
        for f in sorted((wd / "games").glob("*.json")) if (wd / "games").is_dir() else []:
            try:
                r = json.loads(f.read_text())
                games[r["game_id"]] = r
            except Exception:
                continue
        ids = sorted(set(summ.get("graded_game_ids") or []) | set(games))
        if summ:
            summ["graded_game_ids"] = ids
            summ["games_graded_total"] = len(ids)
            sp.write_text(json.dumps(summ, indent=1, default=str))
        agg = {}
        for col in ("floor_hit", "pred_hit", "within_range"):
            k = sum((r.get(col) or {}).get("rate", 0) * (r.get(col) or {}).get("n", 0) for r in games.values() if (r.get(col) or {}).get("rate") is not None)
            n = sum((r.get(col) or {}).get("n", 0) for r in games.values() if (r.get(col) or {}).get("rate") is not None)
            agg[col] = dict(rate=round(k / n, 4) if n else None, n=int(n))
        wr = [r["winner_right"] for r in games.values() if r.get("winner_right") is not None]
        last = max([r.get("graded_at_et", "") for r in games.values()] + [summ.get("generated_at_et") or ""])
        weeks.append(dict(season=summ.get("season"), week=int(wd.name[4:]), graded_game_ids=ids, last_graded_at_et=last or None,
                          winner_right=f"{sum(wr)}/{len(wr)}" if wr else None, totals=agg,
                          pending=[p.get("game_id") for p in summ.get("pending") or []], games=games))
    out = dict(generated_at_et=f"{now:%Y-%m-%d %H:%M}", note="Post-game check: published pre-kickoff numbers vs what happened. Football metrics only.",
               weeks=weeks[:3])
    (root / "grades_status.json").write_text(json.dumps(out, indent=1))
    return out


def cmd_merge_status(a):
    out = merge_status(a.out)
    w = out["weeks"][0] if out["weeks"] else {}
    print(f"MERGE STATUS OK: week {w.get('week')} graded {len(w.get('graded_game_ids') or [])} game(s), last {w.get('last_graded_at_et')}")


# ----------------------------------------------------------------------------- NCB
def cmd_ncb(a):
    """Upsert this run's prediction_grades rows (this week's graded predictions) into NCB prediction_grades with the existing sync helpers. mode: apply | dry."""
    import duckdb
    sys.path.insert(0, str(REPO_ROOT / "ncb"))
    sys.path.insert(0, str(REPO_ROOT / "box"))
    sys.path.insert(0, FDB_DIR)
    os.environ.setdefault("FOOTBALL_DB", DB)
    from client import NCB
    import sync_duckdb_to_ncb as S
    latest = json.load(open(pathlib.Path(a.out) / "football" / "results" / "latest.json"))
    con = duckdb.connect(DB, read_only=True)
    d = S.DEFS["prediction_grades"]
    ids = set()
    for s in latest["weeks"]:
        src = pathlib.Path(a.out) / "football" / "results" / f"week{s['week']:02d}" / "sources.json"
        if src.exists():
            ids |= set(json.load(open(src)))
    rows = [r for r in S.rows_for(con, "prediction_grades", d) if r["game_id"] in ids and (r.get("model_version") or "").startswith(("published-", "live-"))]
    ncb = NCB(dry=(a.mode != "apply"))
    idx = ncb.index("prediction_grades", d["upsert_key"]) if a.mode == "apply" else None
    ch = er = 0
    for r in rows:
        try:
            ncb.upsert("prediction_grades", d["upsert_key"], r, idx)
            ch += 1
        except Exception as e:
            er += 1
            print("  ERROR", str(e)[:200])
    print(f"NCB {a.mode}: {ch} prediction_grades rows, {er} errors, calls={ncb.calls}")
    if a.mode == "apply" and not er:
        ts = dt.datetime.now(ET).replace(microsecond=0).isoformat()
        ncb._req("POST", "/create/load_log", body={"ts_et": ts, "tbl": "gh:grade-done", "mode": "auto", "n": len(rows), "note": json.dumps({"weeks": [s["week"] for s in latest["weeks"]], "run": os.environ.get("GITHUB_RUN_ID", "")})[:240]})
    sys.exit(1 if er else 0)


def cmd_alert(a):
    from_env = os.environ
    sys.path.insert(0, str(REPO_ROOT / "ncb"))
    title = f"FOOTBALL ALERT: football-grade {a.reason}"
    print(f"::error::{title} (run {from_env.get('GITHUB_RUN_ID', '?')})")
    if not (from_env.get("NOCODEBACKEND_API_KEY") and from_env.get("NCB_INSTANCE")):
        print("NCB env not set; alert is the red workflow run only")
        return
    from client import NCB
    ts = dt.datetime.now(ET).replace(microsecond=0).isoformat()
    NCB()._req("POST", "/create/load_log", body={"ts_et": ts, "tbl": "gh:grade-alert", "mode": "auto", "n": 1,
               "note": json.dumps({"t": title[:110], "run": from_env.get("GITHUB_RUN_ID", ""), "d": a.detail[:70]})[:240]})
    print("alert row written to NCB load_log (gh:grade-alert)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for n in ("weeks", "grade", "ncb", "alert", "merge-status"):
        p = sp.add_parser(n)
        p.add_argument("--season", type=int, default=2026)
        p.add_argument("--week", default="")
        p.add_argument("--games", default="")
        p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "xilb51x/football-iq"))
        p.add_argument("--out", default="/tmp/grade_out")
        p.add_argument("--cache", default="/tmp/grade_cache")
        p.add_argument("--mode", default="dry")
        p.add_argument("--reason", default="failed")
        p.add_argument("--detail", default="")
    a = ap.parse_args()
    {"weeks": cmd_weeks, "grade": cmd_grade, "ncb": cmd_ncb, "alert": cmd_alert, "merge-status": cmd_merge_status}[a.cmd](a)


if __name__ == "__main__":
    main()
