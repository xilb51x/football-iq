"""Render WEEK7_TNF_REVIEW.md tables from w7tnf/res.pkl (built by review_w7tnf.py). No model changes."""
import pickle,sys
sys.path.insert(0,'/workspace/football/backtest')
import full_review_w6 as fr
import final_review_w6  # registers longest completion (prov ±10)
R,bx=pickle.load(open('/workspace/football/backtest/w7tnf/res.pkl','rb'))
LOGC=set(fr.LOGTOL);PROVC=set(fr.PROV)
def grp(r): return 'LOG.md' if (r['cat'] in LOGC or r['cat']=='winner') and r['cat']!='winner' else ('provisional' if r['cat'] in PROVC else 'pick right/wrong')
out=[]
sec=None
for r in R:
    s='Game' if r['team'] is None else {'NE':'New England Patriots','CHI':'Chicago Bears'}[r['team']]
    if r['cat'] in ('anytime TD',): s='Anytime TD'
    if s!=sec: out.append(f'\n**{s}**');sec=s
    line=fr.fmt(r)
    if r['cat']=='winner': line=line.replace('Winning margin: ','Winner (straight up): ',1)
    out.append('- '+line)
LIST='\n'.join(out)
# side-by-side table
def num(v):
    if v is None or v=='': return ''
    if isinstance(v,float): return f'{v:g}'
    return str(v)
rows=['| side | line | projected | actual | error (proj−act) | result | tolerance |','|---|---|---|---|---|---|---|']
for r in R:
    side=r['team'] or 'game'
    if r['kind']=='pub':
        if r['cat'] in LOGC: tol=f"±{fr.LOGTOL[r['cat']]:g}"
        elif r['cat'] in PROVC: tol=f"±{fr.PROV[r['cat']]:g} (prov.)"
        else: tol='pick'
        who=r.get('who') or ''
        lab=(f"{who} {r['cat']}" if who else r['line'].split(':')[0] if ':' in r['line'] else r['cat'])
        if r['cat']=='winner': lab='winner'
        if r['cat']=='margin': lab='margin (CHI +)'
        if r['team'] and not who: lab=r['cat']
        p=num(r.get('pred')) if r['cat'] not in('winner',) else r['pred']
        if r['cat'] not in LOGC|PROVC and r['cat']!='winner': p=r['line'].split(':',1)[-1].strip() if ':' in r['line'] else r['line']
        a=num(r.get('act')) if r['cat'] in LOGC|PROVC else r['actual']
        rows.append(f"| {side} | {lab} | {p} | {a} | {num(r.get('err'))} | {'HIT' if r['hit'] else 'miss'} | {tol} |")
    else:
        rows.append(f"| {side} | {r['line'].split(':')[0]} | blank | {r['actual']} | | {r['verdict']} | not counted |")
TABLE='\n'.join(rows)
# category totals
from collections import OrderedDict
C=OrderedDict()
for r in R:
    if r['kind']!='pub' or r['hit'] is None: continue
    g='game' if r['team'] is None and r['cat']!='anytime TD' else ('player' if r.get('who') or r['cat']=='anytime TD' else 'team')
    k=(g,r['cat']);C.setdefault(k,[0,0]);C[k][0]+=r['hit'];C[k][1]+=1
ct=['| group | stat | hits | tolerance |','|---|---|---|---|']
pc=lambda h,n:f'{h}/{n} ({100*h/n:.0f}%)'
for (g,c),(h,n) in C.items():
    tol='LOG.md' if c in LOGC or c=='winner' else ('provisional' if c in PROVC else 'pick right/wrong')
    ct.append(f'| {g} | {c} | {pc(h,n)} | {tol} |')
pub=[r for r in R if r['kind']=='pub' and r['hit'] is not None]
S=lambda f:(sum(r['hit'] for r in pub if f(r)),sum(1 for r in pub if f(r)))
isgame=lambda r:r['team'] is None and r['cat']!='anytime TD'
grps=[('Game-level lines (incl. winner/margin/total)',isgame),('Team lines',lambda r:r['team'] is not None and not r.get('who')),('Player lines (incl. anytime TD)',lambda r:not isgame(r) and (r.get('who') or r['cat']=='anytime TD')),
('LOG-tolerance numeric lines',lambda r:r['cat'] in LOGC),('Provisional-tolerance lines',lambda r:r['cat'] in PROVC),('Pick lines (incl. winner)',lambda r:r['cat'] not in LOGC|PROVC),('**All scored lines**',lambda r:True)]
for lab,f in grps: ct.append(f'| | {lab} | {pc(*S(f))} | |')
CAT='\n'.join(ct)
bl=[r for r in R if r['kind']=='blank']
nj=sum(1 for r in bl if r['verdict'].startswith('justified'));nm=sum(1 for r in bl if r['verdict']=='missed opportunity');nn=len(bl)-nj-nm
BL=f'{len(bl)} blanks: {nj} justified, {nm} missed opportunity, {nn} no model number.'
TOT=f"{pc(*S(lambda r:True))} hits — LOG-tolerance {pc(*S(lambda r:r['cat'] in LOGC))}, provisional {pc(*S(lambda r:r['cat'] in PROVC))}, picks {pc(*S(lambda r:r['cat'] not in LOGC|PROVC))}. {BL}"
open('/workspace/football/backtest/w7tnf/parts.txt','w').write('\n@@LIST\n'+LIST+'\n@@TABLE\n'+TABLE+'\n@@CAT\n'+CAT+'\n@@TOT\n'+TOT+'\n')
print(TOT);print(CAT)
