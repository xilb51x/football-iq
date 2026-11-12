"""Week 7 MNF (DAL@PHI, ESPN 401873009) review, Oct 27 2026 ~12:10 AM ET. Same scorer as review_w7_snf_late.py (full_review_w6 / final_review_w6),
graded with grading.py James's rule (actual >= published floor = HIT). Read-only on week7/.
Version graded: week7/THRESHOLDS.md DAL@PHI block = 6:55 PM ET mnf window rebuild (asserted identical to week7_build_mnf/THRESHOLDS.md).
Lines are floor / prediction / ceiling. Three views: 'floor' (graded), 'pred' and 'ceil' (informative: same line with that number substituted).
Usage: review_w7_mnf.py [--append 'RUN LABEL']  (appends FLOOR-view rows only, ver=post_inactives, like earlier reviews)."""
import sys,re,csv,pickle,os,json
sys.path.insert(0,'/workspace/football/backtest')
import full_review_w6 as fr
import final_review_w6 as fw
import grading
for _k,_v in {'DAL':'Dallas','PHI':'Philadelphia'}.items():
    fr.TN.setdefault(_k,_v);fr.N2T.setdefault(_v,_k)
B=fr.B;F=fr.F
A,H,EID='DAL','PHI','401873009'
TRIP=re.compile(r'^(.+?): (.+?) floor (\d+) / prediction (\d+) / ceiling (\d+)')
def blocks(path):
    """raw bullets of the DAL@PHI block, tagged with team, for the three views"""
    out=[];team=None;on=False
    for l in open(path):
        l=l.rstrip('\n')
        if l.startswith('## '): on=('Dallas Cowboys at Philadelphia Eagles' in l);continue
        if not on: continue
        m=re.match(r'\*\*(.+)\*\*$',l.strip())
        if m and m.group(1) in fr.N2T: team=fr.N2T[m.group(1)];continue
        if l.startswith('- '): out.append((team,l[2:]))
    return out
raw=blocks(f'{F}/week7/THRESHOLDS.md');assert raw==blocks(f'{F}/week7_build_mnf/THRESHOLDS.md'),'week7 block differs from build_mnf'
def view(i):
    G=[]
    for team,b in raw:
        m=TRIP.match(grading.strip_flag(b))
        if m:
            fl=grading.floor_form(b)
            v=m.group(3+i)
            nb=re.sub(r'^(.+?) (\d+) ',lambda mm:f'{mm.group(1)} {v} ',fl,count=1)
            nb=nb.replace(' 1 receptions',' 1 reception')
            if v!='1': nb=re.sub(r' (\d+) reception$',r' \1 receptions',nb)
            G.append((team,nb))
        else: G.append((team,grading.floor_form(b)))
    return G
GW=fr.parse(f'{F}/week7/THRESHOLDS.md');assert GW[(A,H)]==view(0),'floor view != parser'
W0=fw.loadW(F)
W_={k:dict(v) for k,v in W0.items() if k[0] not in (A,H)}
for k in [k for k in W0 if k[0] in (A,H)]:
    W_[k]={st:v for st,v in W0[k].items() if st in ('fantasy points','longest rush','longest reception')}
MDRE=re.compile(r'^\| (.+?) \(('+A+'|'+H+r')\) \| (pass att|completions|pass yds|rush att|rush yds|receptions|rec yds|rush\+rec yds) \| [-\d.]+ \| ([-\d.]+) \|')
for ln in open(f'{F}/week7/{A}_at_{H}.md'):
    m=MDRE.match(ln)
    if m: W_.setdefault((m.group(2),m.group(1)),{})[m.group(3)]=float(m.group(4))
fr.W=f'{B}/w7_mnf/espn'
d=json.load(open(f'{fr.W}/{EID}.json'));assert d['header']['competitions'][0]['status']['type'].get('completed')
bx=fw.box(EID);res={}
for i,vn in enumerate(('floor','pred','ceil')):
    R=fw.score(view(i),bx,W_)
    for r in R:
        if r['kind']=='blank' and r.get('bn',0)==0:
            m=re.search(r'about ([\d.]+) catches, (\d+) yds',r['line'])
            if not m: continue
            q=bx['P'].get((r['team'],fr.norm(r['who']))) if r.get('who') else None
            if q is None: r['actual']='no stat in ESPN box (participation not confirmed)';r['verdict']='justified (no stat / did not play)';continue
            wr=int(round(float(m.group(1))));wy=fr.r5(float(m.group(2)));ar=q.get('receptions',0);ay=q.get('rec yds',0);h1=int(ar>=wr);h2=int(ay>=wy)
            r['actual']=f"receptions {ar} (would-be {wr}, {'would hit' if h1 else 'would miss'}); rec yds {ay} (would-be {wy}, {'would hit' if h2 else 'would miss'})"
            r['verdict']='missed opportunity' if h1+h2==2 else 'justified (volatile result)';r['bh']=h1+h2;r['bn']=2
    grading.regrade(R,'james');res[vn]=R
assert len(res['floor'])==len(res['pred'])==len(res['ceil'])
os.makedirs(f'{B}/w7_mnf',exist_ok=True)
pickle.dump((res,bx),open(f'{B}/w7_mnf/res.pkl','wb'))
with open(f'{B}/w7_mnf/lines.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['game','team','line_floor','cat','kind','pred_floor','pred_pred','pred_ceil','act','hit_floor','hit_pred','hit_ceil','mt_direction','mt_tol7','actual','verdict'])
    for r,p,c in zip(res['floor'],res['pred'],res['ceil']):
        hr=lambda x:'' if x['hit_rule'] is None else x['hit_rule']
        w.writerow([f'{A}@{H}',r['team'] or 'game',r['line'],r['cat'],r['kind'],r.get('pred',''),p.get('pred',''),c.get('pred',''),r.get('act',''),hr(r),hr(p),hr(c),
                    '' if r['hit_dir'] is None else r['hit_dir'],'' if r['hit_tol7'] is None else r['hit_tol7'],r['actual'],r['verdict']])
if '--append' in sys.argv:
    rows=list(csv.DictReader(open(f'{B}/week7_tracking.csv')));have={t['game'] for t in rows}
    run=sys.argv[sys.argv.index('--append')+1];src='ESPN summary box score';ver='post_inactives'
    if f'{A}@{H}' in have: print('already present, skipped');sys.exit()
    n=0
    with open(f'{B}/week7_tracking.csv','a',newline='') as f:
        w=csv.writer(f)
        for r in res['floor']:
            if r['kind']!='pub' or r['hit'] is None or (r['cat'] not in fr.LOGTOL and r['cat']!='winner'): continue
            if r['cat']=='winner': who=r['pred']
            elif r['cat'] in('margin','total'): who=f'{A}@{H}'
            elif r.get('who'): who=f"{r['who']} ({r['team']})"
            else: who=r['team']
            w.writerow([run,src,ver,f'{A}@{H}',r['cat'],who,r.get('pred',''),r.get('act',''),'' if r['cat']=='winner' else r.get('err',''),r['hit'],'' if r['hit_rule'] is None else r['hit_rule']]);n+=1
    print('appended',n)
print('graded',len(res['floor']))
