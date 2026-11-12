"""Week 7 PIT @ NO review (Paris, Sun Oct 25 2026 9:30 AM ET, ESPN event 401873011). No model changes; read-only on week7/.
Same scorer as review_w7tnf.py (full_review_w6 / final_review_w6 unchanged), graded with grading.py James's rule.
Version scored: audit_bak/window_20261025_113816/THRESHOLDS.md PIT@NO block = 8:13 AM ET Oct 25 post-inactives build
(byte-identical to the PIT@NO block in current week7/THRESHOLDS.md; PIT_at_NO.md mtime 08:13).
Would-be numbers for blanks: PIT/NO medians taken from the 8:13 snapshot audit_bak/window_20261025_113816/PIT_at_NO.md
(root VP.pkl is the 11:39 rebuild, which already dropped CJ Donaldson after his in-game shoulder injury, so it is NOT the scored version),
minor-role blanks use the printed 'about X catches, Y yds'.
Outputs: w7pitno/res.pkl, w7pitno/lines.csv; appends PIT@NO rows to week7_tracking.csv (run only once; guarded)."""
import sys,re,csv,pickle,os
sys.path.insert(0,'/workspace/football/backtest')
import full_review_w6 as fr
import final_review_w6 as fw
import grading
B=fr.B;F=fr.F
fr.W=f'{B}/w7pitno/espn'
EID='401873011';A,H='PIT','NO'
SRC=f'{F}/audit_bak/window_20261025_113816/THRESHOLDS.md'
G=fr.parse(SRC)[(A,H)]
assert G==fr.parse(f'{F}/week7/THRESHOLDS.md')[(A,H)], 'published block differs from snapshot'
W_=fw.loadW(F)
for k in [k for k in W_ if k[0] in (A,H)]:
    for st in list(W_[k]):
        if st not in ('fantasy points','longest rush','longest reception'): del W_[k][st]
MDRE=re.compile(r'^\| (.+?) \((PIT|NO)\) \| (pass att|completions|pass yds|rush att|rush yds|receptions|rec yds|rush\+rec yds) \| [-\d.]+ \| ([-\d.]+) \|')
for ln in open(f'{F}/audit_bak/window_20261025_113816/PIT_at_NO.md'):
    m=MDRE.match(ln)
    if m: W_.setdefault((m.group(2),m.group(1)),{})[m.group(3)]=float(m.group(4))
bx=fw.box(EID)
R=fw.score(G,bx,W_)
for r in R:
    if r['kind']=='blank' and r.get('bn',0)==0:
        m=re.search(r'about ([\d.]+) catches, (\d+) yds',r['line'])
        if not m: continue
        q=bx['P'].get((r['team'],fr.norm(r['who']))) if r.get('who') else None
        if q is None:
            r['actual']='no stat in ESPN box (participation not confirmed)';r['verdict']='justified (no stat / did not play)';continue
        wr=int(round(float(m.group(1))));wy=fr.r5(float(m.group(2)))
        ar=q.get('receptions',0);ay=q.get('rec yds',0)
        h1=int(ar>=wr);h2=int(ay>=wy);hits=h1+h2
        r['actual']=f"receptions {ar} (would-be {wr}, {'would hit' if h1 else 'would miss'}); rec yds {ay} (would-be {wy}, {'would hit' if h2 else 'would miss'})"
        r['verdict']='missed opportunity' if hits==2 else 'justified (volatile result)';r['bh']=hits;r['bn']=2
grading.regrade(R,'james')
pickle.dump((R,bx),open(f'{B}/w7pitno/res.pkl','wb'))
with open(f'{B}/w7pitno/lines.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['team','line','cat','kind','pred','act','hit_tolerance','hit_james','mt_direction','mt_tol7','actual','verdict'])
    for r in R: w.writerow([r['team'] or 'game',r['line'],r['cat'],r['kind'],r.get('pred',''),r.get('act',''),'' if r['hit'] is None else r['hit'],'' if r['hit_rule'] is None else r['hit_rule'],'' if r['hit_dir'] is None else r['hit_dir'],'' if r['hit_tol7'] is None else r['hit_tol7'],r['actual'],r['verdict']])
if '--append' in sys.argv:
    rows=list(csv.DictReader(open(f'{B}/week7_tracking.csv')))
    assert not any(t['game']==f'{A}@{H}' for t in rows),'PIT@NO rows already present'
    run=sys.argv[sys.argv.index('--append')+1];src='ESPN summary box score';ver='post_inactives'
    with open(f'{B}/week7_tracking.csv','a',newline='') as f:
        w=csv.writer(f)
        for r in R:
            if r['kind']!='pub' or r['hit'] is None or (r['cat'] not in fr.LOGTOL and r['cat']!='winner'): continue
            if r['cat']=='winner': who=r['pred']
            elif r['cat'] in('margin','total'): who=f'{A}@{H}'
            elif r.get('who'): who=f"{r['who']} ({r['team']})"
            else: who=r['team']
            w.writerow([run,src,ver,f'{A}@{H}',r['cat'],who,r.get('pred',''),r.get('act',''),'' if r['cat']=='winner' else r.get('err',''),r['hit'],'' if r['hit_rule'] is None else r['hit_rule']])
for r in R: print(r['kind'],r['cat'],'|',r['line'][:70],'| pred',r.get('pred'),'act',r.get('act'),'| hit_tol',r['hit'],'james',r['hit_rule'],'|',str(r['actual'])[:90],'|',r['verdict'])
print('ls',bx['ls'],'sc',bx['sc'],'T',bx['T'])
