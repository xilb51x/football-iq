"""Holistic model runner v1.0 (Jan 1 2027). Free code, no AI, football data only (no betting lines).
Downloads this season's nflverse play-by-play, player weeks, snap counts, injuries and schedule, builds one pre-game feature
row per player-week (features.py), trains one model per stat on all football features together, walk-forward week by week,
and compares it with our projections (football-results weekNN/grades_lines.csv). SHAP shows the features and feature pairs
that drive it when the shap package is installed.
Usage: python3 backtest/holistic/run.py --results football/results [--out HOLISTIC.md] [--legs private_legs.json]"""
import argparse, os, subprocess, sys, time, urllib.request
VERSION = "1.0"
REL = "https://github.com/nflverse/nflverse-data/releases/download"
def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000 and time.time() - os.path.getmtime(path) < 6 * 3600: return
    err = None
    for i in range(4):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "football-iq-holistic"}), timeout=180).read()
            open(path, "wb").write(data); return
        except Exception as e:  # noqa: BLE001
            err = e; time.sleep(5 * (i + 1))
    raise err
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--results", default="football/results"); ap.add_argument("--out", default="")
    ap.add_argument("--season", default="2026"); ap.add_argument("--cache", default="/tmp/form_nfl"); ap.add_argument("--legs", default="")
    ap.add_argument("--first", default="5"); ap.add_argument("--max-age-hours", type=float, default=0); a = ap.parse_args()
    if a.out and a.max_age_hours and os.path.exists(a.out):
        # age from the run time written in the file's first line (a fresh git checkout resets file times)
        import calendar, re
        m = re.search(r"\((\d{4}-\d\d-\d\d \d\d:\d\d) UTC\)", open(a.out).readline())
        if m and time.time() - calendar.timegm(time.strptime(m.group(1), "%Y-%m-%d %H:%M")) < a.max_age_hours * 3600:
            print(f"{a.out} was written less than {a.max_age_hours}h ago; skipped"); return
    os.makedirs(a.cache, exist_ok=True); y = a.season
    get(f"{REL}/pbp/play_by_play_{y}.csv.gz", f"{a.cache}/play_by_play_2026.csv.gz")
    get(f"{REL}/stats_player/stats_player_week_{y}.csv", f"{a.cache}/stats_player_week_2026.csv")
    get(f"{REL}/snap_counts/snap_counts_{y}.csv", f"{a.cache}/snap_counts_2026.csv")
    get(f"{REL}/injuries/injuries_{y}.csv", f"{a.cache}/injuries_2026.csv")
    get(f"{REL}/schedules/games.csv", f"{a.cache}/games.csv")
    env = dict(os.environ, FORM_NFL_DIR=a.cache)
    here = os.path.dirname(os.path.abspath(__file__))
    subprocess.run([sys.executable, "-I", os.path.join(here, "features.py")], env=env, check=True, timeout=1800)
    cmd = [sys.executable, "-I", os.path.join(here, "evaluate.py"), "--results", a.results, "--first", a.first]
    if a.legs: cmd += ["--legs", a.legs]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=3600)
    text = f"# Holistic model run v{VERSION} ({time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})\n\n" + r.stdout + (("\n```\n" + r.stderr[-3000:] + "\n```\n") if r.returncode else "")
    if a.out: open(a.out, "w").write(text)
    print(text)
    sys.exit(r.returncode)
if __name__ == "__main__": main()
