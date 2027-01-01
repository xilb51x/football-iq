"""Form study runner v1.0 (Jan 1 2027). Football data only, free code, no AI, no betting data.
Downloads this season's nflverse play-by-play, player week stats, snap counts and schedule, joins pre-game team and player
factors to our graded lines (football-results weekNN/grades_lines.csv) and tests, week by week on held-out weeks, which factors
predict the actual landing over or under our projection, plus the form blend used by football/r23_model.py.
Usage: python3 backtest/form_study/run.py --results football/results [--out FORM_STUDY.md] [--season 2026]"""
import argparse, os, subprocess, sys, time, urllib.request
VERSION = "1.0"
REL = "https://github.com/nflverse/nflverse-data/releases/download"
def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000: return
    for i in range(4):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "football-iq-form-study"}), timeout=180).read()
            open(path, "wb").write(data); return
        except Exception as e:  # noqa: BLE001
            err = e; time.sleep(5 * (i + 1))
    raise err
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--results", default="football/results"); ap.add_argument("--out", default="")
    ap.add_argument("--season", default="2026"); ap.add_argument("--cache", default="/tmp/form_nfl"); a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True); y = a.season
    get(f"{REL}/pbp/play_by_play_{y}.csv.gz", f"{a.cache}/play_by_play_2026.csv.gz")
    get(f"{REL}/stats_player/stats_player_week_{y}.csv", f"{a.cache}/stats_player_week_2026.csv")
    get(f"{REL}/snap_counts/snap_counts_{y}.csv", f"{a.cache}/snap_counts_2026.csv")
    get(f"{REL}/schedules/games.csv", f"{a.cache}/games.csv")
    env = dict(os.environ, FORM_NFL_DIR=a.cache, FORM_GRADES=a.results)
    here = os.path.dirname(os.path.abspath(__file__)); out = [f"# Form study v{VERSION} ({time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})", ""]
    for s in ("build.py", "study.py", "blend.py"):
        r = subprocess.run([sys.executable, "-I", os.path.join(here, s)], env=env, capture_output=True, text=True, timeout=1800)
        out += [f"## {s}", "```", (r.stdout + r.stderr).strip(), "```", ""]
    text = "\n".join(out)
    if a.out: open(a.out, "w").write(text)
    print(text)
if __name__ == "__main__": main()
