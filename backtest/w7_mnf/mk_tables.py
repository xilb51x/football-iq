import csv,sys,collections
sys.path.insert(0,'/workspace/football/backtest/w7_snf')
R=list(csv.DictReader(open('/workspace/football/backtest/w7_mnf/lines.csv')))
import importlib.util
spec=importlib.util.spec_from_file_location('mk','/workspace/football/backtest/w7_snf/mk_tables.py')
# reuse category definitions only
src=open('/workspace/football/backtest/w7_snf/mk_tables.py').read().split('def val')[0].split('\n',2)[2]
exec(src)
def val(r,view,sub=None):
    if r['kind']!='pub': return None
    if r['cat'] in('margin','total'):
        k=r['mt_direction'] if sub!='t7' else r['mt_tol7'];return None if k=='' else int(k)
    if r['cat'] not in PL|TM and view!='floor': view='floor'   # picks are the same in every view
    k=r['hit_'+view];return None if k=='' else int(k)
def agg(rows,view):
    out={}
    for name,cs in CATS:
        h=n=0
        for c in cs:
            cc,sub=(c.split(':')+[None])[:2]
            for r in rows:
                if r['cat']!=cc: continue
                v=val(r,view,sub)
                if v is None: continue
                h+=v;n+=1
        out[name]=(h,n)
    def grp(fn,sub=None):
        h=n=0
        for r in rows:
            if not fn(r['cat']): continue
            v=val(r,view,sub)
            if v is None: continue
            h+=v;n+=1
        return h,n
    out['**Player stat lines**']=grp(lambda c:c in PL);out['**Team stat lines**']=grp(lambda c:c in TM)
    out['**Game picks incl. spread + total (direction)**']=grp(lambda c:c not in PL|TM)
    out['**All graded lines (spread/total by direction)**']=grp(lambda c:True)
    out['**All graded lines (spread/total within 7)**']=grp(lambda c:True,'t7')
    return out
def f(hn): h,n=hn;return '—' if n==0 else (f'{h}/{n} ({100*h/n:.0f}%)' if n>=3 else f'{h}/{n}')
A={v:agg(R,v) for v in ('floor','pred','ceil')}
print('| Category | Floor (graded) | Prediction (info) | Ceiling (info) |\n|---|---|---|---|')
for name in A['floor']:
    if A['floor'][name][1]==0: continue
    print(f"| {name} | {f(A['floor'][name])} | {f(A['pred'][name])} | {f(A['ceil'][name])} |")
