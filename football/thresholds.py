"""THRESHOLDS.md (user-facing): per game, median projections in the user's bullet style. Blank + plain reason when the script or data can't back a number.
Inputs: VP.pkl/VPB.pkl/VPN.pkl (volume model), US.pkl (team + TD + fantasy + longest from user_stats), R.pkl (game model), all.pkl (2026 pbp), gate.json (only gate-passed, Questionable blanked)."""
import pickle,os,re,json,numpy as np,pandas as pd
from gate_lib import load_gate
from order_lib import games as ko_games
OUT=os.environ.get('OUT','week7');rng=np.random.default_rng(7);S=20000
G,PASS,PNAME=load_gate()
R={(r['a'],r['h']):r for r in pickle.load(open('R.pkl','rb'))};VP=pickle.load(open('VP.pkl','rb'));N=pickle.load(open('VPN.pkl','rb'));US=pickle.load(open('US.pkl','rb'))
P=pd.read_pickle('all.pkl');dn=dict(pd.read_csv('players.csv',low_memory=False)[['gsis_id','display_name']].dropna().values)
TN={'ARI':'Arizona','ATL':'Atlanta','BAL':'Baltimore','BUF':'Buffalo','CAR':'Carolina','CHI':'Chicago','CLE':'Cleveland','DAL':'Dallas','GB':'Green Bay','HOU':'Houston','IND':'Indianapolis','JAX':'Jacksonville','KC':'Kansas City','LV':'Las Vegas','LAC':'LA Chargers','LA':'LA Rams','NE':'New England','NO':'New Orleans','NYG':'NY Giants','NYJ':'NY Jets','PHI':'Philadelphia','PIT':'Pittsburgh','SF':'San Francisco','TB':'Tampa Bay','TEN':'Tennessee','WAS':'Washington'}
TN.update({'CIN': 'Cincinnati', 'DEN': 'Denver', 'DET': 'Detroit', 'MIA': 'Miami', 'MIN': 'Minnesota', 'SEA': 'Seattle'})  # WEEK SETUP Oct 20: teams that were on bye/not playing in Week 6
# script tag per team from volume file
TAG={}
for l in open(f'{OUT}/VOLUME_ALL.md'):
    m=re.match(r'\*\*(\w+)\*\* \((LEAD|TRAIL|NEUTRAL)',l)
    if m: TAG[m.group(1)]=m.group(2)
# Questionable names per team (gate flags)
Q={t:{n for g,(n,f) in v['flags'].items() if any(str(x).startswith('QUESTIONABLE') for x in f)} for t,v in G['teams'].items()}
PD={t:{n:str(x).split('pending official inactives')[0] for g,(n,f) in v['flags'].items() for x in f if str(x).startswith('PENDING')} for t,v in G['teams'].items()}  # PROCESS Oct 20: DNP-all-week rule
SH={t:v.get('stale_hold',{}) for t,v in G['teams'].items()}  # R19-02 stale-Out position-group hold (gate.py)
# Dec 11 2026 (P0): the gate keys players by ESPN roster name ("Kyle Pitts Sr.") while lines use the stats name ("Kyle Pitts"), so a
# DNP-all-week player was still published and the Week 14 full publish failed GATE VERIFY (PRACTICE RULE). Match with suffixes stripped.
_NS=lambda s_:re.sub(r'\s+(?:Jr|Sr|II|III|IV|V)\.?$','',str(s_)).strip()
for _t in list(Q): Q[_t]|={_NS(n) for n in Q[_t]}
for _t in list(PD): PD[_t].update({_NS(n):v for n,v in list(PD[_t].items())})
for _t in list(SH): SH[_t]={**SH[_t],**{_NS(n):v for n,v in SH[_t].items()}}
QX={t:Q[t]|set(PD[t])|set(SH.get(t,{})) for t in Q}  # pending (Questionable or DNP-all-week) players get no pick  # FIX Oct 19: was `'QUESTIONABLE' in f` (exact list membership) -> broke when the Oct 18 AM gate changed the flag text; 'was QUESTIONABLE -> ACTIVE' is not pending
def full(t,nm):
    if '.' in nm and ' ' not in nm:
        ini,last=nm.split('.',1)
        c=[x for x in list(G['teams'][t]['passed'].values())+list(G['teams'][t]['arrivals_passed'].values()) if x.split()[0].startswith(ini) and re.sub(r' (Jr\.|Sr\.|II|III|IV)$','',x).split()[-1]==last]
        if len(c)==1: return c[0]
    return nm
# league drive share by quarter, quarter scoring
dq=P[P.drive.notna()&P.posteam.notna()&P.qtr.le(4)].groupby(['game_id','posteam','fixed_drive']).qtr.first().value_counts(normalize=True).sort_index().values
# def/ST TDs per team-game (return TDs incl. INT/fumble/punt/kick returns)
games=pd.concat([P[['game_id','home_team']].rename(columns={'home_team':'t'}),P[['game_id','away_team']].rename(columns={'away_team':'t'})]).drop_duplicates().groupby('t').size()
rt=P[(P.return_touchdown==1)|((P.play_type=='kickoff')&(P.touchdown==1))].drop_duplicates(['game_id','play_id'])
rtt=rt.groupby('td_team').size().reindex(games.index,fill_value=0)/games;LGr=rt.shape[0]/games.sum()
lam_dst=lambda t:0.5*rtt.get(t,LGr)+0.5*LGr
# explosive allowed (opponent) for longest-play adjustment
pa=P[P.pass_attempt==1];ra=P[(P.rush_attempt==1)&(P.qb_scramble!=1)]
ex_p=(pa.yards_gained>=20).groupby(pa.defteam).mean();ex_r=(ra.yards_gained>=10).groupby(ra.defteam).mean()
LGp,LGrr=(pa.yards_gained>=20).mean(),(ra.yards_gained>=10).mean()
def rush_blank(t,v):
    if 'rush att' not in v or 'pass att' in v: return False
    rl=(v['rush yds'][1]-v['rush yds'][0])/max(v['rush yds'][1],.01)
    return v['rush att'][1]<4 or (TAG.get(t)=='TRAIL' and rl>0.5) or rl>0.8
def r5(x): return int(5*round(x/5))
def lng_floor(lng,yds,n):
    """MNF RESCRIPT Oct 19: a longest play can never be shorter than his average gain. Floor = the larger of the model and published (rounded) yards per catch/carry, rounded UP to the next 5."""
    if not yds or not n or n<=0: return lng
    avg=max(yds/n, r5(yds)/max(1,round(n)))
    return max(lng,int(5*np.ceil(avg/5-1e-9)))
def sim(a,h,T):
    """Drive-level Monte Carlo calibrated to each team's projected points: drives ~ N(proj,1.2), quarter from 2026 drive mix, TD p solved so mean pts = projection (FG p from opponent-adjusted rate), XP 94%, def/ST TDs Poisson."""
    out={};r=R[(a,h)]
    for t in (a,h):
        dr=r['sc'][t]['drives'];pfg=T[t]['fg']/dr;ld=lam_dst(t)
        ptd=max(0.02,(T[t]['pts']-7*ld-3*T[t]['fg'])/dr/6.94)
        # 8.2 circadian (gen.py CIRC_PTS): the travel deficit is taken out of 2nd-half drives only (body clock ~11 PM-midnight home time), 1st half priced as if no travel; mean points unchanged
        cp_=-sum(v for k,v in r['sc'][t]['adj'] if k.startswith('8.2') and 'CIRCADIAN' in k and v<0) if r.get('circ',{}).get(t) else 0.0
        cp_=min(cp_,1.5) if cp_ else 0.0
        ptq=np.full(4,ptd)
        if cp_:
            p0=ptd+cp_/dr/6.94;s2=dq[2]+dq[3];p2=max(0.02,p0-cp_/(dr*s2*6.94));ptq=np.array([p0,p0,p2,p2])
        nd=np.clip(np.rint(rng.normal(dr,1.2,S)),5,16).astype(int)
        q=np.zeros((S,4))
        for k in range(16):
            live=nd>k;u=rng.random(S);xp=rng.random(S)<.94
            qq=rng.choice(4,S,p=dq);pq=ptq[qq]
            pts=np.where(u<pq,np.where(xp,7,6),np.where(u<pq+pfg,3,0))*live
            q[np.arange(S),qq]+=pts
        nd_=rng.poisson(ld,S)
        for _ in range(3):
            qq=rng.choice(4,S,p=[.25]*4);q[np.arange(S),qq]+=7*(nd_>_)
        out[t]=q
    return out
from pub_lib import week_label as _wl;_WL=_wl()
H=[f"# {_WL[0]} projections — {_WL[1]}, 2026 (games in kickoff order, ET; finished games dropped)",
f"Median projections (most likely outcome), rounded: yards to 5s, counts to whole numbers. Percentages appear only on yes/no and first/most items. A **blank** means the game script or the 2026 data can't back a number; the reason is given. Only players confirmed on current active rosters and not ruled out are listed; Questionable players are blanked until inactives (90 min before kickoff). Roster/injury check: {G['sources']['I']}.",
"Fantasy = PPR (1 per catch, 0.1 per rush/rec yard, 0.04 per pass yard, 4 per pass TD, 6 per rush/rec TD, −2 per INT). Longest = median of his 2026 per-game longest, adjusted for this opponent's explosive-play rate allowed.",""]
from pub_lib import LONG_PPR as _LP
if not _LP: H.pop(2)  # DROP Oct 23: no fantasy/longest note when those lines are not published
_PC=((json.load(open('model_flags.json')).get('publish_calibration') or {}).get('k') or {}) if os.path.exists('model_flags.json') else {}  # IMPROVE Oct 24 cand 3: disclose the calibrated published number
if _PC: H.insert(2,"PUBLISHED CALIBRATION (backtest Oct 24, kept): player "+", ".join(f"{k} x{float(v):.2f}" for k,v in _PC.items())+" — our projections ran high on these stats, so the published floor/median/ceiling is scaled down by a walk-forward 2026 fit (never raised). Uncalibrated medians are in VOLUME_ALL.md (Method b column and the calibration note on each row). In effect for game blocks built after Oct 24 2026 10 PM ET; a block still from an earlier build shows uncalibrated numbers.")
# IMPROVE ROUND 3 Oct 25 (James 2:47/2:50 PM ET; backtest/IMPROVE_ROUND3_20261025.md): conservative published numbers.
# Hit = actual >= published. Published stat number = round(k_cat x model number) with k_cat a walk-forward 2026 fit (largest k <= 1 whose prior-week
# hit rate reaches the category target); INT / pass TD / team FG = largest n with Poisson P(X >= n) >= poisson_tau. Model medians -> PUBLISHED_MEDIANS.md.
_CP=(json.load(open('model_flags.json')).get('publish_conservative') or {}) if os.path.exists('model_flags.json') else {}
# ---- ROUND 20 (Nov 26 2026, James OK t224u; backtest/r20/SUMMARY.md): per-player receiving-yards floor.
# floor = round5(published prediction x Q_q(player's own last <=16 active-game rec yds) / mean(same games)), q fit walk-forward through week 11 (q=.14, stable every week of 2026).
# Backtest (2023-26 held-out, vs the live k-formula refit weekly): hit +.006/+.029/+.011/+.014, floor/prediction +.108/+.059/+.096/+.086. Fewer than min_games logs -> the k-formula floor.
# Flag precedence: code default (source of truth, so the runner never depends on the bundle's stale model_flags.json) < model_flags.json < rules/flags_override.json (git-tracked, overlaid on the runner every run).
# OFF SWITCH: football/rules/flags_override.json -> {"rec_yds_player_floor": {"enabled": false}}  (merge to main; the next run uses the old floor).
_RYF={'enabled':True,'method':'A2_game_log_quantile','q':0.14,'min_games':3,'max_games':16}
for _ff in ('model_flags.json','rules/flags_override.json'):
    try:
        if os.path.exists(_ff): _RYF.update(json.load(open(_ff)).get('rec_yds_player_floor') or {})
    except Exception as _e: print('flags read failed',_ff,_e)
_RYF_ON=False  # MODEL RANGE: R20 hit-rate-fit q floor retired (model range covers rec yds)
_GLOG={}
if _RYF_ON:
    try: _GLOG=pickle.load(open('VPG.pkl','rb'))
    except Exception as _e: print('VPG.pkl read failed, rec yds floor falls back to the k formula:',_e);_RYF_ON=False
_RYF_N=[0,0]  # [player floors used, fell back to k formula]
# ---- ROUND 21 (Nov 30 2026, James t233u "wire all metrics"): metric layer. Every audit metric feeds the prediction through a weight fitted
# walk-forward out of sample (backtest/r21, GitHub Actions), and floors/ceilings come from each player's own band calibrated to 90% at-or-above.
# Reads metric_state.json (football-metrics data branch, refit Tue/Thu/Sun by football-metrics-r21.yml). Fail-soft: no state / stale state /
# unknown player -> the previous rules below run unchanged and the why-record says why. Football data only (no lines/odds/Kalshi).
# OFF SWITCH: football/rules/flags_override.json -> {"metric_layer": {"enabled": false}} (merge to main; the next run uses the old rules).
_MLF={'enabled':False}  # CTO PR #56: default OFF; only an explicit, readable enabled=true turns it on
for _ff in ('model_flags.json','rules/flags_override.json'):
    try:
        if os.path.exists(_ff): _MLF.update(json.load(open(_ff)).get('metric_layer') or {})
    except Exception as _e: print('flags read failed -> metric layer OFF',_ff,_e);_MLF['enabled']=False;break
_MLL=None;_MLCTX={}
_MLS={'pass att','completions','pass yds','pass TDs','INTs','rush att','rush yds','receptions','rec yds','rush+rec yds','team points'}
if _MLF.get('enabled'):
    try:
        import metric_layer as _MLm
        _wkj=json.load(open('week.json')) if os.path.exists('week.json') else {}  # missing -> Live() fails closed (layer off)
        _MLL=_MLm.Live(_MLm.load_state(),_wkj.get('season'),_wkj.get('week'))
        print('metric layer:', 'ON' if _MLL.ok else f'off ({_MLL.reason})')
    except Exception as _e: print('metric layer unavailable:',_e);_MLL=None
# ---- R23 learned model (Dec 16 2026, James "B WIRE IT NOW"): for its keep stats (rush att, rush yds, receptions, rec yds, rush+rec yds) the
# prediction is the R23 median (r23_state.json on the football-metrics data branch, refit by football-r23-refit.yml); it replaces the
# volume x metric-layer prediction for that line and the model range moves with it (same scale rule as the metric layer). Players or
# weeks without an R23 row keep the old path. Ratio to the old prediction is kept within R23_CLAMP as a guard against a bad join.
# Backtest: backtest/r23/R23_RESULTS.md. OFF SWITCH: football/rules/flags_override.json -> {"r23": {"enabled": false}}.
_R23F={'enabled':False}
try:
    if os.path.exists('rules/flags_override.json'): _R23F.update(json.load(open('rules/flags_override.json')).get('r23') or {})
except Exception as _e: print('r23 flags read failed -> R23 OFF',_e);_R23F['enabled']=False
_R23=None;_R23N=[0,0,0]  # [applied, no row, clamped/refused]
R23_CLAMP=(0.5,1.8)
if _R23F.get('enabled'):
    try:
        import r23_model as _R23m
        _wk3=json.load(open('week.json')) if os.path.exists('week.json') else {}
        _R23=_R23m.Live(_R23m.load_state(),_wk3.get('season'),_wk3.get('week'),_R23F.get('stats'))
        print('R23 learned model:','ON' if _R23.ok else f'off ({_R23.reason})')
    except Exception as _e: print('R23 unavailable:',_e);_R23=None
def _r23(team,name,cat,v0):
    """R23 median for this line, or None (old path)."""
    if _R23 is None or not _R23.ok or team is None or not v0: return None
    try: p=_R23.pred(team,name,cat)
    except Exception as _e: print('R23 lookup failed',team,name,cat,_e);return None
    if p is None: _R23N[1]+=1;return None
    if not (R23_CLAMP[0]<=p/float(v0)<=R23_CLAMP[1]): _R23N[2]+=1;print('R23 refused (ratio outside clamp)',team,name,cat,v0,round(p,1));return None
    _R23N[0]+=1;return p
# (team, volume name, stat) -> volume modifiers / core median after volume.py's 11.4 cap (shared +-25% cap).
# CTO 6120213011: VPC.pkl missing/unreadable or a name miss -> None -> metric_layer.bounds fixes volume-stat mult at 1.0.
_VPC=_MLm.load_vpc('VPC.pkl') if _MLL is not None else {}
def _vratio(team,name,cat):
    try: return _MLm.vol_ratio_lookup(_VPC,team,name,cat)
    except Exception as _e: print('VPC lookup failed -> mult 1.0',team,name,cat,_e);return None
def _ml_apply(team,name,cat,v,game,old_floor=None,rng=None):
    if _MLL is None or not _MLL.ok or cat not in _MLS or team is None: return None
    try:
        _res=_MLL.apply(team,name,cat,float(v),ctx=dict(_MLCTX,vol_ratio=_vratio(team,name,cat),old_floor=old_floor,range=rng),game=game)
        return None if (_res and _res.get('info_only')) else _res  # FIX G: info-only records stay in METRICS_APPLIED for the write-up; numbers use the old rules
    except Exception as _e: print('metric layer apply failed',team,name,cat,_e);return None
_VPS={}  # MODEL RANGE: (team, volume name, stat) -> volume band (p20, p50, p80); missing -> p20/p50 from VP.pkl
try:
    if os.path.exists('VPS.pkl'): _VPS=pickle.load(open('VPS.pkl','rb'))
except Exception as _e: print('VPS.pkl read failed -> model range uses the VP.pkl p20/p50 spread:',_e);_VPS={}
_RTN={v:k for k,v in TN.items()}
def _ryf_floor(team,name,v):
    """per-player rec-yds floor for a published prediction v (already rounded to 5), or None when the player has too few games"""
    if not _RYF_ON or team is None: return None
    lg=_GLOG.get((team,name))
    if lg is None:
        lg=next((l for (t_,n_),l in _GLOG.items() if t_==team and full(t_,n_)==name),None)
    if lg is None or len(lg)<int(_RYF['min_games']): _RYF_N[1]+=1; return None
    import triplet_lib as _T;f=_T.player_floor(lg,v,float(_RYF['q']),int(_RYF['min_games']),int(_RYF['max_games']))
    if f is None: _RYF_N[1]+=1;return None
    _RYF_N[0]+=1;return f
# MODEL RANGE (James t236u, Nov 30 2026: "No hit rates"): floors/ceilings are the model's own 10th/90th percentiles (football/model_range.py).
# The hit-rate-fit publish_conservative k / tau / poisson_tau / receptions_poisson_tau / sack_poisson_tau / count_floor_1 and the
# R20 rec-yds q are NOT read for publishing any more (kept in model_flags.json for the record only).
import model_range as _MR
_CK={};_CPT=0
_CLAB={'pass att':'pass att','completions':'completions','pass yds':'pass yds','rush att':'rush att','rush yds':'rush yds','reception':'receptions','receptions':'receptions','rec yds':'rec yds','rush+rec yds':'rush+rec yds','team points':'team points','team sack':'team sacks','team sacks':'team sacks','team total yards':'team total yards'}
_CYD={'pass yds','rush yds','rec yds','rush+rec yds','team total yards'}
_CRE=re.compile(r'^- (.+?) (\d+) (pass att|completions|pass yds|rush att|rush yds|receptions?|rec yds|rush\+rec yds|team points|team sacks?|team total yards)$')
MEDS=[]
import triplet_lib as _TL;TRIP={};_RAW={};_SKL={}  # TRIPLET Oct 26 2026: (game, floor line) -> (name, cat, floor, prediction, ceiling); display only, floor lines untouched
def _trip(game,ln,name,cat,fl,med,lam=None,raw=None,ce=None):
    if not _TL.ON: return
    if ce is None and lam is not None:
        _b=_MR.poisson_band(lam);ce=max(int(med),_b[1]) if _b else None
    if ce is None: return  # MODEL RANGE: no model range -> no triplet (never a hit-rate-fit ceiling)
    TRIP[(game,ln)]=(name,cat,int(fl),int(med),int(max(ce,med)))
R23_APPLIED=[]  # P0 Dec 18 2026 (Week 15 write-up math): one record per R23 line, written to OUT/R23_APPLIED.json for the write-ups
def _ml_superseded(team,name,cat,game):
    """Mark the factor-layer record(s) for this line as replaced by R23 (kept in METRICS_APPLIED for the record, never used as the
    line's number). Returns a short copy of the record (pred_in, mult, pred) or None."""
    if _MLL is None: return None
    for r_ in reversed(_MLL.why):
        if r_.get('team')==team and r_.get('stat')==cat and r_.get('game')==game and r_.get('name')==name and not r_.get('dist'):
            r_['superseded_by']='r23'
            return dict(pred_in=r_.get('pred_in'),mult=r_.get('mult_info') if r_.get('info_only') else r_.get('mult'),pred=r_.get('pred'),info_only=bool(r_.get('info_only')))
    return None
def _r23_record(game,team,name,cat,v0,r3,sc,pr,band,fl,ce,rg,fl0):
    """Everything the write-up needs to show the R23 step exactly: start number v0, learned-model median, ratio and clamp, rounding,
    and the model range inputs (scaled by the same ratio). Football numbers only."""
    rg_={k:(float(v) if isinstance(v,(int,float)) else v) for k,v in (rg or {}).items() if k in ('kind','p20','p50','p80','sd','n','lam')}
    return dict(game=game,team=team,name=name,stat=cat,v0=int(v0),r23=round(float(r3),4),ratio=round(float(sc),6),clamp=list(R23_CLAMP),
                pred=int(pr),band=[int(band[0]),int(band[1])],floor=int(fl),ceiling=int(ce),range=rg_,factor_layer=fl0,
                model=getattr(_R23,'built',None))
LINE_MATH=[]  # P0 Dec 18 2026: one record per published floor/prediction/ceiling line with every number behind it (OUT/LINE_MATH.json)
def _lm_add(game,team,name,cat,line,mode,v0,pred,fl,ce,det,**kw):
    """Write-up math record (display/write-up only, never read back into a number): start value, the step that set the prediction
    (model median / factor layer / learned model / Poisson median), and the model-range arithmetic behind floor and ceiling."""
    try:
        LINE_MATH.append(dict(game=game,team=team,name=name,stat=cat,line=line,mode=mode,v0=v0,pred=int(pred),floor=int(fl),ceiling=int(ce),detail=det,**kw))
    except Exception as _e: print('LINE_MATH record skipped',name,cat,_e)
def _lm_pois(game,team,name,cat,line,lam,med,fl,ce,mlx=None):
    """Poisson count line (pass TDs, INTs, team FGs): rate, median, floor rule, ceiling; with the factor layer when it set the numbers."""
    if mlx: _lm_add(game,team,name,cat,line,'ml',round(float(lam),4),int(mlx['pred']),int(mlx['floor']),int(mlx['ceiling']),
                    _MR.band_detail(cat,float(lam)*float(mlx.get('mult_raw',mlx['mult'])),dict(kind='poisson',lam=float(lam)),scale=float(mlx.get('mult_raw',mlx['mult']))),
                    lam=round(float(lam),4),mult=float(mlx['mult']),old_floor=int(fl))
    else: _lm_add(game,team,name,cat,line,'poisson',round(float(lam),4),int(med),int(fl),int(ce),_MR.band_detail(cat,float(med),dict(kind='poisson',lam=float(lam))),lam=round(float(lam),4))
def _cons_lines(L,i0,game,team=None,rng=None):
    """MODEL RANGE (James t236u, Nov 30 2026): every numeric stat line -> floor = the model's 10th percentile, ceiling = its 90th
    (football/model_range.py), around the prediction (model median, or the metric-layer prediction). No hit-rate target, no k factor.
    rng: {(full name or team name, cat): model range record}. No record -> blank with the reason (fail closed)."""
    for i in range(i0,len(L)):
        m=_CRE.match(L[i])
        if not m: continue
        c=_CLAB[m.group(3)];_v0=int(m.group(2));nm_=m.group(1)
        _mlx=_ml_apply(team,(team if c=='team points' else nm_),c,_v0,game,rng=(rng or {}).get((nm_,c))) if (c in _MLS and (c!='team points' or _RTN.get(nm_)==team)) else None  # R21 metric layer (prediction only)
        _sc=float(_mlx.get('mult_raw',_mlx['mult'])) if _mlx else 1.0  # Dec 18 2026: the layer's exact multiplier, so floor/ceiling match the layer's own
        _pr=int(_mlx['pred']) if _mlx else _v0
        _r3=_r23(team,nm_,c,_v0) if c!='team points' else None  # R23 learned model replaces the prediction for its keep stats
        _fl0=_ml_superseded(team,nm_,c,game) if _r3 is not None else None  # P0 Dec 18 2026: factor-layer record this R23 number replaced
        if _r3 is not None: _sc=_r3/float(_v0);_pr=int(round(_r3));_mlx=None
        _b=_MR.band(c,_v0*_sc,(rng or {}).get((nm_,c)),scale=_sc)
        if _b is None:
            TRIP.pop((game,L[i]),None);L[i]=f"- {nm_} {c}: blank, no model range for this line (the model has no spread to set a floor from)";continue
        nv,ce=_b;nv=min(nv,_pr);ce=max(ce,_pr)
        if _r3 is not None: R23_APPLIED.append(_r23_record(game,team,nm_,c,_v0,_r3,_sc,_pr,_b,nv,ce,(rng or {}).get((nm_,c)),_fl0))
        lab=m.group(3)
        if c=='receptions': lab='reception' if nv==1 else 'receptions'
        if c=='team sacks': lab='team sack' if nv==1 else 'team sacks'
        TRIP.pop((game,L[i]),None);L[i]=f"- {nm_} {nv} {lab}"
        _lm_add(game,team,nm_,c,L[i],'r23' if _r3 is not None else ('ml' if _mlx else 'model'),_v0,_pr,nv,ce,_MR.band_detail(c,_v0*_sc,(rng or {}).get((nm_,c)),scale=_sc),scale=round(_sc,6))
        MEDS.append((game,L[i],f"{_v0} {m.group(3)}"+(f" (metric layer prediction {_pr})" if _mlx else (f" (R23 learned-model prediction {_pr})" if _r3 is not None else "")),c,'ML' if _mlx else ('R23' if _r3 is not None else 'MR')))
        if _TL.ON: TRIP[(game,L[i])]=(nm_,c,nv,_pr,ce)
def _pq(lam,med):
    """MODEL RANGE: the model's own 10th-percentile Poisson count (largest n with P(X>=n) >= 0.90), never above the median."""
    _b=_MR.poisson_band(lam)
    return min(int(med),_b[0]) if _b else 0
import elo_pick as _EP  # ROUND 8 (Oct 26 2026)
H[:]=[x.replace('Median projections (most likely outcome), rounded:','Projections, rounded (each stat line is floor / prediction / ceiling from the model\'s own range, see below; picks are model picks):',1) for x in H]
H.insert(2,"MODEL RANGE (Nov 30 2026): "+_MR.NOTE+" Floors are not tuned to any hit rate, and no line is blanked or dropped because of past hit rates. Model medians for every line are in PUBLISHED_MEDIANS.md."+(f" ROUND 8 (Oct 26 2026): the projected winner and winning margin blend {1-_EP.W:.0%} model margin with {_EP.W:.0%} walk-forward team-rating (Elo) margin; the projected score, player stats and game script still use the model margin, so the winner can occasionally differ from the projected-score leader." if _EP.ON else ""))
# ---- ROUND 13 display labels (Oct 27 2026, model_flags display_r13; display only, numbers unchanged)
_ELP={};_QAF=set();_TDP={};_TDMP={}  # game -> Elo win prob of the published winner; (game, full name) Questionable-then-active; (team, gsis) -> TD model p
QA={t:{n for g,(n,f) in v['flags'].items() if any('was QUESTIONABLE' in str(x) for x in f)} for t,v in G['teams'].items()}
if _TL.TDM and os.path.exists('td_model_probs.csv'):
    _tdf=pd.read_csv('td_model_probs.csv');_wk13=json.load(open('week.json')) if os.path.exists('week.json') else {}
    if _wk13: _tdf=_tdf[_tdf.game_id.str.startswith(f"{_wk13['season']}_{int(_wk13['week']):02d}_")]  # this week's games only
    _TDP={(r_.posteam,r_.pid):float(r_.p) for r_ in _tdf.itertuples()}
_N2G={t:{n:g for g,n in list(v['passed'].items())+list(v['arrivals_passed'].items())} for t,v in G['teams'].items()}
PUB=None  # structured copy of every published line (single source for USER_STATS sync, SLATE_SUMMARY, INDEX, routine messages)
ORD=ko_games(VP.keys());OM={(g['a'],g['h']):g for g in ORD};BLK={};PUBK={}
for (a,h) in VP.keys():  # compute in model order (keeps the seeded Monte Carlo stream identical regardless of kickoff order/Final games); emit in kickoff order below
    G_=OM.get((a,h),dict(header=f'## FINAL {a} @ {h}'));rows=VP[(a,h)];PUB=PUBK.setdefault((a,h),[])
    r=R[(a,h)];T=US['T'];L=[G_['header'],""];gs=len(L)
    _MLCTX.clear();_MLCTX.update(windy=bool(r.get('windy')),precip=bool(re.search(r'\b(rain|snow|showers?|drizzle|sleet|thunderstorms?|flurries)\b',str(r.get('weather_line') or ''),re.I)),indoor=bool(re.search(r'dome|indoor|closed',str(r.get('weather_line') or ''),re.I)),live=True)
    try:
        import referee_assignments as _RA
        _wk=json.load(open('week.json')) if os.path.exists('week.json') else {}
        if _wk.get('season') is not None and _wk.get('week') is not None:
            _MLCTX.update(_RA.live_ctx(_wk['season'],_wk['week'],a,h,live=True,timeout=5,tries=1))
    except Exception:
        pass
    # Weather is display-only: never appended to L, so it cannot enter graded game-item lines or game_props.
    _wxline=r.get('weather_line')
    if _wxline and not str(_wxline).startswith('- '):
        _wxline=f'- {_wxline}'
    pl={}
    for t,nm,st,fl,md in rows: pl.setdefault((t,nm),{})[st]=(fl,md)
    q=sim(a,h,T);A,Hh=q[a],q[h];fa,fh=A.sum(1),Hh.sum(1)
    fav,m,_pm,_em=_EP.pub(r);dog=h if fav==a else a
    if _TL.WST:
        _em13=_em if _em is not None else _EP.elo_margin(a,h,*((lambda w_:(w_.get('season'),w_.get('week')))(json.load(open('week.json'))) if os.path.exists('week.json') else (None,None)))
        if _em13 is not None: _ELP[G_['header'][3:]]=1/(1+np.exp(-(_em13 if fav==h else -_em13)/7))  # Elo win prob (round 10 scale 7) of the published winner  # ROUND 8: published winner/margin = 0.85 model + 0.15 Elo (elo_pick.py); sim/players keep r['margin']
    def lead(x,y,lab,mm):
        return f"- {lab}: {TN[fav]} by {mm:.1f}" if mm>=0.5 else f"- {lab}: even (projected margin {mm:.1f})"
    s=1 if fav==a else -1
    h1=s*(A[:,:2].sum(1)-Hh[:,:2].sum(1)).mean();q1=s*(A[:,0]-Hh[:,0]).mean()
    # IMPROVE ROUND 3 Oct 25 display fix: a negative 1st-half/1st-quarter value now goes through the same 'even if |margin| < 0.5' check (was printed as e.g. 'NO by 0.0')
    def _lead0(lab,v): return f"- {lab}: {TN[fav] if v>=0 else TN[dog]} by {abs(v):.1f}" if abs(v)>=0.05 else f"- {lab}: even (projected margin {abs(v):.1f})"
    L+=[f"- Winning margin: {TN[fav]} by {m:.1f}",_lead0('1st-half leader',h1),_lead0('1st-quarter leader',q1),
        f"- Total points: {r['total']:.0f}"]
    # AUDIT2 Oct 19: 2nd-half and Q2-Q4 margins from the same simulation (1st half + 2nd half = full-game sim margin)
    def _lead(lab,v): return f"- {lab}: {TN[fav] if v>=0 else TN[dog]} by {abs(v):.1f}" if abs(v)>=0.05 else f"- {lab}: even (projected margin {abs(v):.1f})"
    h2=s*(A[:,2:].sum(1)-Hh[:,2:].sum(1)).mean()
    L.insert(L.index([x for x in L if x.startswith('- 1st-half leader')][0])+1,_lead('2nd-half leader',h2))
    for _qi,_ql in ((1,'2nd'),(2,'3rd'),(3,'4th')): L.insert(-1,_lead(f'{_ql}-quarter leader',s*(A[:,_qi]-Hh[:,_qi]).mean()))
    ht=np.where(A[:,:2].sum(1)>Hh[:,:2].sum(1),a,np.where(A[:,:2].sum(1)<Hh[:,:2].sum(1),h,'Tie'));ft=np.where(fa>fh,a,np.where(fa<fh,h,np.where(rng.random(S)<0.5,a,h)))
    cb=pd.Series([f"{x}/{y}" for x,y in zip(ht,ft)]).value_counts();top=cb.index[0].split('/')
    L.append(f"- Half-time/full-time leader: {TN.get(top[0],top[0])} / {TN[top[1]]}")
    L.append(f"- Both teams score points: yes ({_TL.pct_text(((fa>0)&(fh>0)).mean())})")  # QA Nov 26 2026: never print 100%/0% (R-15)
    beq=((A>0).all(1)&(Hh>0).all(1)).mean();L.append(f"- Both teams score in every quarter: {'yes' if beq>=.5 else 'no'} ({_TL.pct_text(beq)} yes)")
    ot=(fa==fh).mean();L.append(f"- Overtime: no ({_TL.pct_text(ot)} yes)")
    dst=1-np.exp(-(lam_dst(a)+lam_dst(h)));L.append(f"- Defensive or special-teams TD: no ({_TL.pct_text(dst)} yes)")
    pA=T[a]['tdr']/(T[a]['tdr']+T[h]['tdr']);ft_=a if pA>=.5 else h;L.append(f"- First team to score a TD: {TN[ft_]} ({_TL.pct_num(max(pA,1-pA))})")
    # first TD scorer: P(team first) x player share of team offensive TDs
    fts=[]
    for t,pt in ((a,pA),(h,1-pA)):
        e={nm:v for (tt,nm),v in US['etd'].items() if tt==t and nm not in QX[t] and full(t,nm) not in QX[t] and max([N.get((t,nm,s_),0) for s_ in ('rush att','receptions','pass att')])>=3}
        tot=T[t]['tds'];[fts.append((pt*v/tot,t,nm)) for nm,v in e.items()]
    if fts: p_,t_,n_=max(fts);L.append(f"- First TD scorer: {full(t_,n_)} ({_TL.pct_num(p_)})")
    else: L.append("- First TD scorer: blank, no confirmed candidate yet (players pending official inactives)")  # R19-02
    for st,lab in (('rush yds','Most rushing yards'),('rec yds','Most receiving yards')):
        c=[(t,nm,v[st]) for (t,nm),v in pl.items() if st in v and nm not in QX[t] and full(t,nm) not in QX[t] and N.get((t,nm,st),0)>=3]
        if not c: L.append(f"- {lab}: blank, no confirmed candidate yet (players pending official inactives)"); continue  # R19-02: a stale-Out hold can empty the pool
        X=np.column_stack([np.maximum(0,rng.normal(md,max(1,(md-fl)/0.84),S)) for t,nm,(fl,md) in c]);w=np.bincount(X.argmax(1),minlength=len(c))/S;i=w.argmax()
        tv=pl[(c[i][0],c[i][1])]
        if st=='rush yds' and rush_blank(c[i][0],tv): L.append(f"- {lab}: blank, the likeliest leader ({full(c[i][0],c[i][1])}, {w[i]:.0%}) has a script-dependent, volatile workload")
        elif w[i]<0.3: L.append(f"- {lab}: blank, no clear leader (top: {full(c[i][0],c[i][1])} at {w[i]:.0%})")
        else: L.append(f"- {lab}: {full(c[i][0],c[i][1])} ({_TL.pct_num(w[i])})")
    for t,o in ((a,h),(h,a)):
        k=T[t];sk=k['ks'].get('sacks');pt=k['ks'].get('pass TD');it=k['ks'].get('INTs thrown')
        if sk: _SKL[(G_['header'][3:],TN[t])]=sk[2]  # LOWER PROBABILITY flag: team-sacks λ (display tag only)
        _i0c=len(L);_fgm=int(__import__('scipy.stats',fromlist=['poisson']).poisson.median(k['fg']));_fgp=_pq(k['fg'],_fgm)
        if _fgp!=_fgm: MEDS.append((G_['header'][3:],f"- {TN[t]} {_fgp} team FG{'s' if _fgp!=1 else ''}",f"{_fgm} team FGs (Poisson median, λ {k['fg']:.2f})",'team FGs',None))
        _trip(G_['header'][3:],f"- {TN[t]} {_fgp} team FG"+('s' if _fgp!=1 else ''),TN[t],'team FGs',_fgp,_fgm,lam=k['fg'])
        _b_=_MR.poisson_band(k['fg']);_lm_pois(G_['header'][3:],t,TN[t],'team FGs',f"- {TN[t]} {_fgp} team FG"+('s' if _fgp!=1 else ''),k['fg'],_fgm,_fgp,max(_fgm,_b_[1]) if _b_ else _fgm)
        L+=["",f"**{TN[t]}**",f"- {TN[t]} {k['pts']:.0f} team points",f"- {TN[t]} {_fgp} team FG"+('s' if _fgp!=1 else ''),
            (f"- {TN[t]} {sk[1]} team sack{'s' if sk[1]!=1 else ''}" if sk else f"- {TN[t]} team sacks: blank, no 2026 sack-rate data for this matchup"),f"- {TN[t]} {r5(k['yds'][1])} team total yards"]
        mine=[(nm,v) for (tt,nm),v in pl.items() if tt==t]
        mine.sort(key=lambda x:(-('pass att' in x[1]),-x[1].get('rush att',(0,0))[1]*('receptions' not in x[1] or x[1].get('rush att',(0,0))[1]>3),-x[1].get('rec yds',(0,0))[1]))
        tds=[];MK=[]
        for nm,v in mine:
            fn=full(t,nm);MK.append((len(L),t,nm,fn))
            if fn in QA[t] or nm in QA[t]: _QAF.add((G_['header'][3:],fn))
            _p13=_TDP.get((t,_N2G[t].get(fn)));(_TDMP.__setitem__((G_['header'][3:],t,fn),_p13) if _p13 is not None else None);n=max([N.get((t,nm,s_),0) for s_ in v]+[0]);isqb='pass att' in v;rb='rush att' in v and not isqb
            if fn in Q[t] or nm in Q[t]: L.append(f"- {fn}: blank, Questionable — wait for inactives"); continue
            if fn in PD[t] or nm in PD[t] or _NS(fn) in PD[t]: L.append(f"- {fn}: blank, did not practice all week with no game designation, pending official inactives"); continue  # PROCESS Oct 20
            if fn in SH.get(t,{}) or nm in SH.get(t,{}): L.append(f"- {fn}: blank, unconfirmed role: {SH[t].get(fn) or SH[t].get(nm)}; held until official inactives"); continue  # R19-02
            if n==0: L.append(f"- {fn}: blank, no games with {t} yet, so no usage to project from"); continue
            if n<3: L.append(f"- {fn}: blank, only {n} game{'s' if n>1 else ''} in his current {t} role, no reliable sample"); continue
            core=0;rc0=v.get('receptions',(0,0))[1];ca0=v.get('rush att',(0,0))[1]
            if not isqb and rc0<1.5 and ca0<4:
                if 'receptions' in v and 'rec yds' in v: _r=round(rc0);L+=[f"- {fn} {_r} reception{'s' if _r!=1 else ''}",f"- {fn} {r5(v['rec yds'][1]) if _r else 0} rec yds"];_RAW[L[-1]]=v['rec yds'][1]; continue  # BACKTEST W6 review: minor-role (<1.5 catches) rec lines published - lower error than published lines on tune, old holdout AND week 6
                L.append(f"- {fn}: blank, minor role (few touches projected), too thin to call"); continue
            rbl=False;cbl=False
            bl=0;g=lambda s_:v[s_][1] if s_ in v else None
            rel=lambda s_:(v[s_][1]-v[s_][0])/max(v[s_][1],.01) if s_ in v else 9.9  # Dec 10 2026: a missing stat reads as too volatile -> blank, not a KeyError that stops the slate
            if isqb:
                L+=[f"- {fn} {round(g('pass att'))} pass att",f"- {fn} {round(g('completions'))} completions",f"- {fn} {r5(g('pass yds'))} pass yds"]
                ptl=US['tdsplit'][t][0];pm0=int(__import__('scipy.stats',fromlist=['poisson']).poisson.median(ptl));pm=_pq(ptl,pm0)
                _mlx=_ml_apply(t,fn,'pass TDs',ptl,G_['header'][3:],old_floor=pm,rng=dict(kind='poisson',lam=ptl))  # R21 metric layer (None -> Poisson rule)
                if _mlx: pm=int(_mlx['floor'])
                L.append(f"- {fn} {pm} pass TD{'s' if pm!=1 else ''}");_trip(G_['header'][3:],L[-1],fn,'pass TDs',pm,pm0,lam=ptl)
                if _mlx and _TL.ON: TRIP[(G_['header'][3:],L[-1])]=(fn,'pass TDs',pm,int(_mlx['pred']),int(_mlx['ceiling']))
                _b_=_MR.poisson_band(ptl);_lm_pois(G_['header'][3:],t,fn,'pass TDs',L[-1],ptl,pm0,_pq(ptl,pm0),max(pm0,_b_[1]) if _b_ else pm0,mlx=_mlx)
                if pm!=pm0: MEDS.append((G_['header'][3:],L[-1],f"{pm0} pass TDs (Poisson median, λ {ptl:.2f})",'pass TDs',None))
                if it:
                    _ip=_pq(it[2],it[1]);_mli=_ml_apply(t,fn,'INTs',it[2],G_['header'][3:],old_floor=_ip,rng=dict(kind='poisson',lam=it[2]))  # R21 metric layer (None -> Poisson rule)
                    if _mli: _ip=int(_mli['floor'])
                    L.append(f"- {fn} {_ip} INT{'s' if _ip!=1 else ''}");_trip(G_['header'][3:],L[-1],fn,'INTs',_ip,it[1],lam=it[2])
                    if _mli and _TL.ON: TRIP[(G_['header'][3:],L[-1])]=(fn,'INTs',_ip,int(_mli['pred']),int(_mli['ceiling']))
                    _b_=_MR.poisson_band(it[2]);_lm_pois(G_['header'][3:],t,fn,'INTs',L[-1],it[2],it[1],_pq(it[2],it[1]),max(int(it[1]),_b_[1]) if _b_ else it[1],mlx=_mli)
                    if _ip!=it[1]: MEDS.append((G_['header'][3:],L[-1],f"{it[1]} INTs (Poisson median, λ {it[2]:.2f})",'INT',None))
                if g('rush yds') and g('rush yds')>=10:
                    if g('rush att'): L.append(f"- {fn} {round(g('rush att'))} rush att")  # AUDIT2: QB rush attempts were computed but never published
                    L.append(f"- {fn} {r5(g('rush yds'))} rush yds")
                _qc=P[(P.posteam==t)&(P.passer_player_name==nm)&(P.pass_attempt==1)&(P.sack!=1)];_qg=_qc.groupby('week').pass_attempt.sum();_qc=_qc[_qc.week.isin(_qg[_qg>=10].index)&(_qc.complete_pass==1)]
                _ql=_qc.groupby('week').yards_gained.max()
                if not _LP: pass
                elif len(_ql)>=3: L.append(f"- {fn} {lng_floor(r5(np.median(_ql)*(1+0.5*(ex_p.get(o,LGp)/LGp-1))),g('pass yds'),g('completions'))} longest completion")  # AUDIT2: median 2026 per-game longest completion, opponent explosive-adjusted
                else: L.append(f"- {fn} longest completion: blank, only {len(_ql)} games with 10+ attempts")
                _rq=P[(P.posteam==t)&(P.rusher_player_name==nm)&(P.rush_attempt==1)&P.week.isin(_qg[_qg>=10].index)].groupby('week').yards_gained.max();_lr=(None,float(np.median(_rq)),len(_rq)) if len(_rq) else None  # AUDIT2: QB longest rush incl. scrambles, his starts only
                if not _LP: pass
                elif g('rush att') and g('rush att')>=5 and _lr and _lr[2]>=3: L.append(f"- {fn} {lng_floor(r5(_lr[1]*(1+0.5*(ex_r.get(o,LGrr)/LGrr-1))),g('rush yds'),g('rush att'))} longest rush")
                elif g('rush att'): L.append(f"- {fn} longest rush: blank, only a few carries projected for a stable longest")
            if rb:
                ca=g('rush att')
                if ca<4: L.append(f"- {fn} rush att / rush yds: blank, change-of-pace role (under 4 carries projected)"); bl+=2;rbl=True;core=rb
                elif TAG.get(t)=='TRAIL' and rel('rush yds')>0.5: L.append(f"- {fn} rush att / rush yds: blank, {t} projected to trail and lean on the pass, carries too volatile"); bl+=2;rbl=True;core=1
                elif rel('rush yds')>0.8: L.append(f"- {fn} {round(ca)} rush att"); L.append(f"- {fn} rush yds: blank, game-to-game rushing output too volatile (a dud is as likely as a good game)"); bl+=1;rbl=True
                else: L+=[f"- {fn} {round(ca)} rush att",f"- {fn} {r5(g('rush yds'))} rush yds"]
            if 'receptions' in v and 'rec yds' not in v:
                L.append(f"- {fn} receptions / rec yds: blank, no receiving-yards projection for him this week"); bl+=1;cbl=True
            elif 'receptions' in v:
                rc=g('receptions')
                if rc<1.5: _r=round(rc);L+=[f"- {fn} {_r} reception{'s' if _r!=1 else ''}",f"- {fn} {r5(g('rec yds')) if _r else 0} rec yds"];_RAW[L[-1]]=g('rec yds');core|=not rb;cbl=True  # BACKTEST W6 review: minor target role now published (was blank)
                elif rel('rec yds')>0.8: L.append(f"- {fn} {round(rc)} receptions"); L.append(f"- {fn} rec yds: blank, receiving yards swing too much week to week"); bl+=1;cbl=True
                elif g('rec yds')/rc<3: L.append(f"- {fn} {round(rc)} receptions"); L.append(f"- {fn} rec yds: blank, short-area catches only, yardage too small to call"); bl+=1;cbl=True
                elif g('rec yds')/rc>17: L.append(f"- {fn} {round(rc)} receptions"); L.append(f"- {fn} rec yds: blank, few catches with big-play dependence, yards per catch unstable"); bl+=1;cbl=True
                else: L+=[f"- {fn} {round(rc)} receptions",f"- {fn} {r5(g('rec yds'))} rec yds"]
            if not isqb and 'rush att' in v and 'receptions' in v:
                if rbl or (cbl and (g('receptions') or 0)>=1.5) or rel('rush+rec yds')>0.8: L.append(f"- {fn} rush+rec yds: blank, components too volatile")
                else: L.append(f"- {fn} {r5(g('rush+rec yds'))} rush+rec yds")
            if not isqb and 'rush att' not in v and 'receptions' in v:  # AUDIT2: pass-catchers with no carries -> rush+rec = rec yds (2026 carries per game checked)
                _car=P[(P.posteam==t)&(P.rush_attempt==1)&(P.rusher_player_id.map(dn)==fn)].shape[0]/max(1,N.get((t,nm,'receptions'),1))
                if cbl or g('receptions')<1.5: L.append(f"- {fn} rush+rec yds: blank, receiving yards not called")
                elif _car>=0.5: L.append(f"- {fn} rush+rec yds: blank, occasional carries make it less stable than rec yds")
                else: L.append(f"- {fn} {r5(g('rec yds'))} rush+rec yds")
            lr,lc=US['long'].get((t,nm),(None,None))
            if not isqb and _LP:
                if 'receptions' in v:
                    if lc and lc[2]>=3 and g('receptions')>=2.5: L.append(f"- {fn} {lng_floor(r5(lc[1]*(1+0.5*(ex_p.get(o,LGp)/LGp-1))),g('rec yds'),g('receptions'))} longest reception")
                    elif g('receptions')>=1.5: L.append(f"- {fn} longest reception: blank, "+(f"only {lc[2] if lc else 0} games with a catch" if not lc or lc[2]<3 else "too few catches projected for a stable longest"))
                if rb and g('rush att')>=4 and not rbl:
                    if lr and lr[2]>=3 and g('rush att')>=8: L.append(f"- {fn} {lng_floor(r5(lr[1]*(1+0.5*(ex_r.get(o,LGrr)/LGrr-1))),g('rush yds'),g('rush att'))} longest rush")
                    else: L.append(f"- {fn} longest rush: blank, "+(f"only {lr[2] if lr else 0} games with a carry" if not lr or lr[2]<3 else "too few carries projected for a stable longest"))
            fp=US['fant'].get((t,nm))
            if fp is not None and _LP:
                if core: L.append(f"- {fn} fantasy points: blank, his main role stats can't be projected reliably")
                else: L.append(f"- {fn} {fp:.1f} fantasy points (PPR)")
            e=US['etd'].get((t,nm),0);p_td=1-np.exp(-e)
            if p_td>=.5: tds.append((p_td,fn))
        _rc=json.load(open('RECON.json')).get(f'{a}@{h}',{}).get(t) or {}
        for _n,(_rec,_ry) in sorted((_rc.get('unlisted') or {}).items(),key=lambda x:-x[1][0]):
            if _rec>=0.4 and _n not in {x[3] for x in MK}:  # AUDIT2: active gate-passed pass-catchers below the listing threshold now get a one-line blank
                MK.append((len(L),t,_n,_n))
                if _n in Q[t]: L.append(f"- {_n}: blank, Questionable — wait for inactives")  # PROCESS Oct 20: pending players never show projected numbers, even in minor-role lines
                elif _n in PD[t]: L.append(f"- {_n}: blank, did not practice all week with no game designation, pending official inactives")
                else: L.append(f"- {_n}: blank, minor role (about {_rec:.1f} catches, {_ry:.0f} yds projected), too thin to call")
        # MODEL RANGE records for this team's lines: volume band (p20/p50/p80, VPS.pkl; p20/p50 from VP.pkl when VPS is missing),
        # team points = simulated points, team total yards = user_stats band, team sacks = Poisson rate.
        _rg={}
        for (tt_,nm_),v_ in pl.items():
            if tt_!=t: continue
            for st_,(fl_,md_) in v_.items():
                _k3=_VPS.get((t,nm_,st_))
                _rg[(full(t,nm_),st_)]=dict(kind='normal',p20=_k3[0],p50=_k3[1],p80=_k3[2],n=N.get((t,nm_,st_))) if _k3 else dict(kind='normal',p20=fl_,p50=md_,n=N.get((t,nm_,st_)))
        for (_n2,_s2),_r2 in list(_rg.items()):  # pass-catchers with no carries publish rush+rec yds = rec yds (AUDIT2 rule above): same model range
            if _s2=='rec yds' and (_n2,'rush+rec yds') not in _rg: _rg[(_n2,'rush+rec yds')]=_r2
        _rg[(TN[t],'team points')]=dict(kind='samples',x=(fa if t==a else fh))
        _rg[(TN[t],'team total yards')]=dict(kind='normal',p20=T[t]['yds'][0],p50=T[t]['yds'][1])
        if sk: _rg[(TN[t],'team sacks')]=dict(kind='poisson',lam=sk[2])
        _cons_lines(L,_i0c,G_['header'][3:],t,rng=_rg)  # MODEL RANGE floors/ceilings (this team's block only)
        # FIX G (Dec 5 2026, James: "why isn't all data being used"): the football-factor layer also runs on every full-distribution
        # (display-only) line of this team, from the volume median and the same model range. Records are marked dist=True and only
        # full_dist.py reads them; published lines and their numbers are untouched. OFF unless flags metric_layer.dist_lines is true.
        if _MLL is not None and _MLL.ok and _MLF.get('dist_lines'):
            try:
                _gm=G_['header'][3:];_done={(x.get('team'),x.get('name'),x.get('stat')) for x in _MLL.why if x.get('game')==_gm}
                for (tt_,nm_),v_ in sorted(pl.items()):
                    if tt_!=t: continue
                    fn_=full(t,nm_)
                    for st_,(fl_,md_) in sorted(v_.items()):
                        if st_ not in _MLS or st_=='team points' or (t,fn_,st_) in _done or (t,nm_,st_) in _done: continue
                        _k3=_VPS.get((t,nm_,st_));_md=float(_k3[1]) if _k3 else float(md_)
                        _x=_MLL.apply(t,fn_,st_,_md,ctx=dict(_MLCTX,vol_ratio=_vratio(t,nm_,st_),range=_rg.get((fn_,st_)),info_only=not _MLF.get('dist_apply')),game=_gm)
                        if _x is not None: _x['dist']=True;_x['vol_name']=nm_;_x['dist_apply']=bool(_MLF.get('dist_apply'))
            except Exception as _e: print('metric layer dist pass failed (published lines unaffected):',_e)
        MK.append((len(L),None,None,None))
        for p_td,fn in sorted(tds,reverse=True): L.append(f"- {fn} anytime TD ({_TL.pct_num(p_td)})")
        for (i0,tt,nm,fn),(i1,*_) in zip(MK[:-1],MK[1:]): PUB.append(dict(game=G_['header'][3:],a=a,h=h,team=tt,name=nm,full=fn,lines=L[i0:i1]))
        PUB.append(dict(game=G_['header'][3:],a=a,h=h,team=t,name=None,full=TN[t],lines=[x for x in L if x.startswith(f'- {TN[t]} ')],td=[x for x in L[MK[-1][0]:]]))
    gl=L[gs:];PUB.append(dict(game=G_['header'][3:],a=a,h=h,team=None,name=None,full=None,lines=gl[:gl.index('')] if '' in gl else gl))
    BLK[(a,h)]=L[:2]+([_wxline] if _wxline else [])+L[2:]+['']
_TDRE=re.compile(r'^- (.+) anytime TD \(\d+%\)$')
def _disp(game,ln):
    if ln.startswith('- Winning margin: '):
        b_=ln+_TL.lp_winner();return b_+_TL.star_tag(_ELP.get(game),b_)  # LOWER PROBABILITY flag Oct 26 2026 (display only); ROUND 13 star (display only)
    _mt=_TDRE.match(ln)
    if _mt and _TL.TDM:  # ROUND 13: model probability next to a published anytime-TD pick (display only)
        _pp=[p_ for (g_,t_,f_),p_ in _TDMP.items() if g_==game and f_==_mt.group(1)]
        return ln+(_TL.td_tag(_pp[0]) if len(_pp)==1 else '')
    x=TRIP.get((game,ln))
    if not x: return ln
    tg=_TL.lp_tag(x[1],_SKL.get((game,x[0])) if x[1]=='team sacks' else None)  # LOWER PROBABILITY flag Oct 26 2026: display-only tag, floor/prediction/ceiling unchanged
    if (game,x[0]) in _QAF: tg+=_TL.q_tag()  # ROUND 13: Questionable-then-active label (display only)
    if x[1] not in _TL.INCLUDE: return ln+tg
    return _TL.line(x[0],x[1],x[2],x[3],x[4])+tg
if _TL.ON:  # a player's rush+rec yds ceiling is never below his rush yds / rec yds ceiling (WR rush+rec = rec yds)
    _mx={}
    for (gm_,ln_),x in TRIP.items():
        if x[1] in ('rush yds','rec yds'): _mx[(gm_,x[0])]=max(_mx.get((gm_,x[0]),0),x[4])
    for key_,x in list(TRIP.items()):
        if x[1]=='rush+rec yds' and _mx.get((key_[0],x[0]),0)>x[4]: TRIP[key_]=x[:4]+(_mx[(key_[0],x[0])],)
    H.insert(3,_TL.note(None))
    if _TL.LP_ON and _TL.lp_legend(): H.insert(4,_TL.lp_legend())  # LOWER PROBABILITY legend, one line right under the THREE NUMBERS note
    for (a,h),B in BLK.items():
        gm=OM.get((a,h),dict(header=f'## FINAL {a} @ {h}'))['header'][3:];BLK[(a,h)]=[_disp(gm,x) for x in B]
    for k_,its in PUBK.items():
        for it in its:
            if it['name'] is not None or it['team'] is not None: it['display']=[_disp(it['game'],x) for x in it['lines']]
            elif _TL.LP_ON: it['display']=[_disp(it['game'],x) for x in it['lines']]  # game item: winner tag on the Winning margin line (lines stay untagged)
            if it['name'] is None and it['team'] is not None and _TL.TDM and it.get('td'): it['td_display']=[_disp(it['game'],x) for x in it['td']]  # ROUND 13
    if _TL.TDM:  # ROUND 13: per team, model picks at p >= cut among published (not fully blank) players; non-bullet line, never graded
        _TDPK={}
        for k_,its in PUBK.items():
            for it in its:
                if it['name'] is None or it['team'] is None: continue
                p_=_TDMP.get((it['game'],it['team'],it['full']))
                if p_ is not None and p_>=float(_TL.TDM.get('cut',.5)) and any(': blank' not in x for x in it['lines']): _TDPK.setdefault((it['game'],it['team']),[]).append((p_,it['full']))
        for (a,h),B in BLK.items():
            gm=OM.get((a,h),dict(header=f'## FINAL {a} @ {h}'))['header'][3:];B2=[];cur=None
            for x in B+['## END']:
                if cur and (x.startswith('**') or x.startswith('## ') or x=='') and _TDPK.get((gm,cur)): B2.append(_TL.td_model_line(sorted(_TDPK[(gm,cur)],reverse=True)));_TDPK.pop((gm,cur))
                mt_=re.match(r'^\*\*(.+?)\*\*$',x)
                if mt_: cur={v_:k2 for k2,v_ in TN.items()}.get(mt_.group(1),cur)
                if x!='## END': B2.append(x)
            BLK[(a,h)]=B2
for k in OM: H+=BLK[k]
PUB=[x for k in OM for x in PUBK[k]]
open(f'{OUT}/THRESHOLDS.md','w').write('\n'.join(H))
if MEDS: open(f'{OUT}/PUBLISHED_MEDIANS.md','w').write('# Model medians behind the published floors (model range, Nov 30 2026)\n\nEach line: published floor line | model median | method. Floor = the model\'s own 10th percentile for the line (football/model_range.py); never fit to a hit rate.\n\n'+'\n'.join(f"- {g} | {l[2:]} | model {m}"+(' | metric layer prediction + model range 10th percentile' if k=='ML' else ' | R23 learned-model prediction + model range 10th percentile (scaled by the same ratio)' if k=='R23' else ' | model range 10th percentile' if k=='MR' else ' | Poisson 10th percentile') for g,l,m,c,k in MEDS)+'\n')
def _ord(g):
    d=dict(header=g['header'],a=g['a'],h=g['h'],ko=g['ko'],away=g['away'],home=g['home'])
    w=(R.get((g['a'],g['h'])) or {}).get('weather_line')
    if w: d['weather']=w if str(w).startswith('- ') else f'- {w}'
    return d
_JD=dict(order=[_ord(g) for g in ORD],items=PUB)
if _TL.ON: _JD['triplet']=dict(include_stats=[c for c in _TL.CATS if c in _TL.INCLUDE],method=_MR.METHOD,floor_q=_MR.FLOOR_Q,ceil_q=_MR.CEIL_Q,note=_MR.NOTE+' '+'item lines = floor form (graded); item display = floor / prediction / ceiling as shown in THRESHOLDS.md')
if _TL.ON and _TL.LP_ON: _JD['lower_probability']=dict(rates=_TL.LP_RATE,cut=None,winner=_TL.lp_winner().strip(),note='display-only tag; item lines (graded floor form) never carry it; strip with text.split(" \u25bd")[0]')
_OMG={g['header'][3:] for g in ORD}  # emitted (not Final) games only
if _TL.R13_ON: _JD['display_r13']=dict(td_model=[dict(game=g_,team=t_,name=f_,p=round(p_,3)) for (g_,t_,f_),p_ in sorted(_TDMP.items()) if g_ in _OMG and p_>=float(_TL.TDM.get('cut',.5))] if _TL.TDM else [],
    questionable_active=sorted(f_ for g_,f_ in _QAF if g_ in _OMG) if _TL.QTG else [],star_games=sorted(g_ for g_,p_ in _ELP.items() if g_ in _OMG and p_>=float(_TL.WST.get('cut',.75))) if _TL.WST else [],
    note='display-only labels (model_flags display_r13); graded item lines/td never carry them; strip with text.split(" \u25bd")[0]')
json.dump(_JD,open(f'{OUT}/PUBLISHED.json','w'),indent=1)
print('THRESHOLDS written')

# R21 metric layer record (every metric, input, fitted weight, delta) for the why-records. Fail-soft.
try:
    if _MLL is not None: _MLL.dump(f'{OUT}/METRICS_APPLIED.json');print(f"metric layer: {len(_MLL.why)} lines adjusted" if _MLL.ok else f"metric layer off: {_MLL.reason}")
except Exception as _e: print('metric layer dump failed:',_e)
# R23 record per line (P0 Dec 18 2026): the write-ups show the learned-model step from it and end at the published number. Fail-soft.
try:
    if _R23 is not None and _R23.ok: json.dump(dict(rule="Football metrics only. No betting, line, odds or Kalshi data.",clamp=list(R23_CLAMP),lines=R23_APPLIED),open(f'{OUT}/R23_APPLIED.json','w'),indent=1);print(f'R23_APPLIED.json: {len(R23_APPLIED)} lines')
except Exception as _e: print('R23_APPLIED dump failed:',_e)
# LINE_MATH (P0 Dec 18 2026): every published triplet line with the numbers behind it; final values read back from TRIP so a later
# display rule (rush + receiving ceiling never below his rushing / receiving ceiling) is shown as its own step. Fail-soft.
try:
    for _r in LINE_MATH:
        _x=TRIP.get((_r['game'],_r['line']))
        if _x:
            _r['final']=dict(floor=int(_x[2]),prediction=int(_x[3]),ceiling=int(_x[4]))
            if int(_x[4])!=_r['ceiling'] and _r['stat']=='rush+rec yds': _r['ceiling_rule']=dict(rule='never below his rushing or receiving ceiling',to=int(_x[4]))
    json.dump(dict(rule="Football metrics only. No betting, line, odds or Kalshi data.",method=_MR.METHOD,floor_q=_MR.FLOOR_Q,ceil_q=_MR.CEIL_Q,lines=LINE_MATH),open(f'{OUT}/LINE_MATH.json','w'),indent=1)
    print(f'LINE_MATH.json: {len(LINE_MATH)} lines ({sum(1 for _r in LINE_MATH if _r.get("final"))} on the published three-number list)')
except Exception as _e: print('LINE_MATH dump failed:',_e)
# WHY records (Nov 30 2026): deterministic per-line write-ups for the dashboard. Fail-soft: never fail the publish.
try:
    import explain as _EX
    _EX.build_after_thresholds(OUT)
except Exception as _e:
    print('explain: WHY.json skipped:', _e)
print('R23 learned model applied:',_R23N[0],'lines; no row:',_R23N[1],'; refused by clamp:',_R23N[2]) if _R23 is not None and _R23.ok else None
