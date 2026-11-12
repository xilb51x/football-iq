"""PROCESS Oct 20 (round 2): keep week.json on the current NFL week.
Current week = the 2026 regular-season week of the next game whose kickoff date (ET) is today or later (sched.csv, nflverse).
So the week advances on Tuesday (the day after MNF) and stays put through Monday night.
python week_check.py          -> report only (exit 0; prints WEEK CHECK OK or WEEK CHECK MISMATCH)
python week_check.py --fix    -> if mismatched, back up week.json to audit_bak/week_json/ and write the new week (run.sh does this)"""
import json,sys,os,shutil,datetime as dt,pandas as pd
from zoneinfo import ZoneInfo
now=dt.datetime.now(ZoneInfo('America/New_York'));today=now.date().isoformat()
W=json.load(open('week.json'));s=pd.read_csv('sched.csv');s=s[(s.season==W['season'])&(s.game_type=='REG')]
up=s[s.gameday>=today]
if up.empty: print('WEEK CHECK: no upcoming regular-season games in sched.csv; week.json left at',W['week']);sys.exit(0)
cur=int(up.sort_values(['gameday','gametime']).week.iloc[0])
tue=' (Tuesday: new week)' if now.weekday()==1 else ''
if cur==W['week']: print(f"WEEK CHECK OK: week {cur}{tue}");sys.exit(0)
print(f"WEEK CHECK MISMATCH: week.json says {W['week']}, schedule says {cur}{tue}")
if '--fix' in sys.argv:
    os.makedirs('audit_bak/week_json',exist_ok=True);shutil.copy2('week.json',f"audit_bak/week_json/week_{now:%Y%m%d_%H%M}.json")
    W['week']=cur;W['_advanced']=f"{now:%b %d %H:%M} ET by week_check.py";json.dump(W,open('week.json','w'))
    print(f"WEEK ADVANCED to {cur} (old week.json backed up in audit_bak/week_json/)")
