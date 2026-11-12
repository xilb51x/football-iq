"""Week 7 TNF review (NE @ CHI, Thu Oct 22 2026, ESPN event 401873010). No model changes.
Reuses the Week 6 final-review scorer (full_review_w6 / final_review_w6) unchanged: same parser, same tolerances
(LOG.md + provisional), same PPR formula, same blank verdict rule. Only the ESPN cache dir and the game list differ.
Version scored: week7/THRESHOLDS.md NE@CHI block = post-inactives 18:56 ET build (identical to week7_window_tnf/ and
audit_bak/window_20261022_185643/ snapshots; this is what MESSAGE.md / James received).
Would-be numbers for blanks: root VP.pkl/US.pkl (match the published TNF medians); minor-role blanks with no VP row use
the 'about X catches, Y yds projected' numbers printed in the blank reason.
Outputs: w7tnf/lines.csv, week7_tracking.csv (week6_tracking.csv schema), printed summary."""
import sys,re,json,csv,pickle,os
if '--rule' in sys.argv: os.environ['GRADE_RULE']=sys.argv[sys.argv.index('--rule')+1]  # james (default) | tolerance
sys.path.insert(0,'/workspace/football/backtest')
import full_review_w6 as fr
import final_review_w6 as fw
B=fr.B;F=fr.F
fr.W=f'{B}/w7tnf/espn'
EID='401873010';A,H='NE','CHI'
G=fr.parse(f'{F}/week7/THRESHOLDS.md')[(A,H)]
W_=fw.loadW(F)
bx=fw.box(EID)
R=fw.score(G,bx,W_)
import grading;grading.regrade(R)  # market_close removed: betting data barred by James (Oct 27 2026); margin/total graded vs our own numbers  # hit_rule per GRADE_RULE
# minor-role blanks with no VP row: use the printed 'about X catches, Y yds'
for r in R:
    if r['kind']=='blank' and r.get('bn',0)==0:
        m=re.search(r'about ([\d.]+) catches, (\d+) yds',r['line'])
        if not m: continue
        q=bx['P'].get((r['team'],fr.norm(r['who'])))
        if q is None:
            r['actual']='no stat in ESPN box (participation not confirmed)';r['verdict']='justified (no stat / did not play)';continue
        wr=int(round(float(m.group(1))));wy=fr.r5(float(m.group(2)))
        ar=q.get('receptions',0);ay=q.get('rec yds',0)
        h1=fr.judge('receptions',wr,ar);h2=fr.judge('rec yds',wy,ay);hits=h1+h2
        r['actual']=f"receptions {ar} (would-be {wr}, {'would hit' if h1 else 'would miss'}); rec yds {ay} (would-be {wy}, {'would hit' if h2 else 'would miss'})"
        r['verdict']='missed opportunity' if hits*2>=2 and hits>0 else 'justified (volatile result)';r['bh']=hits;r['bn']=2
pickle.dump((R,bx),open(f'{B}/w7tnf/res.pkl','wb'))
with open(f'{B}/w7tnf/lines.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['team','line','cat','kind','pred','act','err','hit','actual','verdict'])
    for r in R: w.writerow([r['team'] or 'game',r['line'],r['cat'],r['kind'],r.get('pred',''),r.get('act',''),r.get('err',''),'' if r['hit'] is None else r['hit'],r['actual'],r['verdict']])
# tracking rows: same schema/conventions as week6_tracking.csv (LOG.md categories + winner only; margin home-signed;
# who = team abbr for game/team rows, 'Name (TEAM)' for players). Full line set incl. provisional/picks/blanks: w7tnf/lines.csv
run='2026-10-23 12:48 ET';src='ESPN summary box score';ver='post_inactives'
with open(f'{B}/week7_tracking.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['run','source','ver','game','cat','who','pred','act','err','hit'])
    for r in R:
        if r['kind']!='pub' or r['hit'] is None or (r['cat'] not in fr.LOGTOL and r['cat']!='winner'): continue
        if r['cat']=='winner': who=r['pred']
        elif r['cat'] in('margin','total'): who=f'{A}@{H}'
        elif r.get('who'): who=f"{r['who']} ({r['team']})"
        else: who=r['team']
        w.writerow([run,src,ver,f'{A}@{H}',r['cat'],who,r.get('pred',''),r.get('act',''),'' if r['cat']=='winner' else r.get('err',''),r['hit']])
for r in R: print(fr.fmt(r))
pub=[r for r in R if r['kind']=='pub' and r['hit'] is not None]
LOGC=set(fr.LOGTOL);PROVC=set(fr.PROV)
g=lambda S:(sum(r['hit'] for r in S),len(S))
print('ALL',g(pub),'LOG',g([r for r in pub if r['cat'] in LOGC]),'PROV',g([r for r in pub if r['cat'] in PROVC]),'PICK',g([r for r in pub if r['cat'] not in LOGC|PROVC]))
print('box lc',bx['lc'],'ls',bx['ls'],'T',bx['T'])
