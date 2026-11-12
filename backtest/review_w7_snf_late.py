"""Week 7 SNF (KC@SEA, 401873022) + late window (DEN@ARI 401873019, GB@DET 401873020, LA@LV 401873021) review, Oct 26 2026.
Same scorer as review_w7_1pm.py / review_w7pitno.py (full_review_w6 / final_review_w6 unchanged), graded with grading.py James's rule.
Read-only on week7/. Versions scored (both conservative-publishing builds):
  SNF : week7/THRESHOLDS.md KC@SEA block = 7:02 PM ET snf window rebuild (identical to week7_build_snf/THRESHOLDS.md); medians week7_build_snf/PUBLISHED_MEDIANS.md
  LATE: week7/THRESHOLDS.md DEN@ARI, GB@DET, LA@LV blocks = 3:02 PM ET late window rebuild (identical to week7_build_late/THRESHOLDS.md); medians week7_build_late/PUBLISHED_MEDIANS.md
Two views: 'floor' = published conservative numbers; 'median' = same lines with the model median substituted (lines absent from
PUBLISHED_MEDIANS.md were published at the median, so unchanged). Picks / winner / margin / total are identical in both views.
Usage: review_w7_snf_late.py [--append 'RUN LABEL']  (appends FLOOR-view rows only, ver=post_inactives, like earlier reviews)."""
import sys,re,csv,pickle,os,json
sys.path.insert(0,'/workspace/football/backtest')
import full_review_w6 as fr
import final_review_w6 as fw
import grading
for _k,_v in {'CIN':'Cincinnati','DEN':'Denver','DET':'Detroit','MIA':'Miami','MIN':'Minnesota','SEA':'Seattle'}.items():
    fr.TN.setdefault(_k,_v);fr.N2T.setdefault(_v,_k)
B=fr.B;F=fr.F
GAMES=[('KC','SEA','401873022','snf'),('DEN','ARI','401873019','late'),('GB','DET','401873020','late'),('LA','LV','401873021','late')]
GW=fr.parse(f'{F}/week7/THRESHOLDS.md')
W0=fw.loadW(F)
def meds(path):
    M={}
    for l in open(path):
        p=l.rstrip('\n')[2:].split(' | ')
        if len(p)<5 or not p[0].startswith(('Sun','Mon')): continue
        line=p[2];m=re.match(r'model ([\d.]+)',p[3])
        if m: M[line]=float(m.group(1))
    return M
def to_median(G,M):
    out=[];n=0
    for team,b in G:
        if b in M:
            v=M[b];vs=str(int(v)) if v==int(v) else str(v)
            nb=re.sub(r'^(.+?) ([\d.]+) ', lambda m:f'{m.group(1)} {vs} ',b,count=1)
            # singular/plural noun fix so the parser regex still matches
            nb=nb.replace(' 1 receptions',' 1 reception')
            out.append((team,nb));n+=1
        else: out.append((team,b))
    return out,n
ALL={}
for A,H,EID,win in GAMES:
    fr.W=f'{B}/w7_{win}/espn'
    d=json.load(open(f'{fr.W}/{EID}.json'))
    if not d['header']['competitions'][0]['status']['type'].get('completed'): print('skip (not final)',A,H);continue
    G=GW[(A,H)];Gb=fr.parse(f'{F}/week7_build_{win}/THRESHOLDS.md')[(A,H)];assert G==Gb,f'{A}@{H} week7 block differs from build_{win}'
    M=meds(f'{F}/week7_build_{win}/PUBLISHED_MEDIANS.md');Gm,nsub=to_median(G,M)
    W_={k:dict(v) for k,v in W0.items() if k[0] not in (A,H)}
    for k in [k for k in W0 if k[0] in (A,H)]:
        W_[k]={st:v for st,v in W0[k].items() if st in ('fantasy points','longest rush','longest reception')}
    MDRE=re.compile(r'^\| (.+?) \(('+A+'|'+H+r')\) \| (pass att|completions|pass yds|rush att|rush yds|receptions|rec yds|rush\+rec yds) \| [-\d.]+ \| ([-\d.]+) \|')
    for ln in open(f'{F}/week7/{A}_at_{H}.md'):
        m=MDRE.match(ln)
        if m: W_.setdefault((m.group(2),m.group(1)),{})[m.group(3)]=float(m.group(4))
    bx=fw.box(EID);res={}
    for view,GG in (('floor',G),('median',Gm)):
        R=fw.score(GG,bx,W_)
        for r in R:
            if r['kind']=='blank' and r.get('bn',0)==0:
                m=re.search(r'about ([\d.]+) catches, (\d+) yds',r['line'])
                if not m: continue
                q=bx['P'].get((r['team'],fr.norm(r['who']))) if r.get('who') else None
                if q is None: r['actual']='no stat in ESPN box (participation not confirmed)';r['verdict']='justified (no stat / did not play)';continue
                wr=int(round(float(m.group(1))));wy=fr.r5(float(m.group(2)));ar=q.get('receptions',0);ay=q.get('rec yds',0);h1=int(ar>=wr);h2=int(ay>=wy)
                r['actual']=f"receptions {ar} (would-be {wr}, {'would hit' if h1 else 'would miss'}); rec yds {ay} (would-be {wy}, {'would hit' if h2 else 'would miss'})"
                r['verdict']='missed opportunity' if h1+h2==2 else 'justified (volatile result)';r['bh']=h1+h2;r['bn']=2
        grading.regrade(R,'james');res[view]=R
    assert len(res['floor'])==len(res['median'])
    ALL[(A,H)]=(res,bx,nsub,len(M));print(A,H,'median substitutions',nsub)
pickle.dump(ALL,open(f'{B}/w7_snf/res.pkl','wb'))
with open(f'{B}/w7_snf/lines.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['game','team','line_floor','line_median','cat','kind','pred_floor','pred_median','act','hit_floor','hit_median','mt_direction','mt_tol7','actual','verdict'])
    for (A,H),(res,bx,_,_) in ALL.items():
        for r,s in zip(res['floor'],res['median']):
            w.writerow([f'{A}@{H}',r['team'] or 'game',r['line'],s['line'],r['cat'],r['kind'],r.get('pred',''),s.get('pred',''),r.get('act',''),
                        '' if r['hit_rule'] is None else r['hit_rule'],'' if s['hit_rule'] is None else s['hit_rule'],
                        '' if r['hit_dir'] is None else r['hit_dir'],'' if r['hit_tol7'] is None else r['hit_tol7'],r['actual'],r['verdict']])
if '--append' in sys.argv:
    rows=list(csv.DictReader(open(f'{B}/week7_tracking.csv')));have={t['game'] for t in rows}
    run=sys.argv[sys.argv.index('--append')+1];src='ESPN summary box score';ver='post_inactives'
    with open(f'{B}/week7_tracking.csv','a',newline='') as f:
        w=csv.writer(f)
        for (A,H),(res,bx,_,_) in ALL.items():
            if f'{A}@{H}' in have: print('already present, skipped',A,H);continue
            for r in res['floor']:
                if r['kind']!='pub' or r['hit'] is None or (r['cat'] not in fr.LOGTOL and r['cat']!='winner'): continue
                if r['cat']=='winner': who=r['pred']
                elif r['cat'] in('margin','total'): who=f'{A}@{H}'
                elif r.get('who'): who=f"{r['who']} ({r['team']})"
                else: who=r['team']
                w.writerow([run,src,ver,f'{A}@{H}',r['cat'],who,r.get('pred',''),r.get('act',''),'' if r['cat']=='winner' else r.get('err',''),r['hit'],'' if r['hit_rule'] is None else r['hit_rule']])
            print('appended',A,H)
print('graded',list(ALL))
