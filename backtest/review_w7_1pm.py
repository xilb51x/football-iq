"""Week 7 1 PM window review (Sun Oct 25 2026). Same scorer as review_w7pitno.py, graded with grading.py James's rule. Read-only on week7/.
Version scored: the 11:39 AM ET window rebuild (post-inactives) = audit_bak/window_20261025_150201/THRESHOLDS.md (backup of week7/ taken at 15:02 just
before the late-window merge; the 1 PM per-game files there have mtime 11:39 and are byte-identical to week7/). NOTE: this is the pre-conservative
version (conservative publishing went live 2:58 PM ET), i.e. calibrated medians.
Would-be numbers for blanks from the 11:39 per-game files. Usage: review_w7_1pm.py [--append 'RUN LABEL']. Outputs w7_1pm/res.pkl, w7_1pm/lines.csv."""
import sys,re,csv,pickle,os,json
sys.path.insert(0,'/workspace/football/backtest')
import full_review_w6 as fr
import final_review_w6 as fw
import grading
for _k,_v in {'CIN':'Cincinnati','DEN':'Denver','DET':'Detroit','MIA':'Miami','MIN':'Minnesota','SEA':'Seattle'}.items():
    fr.TN.setdefault(_k,_v);fr.N2T.setdefault(_v,_k)
B=fr.B;F=fr.F
fr.W=f'{B}/w7_1pm/espn'
SNAP=f'{F}/audit_bak/window_20261025_150201'
GAMES=[('SF','ATL','401873017'),('CLE','TEN','401873013'),('IND','MIN','401873014'),('MIA','NYJ','401873015'),('TB','CAR','401873018'),('CIN','BAL','401873012'),('NYG','HOU','401873016')]
GP=fr.parse(f'{SNAP}/THRESHOLDS.md');GW=fr.parse(f'{F}/week7/THRESHOLDS.md')
W0=fw.loadW(F)
ALL={};done=[]
for A,H,EID in GAMES:
    if not os.path.exists(f'{fr.W}/{EID}.json'): print('skip (no final json)',A,H);continue
    d=json.load(open(f'{fr.W}/{EID}.json'))
    if not d['header']['competitions'][0]['status']['type'].get('completed'): print('skip (not final)',A,H);continue
    G=GP[(A,H)];assert G==GW[(A,H)],f'{A}@{H} published block differs from week7'
    W_={k:dict(v) for k,v in W0.items() if k[0] not in (A,H)}
    for k in [k for k in W0 if k[0] in (A,H)]:
        W_[k]={st:v for st,v in W0[k].items() if st in ('fantasy points','longest rush','longest reception')}
    MDRE=re.compile(r'^\| (.+?) \(('+A+'|'+H+r')\) \| (pass att|completions|pass yds|rush att|rush yds|receptions|rec yds|rush\+rec yds) \| [-\d.]+ \| ([-\d.]+) \|')
    for ln in open(f'{SNAP}/{A}_at_{H}.md'):
        m=MDRE.match(ln)
        if m: W_.setdefault((m.group(2),m.group(1)),{})[m.group(3)]=float(m.group(4))
    bx=fw.box(EID);R=fw.score(G,bx,W_)
    for r in R:
        if r['kind']=='blank' and r.get('bn',0)==0:
            m=re.search(r'about ([\d.]+) catches, (\d+) yds',r['line'])
            if not m: continue
            q=bx['P'].get((r['team'],fr.norm(r['who']))) if r.get('who') else None
            if q is None:
                r['actual']='no stat in ESPN box (participation not confirmed)';r['verdict']='justified (no stat / did not play)';continue
            wr=int(round(float(m.group(1))));wy=fr.r5(float(m.group(2)))
            ar=q.get('receptions',0);ay=q.get('rec yds',0);h1=int(ar>=wr);h2=int(ay>=wy);hits=h1+h2
            r['actual']=f"receptions {ar} (would-be {wr}, {'would hit' if h1 else 'would miss'}); rec yds {ay} (would-be {wy}, {'would hit' if h2 else 'would miss'})"
            r['verdict']='missed opportunity' if hits==2 else 'justified (volatile result)';r['bh']=hits;r['bn']=2
    grading.regrade(R,'james');ALL[(A,H)]=(R,bx);done.append((A,H))
pickle.dump(ALL,open(f'{B}/w7_1pm/res.pkl','wb'))
with open(f'{B}/w7_1pm/lines.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['game','team','line','cat','kind','pred','act','hit_tolerance','hit_james','mt_direction','mt_tol7','actual','verdict'])
    for (A,H),(R,bx) in ALL.items():
        for r in R: w.writerow([f'{A}@{H}',r['team'] or 'game',r['line'],r['cat'],r['kind'],r.get('pred',''),r.get('act',''),'' if r['hit'] is None else r['hit'],'' if r['hit_rule'] is None else r['hit_rule'],'' if r['hit_dir'] is None else r['hit_dir'],'' if r['hit_tol7'] is None else r['hit_tol7'],r['actual'],r['verdict']])
if '--append' in sys.argv:
    rows=list(csv.DictReader(open(f'{B}/week7_tracking.csv')));have={t['game'] for t in rows}
    run=sys.argv[sys.argv.index('--append')+1];src='ESPN summary box score';ver='post_inactives'
    with open(f'{B}/week7_tracking.csv','a',newline='') as f:
        w=csv.writer(f)
        for (A,H),(R,bx) in ALL.items():
            if f'{A}@{H}' in have: print('already present, skipped',A,H);continue
            for r in R:
                if r['kind']!='pub' or r['hit'] is None or (r['cat'] not in fr.LOGTOL and r['cat']!='winner'): continue
                if r['cat']=='winner': who=r['pred']
                elif r['cat'] in('margin','total'): who=f'{A}@{H}'
                elif r.get('who'): who=f"{r['who']} ({r['team']})"
                else: who=r['team']
                w.writerow([run,src,ver,f'{A}@{H}',r['cat'],who,r.get('pred',''),r.get('act',''),'' if r['cat']=='winner' else r.get('err',''),r['hit'],'' if r['hit_rule'] is None else r['hit_rule']])
print('graded',done)
