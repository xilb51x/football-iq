import duckdb,pandas as pd,numpy as np
c=duckdb.connect('/workspace/football-db/football.duckdb',read_only=True)
G=c.execute("""with versions as (select g.game_id,g.model_version,max(f.created_at_et) ca,cast(g.model_version like '%_post_inactives' as integer) pri
 from prediction_grades g left join predictions_frozen f on f.pred_id=g.pred_id where g.kind='line' and not coalesce(g.is_test,false) and g.player is not null and g.floor_hit is not null group by 1,2),
 keep as (select game_id,model_version from versions qualify row_number() over (partition by game_id order by pri desc, ca desc nulls last)=1)
 select g.* from prediction_grades g join keep k using(game_id,model_version) where g.kind='line' and not coalesce(g.is_test,false) and g.player is not null and g.floor_hit is not null""").fetchdf()
G=G[G.stat!='anytime TD'].copy();print(len(G),G.week.value_counts().sort_index().to_dict())
G['dl']=(G.prediction-G.floor).clip(lower=0);G['du']=(G.ceiling-G.prediction).clip(lower=0)
def pin(y,q,t): return np.mean((y-q)*(t-(y<q)))
def fitk(tr,side,target):
  ks=np.arange(0.5,3.01,0.01);best=None
  for k in ks:
    if side=='L': cov=(tr.actual>=tr.prediction-k*tr.dl).mean()
    else: cov=(tr.actual>tr.prediction+k*tr.du).mean()
    e=abs(cov-target)
    if best is None or e<best[0]-1e-12: best=(e,k)
  return best[1]
STAT_FAM={'rush yds':'yds','rec yds':'yds','rush+rec yds':'yds','pass yds':'pass','pass att':'pass','completions':'pass','pass TD':'pass','INT':'pass','rush att':'cnt','receptions':'cnt'}
G['fam']=G.stat.map(STAT_FAM)
rows=[];K={}
for w in sorted(G.week.unique())[1:]:
  tr=G[G.week<w];te=G[G.week==w].copy()
  for st,d in te.groupby('stat'):
    t=tr[tr.stat==st]
    if len(t)<30: t=tr[tr.fam==STAT_FAM[st]]
    nshr=len(t);kl=fitk(t,'L',0.9);ku=fitk(t,'U',0.1)
    # shrink toward 1 with 50 rows (same rule as publish_calibration)
    a=nshr/(nshr+50);kl=1+a*(kl-1);ku=1+a*(ku-1);K[(w,st)]=(kl,ku,nshr)
    f_new=d.prediction-kl*d.dl;c_new=d.prediction+ku*d.du
    if st in ('receptions','rush att','pass att','completions','pass TD','INT'): pass
    for i,(idx,r) in enumerate(d.iterrows()):
      rows.append(dict(week=w,stat=st,y=r.actual,pred=r.prediction,f_old=r.floor,c_old=r.ceiling,f_new=f_new.loc[idx],c_new=c_new.loc[idx],kl=kl,ku=ku))
R=pd.DataFrame(rows)
def summ(d):
  return pd.Series(dict(n=len(d),floor_cov_old=(d.y>=d.f_old).mean(),floor_cov_new=(d.y>=d.f_new).mean(),ceil_exc_old=(d.y>d.c_old).mean(),ceil_exc_new=(d.y>d.c_new).mean(),
    pin10_old=pin(d.y,d.f_old,0.1),pin10_new=pin(d.y,d.f_new,0.1),pin90_old=pin(d.y,d.c_old,0.9),pin90_new=pin(d.y,d.c_new,0.9),
    width_old=(d.c_old-d.f_old).mean(),width_new=(d.c_new-d.f_new).mean()))
pd.set_option('display.width',300)
print(summ(R).round(4).to_dict())
S=R.groupby('stat').apply(summ).round(3);print(S.to_string())
print(R.groupby('week').apply(summ).round(3).to_string())
R.to_csv('bt_band_rows.csv',index=False);S.to_csv('bt_band_by_stat.csv')
# final k fit on all weeks 7-11 for week 13
F={}
for st in G.stat.unique():
  t=G[G.stat==st]
  if len(t)<30: t=G[G.fam==STAT_FAM[st]]
  kl=fitk(t,'L',0.9);ku=fitk(t,'U',0.1);a=len(t)/(len(t)+50);F[st]=dict(k_floor=round(1+a*(kl-1),3),k_ceiling=round(1+a*(ku-1),3),n=int(len(t)),raw_k_floor=round(kl,2),raw_k_ceiling=round(ku,2))
import json;print(json.dumps(F,indent=0));json.dump(F,open('band_k.json','w'),indent=1)
