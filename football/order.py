"""python order.py [--no-fetch]  (--no-fetch: reuse order.json, only re-apply order_override.json)
Pull ESPN NFL scoreboard (week 6, 2026) -> order.json (kickoff time, ESPN list order, status, full names). Fails loudly on fetch failure."""
import json,urllib.request,datetime as dt
from zoneinfo import ZoneInfo
from order_lib import E2N
WK=json.load(open('week.json'))
u=f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?seasontype=2&week={WK['week']}&dates={WK['season']}"
import sys,os
def apply_override(ev):
    ov=json.load(open('order_override.json')).get('same_kickoff_order',[]) if os.path.exists('order_override.json') else []
    for e in ev: e['rank']=ov.index(f"{e['a']}@{e['h']}") if f"{e['a']}@{e['h']}" in ov else len(ov)+e['idx']
    return ev
if '--no-fetch' in sys.argv:
    J=json.load(open('order.json'));J['events']=apply_override(J['events']);J['override']=os.path.exists('order_override.json')
    json.dump(J,open('order.json','w'),indent=1);print('ORDER OK (no fetch, override re-applied)');sys.exit(0)
try: j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
except Exception as e: raise SystemExit(f'ORDER FAIL: cannot fetch ESPN scoreboard: {e}')
ev=[]
for i,e in enumerate(j['events']):
    c=e['competitions'][0];tm={x['homeAway']:x['team'] for x in c['competitors']}
    k=dt.datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York'))
    st=e['status']['type']
    ev.append(dict(idx=i,date=e['date'],a=E2N.get(tm['away']['abbreviation'],tm['away']['abbreviation']),h=E2N.get(tm['home']['abbreviation'],tm['home']['abbreviation']),
                   away=tm['away']['displayName'],home=tm['home']['displayName'],ko=k.strftime('%-I:%M %p ET'),day=k.strftime('%a %b %-d'),
                   final=bool(st.get('completed')) or st.get('state')=='post',status=st.get('description'),eid=e['id']))
if len(ev)<10: raise SystemExit(f'ORDER FAIL: only {len(ev)} events on scoreboard')
ev=apply_override(ev)
json.dump(dict(override=os.path.exists('order_override.json'),pulled=dt.datetime.now().strftime('%b %d %H:%M ET'),src=u,events=ev),open('order.json','w'),indent=1)
print('ORDER OK',sum(not e['final'] for e in ev),'not final of',len(ev))
