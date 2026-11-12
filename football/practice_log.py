"""PROCESS Oct 20 (DNP-all-week rule, rulebook §1.5): append the current NFL.com injury report (nfl_inj.csv) to inactives/practice_log.csv.
NFL.com shows only the latest practice day, so each practice day must be pulled once (run.sh/refresh.py call this on every run;
run `python refresh.py` once each practice day, or `python practice_log.py --backfill` to load src_hist snapshots).
Report day: a pull before 3:00 PM ET belongs to the previous day's report (NFL.com posts reports mid/late afternoon); Sat/Sun pulls carry the
last report of the week. Usage: python practice_log.py [--backfill]"""
from zoneinfo import ZoneInfo
import pandas as pd,json,os,sys,glob,datetime as dt
LOG='inactives/practice_log.csv';WK=json.load(open('week.json'))
def report_day(t):
    d=(t-dt.timedelta(days=1)) if t.hour<15 else t
    return d.date().isoformat()
def add(df,pulled,src):
    df=df.copy();df['pulled']=pulled.strftime('%Y-%m-%d %H:%M');df['report_day']=report_day(pulled);df['week']=WK['week'];df['season']=WK['season'];df['src']=src
    old=pd.read_csv(LOG) if os.path.exists(LOG) else pd.DataFrame()
    allr=pd.concat([old,df[['season','week','report_day','pulled','team','name','pos','inj','practice','game_status','src']]],ignore_index=True)
    allr=allr.sort_values('pulled').drop_duplicates(['season','week','report_day','team','name'],keep='last')  # latest pull of each report day wins
    allr.to_csv(LOG,index=False);return len(df)
if '--backfill' in sys.argv:
    n=0
    for f in sorted(glob.glob('src_hist/nfl_inj.csv.*')):
        s=f.rsplit('.',1)[1];t=dt.datetime.strptime(s,'%Y%m%d_%H%M');n+=add(pd.read_csv(f),t,f)
    print('PRACTICE LOG backfilled',n,'rows')
else:
    p=json.load(open('gate_src/refresh.json'))['pulled'] if os.path.exists('gate_src/refresh.json') else None
    t=dt.datetime.now(ZoneInfo('America/New_York')).replace(tzinfo=None)
    print('PRACTICE LOG +',add(pd.read_csv('nfl_inj.csv'),t,'nfl_inj.csv (refresh '+str(p)+')'),'rows, report day',report_day(t))
