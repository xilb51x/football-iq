"""PROCESS Oct 20 (rulebook §1.5 DNP-all-week rule). A player who logged DNP on EVERY logged practice report of the week and has NO game
designation on the team's final report is PENDING (blank, one-line reason) until his team's official 90-minute inactives are released;
if he is then not on the inactive list he is cleared (active). Shared by gate.py (applies) and verify.py (re-checks independently)."""
from zoneinfo import ZoneInfo
import pandas as pd,json,os,datetime as dt
DNP='Did Not Participate In Practice'
def load_released():
    WK=json.load(open('week.json'))
    j=json.load(open('inactives/released.json')) if os.path.exists('inactives/released.json') else {}
    return {t:v for t,v in j.get('teams',{}).items() if v.get('season')==WK['season'] and v.get('week')==WK['week']}
def kickoffs():
    ev=json.load(open('order.json'))['events'];K={}
    for e in ev:
        k=dt.datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).replace(tzinfo=None)  # ET, DST-aware
        K[e['a']]=k;K[e['h']]=k
    return K
def pending(log_path='inactives/practice_log.csv'):
    """-> {(team,name): reason} for players meeting the rule (independent of release status)."""
    if not os.path.exists(log_path): return {}
    WK=json.load(open('week.json'));L=pd.read_csv(log_path);L=L[(L.season==WK['season'])&(L.week==WK['week'])]
    K=kickoffs();out={}
    for t,x in L.groupby('team'):
        if t not in K: continue
        k=K[t];x=x[(pd.to_datetime(x.report_day)>pd.Timestamp(k.date())-pd.Timedelta(days=7))&(pd.to_datetime(x.report_day)<pd.Timestamp(k.date()))]
        if x.empty: continue
        desig=set(x[x.game_status.notna()].name)  # any designation seen this week counts (NFL.com drops designations on game day)
        fd=(pd.Timestamp(k.date())-pd.Timedelta(days=2)).date().isoformat()  # final report day (Fri for Sun games, Sat for Mon, Tue for Thu)
        x=x.assign(report_day=x.report_day.where(x.report_day<=fd,fd)).sort_values('pulled').drop_duplicates(['report_day','name'],keep='last')  # later pulls only repeat the final report
        days=sorted(x.report_day.unique());last=x[x.report_day==days[-1]]
        final=last.game_status.notna().any() or pd.Timestamp(days[-1])>=pd.Timestamp(k.date())-pd.Timedelta(days=2)
        if not final: continue  # designations only appear on the final report; rule waits for it
        for nm,y in x.groupby('name'):
            if set(y.report_day)==set(days) and (y.practice==DNP).all() and nm not in desig:
                dl=', '.join(pd.Timestamp(d).strftime('%a') for d in days)
                out[(t,nm)]=f"did not practice all week ({dl} reports: DNP) and has no game designation, pending official inactives"
    return out
