#!/usr/bin/env python3
"""Apply kickoff_overrides.json to football.duckdb `games` and /workspace/football/sched.csv (gameday/gametime only).
Idempotent. --dry-run prints what would change. Schedule data only (no betting/line fields touched)."""
import csv, json, os, shutil, sys, time
H = os.path.dirname(os.path.abspath(__file__))
OV = os.path.join(H, "kickoff_overrides.json"); DB = os.path.join(H, "football.duckdb"); SCHED = "/workspace/football/sched.csv"
def main(dry):
    ov = json.load(open(OV))["games"]
    # sched.csv
    rows = list(csv.reader(open(SCHED, newline=""))); hdr = rows[0]; gi, di, ti = hdr.index("game_id"), hdr.index("gameday"), hdr.index("gametime")
    ch = 0
    for r in rows[1:]:
        o = ov.get(r[gi])
        if o and (r[di], r[ti]) != (o["gameday"], o["gametime"]):
            print(f"sched.csv {r[gi]}: {r[di]} {r[ti]} -> {o['gameday']} {o['gametime']}"); r[di], r[ti] = o["gameday"], o["gametime"]; ch += 1
    if ch and not dry:
        shutil.copy2(SCHED, SCHED + ".bak_kickoff_" + time.strftime("%Y%m%d_%H%M%S"))
        tmp = SCHED + ".tmp"; csv.writer(open(tmp, "w", newline="")).writerows(rows); os.replace(tmp, SCHED)
    # duckdb games
    import duckdb
    for i in range(10):
        try: con = duckdb.connect(DB, read_only=dry); break
        except Exception as e:
            if i == 9: print("FAIL duckdb busy:", type(e).__name__); return 1
            time.sleep(6)
    n = 0
    for gid, o in ov.items():
        cur = con.execute("select gameday, gametime from games where game_id=?", [gid]).fetchone()
        if cur and (str(cur[0]), str(cur[1])) != (o["gameday"], o["gametime"]):
            print(f"duckdb games {gid}: {cur[0]} {cur[1]} -> {o['gameday']} {o['gametime']}"); n += 1
            if not dry: con.execute("update games set gameday=?, gametime=? where game_id=?", [o["gameday"], o["gametime"], gid])
    con.close()
    print(f"KICKOFF OVERRIDES {'DRY ' if dry else ''}OK: sched.csv {ch} changed, duckdb games {n} changed")
    return 0
if __name__ == "__main__": sys.exit(main("--dry-run" in sys.argv))
