"""ROUND 8 prepared (backtest/IMPROVE_ROUND8_20261026.md): pick-only Elo blend for the published WINNER and WINNING MARGIN.
Published home margin = (1-w) x model margin + w x walk-forward Elo margin (w = model_flags.json winner_elo_blend.w, 0.15).
Player stats, team scores, total, game script and volume are NOT changed (they keep the model margin).
Elo = round-5 hist.py ratings (K .06, KP .05, season carryover .67, HFA = mean of prior 3 seasons) on nflverse games (sched.csv),
updated only with games that have a final score, so every rating is pre-kickoff. Market columns (spread_line/total_line/moneylines) are never read."""
import os,json,datetime as _dt
import pandas as pd,numpy as np
_F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'model_flags.json')
_CFG=(json.load(open(_F)).get('winner_elo_blend') or {}) if os.path.exists(_F) else {}
ON=bool(_CFG) and float(_CFG.get('w') or 0)>0
W=float(_CFG.get('w') or 0)
_COLS=['game_id','season','week','gameday','gametime','away_team','home_team','away_score','home_score','location']
_FIX={'LAR':'LA'}
def elo_table(path='sched.csv',K=0.06,KP=0.05,C=0.67,hwin=3):
    S=pd.read_csv(path,usecols=_COLS);S=S[S.season>=2002].copy()
    S['dt']=pd.to_datetime(S.gameday+' '+S.gametime.fillna('13:00'));S=S.sort_values(['dt','game_id']).reset_index(drop=True)
    S['neu']=S.location.eq('Neutral')
    r={};o={};d={};mu=44.0;last={};hfa_hist=[];out=[];outt=[]
    for g in S.itertuples():
        h,a,sn=g.home_team,g.away_team,g.season
        for t in (h,a):
            if last.get(t)!=sn: r[t]=r.get(t,0)*C;o[t]=o.get(t,0)*C;d[t]=d.get(t,0)*C;last[t]=sn
        prior=[x for x in hfa_hist if sn-hwin<=x[0]<sn];hfa=np.mean([x[1] for x in prior]) if prior else 2.5
        hf=0 if g.neu else hfa;pm=r[h]-r[a]+hf;out.append(pm)
        ph=mu/2+o[h]-d[a]+hf/2;pa=mu/2+o[a]-d[h]-hf/2;outt.append(ph+pa)
        if pd.isna(g.home_score): continue   # not played yet: no update (pre-kickoff ratings only)
        mg=g.home_score-g.away_score;e=mg-pm;r[h]+=K*e;r[a]-=K*e
        eh=g.home_score-ph;ea=g.away_score-pa;o[h]+=KP*eh;d[a]-=KP*eh;o[a]+=KP*ea;d[h]-=KP*ea
        mu+=0.004*(g.home_score+g.away_score-mu)
        if not g.neu: hfa_hist.append((sn,mg-(r[h]-r[a]-K*e*2)))
    S['pm']=out;S['pt']=outt;return S
_T=None
def stale_games(path='sched.csv'):
    S=pd.read_csv(path,usecols=_COLS);d=pd.to_datetime(S.gameday)
    return S[(d<pd.Timestamp(_dt.date.today()))&S.home_score.isna()&(S.season>=2002)][['season','week','away_team','home_team']]
def elo_margin(a,h,season=None,week=None):
    """walk-forward Elo home margin for a@h (team codes as in gen.py; LAR->LA)."""
    global _T
    if _T is None: _T=elo_table()
    a2,h2=_FIX.get(a,a),_FIX.get(h,h);q=_T[(_T.away_team==a2)&(_T.home_team==h2)]
    if season is not None: q=q[q.season==season]
    if week is not None: q=q[q.week==week]
    return float(q.pm.iloc[-1]) if len(q) else None
def elo_total(a,h,season=None,week=None):
    global _T
    if _T is None: _T=elo_table()
    a2,h2=_FIX.get(a,a),_FIX.get(h,h);q=_T[(_T.away_team==a2)&(_T.home_team==h2)]
    if season is not None: q=q[q.season==season]
    if week is not None: q=q[q.week==week]
    return float(q.pt.iloc[-1]) if len(q) else None
def pub(r,season=None,week=None):
    """(fav, |published margin|, published home margin, elo home margin) for an R.pkl game row; model values if off/unavailable."""
    a,h,m=r['a'],r['h'],float(r['margin'])
    if season is None and os.path.exists('week.json'):
        _wk=json.load(open('week.json'));season,week=_wk.get('season'),_wk.get('week')
    if not ON: return r['fav'],abs(m),m,None
    em=elo_margin(a,h,season,week)
    if em is None: return r['fav'],abs(m),m,None
    b=(1-W)*m+W*em;return (h if b>0 else a),abs(b),b,em
