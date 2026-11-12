import pandas as pd,numpy as np,sys,glob,os
sys.path.insert(0,'.');from ev import TOL
CATS=[c for c in TOL]
def stats(D):
    x=D[(D.cat!='DNP')&(D.blank=='')&D.cat.isin(CATS)]
    mae=x.groupby('cat').err.apply(lambda e:e.abs().mean());nm=(mae/pd.Series(TOL)).dropna()
    hit=D[(D.cat!='DNP')&(D.blank=='')].groupby('cat').hit.mean()
    return nm.mean(),hit.mean(),mae,hit
labs=sys.argv[1:] or sorted({os.path.basename(f)[2:].rsplit('_',1)[0] for f in glob.glob('/workspace/football/backtest/abl2/D_*_NEW.pkl')})
B={s:stats(pd.read_pickle(f'/workspace/football/backtest/abl2/D_base_{s}.pkl')) for s in ('TUNE','HOLD','NEW')}
print(f"{'label':22s} "+'  '.join(f'{s}:nMAE(hit)' for s in B))
for l in labs:
    try: R={s:stats(pd.read_pickle(f'/workspace/football/backtest/abl2/D_{l}_{s}.pkl')) for s in B}
    except FileNotFoundError: continue
    keep=all(R[s][0]<B[s][0]-1e-9 for s in B)
    print(f"{l:22s} "+'  '.join(f"{R[s][0]:.4f}({R[s][1]:.3f}) d{R[s][0]-B[s][0]:+.4f}" for s in B)+('  KEEP' if keep else '  reject'))
