#!/usr/bin/env python3
"""Build a throwaway DuckDB with the real prediction schema (football-db/pred_lib.py DDL) filled with MADE-UP players,
run export_slate.py on it, and check the output. Writes dashboard/sample/slate.sample.json (layout preview only).

  python3 dashboard/tests/make_sample.py          # needs: pip install duckdb
Exit 0 = exporter output passed every check."""
import json, os, random, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DASH = os.path.dirname(HERE)
ROOT = os.path.dirname(DASH)
sys.path.insert(0, os.path.join(ROOT, "football-db"))
import duckdb  # noqa: E402

DDL_SRC = open(os.path.join(ROOT, "football-db", "pred_lib.py")).read()
DDL = DDL_SRC.split('DDL="""', 1)[1].split('"""', 1)[0] if 'DDL="""' in DDL_SRC else None

random.seed(7)
GAMES = [("2099_11_AAA_BBB", "AAA", "BBB", "2099-11-15T13:00:00-05:00"),
         ("2099_11_CCC_DDD", "CCC", "DDD", "2099-11-15T16:25:00-05:00"),
         ("2099_11_EEE_FFF", "EEE", "FFF", "2099-11-16T20:20:00-05:00")]
ROLES = [("QB", ["pass att", "completions", "pass yds", "pass TD", "INT", "rush yds"]),
         ("RB", ["rush att", "rush yds", "receptions", "rush+rec yds", "anytime TD"]),
         ("WR1", ["receptions", "rec yds", "anytime TD"]),
         ("WR2", ["receptions", "rec yds"]),
         ("TE", ["receptions", "rec yds"])]
BASE = {"pass att": 33, "completions": 22, "pass yds": 240, "pass TD": 1.6, "INT": 0.7, "rush att": 15, "rush yds": 62,
        "receptions": 4.6, "rec yds": 55, "rush+rec yds": 85}


def triple(stat, scale):
    m = BASE[stat] * scale
    if stat in ("pass TD", "INT"):
        return 1.0, round(m, 1), float(round(m + 1.6))
    yd = "yds" in stat
    fl = round(m * 0.72 / (5 if yd else 1)) * (5 if yd else 1)
    ce = round((m + 1.1 * (m * (10 if yd else 1)) ** 0.5) / (5 if yd else 1)) * (5 if yd else 1)
    return float(max(fl, 1)), round(m, 1), float(ce)


def build(db):
    con = duckdb.connect(db)
    if not DDL:
        raise SystemExit("could not read DDL from pred_lib.py")
    for s in DDL.split(";"):
        if s.strip() and "predictions" in s:
            con.execute(s)
    con.execute("create table games(game_id varchar, season int, week int, away_team varchar, home_team varchar)")
    con.execute("""create table prediction_grades(grade_id varchar, kind varchar, season int, week int, is_test boolean,
                   player varchar, stat varchar, floor_hit int, pred_hit int, above_ceiling int)""")
    for gid, a, h, ko in GAMES:
        con.execute("insert into games values (?,?,?,?,?)", [gid, 2099, 11, a, h])
        for mv, at in (("live-test", "2099-11-14T09:00:00"), ("live-test_post_inactives", "2099-11-15T11:30:00")):
            pid = f"{gid}|{mv}"
            con.execute("insert into predictions_frozen(pred_id,game_id,season,week,model_version,created_at_et,kickoff_et,away_team,home_team,pred_winner,pred_margin,pred_total,p_win,is_test,late) values (?,?,?,?,?,?,?,?,?,?,?,?,?,false,false)",
                        [pid, gid, 2099, 11, mv, at, ko, a, h, h, 3.5, 44.5, 0.6])
            for team in (a, h):
                for role, stats in ROLES:
                    who = f"Sample {team} {role}"
                    sc = random.uniform(0.75, 1.25) * (1.15 if mv.endswith("inactives") else 1)
                    for st in stats:
                        lid = f"{pid}|{team}|{who}|{st}"
                        if st == "anytime TD":
                            row = (None, 1.0, None, round(random.uniform(0.25, 0.55), 2))
                        else:
                            row = (*triple(st, sc), None)
                        con.execute("insert into predictions_frozen_lines(line_id,pred_id,game_id,season,week,model_version,team,player,stat,floor,prediction,ceiling,td_prob,lower_prob_flag,is_test,late) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,false,false)",
                                    [lid, pid, gid, 2099, 11, mv, team, who, st, *row, random.random() < 0.1])
    # graded history: weeks 1-10 (used) and week 11 (must be ignored: look-ahead)
    for wk in range(1, 12):
        for i in range(40):
            for st in ("rec yds", "receptions", "rush yds", "pass yds"):
                fh = int(random.random() < (0.88 if st != "rush yds" else 0.7))
                con.execute("insert into prediction_grades values (?,?,?,?,?,?,?,?,?,?)",
                            [f"g{wk}{i}{st}", "line", 2099, wk, False, "x", st, 1 if wk == 11 else fh,
                             int(random.random() < 0.5), int(random.random() < 0.14)])
    con.close()


def main():
    tmp = tempfile.mkdtemp()
    db = os.path.join(tmp, "fixture.duckdb")
    out = os.path.join(DASH, "sample", "slate.sample.json")
    build(db)
    r = subprocess.run([sys.executable, os.path.join(DASH, "export_slate.py"), "--db", db, "--out", out],
                       capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    if r.returncode:
        return 1
    J = json.load(open(out))
    errs = []
    if J["week"] != 11 or J["season"] != 2099: errs.append("wrong week")
    if len(J["games"]) != 3: errs.append("games")
    if any(not g["model_version"].endswith("post_inactives") for g in J["games"]): errs.append("latest freeze not chosen")
    if any(l["line_id"].split("|")[1] != "live-test_post_inactives" for l in J["lines"]): errs.append("old freeze lines leaked")
    cal = J["calibration"]
    if cal["rec yds"]["source"] != "graded" or cal["rec yds"]["n"] != 400: errs.append(f"calibration n {cal['rec yds']}")
    if cal["rush att"]["source"] != "default": errs.append("ungraded stat should be default")
    if not (cal["rec yds"]["p_floor"] > cal["rec yds"]["p_pred"] > cal["rec yds"]["p_ceil"]): errs.append("anchors not ordered")
    if cal["rush yds"]["p_floor"] > 0.8: errs.append("week-11 grades leaked into calibration")
    J["generated_at"] = "2099-11-14T12:00:00+00:00"
    J["source"] = "SAMPLE: made-up players from dashboard/tests/make_sample.py. Not model output."
    json.dump(J, open(out, "w"), indent=1)
    print("CHECKS", "FAIL " + "; ".join(errs) if errs else "OK")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
