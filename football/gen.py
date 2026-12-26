import pandas as pd, numpy as np, json, math, os
from gate_lib import load_gate,gate_md
GATE,PASS,PNAME=load_gate()
OUT=os.environ.get('OUT','week7')
from scipy.stats import poisson
_R2F=(json.load(open('model_flags.json')).get('score_model') or {}) if os.path.exists('model_flags.json') else {}  # IMPROVE ROUND 2 Oct 24: score-model flags (null/absent -> previous behaviour)
_R3I=(json.load(open('model_flags.json')).get('int_model') or {}) if os.path.exists('model_flags.json') else {}  # IMPROVE ROUND 3 Oct 25: INT model flags (null/absent -> previous behaviour)
off=pd.read_pickle('off.pkl');de=pd.read_pickle('de.pkl');st=pd.read_pickle('st.pkl');LG=json.load(open('lg.json'))
c=pd.read_pickle('clean.pkl');P=pd.read_pickle('all.pkl')
import datetime as _dt0
WEEK=json.load(open('week.json'))['week']  # WEEK SETUP Oct 20: the slate comes from week.json + nflverse schedule + order.json (no hard-coded game list)
PULL=_dt0.datetime.fromtimestamp(os.path.getmtime('all.pkl')).strftime('%b %d, %H:%M ET');NV=f'nflverse pbp 2026 wk1-{int(P.week.max())}, pulled {PULL}'
INJT='NFL.com injury report + ESPN injuries API (pulled '+json.load(open('gate_src/refresh.json'))['pulled']+')'
nfl=pd.read_csv('nfl_inj.csv');esp=pd.read_csv('espn_inj_all.csv');esp['team']=esp.team.replace({'LAR':'LA','WSH':'WAS'})
dep=pd.read_csv('depth.csv.gz',low_memory=False);dep=dep[dep.dt==dep.dt.max()];DEPT=f'nflverse depth_charts (ESPN), dt {dep.dt.max()} (UTC)'
qw=pd.read_csv('qb_wind.csv',header=[0,1],index_col=0);kw=pd.read_csv('kick_wind.csv',header=[0,1],index_col=0)
wx=json.load(open('wx.json'))
import wx_rule as _WXR;_MFW=json.load(open('model_flags.json')) if os.path.exists('model_flags.json') else {}  # QA Nov 26 2026: 8.1 weather trigger
import os as _os,datetime as _dt
WXT=_dt.datetime.fromtimestamp(_os.path.getmtime('wx.json')).strftime('%b %d %H:%M ET');WK=json.load(open('wx_kick.json'))['games'] if _os.path.exists('wx_kick.json') else {}
ROOF={'ATL':'Mercedes-Benz Stadium roof CLOSED (stadium official game page "Roof Status Closed"; @MBStadium announced Fri Oct 16 12:38 PM ET; gamedayweather.app) - indoor conditions',
      'IND':'Lucas Oil Stadium roof and window OPEN (re-confirmed Oct 18 11:37 AM ET by Titans.com Jim Wyatt on X, and FOX59 meteorologist Ethan Rosuck 8:15 AM ET; Colts.com gameday page; IndyStar Oct 18) - outdoor air ~58-63F, wind ~6 mph, gusts ~12 (NWS via The Sunday Board 9:05 AM ET): below the 8.1 wind threshold',
      'LV':'Allegiant Stadium fixed roof (indoor)'}
import market_guard as _MG;_MG.check(pkls=())  # NO BETTING DATA (James, Oct 27 2026): build fails if any market/line field is present
sched=_MG.strip_df(pd.read_csv('sched.csv'));sched=sched[sched.season==2026];c=_MG.strip_df(c);P=_MG.strip_df(P)
from venue_lib import venue as venue_of,utc_offset_h  # VENUE OVERRIDE Oct 20 (Paris fix): per-game roof/neutral/coordinates/tz overrides
QB={'BAL':('T.Huntley','Tyler Huntley','Lamar Jackson OUT (ankle), re-verified Oct 16 20:52 ET: NFL.com official Fri report=Out (DNP all week); ESPN injuries API=Out; NFL.com news, AP, ESPN story (17:56Z), CBS Sports, BrownsZone all report HC Jesse Minter ruled him out Friday and Huntley starts. CONFIRMED (5+ sources). nflverse schedule QB field (Jackson) is stale',True),
 'PHI':('T.McKee','Tanner McKee','Hurts OUT (calf): NFL.com Out + ESPN Out; nflverse schedule lists McKee as QB. 2 sources',True),
 'TB':('J.Daniels','Jalon Daniels','Mayfield OUT (thumb): NFL.com Out + ESPN Out; nflverse schedule lists Jalon Daniels; Daniels started wk4-5 (pbp). 2 sources',True),
 'CHI':('C.Williams','Caleb Williams','Caleb Williams OFFICIALLY ACTIVE and starting (hamstring, was Questionable): Bears 90-min inactives 11:30 AM ET Oct 18 - PFT/NBC Sports (Josh Alper, 11:34 AM ET), CBS Sports live tracker (11:36 AM ET), Bears beat posts on X (@_phil_thompson 11:43 AM ET); Case Keenum emergency 3rd QB, Tyson Bagent backup. 3 sources. Returning starter, 2 games in 2026 (wk1-2)',True)}
QB_AUTO={}  # team -> auto starter-swap record (notes/week<N>_auto.json); filled below for WEEK!=6
# WEEK SETUP Oct 20: ROOF/QB above are the hand-verified WEEK 6 notes. Other weeks use notes/week<N>.json ({"ROOF":{team:text},"QB":{team:[short,full,note,is_new_starter]}}) if present, else none
if WEEK!=6:
    _nf=f'notes/week{WEEK}.json';import notes_lib as _NL;_n=_NL.load_notes_path(_nf)  # hand notes + auto starter swap from qb_reconfirm.py (notes/week<N>_auto.json)
    ROOF=_n.get('ROOF',{});QB={k:tuple(v) for k,v in _n.get('QB',{}).items()};QB_AUTO=_n.get('QB_AUTO',{})
# INJURY-FIRST Oct 22: QB note entries may carry a 5th field 'returning' (a regular starter back from injury after missing games): the note names him
# and satisfies the stale-QB gate, but he is NOT treated as a backup/new starter (no 4.4 backup adjustments; normal 4.2 QB-form path).
def backup(t): return t in QB and not (len(QB[t])>4 and QB[t][4]=='returning')
# INJURY-FIRST Oct 22 (standing rule: injuries + actual starters checked before ANY projection): injury freshness and the stale-QB check run here too,
# so gen.py/volume.py stop even when called outside run.sh.
import injury_fresh as _if
_ok,_ff,_fi=_if.check()
if not _ok: raise SystemExit('INJURY FRESHNESS FAIL: '+' | '.join(_ff))
from stale_qb_check import run as _qbrun,identity_text as _qbtxt
QBR=_qbrun()
if QBR['fails']: raise SystemExit('STALE-QB GATE FAIL: '+'; '.join(f"{t}: {_qbtxt(t,QBR)}" for t in QBR['fails']))
HOME_LOUD={'SEA','KC','DEN','MIN','NO','BUF','PHI'}
TZ={'ARI':-7,'LA':-7,'LAC':-7,'LV':-7,'SF':-7,'SEA':-7,'DEN':-6,'KC':-5,'DAL':-5,'HOU':-5,'GB':-5,'CHI':-5,'MIN':-5,'NO':-5,'TEN':-5}
def tz(t): return TZ.get(t,-4)
def f(x,fmt='{:.3f}'):
    return 'NOT FOUND' if x is None or (isinstance(x,float) and np.isnan(x)) else fmt.format(x)
pct=lambda x: f(x,'{:.1%}')
def qbname(team):
    if team in QB: return QB[team][0]
    q=P[(P.posteam==team)&(P.pass_attempt==1)].groupby('passer_player_name').size();return q.idxmax()
def qbstats(team,name):
    # Dec 26 2026 (gate v1.1 PS-QB1): a named starter with no 2026 snaps for this team (Week 16 ATL Daniel Jones, elevated from the
    # practice squad) uses his 2026 dropbacks for any team; otherwise every number came out empty/NaN. Team context stays this team's.
    _own=bool(((P.posteam==team)&(P.passer_player_name==name)).any())
    def on(df): return (df.posteam==team) if _own else (df.posteam==df.posteam)
    q=c[on(c)&(c.passer_player_name==name)|(on(c)&(c.rusher_player_name==name)&(c.qb_dropback==1))]
    q=c[on(c)&((c.passer_player_name==name)|(c.rusher_player_name==name))]
    db=q[q.qb_dropback==1]
    wk=sorted(db.week.unique())
    full=P[on(P)&(P.passer_player_name==name)&(P.pass_attempt==1)&(P.sack!=1)]  # AUDIT FIX: nflverse codes sacks as pass_attempt=1
    gl=full.groupby('week').agg(comp=('complete_pass','sum'),att=('pass_attempt','sum'),yds=('passing_yards','sum'),td=('pass_touchdown','sum'),ints=('interception','sum'))
    sk=P[on(P)&(P.passer_player_name==name)].groupby('week').sack.sum()
    gl['sacks']=sk.reindex(gl.index).fillna(0)
    gl=gl[gl.att>=10]
    epa_g=db.groupby('week').epa.mean().reindex(gl.index)
    hit=db[(db.qb_hit==1)|(db.sack==1)]
    r=dict(name=name,n_db=len(db),starts=len(gl),epa=db.epa.mean(),epa_l2=epa_g.tail(2).mean() if len(gl) else np.nan,epa_games=epa_g.round(2).to_dict(),
      sack=db.sack.mean(),hit=((db.qb_hit==1)|(db.sack==1)).mean(),int=db[db.pass_attempt==1].interception.mean(),
      epa_hit=hit.epa.mean(),n_hit=len(hit),epa_clean=db[(db.qb_hit!=1)&(db.sack!=1)].epa.mean(),
      cpoe=db.cpoe.mean(),ypa=full.passing_yards.fillna(0).sum()/max(1,full.shape[0]),
      scr=db.qb_scramble.mean(),rush_ypg=P[on(P)&(P.rusher_player_name==name)].rushing_yards.sum()/max(1,len(gl)),
      gl=gl,sack3=(gl.sacks.tail(3)>=3).sum())
    # ypa season and l2
    r['ypa_l2']=gl.tail(2).yds.sum()/max(1,gl.tail(2).att.sum());r['ypa_s']=gl.yds.sum()/max(1,gl.att.sum());r['att_s']=gl.att.mean();r['att_l2']=gl.tail(2).att.mean()
    if len(gl)>=3:
        e=epa_g.tail(3).values;r['declining']=(e[0]-e[-1])>=0.15
    else: r['declining']=False
    return r
def inj(team):
    a=nfl[(nfl.team==team)&nfl.game_status.isin(['Out','Doubtful','Questionable'])]
    b=esp[(esp.team==team)&esp.status.isin(['Out','Doubtful','Questionable','Injured Reserve'])]
    rows=[]
    for _,r in a.iterrows():
        e=b[b.name==r['name']];es=e.status.iat[0] if len(e) else 'not listed'
        rows.append(dict(name=r['name'],pos=r.pos,inj=r.inj,prac=r.practice,nfl=r.game_status,espn=es,agree=(es==r.game_status) or (es=='Injured Reserve' and r.game_status=='Out')))
    for _,e in esp[(esp.team==team)&(esp.status=='Suspension')].iterrows():  # FIX Oct 19: suspensions are not on the NFL.com injury report (e.g. SF Dre Greenlaw)
        rows.append(dict(name=e['name'],pos=e.pos,inj='Suspension',prac='n/a (suspended)',nfl='Out',espn='Suspension',agree=True))
    return pd.DataFrame(rows,columns=['name','pos','inj','prac','nfl','espn','agree'])
OFFI_=pd.read_csv('inactives/official_inactives.csv') if os.path.exists('inactives/official_inactives.csv') else pd.DataFrame(columns=['team','name'])
_WKJ=json.load(open('week.json')) if os.path.exists('week.json') else None
if _WKJ is not None and 'week' in OFFI_: OFFI_=OFFI_[(OFFI_.season==_WKJ['season'])&(OFFI_.week==_WKJ['week'])]  # PROCESS Oct 20: inactives are per week
def out_names(team):  # MNF RESCRIPT Oct 19: official 90-min inactives (inactives/official_inactives.csv) unioned in
    i=inj(team);return set(OFFI_[OFFI_.team==team].name)|set(i[i.nfl.isin(['Out','Doubtful'])].name)|set(esp[(esp.team==team)&esp.status.isin(['Out','Injured Reserve','Doubtful','Suspension'])].name)
def depth(team,pos,rank=1):
    x=dep[(dep.team==team)&(dep.pos_abb==pos)].sort_values('pos_rank')
    return list(x.player_name)
DEPIDS=PASS  # GATE (§1.5) replaces depth-chart filter; AUDIT FIX: current-roster filter (nflverse/ESPN depth chart Oct 16) - drops traded/released players (e.g. M.Harrison Jr. ARI->HOU, Chris Moore released by BAL)
def players(team,qb):
    full=P[P.posteam==team];G=full.game_id.nunique()
    _ids=pd.concat([full[['receiver_player_name','receiver_player_id']].set_axis(['n','i'],axis=1),full[['rusher_player_name','rusher_player_id']].set_axis(['n','i'],axis=1)]).dropna()
    _gone={n for n,grp in _ids.groupby('n') if not any((team,i) in DEPIDS for i in grp.i.unique())}
    full=full.copy();full.loc[full.receiver_player_name.isin(_gone),'receiver_player_name']=np.nan;full.loc[full.rusher_player_name.isin(_gone),'rusher_player_name']=np.nan
    tg=full[full.receiver_player_name.notna()&(full.pass_attempt==1)]
    rec=tg.groupby(['receiver_player_name','week']).agg(tgt=('pass_attempt','size'),rec=('complete_pass','sum'),yds=('receiving_yards','sum')).reset_index()
    ru=full[(full.rush_attempt==1)&full.rusher_player_name.notna()&(full.rusher_player_name!=qb)]
    rus=ru.groupby(['rusher_player_name','week']).agg(car=('rush_attempt','size'),yds=('rushing_yards','sum')).reset_index()
    ttot=tg.groupby('receiver_player_name').size().sort_values(ascending=False)
    share=(ttot/len(tg))
    rtot=ru.groupby('rusher_player_name').size().sort_values(ascending=False)
    # RZ inside10 shares
    i10=full[(full.yardline_100<=10)&((full.rush_attempt==1)|(full.pass_attempt==1))]
    i10o=pd.concat([i10.rusher_player_name.dropna(),i10.receiver_player_name.dropna()]).value_counts()
    i5=full[(full.yardline_100<=5)&(full.rush_attempt==1)].rusher_player_name.value_counts()
    # explosive share of yards
    ex={}
    for n in list(ttot.index[:4])+list(rtot.index[:2]):
        y=full[(full.receiver_player_name==n)|(full.rusher_player_name==n)]
        yy=y.receiving_yards.fillna(0)+y.rushing_yards.fillna(0)
        big=yy[((y.rush_attempt==1)&(y.yards_gained>=10))|((y.pass_attempt==1)&(y.yards_gained>=20))].sum()
        ex[n]=big/yy.sum() if yy.sum()>0 else np.nan
    # game state target splits
    gs={}
    for n in ttot.index[:3]:
        y=tg[tg.receiver_player_name==n]
        tr=y[y.score_differential<=-7].shape[0]/max(1,full[(full.score_differential<=-7)&(full.pass_attempt==1)].shape[0])
        ne=y[y.score_differential.abs()<7].shape[0]/max(1,full[(full.score_differential.abs()<7)&(full.pass_attempt==1)].shape[0])
        gs[n]=(ne,tr)
    return dict(rec=rec,rus=rus,ttot=ttot,share=share,rtot=rtot,i10=i10o,i5=i5,n_i10=len(i10),n_i5=int(i5.sum()),ex=ex,gs=gs,G=G)
def ryr(team,n):
    full=P[P.posteam==team]
    r=full[full.rusher_player_name==n].groupby('week').rushing_yards.sum()
    c_=full[full.receiver_player_name==n].groupby('week').receiving_yards.sum()
    wk=sorted(set(r.index)|set(c_.index))
    return r.reindex(wk).fillna(0)+c_.reindex(wk).fillna(0), c_.reindex(wk).fillna(0)
def band(vals,mult,mean_extra=1.0,pois=False):
    v=np.array(vals,float)
    if len(v)==0: return None
    a=np.percentile(v,[20,50,80])*mult
    m=v.mean()*mult*mean_extra;sd=v.std(ddof=1) if len(v)>1 else m*0.35
    if np.isnan(sd) or sd==0: sd=max(1,m*0.3)
    b=np.array([max(0,m-0.84*sd),m,m+0.84*sd])
    if len(v)<3:
        sd=max(sd,m*0.35);b=np.array([max(0,m-0.84*sd),m,m+0.84*sd]);return a,b,b,'b (n<3: thin, widened)'
    low='a' if a[1]<=b[1] else 'b'
    pick=a if low=='a' else b
    if low=='a' and ((a[1]-a[0])<0.25*(b[1]-b[0]) or (a[2]-a[1])<0.25*(b[2]-b[1])):
        # AUDIT FIX: small-n percentiles collapse (e.g. 15.8/16.0/24.0); keep method-a median, widen only the collapsed side by half the method-b spread
        f0=a[0] if (a[1]-a[0])>=0.25*(b[1]-b[0]) else max(0,a[1]-0.5*(b[1]-b[0]))
        c0=a[2] if (a[2]-a[1])>=0.25*(b[2]-b[1]) else a[1]+0.5*(b[2]-b[1])
        pick=np.array([f0,a[1],c0]);low='a (collapsed side widened)'
    return a,b,pick,low
def hitrate(vals,thr): v=np.array(vals);return (v>=thr).mean() if len(v) else np.nan

def _games():
    """WEEK SETUP Oct 20: (away, home, day, kickoff ET, venue, ESPN event id, weather key) for every week.json game, in order.json order (ESPN kickoff order)."""
    O=json.load(open('order.json'))['events'];S_=sched[sched.week==WEEK];out=[]
    for e in O:
        r=S_[(S_.away_team==e['a'])&(S_.home_team==e['h'])]
        if not len(r): raise SystemExit(f"GAME LIST FAIL: {e['a']}@{e['h']} (order.json) not in nflverse schedule week {WEEK}")
        r=r.iloc[0];V=venue_of(r);roof=V['roof'] or 'roof NOT FOUND in schedule'  # VENUE OVERRIDE Oct 20: venue_overrides.json (venue_lib.py) over the nflverse schedule
        venue=f"{V['stadium']}{(' ['+V['city']+']') if V['override'] and V['city'] else ''}{' (neutral site)' if V['neutral'] else ''}, {V['surface'] or 'surface NOT FOUND'}, {roof}"
        out.append((e['a'],e['h'],e['day'],e['ko'],venue,e['eid'],f"{e['a']}_{e['h']}"))
    if len(out)!=len(S_):
        # ROUND 19 (Nov 13 2026): postinactives.py builds one kickoff window in a scratch copy whose order.json holds only that window's games
        # (TNF-only style, so another team's roster/QB gate cannot block the window). Only then is the full-slate count guard relaxed.
        if os.environ.get('GAME_COUNT_RELAX')=='1' and len(out)>0: print(f'WINDOW-ONLY BUILD: order.json has {len(out)} of {len(S_)} schedule week {WEEK} games (count guard relaxed by postinactives.py)')
        else: raise SystemExit(f'GAME LIST FAIL: order.json has {len(out)} games, schedule week {WEEK} has {len(S_)}')
    return out
GAMES=_games()
DOME={'CHI':1,'TEN':1,'BUF':1,'ARI':0}
def _espn_summary(eid, max_age_h=6):
    """Load the ESPN game summary, re-fetching when missing or older than max_age_h hours.
    Betting keys are stripped before the file is written (James Oct 27 2026 rule)."""
    import time
    fn=f'espn/{eid}.json'
    fresh=os.path.exists(fn) and os.path.getsize(fn)>0 and (time.time()-os.path.getmtime(fn))<=max_age_h*3600
    if not fresh:
        try:
            import urllib.request as _u;os.makedirs('espn',exist_ok=True)
            import market_guard as _MG2;_b=_MG2.strip_espn_bytes(_u.urlopen(f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}',timeout=30).read())
            open(fn,'wb').write(_b)
        except Exception:
            if not os.path.exists(fn) or os.path.getsize(fn)==0: return None, None
    try:
        return json.load(open(fn)), _dt.datetime.fromtimestamp(os.path.getmtime(fn)).strftime('%b %d %H:%M ET')
    except Exception:
        return None, None
def espn_wx(eid):
    j,_= _espn_summary(eid)
    if not j: return None
    return j.get('gameInfo',{}).get('weather')
def _grass(eid):  # ROUND 19 FIX: an unavailable ESPN summary no longer crashes the build
    try:
        j,_=_espn_summary(eid)
        return 'grass' if j['gameInfo']['venue'].get('grass') else 'turf'
    except Exception: return 'surface NOT FOUND'
CIRC_TXT='CIRCADIAN: East Coast team, 3-time-zone westward trip, kickoff 8 PM ET or later (body clock ~11 PM-midnight by 2nd half)'
CIRC_PTS=-1.5  # research-sized (Smith et al. SLEEP 2013: WC beat spread by 5.26+/-1.33 pts in 8 PM+ ET WC-vs-EC games 1970-2011; Roy & Forest JSR 2018: NFL westward-evening trend p=0.058) shrunk ~70% for era/market drift; UNTESTED in 2026 backtest
CIRC_EFF=0.93  # player efficiency lean (YPA/YPC/yds per target), ~half a notch, sized to the -1.5 pts (~-7% of a ~22-pt team); 8.2 cap one notch
def tvval(fl): return max(-3.0,sum(CIRC_PTS if x==CIRC_TXT else -1.0 for x in fl))
def travel_flags(team,opp,home,eid_time_et,rest,opp_rest,is_home,venue_tz=None):
    fl=[]
    tzv=(lambda x: venue_tz if (x==home and venue_tz is not None) else tz(x))  # VENUE OVERRIDE Oct 20: overridden venue's own UTC offset replaces the home team's zone
    if not is_home:
        if tz(team)==-7 and eid_time_et.startswith('1:00'): fl.append('West Coast team at 1 PM ET kickoff')
        _hr=int(eid_time_et.split(':')[0]) if 'PM' in eid_time_et else 0
        if tz(team)-tzv(home)>=3 and 8<=_hr<12: fl.append(CIRC_TXT)  # Oct 19 rule: East->West 3-zone trip, kickoff >=8 PM ET (replaces, not stacks on, the late-kick flag)
        elif tz(team)==-4 and tzv(home)==-7 and _hr>=4: fl.append('East Coast team at late West Coast kickoff')
        if abs(tz(team)-tzv(home))>=2 and rest<=6: fl.append(f'{abs(tz(team)-tzv(home))} time zones on short week (rest {rest})')
    if opp_rest>=13: fl.append(f'opponent off bye (opp rest {opp_rest} days)')
    s=sched[((sched.away_team==team)|(sched.home_team==team))&(sched.week<=6)].sort_values('week')
    last=s.tail(3)
    if len(last)==3 and all(last.away_team==team) and not is_home: fl.append('third straight road game')
    return fl

# ---- MNF RESCRIPT Oct 19 (rulebook 7.3/7.4 + §0 one-notch cap): the official active/inactive set re-derives the game script, not only player lines.
from practice_rule import load_released as _lrel
_REL=_lrel()
RESCRIPT={(e['a'],e['h']) for e in json.load(open('order.json'))['events'] if e['a'] in _REL and e['h'] in _REL}  # PROCESS Oct 20: every game whose two official inactive lists are released (was {('WAS','SF')} only)
SNP=pd.read_csv('snaps.csv');_PLN=pd.read_csv('players.csv',low_memory=False)[['gsis_id','display_name','position']]
def _base(n): return re.sub(r' (Jr\.|Sr\.|II|III|IV)$','',n)
import re
def _wks(t,n,col):
    x=SNP[(SNP.team==t)&(SNP.player.map(_base)==_base(n))];return set(x[x[col]>=8].week)
def inact_delta(t,o,T,qs):
    """t offense. (a) 7.4 offensive cascade: each Out/IR/inactive skill player with 2026 volume for t -> per-game points delta = his targets/carries
    x (teammates' EPA per target/carry - his, shrunk 30 plays) and a QB YPA factor from yards/target; (b) 7.3: opposing depth-chart pass-rush starter out ->
    that D's hit+sack rate from its 2026 games without him (shrunk to season with 70-dropback prior), QB efficiency re-weighted by his clean vs hit EPA/yds per dropback.
    Each piece capped at one notch (±2 pts; ±12.5% efficiency)."""
    out=dict(pts=[],eff=1.0,dhit=None,notes=[])
    full=P[(P.posteam==t)&P.play_type.isin(['pass','run'])]
    G_=full.game_id.nunique()
    yf=0.0
    for n in sorted(T[t]['outs']):
        ids=set(_PLN[_PLN.display_name.map(_base)==_base(n)].gsis_id)
        tg=full[full.receiver_player_id.isin(ids)&(full.pass_attempt==1)];ru=full[full.rusher_player_id.isin(ids)&(full.rush_attempt==1)]
        if len(tg)+len(ru)<5: continue
        if n in (QB[t][1] if t in QB else ''): continue
        if (ru.rusher_player_id.map(dict(zip(_PLN.gsis_id,_PLN.position)))=='QB').any(): continue
        gp=max(1,len(_wks(t,n,'offense_snaps')) or tg.week.nunique())
        otg=full[(full.pass_attempt==1)&full.receiver_player_id.notna()&~full.receiver_player_id.isin(ids)];oru=full[(full.rush_attempt==1)&full.rusher_player_id.notna()&~full.rusher_player_id.isin(ids)&(full.qb_scramble!=1)&(full.rusher_player_id.map(dict(zip(_PLN.gsis_id,_PLN.position)))!='QB')]  # non-QB carries only
        e_o_t=otg.epa.mean();e_o_r=oru.epa.mean() if len(oru) else 0
        e_h_t=(tg.epa.sum()+e_o_t*30)/(len(tg)+30) if len(tg) else e_o_t;e_h_r=(ru.epa.sum()+e_o_r*30)/(len(ru)+30) if len(ru) else e_o_r
        tpg=len(tg)/gp;cpg=len(ru)/gp
        dp=tpg*(e_o_t-e_h_t)+cpg*(e_o_r-e_h_r)
        ypt_o=otg.yards_gained.fillna(0).mean();ypt_h=(tg.yards_gained.fillna(0).sum()+ypt_o*30)/(len(tg)+30) if len(tg) else ypt_o
        sh=len(tg)/max(1,(full.pass_attempt==1).sum()/G_*gp);yf+=sh*(ypt_o-ypt_h)/max(1,ypt_o)
        out['pts'].append((n,round(max(-2,min(2,dp)),2)))
        out['notes'].append(f"{n} out: {tpg:.1f} tgt + {cpg:.1f} car per game (n={gp} games) at EPA/tgt {e_h_t:+.2f}, EPA/car {e_h_r:+.2f} vs teammates {e_o_t:+.2f}/{e_o_r:+.2f}, yds/tgt {ypt_h:.1f} vs {ypt_o:.1f} -> {max(-2,min(2,dp)):+.2f} pts")
    # (b) opposing pass rusher out
    rush_spots=['LDE','RDE'] if any(dep[(dep.team==o)].pos_grp.astype(str).str.contains('4-3')) else ['LDE','RDE','SLB','WLB']
    eo=[x for x in [(depth(o,p) or [None])[0] for p in rush_spots] if x and x in T[o]['outs']]
    D=de.loc[o];Od=off.loc[t]
    if eo:
        dd=P[(P.defteam==o)&(P.qb_dropback==1)];hit=((dd.sack==1)|(dd.qb_hit==1))
        pw=set.union(*[_wks(o,x,'defense_snaps') for x in eo])
        wo=dd.week.map(lambda w:w not in pw)
        n0=int(wo.sum());h0=hit[wo].mean() if n0 else np.nan
        if n0>=20: dh=(h0*n0+D.hit*70)/(n0+70);how=f"{o} 2026 games without {', '.join(eo)} (weeks {sorted(set(dd.week[wo]))}): hit+sack rate {h0:.1%} on {n0} db, shrunk to season {D.hit:.1%} (70-db prior)"
        else:
            sh_=sum(((dd.sack_player_name==x)|(dd.qb_hit_1_player_name==x)|(dd.qb_hit_2_player_name==x)).sum() for x in [e.split()[0][0]+'.'+_base(e).split()[-1] for e in eo])/max(1,hit.sum())
            dh=D.hit*(1-0.5*sh_);how=f"{', '.join(eo)} played every 2026 game: removed half his share ({sh_:.0%}) of {o} hits+sacks [JUDGMENT]"
        dh=min(dh,D.hit)
        hr0=(Od.hit+D.hit)/2;hr1=(Od.hit+dh)/2;dhr=hr0-hr1
        cdb=c[(c.posteam==t)&(c.passer_player_name==qs['name'])&(c.qb_dropback==1)];hh=(cdb.sack==1)|(cdb.qb_hit==1)
        ypd_c=cdb[~hh].yards_gained.fillna(0).mean();ypd_h=cdb[hh].yards_gained.fillna(0).mean();ypd=cdb.yards_gained.fillna(0).mean()
        db_=(qs['att_s'] if pd.notna(qs['att_s']) else 30)*1.08
        dpp=dhr*db_*((qs['epa_clean'] or 0)-(qs['epa_hit'] or 0))
        ef=1+dhr*(ypd_c-ypd_h)/max(1,ypd)
        out['eff']*=max(1-0.125,min(1+0.125,ef));out['dhit']=dh
        out['pts'].append((f"{o} without {', '.join(eo)}",round(max(-2,min(2,dpp)),2)))
        out['notes'].append(f"7.3 pressure: {how} -> expected hit+sack rate on {qs['name']} {hr0:.1%} -> {hr1:.1%} x {db_:.0f} db x (EPA clean {qs['epa_clean']:+.2f} - hit {qs['epa_hit']:+.2f}) = {dpp:+.2f} pts; efficiency (yds/db clean {ypd_c:.1f} vs hit {ypd_h:.1f}) x{ef:.3f}")
    out['eff']*=max(1-0.125,min(1+0.125,1+yf))
    if abs(yf)>1e-9: out['notes'].append(f"7.4 receiving replacement: QB yards/attempt x{1+yf:.3f} (teammates' yds/tgt vs the out players', share-weighted)")
    out['eff']=max(1-0.125,min(1+0.125,out['eff']))
    return out
_s0=lambda x: None if str(x) in ('nan','') else str(x)
def qb_inj(t,short):
    """INJURY-FIRST Oct 22: the projected QB's current NFL.com practice/game status and ESPN status (both from the refresh.py pull)."""
    ids=P[(P.posteam==t)&(P.passer_player_name==short)].passer_player_id.mode()
    full=(QB[t][1] if t in QB else None) or (_PLN[_PLN.gsis_id==ids.iat[0]].display_name.iat[0] if len(ids) and (_PLN.gsis_id==ids.iat[0]).any() else short)
    n_=nfl[(nfl.team==t)&(nfl.name==full)];e_=esp[(esp.team==t)&(esp.name==full)]
    nt=(f"NFL.com {n_.practice.iat[0]}{(', '+str(n_.game_status.iat[0])) if pd.notna(n_.game_status.iat[0]) else ''}{(' ('+str(n_.inj.iat[0])+')') if pd.notna(n_.inj.iat[0]) else ''}" if len(n_) else 'NFL.com: not on report')
    et=(f"ESPN {e_.status.iat[0]} ({str(e_.date.iat[0])[:10]})" if len(e_) else 'ESPN: not listed')
    return f"{full}: {nt}; {et} [{INJT}]"
def _auto_qb_note(e):
    """Dec 19 2026: True for a QB note written by qb_notes_auto.py from the ESPN depth chart (not a hand-verified note).
    Week 15: ESPN's depth chart still listed MIA M.Willis (on IR since Dec 11); the roster gate removed him (nflverse RES) and the
    full publish stopped. An auto note may fall back like a missing note; a hand note never does."""
    src=str(e[2]) if e is not None and len(e)>2 else ''
    return 'on the ESPN depth chart' in src and 'site.api.espn.com' in src
def recent_passer_fallback(t,proj):
    """Dec 19 2026: the team's most recent passer (latest week, then most attempts) who passes the roster gate (A active + B ACT).
    Used after the schedule QB when the projected QB fails the gate. Returns a QB-note tuple or None."""
    from qb_reconfirm import same_qb
    q=P[(P.posteam==t)&(P.pass_attempt==1)&P.passer_player_id.notna()]
    if not len(q): return None
    g=q.groupby(['passer_player_id','passer_player_name']).agg(wk=('week','max'),n=('week','size')).reset_index().sort_values(['wk','n'],ascending=False)
    for _,r in g.iterrows():
        if (t,r.passer_player_id) not in PASS or same_qb(proj,r.passer_player_name): continue
        m=_PLN[_PLN.gsis_id==r.passer_player_id]
        full=m.display_name.iat[0] if len(m) else r.passer_player_name
        return (r.passer_player_name,full,f'AUTO {_dt.datetime.now():%b %d %H:%M} ET: projected {proj} not confirmed by the roster gate; '
                f'{full} is the team\'s most recent passer (week {int(r.wk)}) and passes the gate (ESPN roster active + nflverse ACT), so he is projected',True)
    return None
def sched_qb_fallback(t,S,proj):
    """Dec 10 2026 (Week 14 full publish stopped twice on one team): the projected QB has no manual note and failed the roster gate.
    Use the nflverse schedule's QB for this game instead, only when that QB himself passes the same gate (A active + B ACT, not Out/Doubtful/IR).
    Returns a QB-note tuple (short, full, source) or None (then the build still stops). A manual notes/week<N>.json QB entry is never overridden."""
    if t in QB and not _auto_qb_note(QB[t]): return None
    full=str(S.home_qb_name if S.home_team==t else S.away_qb_name)
    from qb_reconfirm import same_qb,short_name
    if not full or full=='nan' or (t,full) not in PNAME or same_qb(proj,full): return recent_passer_fallback(t,proj)
    cand=P[(P.posteam==t)&P.passer_player_name.notna()].passer_player_name.unique()
    short=next((n for n in cand if same_qb(n,full)),None) or short_name(full)
    return (short,full,f'AUTO {_dt.datetime.now():%b %d %H:%M} ET: projected {proj} not confirmed by the roster gate (no QB note); '
                        f'nflverse schedule QB {full} passes the gate (ESPN roster active + nflverse ACT, not Out/Doubtful/IR), so he is projected',True)
def rep(a,h,date,ko,venue,eid,wxk):
    S=sched[(sched.week==WEEK)&(sched.away_team==a)&(sched.home_team==h)].iloc[0]
    V=venue_of(S);neutral=V['neutral']  # REFINE R1: neutral site from the nflverse schedule (was hard-coded HOU@JAX); VENUE OVERRIDE Oct 20: venue_overrides.json can set it
    VTZ=utc_offset_h(V['tz'],V['kickoff_utc']) if V['tz'] else None
    T={}
    for t,o,ih in [(a,h,False),(h,a,True)]:
        q=qbname(t)
        qfull=QB[t][1] if t in QB else None
        qid_=P[(P.posteam==t)&(P.passer_player_name==q)].passer_player_id.mode()
        if not ((len(qid_) and (t,qid_.iat[0]) in PASS) or (qfull and (t,qfull) in PNAME)):
            fb=sched_qb_fallback(t,S,q)
            if not fb: raise SystemExit(f'GATE FAIL: {t} QB {q} not confirmed by roster gate')
            QB[t]=fb;print(f'QB GATE FALLBACK {t}: {fb[2]}');q=qbname(t);qfull=fb[1]
        T[t]=dict(qb=q,qs=qbstats(t,q),pl=players(t,q),inj=inj(t),outs=out_names(t),opp=o,home=ih)
    lines=[]
    L=lines.append
    wsrc='NOT FOUND';WXWHY=[]
    # weather
    ew=espn_wx(eid)
    if wxk and wxk in wx and isinstance(wx[wxk],list):
        w0=wx[wxk][0];gust=max([g[1] for g in wx[wxk][-1][1]] or [0]);_src=wx.get('_src',{}).get(wxk)
        if _src: wtxt=f"{V['roof']} ({'venue override' if V['override'] else 'weather.gov down, fallback'}) - Open-Meteo hourly @kickoff local {w0[0]}: {w0[1]}F, wind {w0[2]} {w0[3]}, PoP {w0[4]}%, {w0[5]}; max gust that calendar day (UTC) {gust} mph; kickoff-window gust/sustained {WK.get(wxk)} [{_src}] | ESPN/AccuWeather: {ew.get('temperature') if ew else 'NA'}F, gust {ew.get('gust') if ew else 'NA'} mph, precip {ew.get('precipitation') if ew else 'NA'}% [ESPN summary API]"
        else: wtxt=f"weather.gov hourly @kickoff local {w0[0]}: {w0[1]}F, wind {w0[2]} {w0[3]}, PoP {w0[4]}%, {w0[5]}; max gust that calendar day (UTC grid) {gust} mph [weather.gov, pulled {WXT}; kickoff-window gust/sustained {WK.get(wxk)}] | ESPN/AccuWeather: {ew.get('temperature') if ew else 'NA'}F, gust {ew.get('gust') if ew else 'NA'} mph, precip {ew.get('precipitation') if ew else 'NA'}% [ESPN summary API, pulled {WXT}]"
        # QA Nov 26 2026 (wx_rule.py): 8.1 over the whole kickoff window (kickoff hour + 3 h) and the window gust from the weather.gov grid /
        # Open-Meteo (wx_kick.json, only entries stamped by this week's wx.py pull). The old kickoff-hour / ESPN-gust path is kept inside trigger().
        # Heavy rain/snow fires 8.1 (weather_81.precip_trigger, ON by James Nov 26 2026; effect size untested).
        _kk=WK.get(wxk) if isinstance(WK.get(wxk),dict) and WK.get(wxk).get('pulled') else None
        windy,WXWHY=_WXR.trigger(wx[wxk],_kk,ew,_MFW)
    elif h in ROOF and not V['override']:  # VENUE OVERRIDE Oct 20: ROOF notes describe the home team's own stadium
        wtxt=f"{ROOF[h]}; ESPN/AccuWeather outside: {ew.get('temperature') if ew else 'NA'}F gust {ew.get('gust') if ew else 'NA'} [ESPN summary API, pulled {WXT}]";windy=False
    elif V['override'] and V['roof'] not in ('dome','closed'):
        wtxt=f"{V['stadium']} ({V['roof']}, venue override): {V['wx_source'] or 'weather.gov'} forecast NOT FOUND ({wx.get(wxk,'not pulled') if wxk else 'not pulled'}; run wx.py); ESPN: {ew or 'no weather'}";windy=False
    elif neutral:
        wtxt=f"{S.stadium} (neutral site abroad): weather.gov does not cover it; ESPN: {ew or 'no weather'}. Weather NOT FOUND - needs a local met-office check.";windy=False
    else:
        wtxt=(f"{V['stadium']}: {V['roof']} per {'venue override' if V['override'] else 'nflverse schedule'} (indoor; wind not a factor). ESPN: {ew}" if str(V['roof']) in ('dome','closed') else f"{S.stadium}: weather.gov hourly NOT FOUND (run wx.py); ESPN: {ew}");windy=False  # WEEK SETUP: was the Week-6 SoFi-specific text
    import wx_fresh as _wxf
    _indoor=str(V['roof']) in ('dome','closed')
    _rows=wx[wxk] if wxk and wxk in wx and isinstance(wx[wxk],list) else None
    weather_line=_wxf.plain_weather_line(_rows, windy=windy, indoor=_indoor, stadium=V.get('stadium') or getattr(S,'stadium',None), reasons=WXWHY)
    res={}
    # ----- per offense computations
    for t in (a,h):
        d=T[t];o=d['opp'];qs=d['qs'];O=off.loc[t];D=de.loc[o]
        # 3.3
        cond=[]
        if O.hit>=0.18 or O.sack>=0.065: cond.append(f"OL allowed hit% {O.hit:.1%}/sack% {O.sack:.1%} (>=18%/6.5%)")
        if D.hit>=0.18 or D.sack>=0.065: cond.append(f"{o} D hit% {D.hit:.1%}/sack% {D.sack:.1%}")
        if qs['sack3']>=2: cond.append(f"{qs['name']} 3+ sacks in {qs['sack3']} of last 3 starts")
        if qs['epa_hit']<=-0.60 and qs['n_hit']>=8: cond.append(f"EPA on hit dropbacks {qs['epa_hit']:.2f} (n={qs['n_hit']})")
        d['p33']=True if len(cond)>=2 else ('decline' if qs['declining'] else False);d['cond']=cond  # FIX Oct 19: rulebook 4.2 'QB DECLINING -> apply 3.3 as triggered' (was only printed, never applied)
        if d['p33']=='decline': d['cond']=cond+['4.2 QB DECLINING (EPA/db fell >=0.15 over last 3 starts) -> 3.3 applied as triggered']
        # IQ audit
        ol=['LT','LG','C','RG','RT'];olst={p:(depth(o if False else t,p) or ['NOT FOUND']) for p in ol}
        ol_out=[(p,olst[p][0]) for p in ol if olst[p][0] in d['outs']]
        ol_q=[(r['name'],r.pos) for _,r in d['inj'].iterrows() if r.pos in ('T','G','C','OT','OL') and r.nfl=='Questionable']
        F={}
        f1=-1 if (ol_out or (O.hit>=0.18 and D.hit>=0.18)) else 0
        F['F1']=(f1,f"OL starters out (depth-chart starter on Out/Doubtful/IR list): {ol_out or 'none'}; Q: {ol_q or 'none'}; OL hit% {O.hit:.1%} vs {o} D hit% {D.hit:.1%} [{NV}; {INJT}; {DEPT}]. Named-mismatch check: per-player pressure data NOT FOUND")
        F['F2']=(0,"Play-caller identity/years and DC tenure NOT FOUND in pulled sources (not two-sourced); no prior-meeting test run -> scored 0")
        firsts=[]
        if backup(t) and QB[t][3]:
            prev=P[(P.posteam==t)&(P.passer_player_name==qs['name'])]
            wks=prev.groupby('week').size();wks=wks[wks>=10].index
            gm=sched[(sched.week.isin(wks))]
            gm=gm[(gm.away_team==t)|(gm.home_team==t)]
            if not d['home'] and not (gm.away_team==t).any(): firsts.append('first road start of 2026 [UNVERIFIED career check]')
            if ('SNF' in ko or 'MNF' in ko): firsts.append('first primetime start [UNVERIFIED]')
        drank=de.pass_epa.rank().loc[o]
        if backup(t) and drank<=5: firsts.append(f'faces top-5 pass D by EPA (rank {int(drank)}) [UNVERIFIED as a career first]')
        dhi_rank=de.hit.rank(ascending=False).loc[o]
        f3=0;why3=f"Blitz rate NOT FOUND (PFR/FTN unavailable); proxy: {o} D hit% rank {int(dhi_rank)}/32 [UNVERIFIED proxy]. QB 3.3={'YES' if d['p33'] else 'no'}, 4.2 declining={'YES' if qs['declining'] else 'no'}."
        if dhi_rank<=11 and (d['p33'] or qs['declining']): f3-=1;why3+=' Pressure-heavy D (top third hit%) AND QB trigger -> -1.'
        f3-=len(firsts)
        if firsts: why3+=f" 4.3 firsts: {firsts} (-1 each)."
        F['F3']=(f3,why3)
        rb1=d['pl']['rtot'].index[0] if len(d['pl']['rtot']) else None
        te=depth(t,'TE')[:1]
        rbo=[n for n in d['outs'] if n in set(esp[(esp.team==t)&(esp.pos.isin(['RB','TE']))].name) or n in set(nfl[(nfl.team==t)&nfl.pos.isin(['RB','TE'])].name)]
        rbo=[n for n in rbo if n in set(nfl[(nfl.team==t)&nfl.game_status.isin(['Out','Doubtful'])].name)]
        rec2=P[(P.posteam==t)&(P.week>=P[P.posteam==t].week.max()-1)]
        ab=lambda n: n.split()[0][0]+'.'+n.split()[1] if len(n.split())>1 else n
        used=set(rec2.rusher_player_name.dropna())|set(rec2.receiver_player_name.dropna())
        rbo=[n for n in rbo if ab(n) in used]
        F['F4']=(-1 if rbo else 0,f"RB/TE Out/Doubtful on Friday report who had a touch/target in team's last 2 games: {rbo or 'none'} [NFL.com+ESPN]. Pass-pro snap/route share NOT FOUND (participation data 404); any listed RB/TE out treated as pass-pro loss [UNVERIFIED role]")
        F['F5']=(0,'No ex-player/coach system link researched with sources -> 0 (NOT FOUND)')
        rest=S.away_rest if t==a else S.home_rest
        f6=-1 if (not d['home'] and rest<7 and O.give_l3_pg>=2) else 0
        F['F6']=(f6,f"rest {rest} days, road={not d['home']}, giveaways last 3 = {O.give_l3_pg:.2f}/g [{NV}; schedule nflverse games.csv]")
        score=sum(1 for v in F.values() if v[0]<0 and v[0]!=0 for _ in range(abs(v[0])))-sum(1 for v in F.values() if v[0]>0)
        d['F']=F;d['iq']=score;d['firsts']=firsts
    for t in (a,h):
        T[t]['ix']=inact_delta(t,T[t]['opp'],T,T[t]['qs']) if (a,h) in RESCRIPT else dict(pts=[],eff=1.0,dhit=None,notes=[])
    # ----- score model
    sc={}
    for t in (a,h):
        d=T[t];o=d['opp'];O=off.loc[t];D=de.loc[o]
        drives=(off.loc[t].drives_pg+off.loc[o].drives_pg)/2
        _nk=float(_R2F.get('ppd_shrink_games_k') or 0);_shk=(O.games/(O.games+_nk)) if _nk else 0.3  # IMPROVE ROUND 2 Oct 24 (backtest/IMPROVE_ROUND2_20261024.md): pts/drive shrink = games/(games+k), k=8 (was fixed 0.3)
        ppd=LG['ppd']+_shk*(O.ppd-LG['ppd'])  # BACKTEST R17: opponent pts/drive-allowed term dropped ('pts' adj: tune MAE worse); drives still average own+opp ('pace' kept)  # BACKTEST R6/R14: 0.6 -> 0.3 (more regression; walk-forward wk2-6)  # additive, 40% shrink to league (5-6 game samples, 1.1)
        base=drives*ppd
        adj=[]
        if backup(t):
            # backup / new QB: use QB-specific EPA vs team EPA
            qs=d['qs'];te=c[(c.posteam==t)&(c.qb_dropback==1)].epa.mean()
            dq=(qs['epa']-te) if qs['n_db']>=30 else -0.10
            pts=max(-3,min(3,dq*35*0.6))
            if t=='CHI': pts=pts
            adj.append(('4.4/QB-specific EPA adj (dropback EPA delta x ~35 db x0.6)',round(pts,1)))
        # QB form 4.2
        qs=d['qs']
        if qs['starts']>=3:
            form=(qs['epa_l2']-qs['epa'])*35*0.5;form=max(-1.5,min(1.5,form));adj.append(('4.2 QB form (L2 vs season, 50/50)',round(form,1)))
        # turnovers regressed
        tod=(de.loc[t].take_pg-O.give_pg)*0.5
        _tw=float(_R2F.get('to_diff_weight',1.0) if _R2F.get('to_diff_weight') is not None else 1.0)  # IMPROVE ROUND 2 Oct 24: TO term x0.9 (turnovers regress harder)
        adj.append((f"9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2){' x'+format(_tw,'g')+' (IMPROVE R2)' if _tw!=1.0 else ''}",round(_tw*max(-2,min(2,tod*1.5)),1)))
        rt_=S.away_rest if t==a else S.home_rest;ro_=S.home_rest if t==a else S.away_rest
        adj.append((f'F14.64 rest diff {rt_}-{ro_} days x0.25 (cap ±1.5; BACKTEST R17 kept)',round(max(-1.5,min(1.5,0.25*(rt_-ro_))),2)))
        if not neutral and d['home']: adj.append((f"home field (JUDGMENT, rulebook silent; +1.5 per backtest W6 review K1{'; division game -0.5 (REFINE R1, 8.6 division familiarity, schedule-sourced)' if S.div_game==1 else ''})",1.5-(0.5 if S.div_game==1 else 0)))
        if d['iq']>=2: adj.append((f'§10 IQ fade (score {d["iq"]}): margin shift 3 toward defense',-2.0))
        if T[o]['iq']>=2: adj.append((f'§10 opponent IQ fade -> +1 to this team',1.0))
        if T[o]['iq']<=-2: pass
        if d['iq']<=-2: adj.append(('§10 favors offense (score<=-2)',1.0))
        tf=travel_flags(t,o,h,ko,S.away_rest if t==a else S.home_rest,S.home_rest if t==a else S.away_rest,d['home'],VTZ)
        tfs=[x for x in tf if not x.startswith('opponent off bye')]  # R17: bye/rest effect now in F14.64 rest diff (no double count)
        if tfs: adj.append((f'8.2 travel flags {tfs}'+(' [circadian -1.5 research-sized, 2nd-half weighted in sim; UNTESTED in backtest]' if CIRC_TXT in tfs else ''),tvval(tfs)))
        d['tf']=tf
        if windy: adj.append(('8.1 wind (sustained>=15 or gusts~25+): team score -1',-1))
        sfp=(de.loc[t].start_fp - off.loc[t].start_fp)  # yardline_100: higher start for opp = worse for them
        sfp2=(off.loc[o].start_fp - off.loc[t].start_fp)
        if sfp2>=5: adj.append((f'§2.3 short-field edge {sfp2:.1f} yds',1.5))
        for nm_,v_ in d['ix']['pts']: adj.append((f'7.3/7.4 official inactives (MNF rescript): {nm_}',v_))
        tot=base+sum(x[1] for x in adj)
        sc[t]=dict(base=base,drives=drives,ppd=ppd,adj=adj,score=tot,shk=_shk)
    # ROUND 13 R13-01 (Oct 27 2026, applied by James's decision; backtest/WEEK7_MNF_SELF_ANALYSIS.md, improve_round13_20261027/r13_total.py):
    # game total = (1-w) x model total + w x walk-forward Elo total (elo_pick.elo_total; football results only, no betting lines);
    # each team's points scaled by its model share of the total (same as the backtest). Off switch: model_flags.json total_elo_blend.enabled=false.
    _R13EB=(json.load(open('model_flags.json')).get('total_elo_blend') or {}) if os.path.exists('model_flags.json') else {}
    if _R13EB.get('enabled') and float(_R13EB.get('weight') or 0)>0:
        import elo_pick as _R13EP
        _r13w=float(_R13EB['weight']);_r13et=_R13EP.elo_total(a,h,int(S.season),int(S.week));_r13t0=sc[a]['score']+sc[h]['score']
        if _r13et is not None and _r13t0>0:
            _r13tb=(1-_r13w)*_r13t0+_r13w*_r13et
            for t in (a,h):
                _r13s0=sc[t]['score'];_r13s1=_r13s0*_r13tb/_r13t0
                sc[t]['adj'].append((f"R13-01 Elo total blend: game total {1-_r13w:.2f}x model {_r13t0:.1f} + {_r13w:.2f}x Elo {_r13et:.1f} = {_r13tb:.1f}, split by model share",round(_r13s1-_r13s0,2)))
                sc[t]['score']=_r13s1;sc[t]['r13_01']=dict(model_total=_r13t0,elo_total=_r13et,blend_total=_r13tb,w=_r13w,pre=_r13s0)
    margin=sc[h]['score']-sc[a]['score'];total=sc[a]['score']+sc[h]['score']
    fav=h if margin>0 else a
    conf='low' if abs(margin)<7 else ('med' if abs(margin)<10 else 'high')
    script=f"{fav} LEAD / {a if fav==h else h} TRAIL"+(' (low confidence - present both scripts)' if abs(margin)<7 else '')
    # ----- write
    L(f"# {a} @ {h}, {date} 2026, {ko}, {venue}")
    L(f"Week {WEEK} of 2026 (folder {OUT}). Data pulled: {PULL} (pbp, 2026 wk{int(P[P.posteam.isin([a,h])].week.min())}-{int(P[P.posteam.isin([a,h])].week.max())} for these teams); injuries {INJT}; weather.gov {WXT}; depth chart {DEPT} [single source]. Status sources: {INJT}. "+(f"Official 90-minute inactives applied (inactives/official_inactives.csv; released {_REL[a]['released_at']} / {_REL[h]['released_at']} ET; game script re-derived, rulebook 7.3/7.4)." if (a,h) in RESCRIPT else "90-minute inactives NOT YET AVAILABLE - re-check required.")+"\n")
    L("## 1. Snapshot")
    L(f"Projected score: **{a} {sc[a]['score']:.1f} – {h} {sc[h]['score']:.1f}** (margin {fav} by {abs(margin):.1f}, total {total:.1f}). Script: {script}, confidence {conf}")
    drivers=[]
    for t in (a,h):
        if t in QB:  # INJURY-FIRST Oct 22: say the status instead of a cut-off note (the cut could drop a Questionable tag; full note is in the QB identity line)
            _qq=sorted(set(esp[(esp.team==t)&(esp.pos=='QB')&esp.status.astype(str).str.contains('Questionable')].name)|set(nfl[(nfl.team==t)&(nfl.pos=='QB')&(nfl.game_status.astype(str)=='Questionable')].name))
            if t in QB_AUTO: drivers.append(f"STARTER CHANGED ({t}): {QB_AUTO[t]['from_qb']} -> {QB_AUTO[t]['to_qb']}; {QB_AUTO[t]['why']}. This game was rebuilt with {QB_AUTO[t]['to_qb']} as the starter (4.4 backup/new-starter logic applies unless he is the season's regular starter).")
            drivers.append(f"QB: {QB[t][1]} starting for {t} per dated QB note"+(f" ({QB[t][2].split('.')[0]})" if QB[t][2].startswith('PENDING') else '')+(f"; Questionable: {', '.join(_qq)}" if _qq else ''))
    for t in (a,h):
        if T[t]['p33']: drivers.append(f"{'QB form: 4.2 decline' if T[t]['p33']=='decline' else 'Pass rush vs protection'}: 3.3 TRIGGERED vs {t} ({'; '.join(T[t]['cond'])})")
    for t in (a,h):
        if T[t]['iq']>=2: drivers.append(f"IQ audit FADE on {t} offense (score {T[t]['iq']})")
    if windy: drivers.append('Wind: gusts/sustained near or above 15-25 mph threshold')
    keyinj=[]
    for t in (a,h):
        for _,r in T[t]['inj'].iterrows():
            if r.nfl in ('Out','Doubtful') and r.pos in ('QB','T','OT','CB','RB','WR','TE','DE','S','C','G'): keyinj.append(f"{t} {r['name']} ({r.pos}, {r.nfl})")
    if keyinj: drivers.append('Key injuries: '+', '.join(keyinj[:6]))
    eg=off.loc[a].epa-off.loc[h].epa
    drivers.append(f"Efficiency gap: {a} off EPA/play {off.loc[a].epa:+.3f} vs {h} {off.loc[h].epa:+.3f}; {a} D allowed {de.loc[a].epa:+.3f}, {h} D {de.loc[h].epa:+.3f} [{NV}]")
    for t in (a,h):
        if T[t]['tf']: drivers.append(f"Rest/travel: {t} {T[t]['tf']}")
    L("Core drivers (top 3): "+' | '.join(f"({i+1}) {x}" for i,x in enumerate(drivers[:3])))
    if len(drivers)>3: L("Other drivers: "+' | '.join(drivers[3:]))
    L("\n## 2. Unit cards (both teams)")
    for t in (a,h):
        O=off.loc[t];D=de.loc[t];K=st.loc[t]
        L(f"### {t} offense [{NV}; garbage time = WP<5%/>95% in Q4 or <2%/>98% any time, kneels/spikes removed; success = EPA>0]")
        L(f"- Play-caller: NOT FOUND (HC per nflverse schedule: {S.away_coach if t==a else S.home_coach}); years calling NOT FOUND")
        _spp=__import__('input_metrics',fromlist=['sec_per_play']).sec_per_play(P,t)
        L(f"- PROE {P[(P.posteam==t)&P.pass_oe.notna()].pass_oe.mean():+.1f} pts (nflverse pass_oe, all run/pass plays) | neutral-script pass rate (WP 20-80%, downs 1-2, Q1-3) {pct(O.neutral_pass)} | early-down run rate {pct(O.early_run)} | plays/g {O.ppg_plays:.1f} | sec/play {f'{_spp:.1f} (snap-to-snap, 8-80s gaps) [nflverse pbp time_of_day]' if _spp else 'NOT FOUND (time_of_day sample too thin)'}")
        L(f"- EPA/play {O.epa:+.3f} (pass {O.pass_epa:+.3f}, rush {O.rush_epa:+.3f}) | success {pct(O.sr)} | explosive: runs 10+ {pct(O.run10)}, passes 20+ {pct(O.pass20)}")
        L(f"- RZ TD% {pct(O.rz_td)} on {int(O.rz_trips)} trips | 3rd-down conv {pct(O['3d'])} by distance {O['3d_split']} | points/drive {O.ppd:.2f} (TD=6.95 approx) | drives/g {O.drives_pg:.1f}")
        L(f"- Personnel groupings / motion / PA / screen / RPO rates: NOT FOUND (2026 participation + FTN files 404 at nflverse, pulled 19:57 ET)")
        L(f"- Run scheme tag (zone vs gap): NOT FOUND; run direction mix {O.run_dir} [{NV}]")
        _olst=[(depth(t,p) or ['NOT FOUND'])[0] for p in ('LT','LG','C','RG','RT')]
        try:
            _sn=pd.read_csv('snaps.csv',low_memory=False) if os.path.exists('snaps.csv') else None
            _cont=__import__('input_metrics',fromlist=['ol_continuity']).ol_continuity(_sn,t,_olst)
        except Exception:
            _cont=None
        L(f"- Protection: sack% {pct(O.sack)}, hit% (hits+sacks/dropbacks) {pct(O.hit)}; continuity {_cont or 'NOT FOUND'}")
        L(f"- Giveaways/g season {O.give_pg:.2f}, last 3 {O.give_l3_pg:.2f}; fumble recovery % (all fumbles involving team) {pct(O.fum_rec)} (n={int(O.fum_n)})")
        L(f"- Weak spot: JUDGMENT from data — " + ("protection (hit% >=18%)" if O.hit>=0.18 else ("run game (rush EPA below league)" if O.rush_epa<LG['rush_epa'] else ("passing efficiency below league" if O.pass_epa<LG['pass_epa'] else "no clear unit weakness in season rates"))))
        L(f"### {t} defense [{NV}]")
        L(f"- Front style / alignment: NOT FOUND | sack% {pct(D.sack)} | hit% {pct(D.hit)} | pressure rate & blitz rate: NOT FOUND (PFR/NGS not pulled) | home sack% {pct(D.sack_home)} road {pct(D.sack_road)}")
        cb=[depth(t,x)[:1] for x in ['LCB','RCB','NB']]
        L(f"- Coverage man/zone & base/nickel rates: NOT FOUND | listed CBs LCB {cb[0]} RCB {cb[1]} NB {cb[2]} [{DEPT}]; shadow assignments NOT FOUND")
        L(f"- Run D: YPC {D.ypc:.2f}, rush EPA {D.rush_epa:+.3f}, stuff rate (<=0 yds) {pct(D.stuff)}; YPC by direction {D.run_dir}; light-box rate NOT FOUND")
        L(f"- Pass D: EPA/db {D.pass_epa:+.3f}, YPA {D.ypa:.2f}, INT rate {pct(D.int_rate)} | explosives allowed: 10+ runs {pct(D.run10)}, 20+ passes {pct(D.pass20)} | RZ TD% allowed {pct(D.rz_td)} | takeaways/g {D.take_pg:.2f} (INT/g {D.int_pg:.2f})")
        fn = 'run-funnel (pass D better than run D vs league)' if (D.pass_epa-LG['pass_epa'])<(D.rush_epa-LG['rush_epa']) else 'pass-funnel (run D better than pass D vs league)'
        L(f"- Funnel check: {fn} [derived from above]")
        fgk=P[(P.posteam==t)&(P.field_goal_attempt==1)].copy();fgall=P[P.field_goal_attempt==1].copy()
        bands=[(0,39,'<40'),(40,49,'40-49'),(50,70,'50+')];kt=[]
        for lo,hi,lb in bands:
            k_=fgk[fgk.kick_distance.between(lo,hi)];l_=fgall[fgall.kick_distance.between(lo,hi)]
            lg_=(l_.field_goal_result=='made').mean();mk=(k_.field_goal_result=='made').sum();n_=len(k_)
            kt.append(f"{lb}: {mk}/{n_} raw -> {(mk+15*lg_)/(n_+15):.0%} shrunk (lg {lg_:.0%})")
        L(f"- F14.57 kicker FG% by distance, empirical-Bayes shrunk to 2026 league rate with 15-attempt prior: {'; '.join(kt)} [{NV}]; stadium adjustment NOT FOUND")
        xo=c[(c.posteam==t)]
        fd=xo[(xo.down==1)&(xo.ydstogo==10)];st_=np.where(xo.down==1,xo.yards_gained>=np.where(xo.ydstogo==10,4,xo.ydstogo/2),np.where(xo.down==2,xo.yards_gained>=xo.ydstogo/2,xo.first_down==1))
        L(f"- F14.19 success (Stoeber standard) {st_.mean():.1%} | F14.35 1st-&-10 efficiency (4+ yds) {(fd.yards_gained>=4).mean():.1%} (n={len(fd)}) | F14.38 RZ trips/g {off.loc[t].rz_trips/off.loc[t].games:.1f} (book baseline ~3, 80-85% scoring) [{NV}, non-garbage]")
        L(f"### {t} special teams [{NV}]")
        _stp=__import__('input_metrics',fromlist=['st_penalties']).st_penalties(P,t)
        L(f"- K: {K.kicker} | punt net (approx, TB=20) {f(K.punt_net,'{:.1f}')} | inside-20 rate {pct(K.punt_i20)} | KR avg {f(K.kr_avg,'{:.1f}')} / allowed {f(K.kr_allowed,'{:.1f}')} | PR avg {f(K.pr_avg,'{:.1f}')} / allowed {f(K.pr_allowed,'{:.1f}')} | return TDs {int(K.ret_td) if pd.notna(K.ret_td) else 0} | avg start (yds from opp EZ) for {off.loc[t].start_fp:.1f} vs against {de.loc[t].start_fp:.1f} | {_stp or 'ST penalties NOT FOUND'}")
    L("\n## 3. Trenches")
    for t in (a,h):
        d=T[t];o=d['opp'];O=off.loc[t];D=de.loc[o]
        ol=['LT','LG','C','RG','RT'];dl={'LT':'RDE','LG':'RDT','C':'NT','RG':'LDT','RT':'LDE'}
        grid=[]
        for p in ol:
            s=depth(t,p);st0=s[0] if s else 'NOT FOUND'
            stat='OUT' if st0 in d['outs'] else ('Q' if st0 in set(d['inj'][d['inj'].nfl=='Questionable'].name) else 'active')
            opp=depth(o,dl[p])[:1] or depth(o,{'NT':'LDT'}.get(dl[p],dl[p]))[:1]
            grid.append(f"{p} {st0} ({stat}; backup {s[1] if len(s)>1 else 'NOT FOUND'}) vs {opp[0] if opp else 'NOT FOUND'}")
        L(f"**{t} OL vs {o} DL** [{DEPT}; status {INJT}]: "+' | '.join(grid)+" (backup snaps NOT FOUND; edge style NOT FOUND)")
        L(f"- 3.3 pressure check {t} ({d['qs']['name']}): **{'TRIGGERED (via 4.2 QB DECLINING)' if d['p33']=='decline' else ('TRIGGERED' if d['p33'] else 'NO')}** — conditions met: {d['cond'] or 'none'}. QB EPA hit dropbacks {f(d['qs']['epa_hit'],'{:+.2f}')} (n={d['qs']['n_hit']}) vs clean {f(d['qs']['epa_clean'],'{:+.2f}')} [{NV}; hit-rate proxy, PFF/NGS pressure NOT FOUND -> [UNVERIFIED]]")
        db=(d['qs']['att_s'] if pd.notna(d['qs']['att_s']) else 30)*1.08
        _dh=d['ix']['dhit'] if d['ix']['dhit'] is not None else D.hit
        hr=(O.hit+_dh)/2;L(f"- Expected hits+sacks on {d['qs']['name']}: {hr:.1%} x ~{db:.0f} dropbacks = {hr*db:.1f}"+(f" ({o} D hit% {D.hit:.1%} -> {_dh:.1%} with its pass-rush starter out, 7.3)" if d['ix']['dhit'] is not None else ''))
        for _n in d['ix']['notes']: L(f"- Inactives rescript (official inactives): {_n}")
        qs=d['qs']
        mob = (qs['rush_ypg']>=25) or (qs['scr']>=off.index.size and False)
        L(f"- 3.5 mobility: scramble rate {pct(qs['scr'])}, rush yds/start {qs['rush_ypg']:.1f} -> {'MOBILE' if qs['rush_ypg']>=25 else 'pocket'}{'; vs strong rush -> rushing +1 notch, D sacks -1 notch' if (qs['rush_ypg']>=25 and d['p33']) else ''}")
        crowd=(h in HOME_LOUD or 'NF' in ko) and t==a and not neutral  # VENUE OVERRIDE Oct 20: no home-crowd edge at a neutral site
        L(f"- 3.6 crowd: {'applies' if crowd else 'n/a'} (venue {h if not neutral else str(V['stadium'])+', neutral site'}{', primetime' if 'NF' in ko else ''}); {t} road false starts/g {f(O.fs_road_pg,'{:.2f}')}, sack% road {pct(O.sack_road)} vs home {pct(O.sack_home)}" + (" -> F1=-1 or FS>=1.5 present: home D sacks +1 notch" if crowd and (d['F']['F1'][0]<0 or (pd.notna(O.fs_road_pg) and O.fs_road_pg>=1.5)) else ''))
        L(f"- 3.8 blitz: {o} blitz rate NOT FOUND; QB blitz splits NOT FOUND -> no adjustment")
        dd=de.loc[o];L(f"- 3.9 run scheme vs front: scheme tag NOT FOUND; {o} YPC allowed by direction {dd.run_dir}; {t} run mix {O.run_dir}; {o} stuff rate {pct(dd.stuff)} -> " + ("RB +1 notch (league-worse run D, rush EPA allowed above league)" if dd.rush_epa>LG['rush_epa']+0.05 else ("RB -1 notch (strong run D)" if dd.rush_epa<LG['rush_epa']-0.05 else "no change"))+" [NOT APPLIED to projections: backtest R17 removed the 3.9 notch - documented override]")
        L(f"- 3.7 check-down shift: {'APPLIES (RB/TE rec +1 notch, outside WR yds -1 notch)' if (d['p33'] or d['iq']>=2) else 'not triggered'}; air-yards by hit/clean NOT FOUND")
    L("\n## 4. QBs")
    for t in (a,h):
        d=T[t];qs=d['qs'];o=d['opp']
        L(f"**{t}: {qs['name']}** — QB identity: {_qbtxt(t,QBR)}; injury status: {qb_inj(t,qs['name'])}" + (f" | QB note: {QB[t][2]}" if t in QB else ''))  # INJURY-FIRST Oct 22: real check result (was fixed text 'schedule + depth QB1 agree')
        L(f"- Sample: {qs['n_db']} non-garbage dropbacks, {qs['starts']} games with 10+ att [{NV}]")
        L(f"- Form 4.2: EPA/db season {f(qs['epa'],'{:+.3f}')} / last-2 {f(qs['epa_l2'],'{:+.3f}')} / by week {qs['epa_games']} -> {'QB DECLINING (>=0.15 drop over last 3) -> 3.3 applied as triggered' if qs['declining'] else 'no decline flag'}")
        L(f"- CPOE {f(qs['cpoe'],'{:+.1f}')} | YPA season {qs['ypa_s']:.2f}, last-2 {qs['ypa_l2']:.2f} | att/g season {f(qs['att_s'],'{:.1f}')}, last-2 {f(qs['att_l2'],'{:.1f}')} | sack% {pct(qs['sack'])} | INT% {pct(qs['int'])}")
        L(f"- Clean vs pressured / vs blitz / vs man-zone / single-high vs two-high / TTT / deep accuracy / TWP: NOT FOUND (NGS/PFR/FTN not available for 2026 in pulled data)")
        L(f"- 4.3 young/new QB firsts: {d['firsts'] or 'none flagged'} | 4.4 backup named starter: {'YES -> run-heavier, shorter plan; RB/TE/first-read target lean' if backup(t) else ('no (returning starter per QB note)' if t in QB else 'no')}")
        att=np.nanmean([qs['att_s'],qs['att_l2']]) if qs['starts'] else 30
        if np.isnan(att): att=30
        lam_s=(qs['sack'] if qs['n_db']>=40 else LG['sack'])*att*1.08  # R17: defense sack-rate averaging dropped (backtest 'sack' adj hurt both splits)
        qi=qs['int'] if pd.notna(qs['int']) else LG['int']  # AUDIT FIX: n_db=0 gave NaN
        lam_i=((qi if qs['n_db']>=100 else (qi*qs['n_db']+LG['int']*100)/(qs['n_db']+100)) + de.loc[o].int_rate)/2*att
        # FIX Oct 19: count notches (rulebook §0: one notch = one count for sacks/INTs; §11.4 cap two notches). Previously printed as text only.
        nadj=[];sa=0;ia=0
        if d['p33']: sa+=1;ia+=(0 if _R3I.get('no_int_count_notch') else 1);nadj.append(f"3.3{' (via 4.2 decline)' if d['p33']=='decline' else ''}: {o} sacks +1, "+(f"{qs['name']} INT notch not applied (round-3 INT model, backtest/IMPROVE_ROUND3_20261025.md)" if _R3I.get('no_int_count_notch') else f"{qs['name']} INT +1"))
        if d['p33'] is True and qs['rush_ypg']>=25: sa-=1;nadj.append(f"3.5 mobile QB vs strong rush: {o} sacks -1")
        rush_spots=['LDE','RDE'] if any(dep[(dep.team==o)].pos_grp.astype(str).str.contains('4-3')) else ['LDE','RDE','SLB','WLB']
        edge_out=[x for x in [(depth(o,p) or [None])[0] for p in rush_spots] if x and x in T[o]['outs']]
        if edge_out: sa-=1;nadj.append(f"7.3 starting pass rusher out ({', '.join(edge_out)}; depth-chart starter [single source], status NFL.com+ESPN): {o} sacks -1")
        sa=max(-2,min(2,sa));ia=max(-2,min(2,ia))
        lam_s=max(0.05,lam_s+sa);lam_i=max(0.05,lam_i+ia)
        if _R3I.get('qb_season_blend'):  # IMPROVE ROUND 3 Oct 25: blend with the QB's 2026 INTs/game shrunk to league INTs/team-game (prior_games games)
            _w3=float(_R3I['qb_season_blend']);_k3=float(_R3I.get('prior_games') or 4);_lg3=P.groupby(['game_id','posteam']).interception.sum().mean();_g3=qs['gl']
            _q3=(_g3.ints.sum()+_lg3*_k3)/(len(_g3)+_k3);lam_i=(1-_w3)*lam_i+_w3*_q3;nadj.append(f"INT λ = {1-_w3:.1f}x rate model + {_w3:.1f}x season INTs/g shrunk to league ({int(_g3.ints.sum())} INT in {len(_g3)} g, lg {_lg3:.2f}/g, prior {_k3:.0f} g) = {_q3:.2f}/g")
        d['nadj']=nadj or ['none']
        d['lam_s']=lam_s;d['lam_i']=lam_i
        req=[]
        if qs['sack']>=0.065 and de.loc[o].sack>=0.065: req.append('2+ sacks REQUIRED CALL (3.4)')
        if qs['int']>=0.035: req.append('1+ INT REQUIRED CALL (3.4)')
        if d['iq']>=2 or d['p33']: req.append('2+ sacks & 1+ INT required (3.3/§10)')
        L(f"- 3.4 Poisson: {o} sacks λ={lam_s:.2f} -> P(2+)={1-poisson.cdf(1,lam_s):.0%}, P(3+)={1-poisson.cdf(2,lam_s):.0%}; {qs['name']} INT λ={lam_i:.2f} -> P(1+)={1-poisson.cdf(0,lam_i):.0%} (INT rate shrunk toward league when <100 db). Count notches applied: {'; '.join(d['nadj'])} (cap ±2). {req or ''}")
        hw=qw.index.isin([qs['name']])
        if windy:
            if qs['name'] in qw.index:
                r=qw.loc[qs['name']];L(f"- Career wind split (2021-25, outdoor, wind>=15 mph; 1.1 exception): calm EPA/db {r[('epa','False')]:+.3f} (n={r[('db','False')]:.0f}) vs windy {r[('epa','True')]:+.3f} (n={r[('db','True')]}) [nflverse pbp 2021-25, pulled 20:00 ET]")
            else: L("- Career wind split: no sample (NOT FOUND) -> passing lowered per 8.1")
    L("\n## 5. Skill matchups")
    for t in (a,h):
        d=T[t];o=d['opp'];pl=d['pl']
        L(f"**{t}** [{NV}; defenders from {DEPT}; coverage/shadow data NOT FOUND -> no CB-based notch]")
        cbs=[ (depth(o,x)[:1] or ['NOT FOUND'])[0] for x in ['LCB','RCB','NB']]
        coutd=[x for x in cbs if x in T[o]['outs']]
        for n in pl['ttot'].index[:4]:
            ne,tr=pl['gs'].get(n,(np.nan,np.nan))
            L(f"- {n}: target share {pl['share'][n]:.1%} ({pl['ttot'][n]} tgts), explosive share of yds {pct(pl['ex'].get(n))}, tgt share neutral {pct(ne)} / trailing 7+ {pct(tr)}; likely defenders {o} CBs {cbs} (assignment NOT FOUND)" + (f"; {o} CB(s) OUT: {coutd} -> +1 notch to primary outside WR (7.3)" if coutd else ''))
        i10=pl['i10'].head(3);i5=pl['i5'].head(2)
        L(f"- 5.2 Red zone: inside-10 opportunities (car+tgt, n={pl['n_i10']}): {', '.join(f'{k} {v/pl['n_i10']:.0%}' for k,v in i10.items())}; inside-5 carries (n={pl['n_i5']}): {', '.join(f'{k} {v}' for k,v in i5.items()) or 'none'}; {t} RZ TD% {pct(off.loc[t].rz_td)} vs {o} RZ TD% allowed {pct(de.loc[o].rz_td)}; short-yardage conv {pct(off.loc[t].sy_conv)} (n={int(off.loc[t].sy_n)}) vs {o} stop rate {pct(de.loc[o].sy_stop)}")
        ex20=lambda m:(m.yards_gained>=20).sum()/max(1,m.game_id.nunique())
        eo=ex20(P[(P.posteam==t)&P.play_type.isin(['pass','run'])]);ed=ex20(P[(P.defteam==o)&P.play_type.isin(['pass','run'])])
        eo2=ex20(P[(P.posteam==o)&P.play_type.isin(['pass','run'])]);ed2=ex20(P[(P.defteam==t)&P.play_type.isin(['pass','run'])])
        L(f"- F14.36 explosive (20+ yd) margin: {t} off {eo:.1f}/g vs {o} D allowed {ed:.1f}/g; {o} off {eo2:.1f}/g vs {t} D {ed2:.1f}/g -> projected {t} margin {(eo+ed)/2-(eo2+ed2)/2:+.1f} per game (book: +2 margin won 80-85%; context only, not added to score to avoid double count with pts/drive)")
        L(f"- 5.3 personnel: NOT FOUND | 5.4 explosives: {t} explosive rate {pct(off.loc[t].expl)} vs {o} allowed {pct(de.loc[o].expl)} (league {LG['expl']:.1%})")
    L("\n## 6. Coaching")
    for t in (a,h):
        O=off.loc[t];L(f"- {t}: F2 {T[t]['F']['F2'][1]}. Caller tendencies (team-level, all 2026 games; caller-specific split NOT FOUND): PROE {P[(P.posteam==t)&P.pass_oe.notna()].pass_oe.mean():+.1f}, early-down run {pct(O.early_run)}, 4th-down go rate (WP 10-90%) {pct(O.go4)}, plays/g {O.ppg_plays:.1f}. Short yardage conv {pct(O.sy_conv)} (n={int(O.sy_n)}); sneak/tush-push split NOT FOUND. Halftime 6.4: off EPA 1H {O.epa_1h:+.3f} / 2H {O.epa_2h:+.3f}; D allowed 1H {de.loc[t].epa_1h:+.3f} / 2H {de.loc[t].epa_2h:+.3f} [{NV}]")
    L("\n## 7. Injuries and cascades")
    L(f"Sources: {INJT}. 'agree' = both sources list the same game status.")
    for t in (a,h):
        i=T[t]['inj']
        if len(i)==0: L(f"- {t}: no Out/Doubtful/Questionable on NFL.com Friday report");continue
        for _,r in i.iterrows():
            pos=r.pos
            chain={'QB':'see §4 QB identity','RB':'RB1/committee shift; F4 pass-pro check; goal-line role reassigned','WR':'targets redistribute to next WR/TE (7.4)','TE':'F4 if blocking TE; 12-personnel usage drops','T':'OL downgrade -> F1; QB hits up','G':'OL downgrade -> F1 interior pressure','C':'OL downgrade -> F1; snap/protection calls','CB':'matched WR +1 notch (7.3)','S':'more explosives/seams allowed (7.3)','DE':'7.3: -1 notch to that D sacks only if he is the depth-chart starter (see 3.4 line)','DT':'interior rush/run-stop downgrade','LB':'run fits/TE-RB coverage downgrade','K':'kicking','P':'punting','LS':'snapping'}.get(pos,'minor')
            L(f"- {t} {r['name']} ({pos}) — {r.inj}; practice: {r.prac}; NFL.com: {'not on injury report (suspension)' if r.inj=='Suspension' else r.nfl}; ESPN: {r.espn}{' + nflverse wk6 RES' if r.inj=='Suspension' else ''} ({'agree' if r.agree else 'MISMATCH/one source -> [UNVERIFIED]'}); replacement: {([x for x in depth(t,{'T':'LT','OT':'LT','G':'LG','CB':'LCB','S':'SS','DE':'LDE','DT':'LDT','LB':'WLB'}.get(pos,pos)) if x!=r['name'] and x not in T[t]['outs']][:1] or ['NOT FOUND'])[0]} (depth-chart next man [UNVERIFIED]); chain: {chain if r.nfl in ('Out','Doubtful') else 'projected to play unless inactive; re-check 90-min list'}")
    L("\n## 8. Environment")
    L(f"- Weather: {wtxt}" + (f" -> **WEATHER FLAG (8.1)** ({'; '.join(WXWHY) or 'wind'}): passing/FG projections lowered unless career splits hold; total -2" if windy else ''))
    if windy:
        for t in (a,h):
            k=st.loc[t].kicker.split(';')[0] if isinstance(st.loc[t].kicker,str) else None
            if k in kw.index:
                r=kw.loc[k];L(f"  - {t} K {k} career FG% (2021-25, outdoor): calm {r[('pct','False')]:.0%} (n={r[('n','False')]:.0f}) vs wind>=15 {r[('pct','True')]} (n={r[('n','True')]}) [nflverse 2021-25]")
            else: L(f"  - {t} K career wind split: NOT FOUND")
    L(f"- Roof: {venue.split(',')[-1].strip()} (venue type from nflverse schedule + ESPN venue; retractable status for game day NOT FOUND where noted)"+(f" [VENUE OVERRIDE venue_overrides.json: nflverse schedule says roof {S.roof}, surface {S.surface}; {V['note']}]" if V['override'] else ''))
    rd=S.home_rest-S.away_rest
    L(f"- F14.64 rest differential: {h} {S.home_rest} days vs {a} {S.away_rest} days -> {h if rd>0 else a} {'+' if rd else ''}{abs(rd)} days" + (f"; RESTED OPPONENT tag ({h if rd>0 else a} off bye/extra rest)" if max(S.home_rest,S.away_rest)>=10 else "") + " [nflverse schedule]; applied in score as 0.25 pts/day, cap ±1.5 (8.2 bye flag removed from score, no double count)")
    for t in (a,h): L(f"- Travel 8.2 {t}: {T[t]['tf'] or 'no flags'} (rest {S.away_rest if t==a else S.home_rest} days; source nflverse schedule)"+(f"; applied: team {CIRC_PTS} pts (weighted to 2nd half in the quarter sim) + player efficiency x{CIRC_EFF} on YPA/YPC/yds per target (volume unchanged) [sources: Smith, Efron, Mah & Malhotra, SLEEP 2013;36(12):1999 (PMC3825451); Smith, Guilleminault & Efron, SLEEP 1997;20(5):362; Roy & Forest, J Sleep Res 2018;27(1):86] [UNTESTED: no 2026 backtest sample]" if CIRC_TXT in T[t]['tf'] else ''))
    L(f"- Crowd: {('loud venue list' if h in HOME_LOUD else 'not on loud list') if not neutral else 'home-crowd list n/a'}{'; primetime' if 'NF' in ko else ''}{'; neutral site ('+str(S.stadium)+')' if neutral else ''}")
    L(f"- Surface: {V['surface'] or 'NOT FOUND'} ({'venue override' if V['override'] and V['surface']!=_s0(S.surface) else 'nflverse'}) / {_grass(eid)} (ESPN); condition report NOT FOUND; turf/grass player splits NOT FOUND")
    _sum,_spull=_espn_summary(eid)
    import input_metrics as _im
    _crew=_im.espn_officials(_sum)
    _feat=None
    try:
        import referee_assignments as _RA
        _wkj=_WKJ or {}
        _feat=_RA.features_for_game(_wkj.get('season') or 2026, _wkj.get('week') or WEEK, a, h, espn=_sum, live=True, timeout=5, tries=1)
        if _feat and _feat.get('referee') and not _crew:
            _crew=_feat['referee']
    except Exception:
        _feat=None
    L(f"- {_im.format_officials_line(_crew,_spull,tendencies=_feat)}")
    L(f"- Situational 8.6: division game = {'YES (familiarity)' if S.div_game==1 else 'no'} [nflverse schedule]; let-down/look-ahead/revenge/hot-seat: NOT FOUND (not sourced)")
    L("\n## 9. Script and score")
    for t in (a,h):
        s=sc[t];L(f"- {t}: base = {s['drives']:.1f} drives x {s['ppd']:.2f} pts/drive (lg {LG['ppd']:.2f} + {s.get('shk',0.3):.2f}x(off {off.loc[t].ppd:.2f}-lg); opponent D term dropped per backtest R17) = {s['base']:.1f}; adjustments: " + ('; '.join(f'{k} {v:+.1f}' for k,v in s['adj']) or 'none') + f" -> **{s['score']:.1f}**")
    for t in (a,h):
        pts_=[];g_=sched[((sched.home_team==t)|(sched.away_team==t))&sched.home_score.notna()]
        for r_ in g_.itertuples(): pts_.append(r_.home_score if r_.home_team==t else r_.away_score)
        L(f"- F14.61 {t} points/g: median {np.median(pts_):.1f}, IQR {np.percentile(pts_,25):.1f}-{np.percentile(pts_,75):.1f} (mean {np.mean(pts_):.1f}, n={len(pts_)}) [nflverse schedule]; median reported because one blowout skews the mean")
    L(f"- Margin: {fav} by {abs(margin):.1f}; total {total:.1f}. Offensive EPA rank cap ±3 is embedded in the pts/drive base (not added separately to avoid double count).")
    O1,O2=off.loc[a],off.loc[h]
    L(f"- 9.3 two-minute: {a} off {O1['2min_ypg']:.1f} yds/g in last 2:00 of halves vs {h} D allowed {de.loc[h]['2min_ypg']:.1f}; {h} off {O2['2min_ypg']:.1f} vs {a} D {de.loc[a]['2min_ypg']:.1f} [{NV}] (points split NOT FOUND) -> no notch")
    dog=a if fav==h else h
    L(f"- If the script flips ({dog} leads): {dog} RB carries hold/rise (four-minute), {fav} QB attempts rise ~+6 and his yardage median moves toward ceiling, {fav} RB carries fall below floor. Blowout check: " + ("possible (margin >=10) - starters may sit late" if abs(margin)>=10 else "unlikely"))
    L("\n## 10. Football IQ audit")
    for t in (a,h):
        d=T[t];L(f"**{t} offense vs {d['opp']} defense**\n\n| # | Score | Evidence |\n|---|---|---|")
        for k,(v,w) in d['F'].items(): L(f"| {k} | {v:+d} | {w} |")
        trig='STRONG FADE (>=3)' if d['iq']>=3 else ('FADE (>=2)' if d['iq']>=2 else ('FAVORS OFFENSE (<=-2)' if d['iq']<=-2 else 'no trigger'))
        L(f"\nDefense advantage score: **{d['iq']}** -> {trig}. Projections changed: " + ("QB yds -10%, no pass-TD upside, team score -2/margin 3 toward D, check-down shift, 2+ sacks & 1+ INT required" if d['iq']>=2 else "none from IQ audit")+"\n")
    L("\n## 11. Player projections")
    L("Method a = current-season game-log percentiles (20/50/80) x matchup factor; method b = matchup mean ± 0.84 SD (game-to-game). 'Lower' = band with the lower median (reported). Samples = 2026 games only (n stated).\n")
    L("| Player | Stat | Floor | Median | Ceiling | Method a (20/50/80) | Method b (mean±) | Lower | Script tag | Modifiers [rules] |\n|---|---|---|---|---|---|---|---|---|---|")
    proj={}
    for t in (a,h):
        d=T[t];o=d['opp'];qs=d['qs'];pl=d['pl'];lead=(fav==t)
        gl=qs['gl']
        mf=de.loc[o].ypa/LG['ypa']
        mods=[f'matchup {o} YPA allowed x{mf:.2f}']
        mult=mf
        if d['iq']>=2: mult*=0.9;mods.append('§10 fade -10%')
        if d['p33']: mods.append('3.3 -> floor band reported as median')
        if windy and not (qs['name'] in qw.index and qw.loc[qs['name']][('epa','True')]>=qw.loc[qs['name']][('epa','False')]): mult*=0.92;mods.append('8.1 wind -8%')
        if backup(t): mods.append('4.4 backup/new starter (base uses own games only)')
        # blended per-game yards: att x ypa blend
        if len(gl):
            att=np.nanmean([qs['att_s'],qs['att_l2']]);ypa=np.nanmean([qs['ypa_s'],qs['ypa_l2']])
            if not lead: att*=1.05
            meanx=att*ypa/ (gl.yds.mean() if gl.yds.mean()>0 else 1)
            bd=band(gl.yds.values,mult,meanx)
            a_,b_,pk,low=bd
            fl,md,ce=pk
            if d['p33'] or d['iq']>=2: md=fl+0.5*(md-fl)
            proj[(t,'QB')]=(qs['name'],fl,md)
            L(f"| {qs['name']} ({t}) | pass yds | {fl:.0f} | {md:.0f} | {ce:.0f} ({'LEAD' if lead else 'TRAIL'}) | {a_[0]:.0f}/{a_[1]:.0f}/{a_[2]:.0f} | {b_[0]:.0f}/{b_[1]:.0f}/{b_[2]:.0f} | {low} | {'TRAIL (volume up)' if not lead else 'LEAD'} | {'; '.join(mods)} (n={len(gl)}) |")
            tdv=gl.td.mean()*off.loc[t].rz_td/ max(.01,LG['rz'])*de.loc[o].rz_td/max(.01,LG['rz'])
            if len(gl)<3: tdv=(tdv*len(gl)+1.4*3)/(len(gl)+3)
            if d['p33'] or d['iq']>=2: tdv=min(tdv,max(gl.td.median(),0.8))
            cm=mult/mf*(1.0 if lead else 1.05)  # completions: volume-driven; matchup YPA factor not applied, IQ/wind haircut kept
            if d['p33'] or d['iq']>=2: cm=max(cm,0.97)  # 3.7: completions hold under check-down shift
            bdc=band(gl.comp.values,cm)
            if bdc:
                ac,bc,pc,lc=bdc
                L(f"| {qs['name']} ({t}) | completions | {pc[0]:.1f} | {pc[1]:.1f} | {pc[2]:.1f} | {ac[0]:.1f}/{ac[1]:.1f}/{ac[2]:.1f} | {bc[0]:.1f}/{bc[1]:.1f}/{bc[2]:.1f} | {lc} | {'TRAIL (volume up)' if not lead else 'LEAD'} | completions hold under 3.7; trailing +5% (n={len(gl)}) |")
                proj[(t,'QBC')]=(qs['name'],pc[0],pc[1])
            L(f"| {qs['name']} ({t}) | pass TD | {poisson.ppf(.2,tdv):.0f} | {poisson.ppf(.5,tdv):.0f} | {poisson.ppf(.8,tdv):.0f} | — | Poisson λ={tdv:.2f} | b | {'LEAD' if lead else 'TRAIL'} | RZ TD% matchup; low confidence (TDs) |")
        rbn=pl['rtot'].index[0] if len(pl['rtot']) else None
        rbs=[n for n in pl['rtot'].index[:3] if not any(n.split('.')[-1]==x.split()[-1] and n[0]==x[0] for x in d['outs'] if len(x.split())>1)]  # AUDIT FIX: was substring match
        if rbs:
            n=rbs[0];v=pl['rus'][pl['rus'].rusher_player_name==n].yds.values
            m2=de.loc[o].ypc/LG['ypc'];mods=[f'{o} YPC allowed x{m2:.2f}']
            if de.loc[o].rush_epa>LG['rush_epa']+0.05: m2*=1.1;mods.append('3.9 +1 notch')
            elif de.loc[o].rush_epa<LG['rush_epa']-0.05: m2*=0.9;mods.append('3.9 -1 notch')
            if d['iq']>=2: m2*=0.92;mods.append('§10 lead-dependent cut')
            if lead: m2*=1.05;mods.append('LEAD script +5%')
            if rbn!=n: mods.append(f'RB1 {rbn} out/limited -> {n} elevated; sample from reduced role [UNVERIFIED volume]')
            bd=band(v,m2)
            if bd:
                a_,b_,pk,low=bd;fl,md,ce=pk;proj[(t,'RB')]=(n,fl,md)
                if rbn!=n: md*=1.25;fl*=1.25;ce*=1.25;mods.append('volume x1.25 for role bump (JUDGMENT)');proj[(t,'RB')]=(n,fl,md)
                tot,recy=ryr(t,n);m4=(m2+de.loc[o].ypa/LG['ypa'])/2*(1.1 if (d['p33'] or d['iq']>=2) else 1.0)
                b1=band(recy.values,m4*(1.25 if rbn!=n else 1.0));b2=band(tot.values,m4*(1.25 if rbn!=n else 1.0))
                extra=[]
                if b1: extra.append(('rec yds',b1))
                if b2:
                    # AUDIT FIX: rush+rec band used a different multiplier (avg run/pass factor, 3.7 +10% applied to rush yards too) and could land below the rush median or far above rush+rec; clamp each point into [rush, rush + rec]
                    rp=np.array([fl,md,ce]);cp=b1[2] if b1 else np.zeros(3);pk=np.clip(np.array(b2[2],float),rp,rp+cp)
                    b2=(b2[0],b2[1],pk,str(b2[3])+'; clamped to [rush, rush+rec]')
                    extra.append(('rush+rec yds',b2));proj[(t,'RBT')]=(n,b2[2][0],b2[2][1])
                L(f"| {n} ({t}) | rush yds | {fl:.0f} | {md:.0f} | {ce:.0f} | {a_[0]:.0f}/{a_[1]:.0f}/{a_[2]:.0f} | {b_[0]:.0f}/{b_[1]:.0f}/{b_[2]:.0f} | {low} | {'LEAD' if lead else 'TRAIL'} | {'; '.join(mods)} (n={len(v)}) |")
                for lab,(a3,b3,p3,l3) in extra:
                    L(f"| {n} ({t}) | {lab} | {p3[0]:.0f} | {p3[1]:.0f} | {p3[2]:.0f} | {a3[0]:.0f}/{a3[1]:.0f}/{a3[2]:.0f} | {b3[0]:.0f}/{b3[1]:.0f}/{b3[2]:.0f} | {l3} | {'LEAD' if lead else 'TRAIL'} | avg of run/pass matchup factors{'; 3.7 RB rec +1 notch' if (d['p33'] or d['iq']>=2) else ''}{'; role bump x1.25 (JUDGMENT)' if rbn!=n else ''} (n={len(tot)}) |")
        k=0
        for n in pl['ttot'].index:
            if any(len(x.split())>1 and n.split('.')[-1]==x.split()[-1] and n[0]==x[0] for x in d['outs']): continue  # AUDIT FIX: exact last name
            if k>=3: break
            k+=1
            r=pl['rec'][pl['rec'].receiver_player_name==n]
            m3=de.loc[o].ypa/LG['ypa'];mods=[f'{o} YPA x{m3:.2f}']
            if d['iq']>=2 or d['p33']: m3*=0.9;mods.append('3.7 check-down (WR -1 notch; RB/TE hold)')
            if windy: m3*=0.95;mods.append('8.1 wind')
            ex=pl['ex'].get(n,0)
            if ex and ex>=0.4 and de.loc[o].pass20<=de.pass20.quantile(1/3): m3*=0.88;mods.append('5.4 boom-bust -1 notch')
            bd=band(r.yds.values,m3)
            if bd:
                a_,b_,pk,low=bd;fl,md,ce=pk;proj.setdefault((t,'WR'),[]).append((n,fl,md))
                dup=((t,'RB') in proj and proj[(t,'RB')][0]==n)  # AUDIT FIX: featured RB was listed twice with conflicting rec yds / rush+rec lines
                if not dup: L(f"| {n} ({t}) | rec yds | {fl:.0f} | {md:.0f} | {ce:.0f} | {a_[0]:.0f}/{a_[1]:.0f}/{a_[2]:.0f} | {b_[0]:.0f}/{b_[1]:.0f}/{b_[2]:.0f} | {low} | {'NEUTRAL' } | {'; '.join(mods)} (n={len(r)} games w/ target) |")
                bd2=band(r.rec.values,1.0)
                a2,b2,pk2,low2=bd2
                tot,_=ryr(t,n);b4=band(tot.values,m3)
                if b4 and not dup:
                    a4,bb4,p4,l4=b4;L(f"| {n} ({t}) | rush+rec yds | {p4[0]:.0f} | {p4[1]:.0f} | {p4[2]:.0f} | {a4[0]:.0f}/{a4[1]:.0f}/{a4[2]:.0f} | {bb4[0]:.0f}/{bb4[1]:.0f}/{bb4[2]:.0f} | {l4} | NEUTRAL | same modifiers as rec yds (n={len(tot)}) |")
                L(f"| {n} ({t}) | receptions | {pk2[0]:.1f} | {pk2[1]:.1f} | {pk2[2]:.1f} | {a2[0]:.1f}/{a2[1]:.1f}/{a2[2]:.1f} | {b2[0]:.1f}/{b2[1]:.1f}/{b2[2]:.1f} | {low2} | NEUTRAL | volume only |")
        lam=T[o]['lam_s'] if 'lam_s' in T[o] else 2
        L(f"| {t} defense | sacks | {poisson.ppf(.2,d.get('lam_s',2) if False else T[o]['lam_s']):.0f} | {poisson.ppf(.5,T[o]['lam_s']):.0f} | {poisson.ppf(.8,T[o]['lam_s']):.0f} | — | Poisson λ={T[o]['lam_s']:.2f} | b | NEUTRAL | 3.4 |")
        L(f"| {T[o]['qs']['name']} ({o}) | INTs thrown | {poisson.ppf(.2,T[o]['lam_i']):.0f} | {poisson.ppf(.5,T[o]['lam_i']):.0f} | {poisson.ppf(.8,T[o]['lam_i']):.0f} | — | Poisson λ={T[o]['lam_i']:.2f} | b | NEUTRAL | 3.4 / 9.2 |")
    L("\n## 14. Source-review rules (F14.1-F14.82)")
    L("Applied (computable): F14.17 score-state filter on base pass rate (volume model: only |score diff|<=7, 2-min and 4-minute snaps excluded) | F14.22/F14.26 play-calling window: base pass rate = 60% last 4 games / 40% season; pressure stays full-season | F14.61 team plays/g = median of game logs; points median/IQR (§9) | F14.36 explosive margin (§5) | F14.57 kicker shrinkage (§2) | F14.64 rest differential (§8) | F14.19 Stoeber success, F14.35 1st-down efficiency, F14.38 RZ trips (§2) | F14.58 samples stated; splits with n<50 treated as low confidence.")
    L("NOT FOUND (needs charting/participation/film data not in pulled sources): F14.1-F14.4, F14.6, F14.7, F14.10-F14.13, F14.18 (personnel 404), F14.20, F14.21, F14.25, F14.37 (raw 3rd-down split in §2 only), F14.39-F14.44, F14.62 (EP distribution), F14.63, F14.65, F14.67-F14.82 operational/timing items.")
    L("JUDGMENT/context only (no number): F14.5, F14.8, F14.9, F14.14-F14.16, F14.23, F14.24, F14.27-F14.34, F14.45-F14.56, F14.59, F14.60, F14.66.")
    L("\n## 12. Gaps and caveats")
    _ref_gap="Referee crew NOT FOUND" if not _crew else None
    gaps=["Play-caller identities/years, DC tenure (F2) NOT FOUND","Blitz rate, man/zone, pressure rate, time-to-throw, separation, PFF/NGS grades NOT FOUND (2026 NGS/FTN/participation and PFR advstats still 404 on nflverse; re-checked 2026-11-23)","Personnel grouping matchups (5.3) NOT FOUND",*([_ref_gap] if _ref_gap else []),"Run scheme tag NOT FOUND","Turnover-worthy plays / dropped INTs NOT FOUND","Head-to-head (last 3 seasons, same personnel) not evaluated -> no H2H lean","Situational spots not sourced",f"Depth-chart OL/DL/CB assignments from ESPN depth (nflverse) dated {DEPT}: single source [UNVERIFIED]","Home field +1.5 = JUDGMENT (rulebook silent; backtest W6 review K1 Oct 20, was +2.0 per R14)","DOCUMENTED BACKTEST OVERRIDES (backtest/LOG.md): R2 median = method b, not the §11.2 lower-of-two; R13 QB YPA 75% season / 25% last 2 (rulebook 4.2 says 50/50; the 4.2 points-model form term stays 50/50); R14 home +2.0 -> +1.5 (W6 review K1); W6 K1 trailing-team pass-rate boost; R17 opponent terms removed (defensive ppd, defense YPA/YPC factors, 3.9 rush-EPA notch, defense sack-rate averaging -> sack λ = QB's own rate x attempts)"]
    if (a,h) not in RESCRIPT:
        gaps.append('Official 90-minute inactives not yet released for this game — latest injury news used, re-check before kickoff')
    for t in (a,h):
        if t in QB: gaps.insert(0,f"{t} QB: {QB[t][2]}")
        mm=T[t]['inj'][~T[t]['inj'].agree]
        if len(mm): gaps.append(f"{t} injury status mismatches NFL.com vs ESPN: "+', '.join(f"{r['name']} ({r.nfl}/{r.espn})" for _,r in mm.iterrows()))
    for g in gaps: L(f"- {g}")
    L("\n## 13. Post-game (fill after the game)\n- Actual vs projection per line: _pending_\n- Factor grades: _pending_\n- Misses with reasons: _pending_")
    open(f'{OUT}/{a}_at_{h}.md','w').write('\n'.join(lines))
    return dict(a=a,h=h,sc=sc,margin=margin,total=total,fav=fav,conf=conf,script=script,T=T,drivers=drivers[:3],proj=proj,windy=windy,weather_line=weather_line,ieff={t:T[t]['ix']['eff'] for t in (a,h)},inotes={t:T[t]['ix']['notes'] for t in (a,h)},circ={t:(CIRC_TXT in T[t]['tf']) for t in (a,h)})
R=[rep(*g) for g in GAMES]
import pickle;pickle.dump([{k:v for k,v in r.items() if k!='T'}|{'iq':{t:(r['T'][t]['iq'],[(k,v[0]) for k,v in r['T'][t]['F'].items() if v[0]!=0],r['T'][t]['p33'],r['T'][t]['qs']['name']) for t in (r['a'],r['h'])}} for r in R],open('R.pkl','wb'))
print('done')
