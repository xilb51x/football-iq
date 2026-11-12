"""INJURY-FIRST (Oct 22 2026, standing rule: check injury status before ANY projection or pick).
Fails unless the injury inputs written by refresh.py (nfl_inj.csv + espn_inj_all.csv/espn_allinj2.json, stamped in gate_src/refresh.json) are
  1. machine-stamped (refresh.json 'pulled_iso'; old-format files fail -> rerun refresh.py),
  2. younger than INJURY_MAX_AGE_H hours (default 24),
  3. not older than the latest practice report that should be posted: NFL.com posts each day's report mid/late afternoon ET (pull before 3 PM ET =
     previous day's report, same rule as practice_log.py). Report days per game: kickoff-4/-3/-2 days (Sun/Mon/Sat games), kickoff-3/-2/-1 (Thu games).
     If a report day of any not-final game falls after the pulled report day and on/before today's posted report day -> stale.
  4. the NFL.com page was verified as THIS week (refresh.py matchup check), and every not-final game whose first report day has passed is on it.
Used by run.sh (after refresh.py, before gate.py) and by gate_lib.load_gate() (so gen.py/volume.py cannot project on stale injury data).
CLI: python injury_fresh.py   (exit 1 + INJURY FRESHNESS FAIL lines on failure). Override for tests only: INJURY_MAX_AGE_H=..."""
import json,os,sys,datetime as dt
from zoneinfo import ZoneInfo
ET=ZoneInfo('America/New_York')
def _rd(t): return ((t-dt.timedelta(days=1)) if t.hour<15 else t).date()
def report_days(k):
    k=k.date();offs=(3,2,1) if k.weekday()==3 else (4,3,2)
    return [k-dt.timedelta(days=o) for o in offs]
def check(now=None):
    now=now or dt.datetime.now(ET);fails=[];info=[]
    if not os.path.exists('gate_src/refresh.json'): return False,['gate_src/refresh.json missing - run refresh.py'],info
    R=json.load(open('gate_src/refresh.json'))
    if 'pulled_iso' not in R: return False,[f"injury pull has no machine timestamp (pulled '{R.get('pulled')}', old refresh.py format) - run refresh.py"],info
    p=dt.datetime.fromisoformat(R['pulled_iso']);age=(now-p).total_seconds()/3600;mx=float(os.environ.get('INJURY_MAX_AGE_H',24))
    info.append(f"injury files pulled {p:%a %b %d %H:%M} ET ({age:.1f} h ago; limit {mx:g} h); NFL.com week {R.get('nfl_week')} verified={R.get('nfl_week_verified')}, report day {R.get('nfl_report_day')}, {R.get('nfl_rows')} rows / {len(R.get('nfl_teams',[]))} teams; ESPN {R.get('espn_rows')} rows")
    if age>mx: fails.append(f'injury files are {age:.1f} h old (> {mx:g} h) - run refresh.py')
    W=json.load(open('week.json'))
    if R.get('nfl_week')!=W['week']: fails.append(f"injury pull is for week {R.get('nfl_week')}, week.json says {W['week']} - run refresh.py")
    pr=dt.date.fromisoformat(R['nfl_report_day']) if R.get('nfl_report_day') else None
    posted=_rd(now.replace(tzinfo=None));pairs=set(R.get('nfl_matchups',[]))
    for e in json.load(open('order.json'))['events']:
        if e['final']: continue
        k=dt.datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(ET);days=report_days(k);g=f"{e['a']}@{e['h']}"
        due=[d for d in days if d<=posted]
        if not due: continue
        if pr is None: fails.append(f"{g}: practice report for {due[-1]:%a %b %d} should be posted but the NFL.com week-{W['week']} report was not verified - run refresh.py");continue
        newer=[d for d in due if d>pr]
        if newer: fails.append(f"{g}: injury pull covers the {pr:%a %b %d} report but the {newer[-1]:%a %b %d} report is posted - run refresh.py")
        elif g not in pairs and days[0]<=pr: fails.append(f"{g}: first practice report ({days[0]:%a %b %d}) is due but the game is not on the pulled NFL.com page")
    return not fails,fails,info
if __name__=='__main__':
    ok,f,i=check()
    for x in i: print('INJURY FRESHNESS:',x)
    for x in f: print('INJURY FRESHNESS FAIL:',x)
    print('INJURY FRESHNESS OK' if ok else 'INJURY FRESHNESS FAIL');sys.exit(0 if ok else 1)
