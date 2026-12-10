"""weather.gov hourly forecast at kickoff for every outdoor / retractable-roof game of the week.json week (WEEK SETUP Oct 20: was a hard-coded Week 6 list).
Skips neutral sites abroad and fixed domes (schedule roof == 'dome'). Writes wx.json {AWAY_HOME: [(local time, F, wind, dir, PoP, forecast) x4, ('gusts_mph_that_day', [...])]}.
VENUE OVERRIDE Oct 20 (Paris fix): venue_overrides.json (venue_lib.py) replaces roof/neutral/coordinates per game. An overridden outdoor game is pulled at its own
lat/lon even when neutral; wx_source 'open-meteo' (venues abroad, weather.gov is US-only) pulls Open-Meteo hourly in UTC at the kickoff hour plus a met.no cross-check,
and writes the kickoff-window gust/sustained max (kickoff hour + 3 h) for that game into wx_kick.json (other wx_kick.json entries untouched).
Source notes per game go to wx.json['_src'] (games without an entry are weather.gov)."""
import json,urllib.request,datetime as dt,pandas as pd,time
from zoneinfo import ZoneInfo
W=json.load(open('week.json'))
C={'ARI':(33.5276,-112.2626,'America/Phoenix'),'ATL':(33.7554,-84.4008,'America/New_York'),'BAL':(39.2780,-76.6227,'America/New_York'),'BUF':(42.7738,-78.7870,'America/New_York'),
 'CAR':(35.2258,-80.8528,'America/New_York'),'CHI':(41.8623,-87.6167,'America/Chicago'),'CIN':(39.0954,-84.5160,'America/New_York'),'CLE':(41.5061,-81.6995,'America/New_York'),
 'DAL':(32.7473,-97.0945,'America/Chicago'),'DEN':(39.7439,-105.0201,'America/Denver'),'DET':(42.3400,-83.0456,'America/Detroit'),'GB':(44.5013,-88.0622,'America/Chicago'),
 'HOU':(29.6847,-95.4107,'America/Chicago'),'IND':(39.7601,-86.1639,'America/Indiana/Indianapolis'),'JAX':(30.3239,-81.6373,'America/New_York'),'KC':(39.0489,-94.4839,'America/Chicago'),
 'LV':(36.0909,-115.1833,'America/Los_Angeles'),'LAC':(33.9535,-118.3392,'America/Los_Angeles'),'LA':(33.9535,-118.3392,'America/Los_Angeles'),'MIA':(25.9580,-80.2389,'America/New_York'),
 'MIN':(44.9738,-93.2581,'America/Chicago'),'NE':(42.0909,-71.2643,'America/New_York'),'NO':(29.9511,-90.0812,'America/Chicago'),'NYG':(40.8135,-74.0745,'America/New_York'),
 'NYJ':(40.8135,-74.0745,'America/New_York'),'PHI':(39.9008,-75.1675,'America/New_York'),'PIT':(40.4468,-80.0158,'America/New_York'),'SF':(37.4030,-121.9700,'America/Los_Angeles'),
 'SEA':(47.5952,-122.3316,'America/Los_Angeles'),'TB':(27.9759,-82.5033,'America/New_York'),'TEN':(36.1665,-86.7713,'America/Chicago'),'WAS':(38.9078,-76.8645,'America/New_York')}
s=pd.read_csv('sched.csv');s=s[(s.season==W['season'])&(s.week==W['week'])]
import sys,os
# --only AWAY_HOME[,AWAY_HOME]: pull just these games and merge into the existing wx.json (other entries and the file mtime, which gen.py prints as
# their weather.gov pull time, are left as they were). Default: pull every game and rewrite wx.json.
ONLY=set(sys.argv[sys.argv.index('--only')+1].split(',')) if '--only' in sys.argv else None
if ONLY: s=s[(s.away_team+'_'+s.home_team).isin(ONLY)]
H={'User-Agent':'agentj-football (research)'};out={}
from venue_lib import venue
import wx_rule as _wr
SRC={};KW={}
CARD=['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSW','SW','WSW','W','WNW','NW','NNW']
WMO={0:'Clear',1:'Mostly Clear',2:'Partly Cloudy',3:'Overcast',45:'Fog',48:'Freezing Fog',51:'Light Drizzle',53:'Drizzle',55:'Heavy Drizzle',56:'Freezing Drizzle',57:'Freezing Drizzle',
     61:'Light Rain',63:'Rain',65:'Heavy Rain',66:'Freezing Rain',67:'Freezing Rain',71:'Light Snow',73:'Snow',75:'Heavy Snow',77:'Snow Grains',80:'Rain Showers',81:'Rain Showers',82:'Heavy Rain Showers',
     85:'Snow Showers',86:'Heavy Snow Showers',95:'Thunderstorms',96:'Thunderstorms w/ Hail',99:'Thunderstorms w/ Hail'}
def http_json(url, headers=None, timeout=30, attempts=3):
    """GET JSON with 2-3 retries and linear backoff (2s, 4s)."""
    err=None; hdrs=headers or H
    for i in range(attempts):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url,headers=hdrs),timeout=timeout))
        except Exception as e:
            err=e
            if i+1<attempts: time.sleep(2*(i+1))
    raise err
def openmeteo(k,V):
    """Open-Meteo hourly (UTC) for an overridden venue abroad; same row format as weather.gov (local time = venue tz)."""
    ko=V['kickoff_utc'];t=ko.strftime('%Y-%m-%dT%H');d=ko.strftime('%Y-%m-%d')
    u=(f"https://api.open-meteo.com/v1/forecast?latitude={V['lat']}&longitude={V['lon']}&hourly=temperature_2m,precipitation_probability,precipitation,weather_code,"
       f"wind_speed_10m,wind_direction_10m,wind_gusts_10m&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch&timezone=UTC&start_date={d}&end_date={d}")
    j=http_json(u);hh=j['hourly'];tm=[x[:13] for x in hh['time']]
    if t not in tm: return f'kickoff hour {t}Z not yet in the Open-Meteo forecast window'
    i=tm.index(t);rows=[]
    for x in range(i,min(i+4,len(tm))):
        if hh['temperature_2m'][x] is None: return f'Open-Meteo returned no data for {hh["time"][x]}Z (beyond model range?)'
        lt=dt.datetime.fromisoformat(hh['time'][x]).replace(tzinfo=dt.timezone.utc).astimezone(ZoneInfo(V['tz']))
        rows.append((lt.strftime('%m-%dT%H:%M'),round(hh['temperature_2m'][x]),f"{round(hh['wind_speed_10m'][x])} mph",CARD[int((hh['wind_direction_10m'][x]%360)/22.5+0.5)%16],
                     hh['precipitation_probability'][x],WMO.get(hh['weather_code'][x],f"WMO code {hh['weather_code'][x]}")))
    rows.append(('gusts_mph_that_day',[(hh['time'][x][:16],round(hh['wind_gusts_10m'][x])) for x in range(len(tm)) if hh['wind_gusts_10m'][x] is not None]))
    KW[k]=dict(gust_kick_window=round(max(hh['wind_gusts_10m'][i:i+4])),sustained_max=round(max(hh['wind_speed_10m'][i:i+4])),source='open-meteo',pulled=dt.datetime.now(ZoneInfo('America/New_York')).strftime('%Y-%m-%d %H:%M ET'))
    pin=round(sum(hh['precipitation'][i:i+4]),2)
    # met.no cross-check (Norwegian Met Institute; ECMWF-based for Europe) at the kickoff hour
    try:
        m=json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={V['lat']}&lon={V['lon']}",headers=H),timeout=30))
        ts=[x for x in m['properties']['timeseries'] if x['time'][:13]<=t and x['time'][:13]>=(ko-dt.timedelta(hours=6)).strftime('%Y-%m-%dT%H')]  # beyond ~60 h met.no steps are 6-hourly: nearest step at/before kickoff
        if ts:
            dd=ts[-1]['data'];t=ts[-1]['time'][:13];ins=dd['instant']['details'];nx=dd.get('next_1_hours') or dd.get('next_6_hours') or {}
            mn=f"met.no @{t}Z: {round(ins['air_temperature']*9/5+32)}F, wind {round(ins['wind_speed']*2.23694)} mph {CARD[int((ins['wind_from_direction']%360)/22.5+0.5)%16]}, precip next {'1' if dd.get('next_1_hours') else '6'} h {round(nx.get('details',{}).get('precipitation_amount',0)/25.4,2)} in ({nx.get('summary',{}).get('symbol_code','NA')})"
        else: mn=f'met.no: kickoff hour {t}Z not in its forecast window'
    except Exception as e: mn=f'met.no cross-check failed: {e}'
    SRC[k]=(f"Open-Meteo hourly (best-match models), pulled {dt.datetime.now():%b %d %H:%M} ET, at {V['stadium']}, {V['city']} ({V['lat']},{V['lon']}); kickoff {ko:%Y-%m-%d %H:%M}Z = {ko.astimezone(ZoneInfo(V['tz'])):%H:%M %Z} local; "
            f"precip kickoff hour+3 h {pin} in | {mn}")
    return rows
for r in s.itertuples():
    k=f"{r.away_team}_{r.home_team}";V=venue(r)
    if (V['neutral'] and not V['override']) or str(V['roof'])=='dome': continue
    if V['override'] and V['wx_source']=='open-meteo':
        try: out[k]=openmeteo(k,V)
        except Exception as e: out[k]=f'Open-Meteo: {e}'
        continue
    la,lo,tz=(V['lat'],V['lon'],V['tz']) if V['lat'] is not None else C[r.home_team]
    ko=dt.datetime.fromisoformat(f"{r.gameday}T{r.gametime}").replace(tzinfo=ZoneInfo('America/New_York')).astimezone(ZoneInfo(tz));t=ko.strftime('%Y-%m-%dT%H')
    try:
        p=http_json(f'https://api.weather.gov/points/{la},{lo}')
        h=http_json(p['properties']['forecastHourly'])
        per=h['properties']['periods'];rows=[x for x in per if x['startTime'].startswith(t)]
        if not rows: out[k]=f'kickoff hour {t} not yet in the weather.gov hourly window';continue
        i=per.index(rows[0]);out[k]=[(x['startTime'][5:16],x['temperature'],x['windSpeed'],x['windDirection'],x['probabilityOfPrecipitation']['value'],x['shortForecast']) for x in per[i:i+4]]
        # QA Nov 26 2026 (wx_rule.py): kickoff-window wind for rulebook 8.1, kickoff hour + 3 h. The 'gusts_mph_that_day' list below is the UTC
        # calendar day of the LOCAL kickoff date, which ends before kickoff for night games, so the window gust is computed separately here.
        KW[k]=dict(sustained_max=max([_wr.parse_mph(x['windSpeed']) or 0 for x in per[i:i+4]]),gust_kick_window=None,source='weather.gov',pulled=dt.datetime.now(ZoneInfo('America/New_York')).strftime('%Y-%m-%d %H:%M ET'))
        try:
            g=http_json(p['properties']['forecastGridData'])
            _gv=[(v['validTime'],round(v['value']*0.621)) for v in g['properties']['windGust']['values'] if v.get('value') is not None]
            out[k].append(('gusts_mph_that_day',[(v[:16],m) for v,m in _gv if v.startswith(t[:10])]))
            KW[k]['gust_kick_window']=_wr.window_gust(_gv,ko,4)
        except Exception as e:
            # Keep the hourly rows; a grid/gust failure must not wipe a good forecast.
            print(f'WX GUST SKIP {k}: {e}')
    except Exception as e:
        # Dec 10 2026: weather.gov 500'd on the MIA gridpoint for hours and blocked the whole Week 14 publish at the
        # freshness gate. Fall back to Open-Meteo hourly at the same stadium (same row format, source noted in _src).
        try:
            V2={**V,'lat':la,'lon':lo,'tz':tz,'stadium':V.get('stadium') or f'{r.home_team} home stadium','city':V.get('city') or r.home_team}
            if V2.get('kickoff_utc') is None: V2['kickoff_utc']=ko.astimezone(dt.timezone.utc)
            fb=openmeteo(k,V2)
            if isinstance(fb,list):
                out[k]=fb;SRC[k]=f'weather.gov failed ({str(e)[:80]}); fallback '+SRC.get(k,'Open-Meteo hourly')
                print(f'WX FALLBACK {k}: weather.gov failed ({e}); used Open-Meteo')
            else: out[k]=f'{e}; Open-Meteo fallback: {fb}'
        except Exception as e2: out[k]=f'{e}; Open-Meteo fallback failed: {e2}'
pulled=dt.datetime.now(ZoneInfo('America/New_York')).strftime('%Y-%m-%d %H:%M ET')
pg={}
if ONLY:
    _mt=os.stat('wx.json');prev=json.load(open('wx.json'));psrc=prev.pop('_src',{});pg=prev.pop('_pulled_games',{}) or {};prev.pop('_pulled',None)
    prev.update(out);psrc.update(SRC);SRC=psrc;out=prev
for k in list(out):
    if k.startswith('_'): continue
    if (not ONLY) or k in ONLY: pg[k]=pulled
out['_pulled']=pulled;out['_pulled_games']=pg
if SRC: out['_src']=SRC
json.dump(out,open('wx.json','w'),indent=1)
# Do not preserve the old mtime on --only: freshness is per-game in _pulled_games, but gen.py also prints file mtime.
if ONLY: print('WX',{k:(v[0][1:3] if isinstance(v,list) else v[:60]) for k,v in out.items() if not str(k).startswith('_')})
if KW:
    import os
    WKJ=json.load(open('wx_kick.json')) if os.path.exists('wx_kick.json') else {'pulled':'','games':{}}
    if not ONLY: WKJ={'pulled':'','games':{}}  # QA Nov 26 2026: a full pull drops last weeks' entries so a failed pull can never reuse an old game's window wind
    WKJ['games'].update(KW);WKJ['pulled']='; '.join([p for p in WKJ.get('pulled','').split('; ') if p and 'Open-Meteo' not in p and 'weather.gov' not in p]+[f"{', '.join(KW)} weather.gov/Open-Meteo {dt.datetime.now():%b %d %H:%M} ET (kickoff hour+3 h)"])
    json.dump(WKJ,open('wx_kick.json','w'),indent=1);print('WX_KICK',KW)
for k,v in SRC.items(): print('SRC',k,v)
