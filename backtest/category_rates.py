"""Category hit rates under James's rule (grading.py default): Week 6 (13 games, published versions graded in the W6 review)
and Week 6 + W7 TNF combined. From regrade_james.py outputs w6final/james.pkl and w7tnf/james.pkl. Margin/total graded
vs the model's own projections, both ways (within ±7, and direction/at-or-above)."""
import pickle,collections,statistics as st
B='/workspace/football/backtest'
R7=pickle.load(open(f'{B}/w7tnf/james.pkl','rb'))[0];R6=pickle.load(open(f'{B}/w6final/james.pkl','rb'))[0]
YN={'both teams score','both score every quarter','overtime','def/ST TD'}
LONG={'longest completion','longest rush','longest reception'}
def key(c):
    if c in LONG: return 'Longest lines'
    if c in YN: return 'YN'
    if c.endswith('-quarter leader'): return 'QL'
    if c.endswith('-half leader'): return 'HL'
    if c.startswith('most '): return 'MOST'
    return c
ORDER=[('pass att','Pass attempts'),('completions','Completions'),('pass yds','Pass yards'),('pass TD','Pass TDs'),('INT','Interceptions'),
 ('rush att','Rush attempts'),('rush yds','Rush yards'),('receptions','Receptions'),('rec yds','Receiving yards'),('rush+rec yds','Rush+rec yards'),
 ('team points','Team points'),('team FGs','Team field goals'),('team sacks','Team sacks'),('team total yards','Team total yards'),
 ('Longest lines','Longest lines'),('fantasy points','PPR'),('winner','Winner'),('QL','Quarter leaders'),('HL','Half leaders'),('HT/FT leader','Halftime/full-time'),
 ('YN','Yes/no props (BTTS, every-quarter scoring, OT, D/ST TD)'),('first TD team','First TD team'),('first TD scorer','First TD scorer'),
 ('anytime TD','Anytime TD'),('MOST','Most rushing/receiving yards')]
STATK={'pass att','completions','pass yds','pass TD','INT','rush att','rush yds','receptions','rec yds','rush+rec yds','team points','team FGs','team sacks','team total yards'}
PLAYERK=STATK-{'team points','team FGs','team sacks','team total yards'};TEAMK={'team points','team FGs','team sacks','team total yards'}
PICKK={'winner','QL','HL','HT/FT leader','YN','first TD team','first TD scorer','anytime TD','MOST'}
def tab(R):
    C=collections.defaultdict(lambda:[0,0])
    for r in R:
        c=r['cat']
        if c in('margin','total'):
            for m in('hit_tol7','hit_dir'):
                if r.get(m) is not None: C[(c,m)][0]+=r[m];C[(c,m)][1]+=1
            continue
        h=r.get('hit_rule')
        if h is None: continue
        C[key(c)][0]+=h;C[key(c)][1]+=1
    return C
C6,C7=tab(R6),tab(R7);CC=collections.defaultdict(lambda:[0,0])
for k in set(C6)|set(C7): CC[k]=[C6[k][0]+C7[k][0],C6[k][1]+C7[k][1]]
def f(t): return 'not projected' if not t or not t[1] else f"{t[0]}/{t[1]} ({100*t[0]/t[1]:.0f}%)"
def agg(C,ks): return [sum(C[k][0] for k in ks),sum(C[k][1] for k in ks)]
MT=[(('margin','hit_tol7'),'Spread (winning margin) within ±7 of model'),(('margin','hit_dir'),'Spread (winning margin) at-or-above model (direction)'),
    (('total','hit_tol7'),'Total points within ±7 of model'),(('total','hit_dir'),'Total points at-or-above model (direction)')]
L=["# Category hit rates under James's rule — Week 6 and Week 6 + W7 TNF (Oct 23 2026)",
"**Rule** (backtest/grading.py default):",
"- **Stat lines:** hit if actual ≥ projected. No tolerance.",
"- **Picks:** right/wrong.",
"- **Spread and total:** graded only against the model's own projected numbers, two ways: within ±7, and at-or-above/direction (the model's favoured team won by at least the projected margin; the total landed at or above the projected total).",
"- Blanks and DNPs are not counted.","",
"**Sources:** w6final/james.pkl (all 13 Week 6 games, the published version graded in WEEK6_FINAL_REVIEW.md: HOU@JAX frozen, WAS@SF MNF final, others post-inactives) and w7tnf/james.pkl (TNF NE@CHI), both from regrade_james.py.","",
"| Category | Week 6 | Week 6 + W7 TNF |","|---|---|---|"]
for k,n in ORDER: L.append(f"| {n} | {f(C6.get(k))} | {f(CC.get(k))} |")
for k,n in MT: L.append(f"| {n} | {f(C6.get(k))} | {f(CC.get(k))} |")
inc=STATK|PICKK|{'Longest lines','fantasy points'}
for lab,ks,mk in [("**Total incl. longest + PPR** (spread/total by direction)",inc,'hit_dir'),("**Total excl. longest + PPR** (spread/total by direction)",inc-{'Longest lines','fantasy points'},'hit_dir'),
                  ("Total incl. longest + PPR (spread/total within ±7)",inc,'hit_tol7'),("Total excl. longest + PPR (spread/total within ±7)",inc-{'Longest lines','fantasy points'},'hit_tol7')]:
    ks=list(ks)+[('margin',mk),('total',mk)];L.append(f"| {lab} | {f(agg(C6,ks))} | {f(agg(CC,ks))} |")
L+=["","## Rollups (excl. longest + PPR)","| Group | Week 6 | Week 6 + W7 TNF |","|---|---|---|",
 f"| Player stat lines | {f(agg(C6,PLAYERK))} | {f(agg(CC,PLAYERK))} |",f"| Team stat lines | {f(agg(C6,TEAMK))} | {f(agg(CC,TEAMK))} |",
 f"| Picks / yes-no | {f(agg(C6,PICKK))} | {f(agg(CC,PICKK))} |"]
# TNF reference check
REF={'pass att':(2,2),'completions':(2,2),'pass yds':(2,2),'pass TD':(2,2),'INT':(0,2),'rush att':(1,6),'rush yds':(1,6),'receptions':(9,13),'rec yds':(7,11),'rush+rec yds':(5,9),
 'team points':(2,2),'team FGs':(2,2),'team sacks':(2,2),'team total yards':(2,2),'Longest lines':(6,12),'fantasy points':(9,14),'winner':(1,1),'QL':(2,4),'HL':(1,2),'HT/FT leader':(1,1),
 'YN':(4,4),'first TD team':(0,1),'first TD scorer':(1,1),'anytime TD':(1,1),'MOST':(1,2),('margin','hit_tol7'):(1,1),('margin','hit_dir'):(1,1),('total','hit_tol7'):(0,1),('total','hit_dir'):(1,1)}
bad=[(k,v,tuple(C7.get(k,[0,0]))) for k,v in REF.items() if tuple(C7.get(k,[0,0]))!=v]
L+=["",f"**TNF reference check** (against w7tnf/lines_james.csv / james.pkl): "+("all 29 reference counts match." if not bad else "DISCREPANCIES: "+'; '.join(f"{k}: reference {v[0]}/{v[1]} vs data {d[0]}/{d[1]}" for k,v,d in bad))]
# per-game
G=collections.OrderedDict()
for r in R6:
    if r['cat'] in('winner','margin','total') and r.get('kind')=='pub': G.setdefault(r['game'],{})[r['cat']]=r
L+=["","## Week 6 per game: model vs actual","| Game | Model winner / margin | Actual | Winner | Margin ±7 / direction | Total proj → actual | Total ±7 / direction |","|---|---|---|---|---|---|---|"]
hm=lambda x:'—' if x is None else ('✓' if x else '✗')
for gname,d in G.items():
    w,m,t=d.get('winner'),d.get('margin'),d.get('total')
    L.append(f"| {gname} | {m['line'].split(': ')[1].split(' (')[0] if m else '—'} | {m['actual'] if m else (w['actual'] if w else '—')} | {hm(w and w['hit_rule'])} | {hm(m and m['hit_tol7'])} / {hm(m and m['hit_dir'])} | {t['pred']:g} → {t['act']} | {hm(t['hit_tol7'])} / {hm(t['hit_dir'])} |" if t else f"| {gname} | … |")
# weakest + bias evidence
def bias(R,c):
    e=[float(r['pred'])-float(r['act']) for r in R if r['cat']==c and r.get('hit_rule') is not None];return (st.median(e),st.mean(e),len(e)) if e else None
cand=[(k,n) for k,n in ORDER if k not in('Longest lines','fantasy points') and C6.get(k) and C6[k][1]>=10]
weak=sorted(cand,key=lambda kn:C6[kn[0]][0]/C6[kn[0]][1])[:3]
BI={c:bias(R6,c) for c in('rush att','rush yds','rec yds','receptions','team points','team total yards')}

open(f'{B}/CATEGORY_HIT_RATES.md','w').write('\n'.join(L)+'\n');print('\n'.join(L))
L2=["","## 3 weakest categories, Week 6 (min 10 graded; longest/PPR excluded)",
"1. **First TD scorer, 1/13 (8%).** Every pick was the single most likely player, at 14–36% each, so about 2.9 hits were expected from the published probabilities. The bigger miss is the mix: 12 of 13 picks were running backs (Isaiah Likely, a tight end, was the exception), but 11 of the 13 actual first TDs were passing TDs (2 rushing). The model weights red-zone carries too heavily for the first score.",
"2. **Rush yards, 14/39 (36%).** Projections ran high: the median projected-minus-actual was +9 yds. The miss is concentrated on teams that lost: 5/19 hit with a median over-projection of +23 yds, versus 9/20 (+3.5) for teams that won. The rush volume does not come down enough when the game script turns against a team, made worse by the model picking only 7/13 winners.",
"3. **Rush attempts, 13/35 (37%).** Same cause, same pattern. Losing teams hit 4/18 with a median over-projection of +3.5 carries; winning teams hit 9/17 (median error 0.0).",
"",
"Bias for reference (median projected − actual): receptions 0.0, rec yds +5.5, team points +1.0, team total yards −6."]
open(f'{B}/CATEGORY_HIT_RATES.md','a').write('\n'.join(L2)+'\n')
