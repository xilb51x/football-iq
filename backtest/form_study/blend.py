# walk-forward: new projection = pred + a*(recent - pred); recent = w3*l3 + (1-w3)*season avg. a, w3 fit per stat on weeks < W.
import os
import json,collections as C
R=[r for r in json.load(open(os.environ.get('FORM_NFL_DIR','/tmp/form_nfl')+'/lines_feat.json')) if r.get('p_l3') is not None and r.get('p_avg') is not None]
STATS=sorted(set(r['stat'] for r in R))
A=[i/10 for i in range(0,11)]; W3=[0,.25,.5,.75,1]
def newp(r,a,w3): rec=w3*r['p_l3']+(1-w3)*r['p_avg']; return r['pred']+a*(rec-r['pred'])
tot=C.Counter(); per=C.defaultdict(C.Counter); fits={}
for W in (14,15,16,17):
    for s in STATS:
        tr=[r for r in R if r['week']<W and r['stat']==s]; te=[r for r in R if r['week']==W and r['stat']==s]
        if len(tr)<40 or not te: continue
        best=min(((sum(abs(r['actual']-newp(r,a,w3)) for r in tr),a,w3) for a in A for w3 in W3))
        _,a,w3=best; fits[(W,s)]=(a,w3)
        for r in te:
            e0=abs(r['actual']-r['pred']); e1=abs(r['actual']-newp(r,a,w3))
            tot['n']+=1; tot['mae0']+=e0; tot['mae1']+=e1; per[s]['n']+=1; per[s]['mae0']+=e0; per[s]['mae1']+=e1
            # coin-flip strike at OUR old projection: does the new projection call the side right?
            np_=newp(r,a,w3)
            if abs(np_-r['pred'])>=0.5 and r['actual']!=r['pred']:
                hit=(np_>r['pred'])==(r['actual']>r['pred']); tot['sn']+=1; tot['sh']+=hit; per[s]['sn']+=1; per[s]['sh']+=hit
                tot[f'sn{W}']+=1; tot[f'sh{W}']+=hit
print('ALL: lines',tot['n'],f"MAE old {tot['mae0']/tot['n']:.2f} -> new {tot['mae1']/tot['n']:.2f}",f"| side calls at old projection: {tot['sh']}/{tot['sn']} = {100*tot['sh']/tot['sn']:.1f}%",' '.join(f"w{W} {tot[f'sh{W}']}/{tot[f'sn{W}']}" for W in (14,15,16,17)))
for s in STATS:
    p=per[s]
    if p['n']: print(s,'n',p['n'],f"MAE {p['mae0']/p['n']:.2f}->{p['mae1']/p['n']:.2f}",f"side {p['sh']}/{p['sn']}" ,'fit(a,w3) wk17:',fits.get((17,s)) or fits.get((16,s)))
