"""Re-grade stored review results with grading.py (default James's rule) without re-parsing published files.
W7 TNF: w7tnf/res.pkl . W6: w6final/res.pkl, version shown per game in WEEK6_FINAL_REVIEW.md
(HOU@JAX frozen, WAS@SF mnf_final, others post). Writes w7tnf/lines_james.csv,
w6final/lines_james.csv, w7tnf/james.pkl; adds hit_james to week7_tracking.csv."""
import sys,csv,pickle,copy,collections
sys.path.insert(0,'/workspace/football/backtest')
import grading as g, full_review_w6 as fr  # LOWER PROBABILITY flag Oct 26 2026: g.strip_flag drops any display-only ' \u25bd' tag from stored line text
B='/workspace/football/backtest'
def tally(R,key):
    out=collections.OrderedDict()
    for grp in ('stat','pick','margin_total'):
        S=[r for r in R if r.get(key) is not None and (('margin_total' if r['cat'] in g.MT_CATS else 'pick' if g.is_pick(r['cat']) else 'stat')==grp)]
        out[grp]=(sum(r[key] for r in S),len(S))
    out['all']=(sum(v[0] for v in out.values()),sum(v[1] for v in out.values()));return out
# ---- W7 TNF
R,bx=pickle.load(open(f'{B}/w7tnf/res.pkl','rb'));R=copy.deepcopy(R)
M7=None  # Oct 23 correction: margin/total vs model projections
for r in R: r['hit_old']=r['hit']
g.regrade(R,'james',include_dropped=True)
# old tally in same buckets
for r in R: r['hit_oldc']=r['hit'] if (r.get('kind')=='pub') else None
T7n=tally(R,'hit_rule');T7o=tally(R,'hit_oldc')
pickle.dump((R,M7,T7n,T7o),open(f'{B}/w7tnf/james.pkl','wb'))
with open(f'{B}/w7tnf/lines_james.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['team','line','cat','kind','pred','act','hit_tolerance','hit_james','mt_direction','mt_tol7'])
    for r in R: w.writerow([r['team'] or 'game',g.strip_flag(r['line']),r['cat'],r['kind'],r.get('pred',''),r.get('act',''),'' if r['hit_old'] is None else r['hit_old'],'' if r['hit_rule'] is None else r['hit_rule'],'' if r['hit_dir'] is None else r['hit_dir'],'' if r['hit_tol7'] is None else r['hit_tol7']])
# tracking csv: add hit_james column
rows=list(csv.DictReader(open(f'{B}/week7_tracking.csv')))
fld=[k for k in rows[0].keys() if k!='hit_james']+['hit_james']
for t in rows:
    c=t['cat']
    if c=='winner': t['hit_james']=t['hit']
    elif c=='margin': t['hit_james']=g.margin_dir(t['pred'],t['act'])  # direction vs model's own margin (default); tol7 version = old hit
    elif c=='total': t['hit_james']=g.total_dir(t['pred'],t['act'])
    else: t['hit_james']=int(float(t['act'])>=float(t['pred']))
with open(f'{B}/week7_tracking.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fld);w.writeheader();[w.writerow(t) for t in rows]
# ---- W6
R6=pickle.load(open(f'{B}/w6final/res.pkl','rb'));W6=[];M6={}
import final_review_w6 as fw
for a,h,eid,ko in fw.GAMES:
    ver='frozen' if (a,h)==('HOU','JAX') else 'mnf_final' if (a,h)==('WAS','SF') else 'post'
    rr=copy.deepcopy(R6.get((ver,a,h)) or [])
    for r in rr: r['game']=f'{a}@{h}';r['ver']=ver;r['hit_oldc']=r['hit'] if r.get('kind')=='pub' else None
    g.regrade(rr,'james',include_dropped=True);W6+=rr
T6n=tally(W6,'hit_rule');T6o=tally(W6,'hit_oldc')
with open(f'{B}/w6final/lines_james.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['game','ver','team','line','cat','kind','pred','act','hit_tolerance','hit_james','mt_direction','mt_tol7'])
    for r in W6: w.writerow([r['game'],r['ver'],r['team'] or 'game',g.strip_flag(r['line']),r['cat'],r['kind'],r.get('pred',''),r.get('act',''),'' if r['hit_oldc'] is None else r['hit_oldc'],'' if r['hit_rule'] is None else r['hit_rule'],'' if r['hit_dir'] is None else r['hit_dir'],'' if r['hit_tol7'] is None else r['hit_tol7']])
pickle.dump((W6,M6,T6n,T6o),open(f'{B}/w6final/james.pkl','wb'))
print('W7 new',dict(T7n));print('W7 old',dict(T7o))
print('W6 new',dict(T6n));print('W6 old',dict(T6o))
