import os,sys,pandas as pd,numpy as np
os.environ.setdefault('BT_PBP','/workspace/football/backtest/w6data/all_w6.pkl')
sys.path.insert(0,'/workspace/football/backtest');from ev import TOL;import bt
B='/workspace/football/backtest/'
FULL={'ARI':'Arizona Cardinals','ATL':'Atlanta Falcons','BAL':'Baltimore Ravens','BUF':'Buffalo Bills','CAR':'Carolina Panthers','CHI':'Chicago Bears','CIN':'Cincinnati Bengals','CLE':'Cleveland Browns','DAL':'Dallas Cowboys','DEN':'Denver Broncos','DET':'Detroit Lions','GB':'Green Bay Packers','HOU':'Houston Texans','IND':'Indianapolis Colts','JAX':'Jacksonville Jaguars','KC':'Kansas City Chiefs','LA':'Los Angeles Rams','LAC':'Los Angeles Chargers','LV':'Las Vegas Raiders','MIA':'Miami Dolphins','MIN':'Minnesota Vikings','NE':'New England Patriots','NO':'New Orleans Saints','NYG':'New York Giants','NYJ':'New York Jets','PHI':'Philadelphia Eagles','PIT':'Pittsburgh Steelers','SEA':'Seattle Seahawks','SF':'San Francisco 49ers','TB':'Tampa Bay Buccaneers','TEN':'Tennessee Titans','WAS':'Washington Commanders'}
O=pd.read_pickle(B+'newmodel/D_old.pkl');N=pd.read_pickle(B+'r2/D_V1.pkl')
N.loc[N.blank=='minor','blank']=''   # NEW: minor-role receivers are published
CATS=list(TOL);LINES=[c for c in CATS if c!='winner']
def pub(D): return D[(D.cat!='DNP')&(D.blank=='')&D.cat.isin(CATS)]
def nmae(D):
    x=pub(D);m=x.groupby('cat').err.apply(lambda e:e.abs().mean());return (m/pd.Series(TOL)).dropna().mean()
def summ(D):
    x=pub(D);w=D[D.cat=='winner'].dropna(subset=['hit'])
    return dict(win=int(w.hit.sum()),ng=len(w),lines=len(x),hit=x.hit.mean(),nmae=nmae(D),per=x.groupby('cat').hit.mean(),pern=x.groupby('cat').size(),
                mae=(x.groupby('cat').err.apply(lambda e:e.abs().mean())/pd.Series(TOL)))
S=pd.read_csv('/workspace/football/sched.csv');S=S[(S.season==2026)&(S.game_type=='REG')]
L=[];A=L.append
A('# New model vs old model: walk-forward backtest, weeks 2-6 (every game)\n')
A('Updated Oct 20 2026 (ET) after refinement rounds R1-R3 and the variance pass (backtest/ev2.py, sc2.py, va.py, bt_newmodel_report3.py; log in backtest/LOG.md, REFINE_R2.md, VARIANCE_ANALYSIS.md). Each week is predicted using only play-by-play from earlier weeks; actives = that week\'s game-day roster status (ACT; game-day inactives removed), i.e. what the 90-minute inactives showed at kickoff. Nothing from the game itself or later weeks is used.\n')
A('- OLD = model before the Week 6 review (home field +2.0, no trailing pass boost, receiver yards not reconciled, minor-role receivers blank).')
A('- NEW = the Week 6 review model (home field +1.5, trailing pass-rate boost, receiver yards reconciled to pass yards, minor-role receivers published) PLUS the refinement-round keeps: R1 all-situation pass-rate offset, neutral-site games get no home field, division home games −0.5; R2 second plays shrink (2 pseudo-games), QB YPA last-2 weight 0.5, completion-rate prior 300 attempts. Volatile, small-sample and trailing-script blanks are unchanged in both.')
A('- Variance pass (Oct 20, user-directed): completion-rate prior now uses the 2026 league completion rate (was fixed 64%); the inactives score adjustment is ON (user decision; it had failed the keep rule in R1); trailing/leading script split: the pass-rate shift when LEADING is halved (lead_k 0.5); receiver target-share prior raised from 20 to 40 targets (ypt_k 40). Probability recalibration NOT applied (awaiting approval). Target double-count fix is in both models. Longest reception >= average catch is scored separately in REFINE_R2.md (not part of scaled error).')
A('- Hit = projection within the fixed tolerance: '+', '.join(f'{k} ±{v}' for k,v in TOL.items() if k!='winner')+'. Scaled error = average over the 11 line types of (mean absolute error ÷ tolerance); lower is better.')
A('- Week 6 rosters use the Oct 20 08:51 ET roster pull (corrected 6 San Francisco MNF statuses).\n')
A('## Per-week summary\n')
A('| Week | Games | Winners old | Winners new | Lines old | Lines new | Hit old | Hit new | Scaled err old | Scaled err new | New worse? |')
A('|---|---|---|---|---|---|---|---|---|---|---|')
R={}
for w in [2,3,4,5,6,'all']:
    o=O if w=='all' else O[O.W==w];n=N if w=='all' else N[N.W==w];so,sn=summ(o),summ(n);R[w]=(so,sn)
    worse=[]
    if sn['win']<so['win']: worse.append('winners')
    if sn['hit']<so['hit']-1e-9: worse.append('hit rate')
    if sn['nmae']>so['nmae']+1e-9: worse.append('scaled error')
    A(f"| {'All' if w=='all' else w} | {so['ng']} | {so['win']}/{so['ng']} | {sn['win']}/{sn['ng']} | {so['lines']} | {sn['lines']} | {so['hit']:.1%} | {sn['hit']:.1%} | {so['nmae']:.3f} | {sn['nmae']:.3f} | {', '.join(worse) or 'no'} |")
A('\nGames counted for winners exclude ties (none so far). "Lines new" is higher because minor-role receivers are now published.\n')
A('## Per-stat hit rate (published lines), old → new\n')
A('| Stat | '+' | '.join(f'W{w}' for w in [2,3,4,5,6])+' | All |');A('|---|'+'---|'*6)
for c in LINES:
    A(f'| {c} | '+' | '.join(f"{R[w][0]['per'].get(c,np.nan):.0%} → {R[w][1]['per'].get(c,np.nan):.0%}" for w in [2,3,4,5,6,'all'])+' |')
A('\n## Per-stat scaled error (MAE ÷ tolerance), old → new\n')
A('| Stat | '+' | '.join(f'W{w}' for w in [2,3,4,5,6])+' | All |');A('|---|'+'---|'*6)
for c in LINES:
    A(f'| {c} | '+' | '.join(f"{R[w][0]['mae'].get(c,np.nan):.2f} → {R[w][1]['mae'].get(c,np.nan):.2f}" for w in [2,3,4,5,6,'all'])+' |')
# same-lines comparison (only lines both models publish) to separate the minor-role effect
A('\n## Like-for-like check (only lines the OLD model published)\n')
A('| Week | Hit old | Hit new | Scaled err old | Scaled err new |');A('|---|---|---|---|---|')
key=['ga','gh','tm','cat','who','W']
for w in [2,3,4,5,6,'all']:
    o=O if w=='all' else O[O.W==w];n=N if w=='all' else N[N.W==w]
    po=pub(o);m=n.merge(po[key].drop_duplicates(),on=key);pm=pub(m)
    A(f"| {'All' if w=='all' else w} | {po.hit.mean():.1%} | {pm.hit.mean():.1%} | {nmae(o):.3f} | {nmae(m):.3f} |")
FLAG_AT=len(L)
# per game
A('\n## Per-game detail (kickoff order, away team first)\n')
A('Score = projected away–home (actual). Winner ✔/✘. Lines = published lines (hits).\n')
for w in [2,3,4,5,6]:
    s=S[S.week==w].sort_values(['gameday','gametime','game_id'])
    A(f'\n### Week {w}\n');A('| Kickoff (ET) | Game | Actual | Old proj | New proj | Old winner | New winner | Old lines (hit) | New lines (hit) | Old scaled err | New scaled err |');A('|---|---|---|---|---|---|---|---|---|---|---|')
    for r in s.itertuples():
        a,h=r.away_team,r.home_team;go=O[(O.W==w)&(O.ga==a)&(O.gh==h)];gn=N[(N.W==w)&(N.ga==a)&(N.gh==h)]
        if go.empty: A(f'| {r.gameday} {r.gametime} | {FULL[a]} at {FULL[h]} | not in backtest data | | | | | | | | |');continue
        def proj(G):
            tp=G[G.cat=='team points'].set_index('tm').pred;return f'{tp[a]:.1f}–{tp[h]:.1f}'
        act=go[go.cat=='team points'].set_index('tm').act
        def win(G):
            x=G[G.cat=='winner'].iloc[0];t=h if x.pred>0 else a;return f"{t} {'✔' if x.hit==1 else ('✘' if x.hit==0 else 'tie')}"
        def ln(G): x=pub(G);return f'{len(x)} ({int(x.hit.sum())}, {x.hit.mean():.0%})'
        day=pd.Timestamp(r.gameday).strftime('%a %b %-d');A(f'| {day} {r.gametime} | {FULL[a]} at {FULL[h]} | {int(act[a])}–{int(act[h])} | {proj(go)} | {proj(gn)} | {win(go)} | {win(gn)} | {ln(go)} | {ln(gn)} | {nmae(go):.2f} | {nmae(gn):.2f} |')
open(B+'BACKTEST_NEWMODEL.md','w').write('\n'.join(L)+'\n')
import pickle;pickle.dump(R,open(B+'newmodel/R.pkl','wb'))
for w in [2,3,4,5,6,'all']:
    so,sn=R[w];print(w,f"win {so['win']}/{so['ng']}->{sn['win']}/{sn['ng']} hit {so['hit']:.3f}->{sn['hit']:.3f} n {so['lines']}->{sn['lines']} nmae {so['nmae']:.4f}->{sn['nmae']:.4f}")
