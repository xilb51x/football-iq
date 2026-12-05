import pandas as pd,numpy as np,json,math
cfg=json.load(open('td_share_v2.json'))
P=pd.read_parquet('/workspace/fiq-model-fixes/data/pbp_2026.parquet');P=P[(P.season_type=='REG')&(P.week<=12)]
pl=pd.read_csv('/workspace/fiq-model-fixes/data/players.csv',low_memory=False)
dn=dict(pl[['gsis_id','display_name']].dropna().values);_o={'QB':0,'RB':1,'FB':1,'WR':2,'TE':3};_q=pl.dropna(subset=['display_name']).assign(o=lambda d:d.position.map(_o)).dropna(subset=['o']).sort_values('o')
pos_by_name=_q.drop_duplicates('display_name').set_index('display_name').position.replace({'FB':'RB'}).to_dict()
L=json.load(open('/workspace/fiq-plain-writeups/art/full/full_dist.json'))['lines']
teams={}
for l in L:
  if l.get('kind')!='player': continue
  teams.setdefault((l['game_id'],l['team']),{}).setdefault(l['player'],{})[l['stat']]=l['prediction'] if l['stat']!='anytime TD' else l['td_prob']
rw=list(cfg['rush_weights'].values());cw=list(cfg['rec_weights'].values());C=cfg['calibration']
out=[]
for (gid,t),V in teams.items():
  c=P[P.posteam==t]
  r=c[(c.rush_attempt==1)];p=c[(c.pass_attempt==1)&c.receiver_player_id.notna()]
  def cnt(df,col,mask=None):
    d=df if mask is None else df[mask];return d[col].map(dn).value_counts()
  c10=cnt(r,'rusher_player_id',r.yardline_100<=10);c5=cnt(r,'rusher_player_id',r.yardline_100<=5)
  t20=cnt(p,'receiver_player_id',p.yardline_100<=20);t10=cnt(p,'receiver_player_id',p.yardline_100<=10)
  tg=cnt(p,'receiver_player_id');gp=pd.concat([r[['week','rusher_player_id']].rename(columns={'rusher_player_id':'i'}),p[['week','receiver_player_id']].rename(columns={'receiver_player_id':'i'})]).assign(n=lambda d:d.i.map(dn)).groupby('n').week.nunique()
  mine=[n for n,v in V.items() if 'anytime TD' in v]
  if not mine: continue
  def share(vals):
    s=sum(vals.values());return {k:(v/s if s>0 else 0) for k,v in vals.items()}
  ry=share({n:max(0,V[n].get('rush yds',0)) for n in mine});cy=share({n:max(0,V[n].get('rec yds',0)) for n in mine})
  ca=share({n:max(0,V[n].get('rush att',0)) for n in mine});ts=share({n:tg.get(n,0)/max(1,gp.get(n,1)) for n in mine})
  s10=share({n:c10.get(n,0) for n in mine});s5=share({n:c5.get(n,0) for n in mine});s20=share({n:t20.get(n,0) for n in mine});st10=share({n:t10.get(n,0) for n in mine})
  if sum(s10.values())==0: s10=ry
  if sum(s20.values())==0: s20=cy
  isqb={n:('pass att' in V[n]) for n in mine}
  A=np.array([[0.5*ry[n]+0.5*s10[n],0 if isqb[n] else 0.5*cy[n]+0.5*s20[n]] for n in mine]);b=np.array([-math.log(1-V[n]['anytime TD']) for n in mine])
  x=np.linalg.lstsq(A,b,rcond=None)[0];x=np.clip(x,0.05,None);rushTD,passTD=x
  for i,n in enumerate(mine):
    e_new=rushTD*(rw[0]*ry[n]+rw[1]*ca[n]+rw[2]*s10[n]+rw[3]*s5[n])+(0 if isqb[n] else passTD*(cw[0]*cy[n]+cw[1]*ts[n]+cw[2]*s20[n]+cw[3]*st10[n]))
    ps='QB' if isqb[n] else pos_by_name.get(n,'other')
    e_=max(e_new,0.005);z=C['a']+C['b']*math.log(e_)+C['c']*e_+C['pos_offset'].get(ps,0.0);p_new=1/(1+math.exp(-z))
    out.append(dict(game=gid,team=t,player=n,pos=ps,p_old=V[n]['anytime TD'],etd_old=b[i],etd_old_recon=float(A[i]@x),etd_new=e_new,p_new=p_new,rushTD=rushTD,passTD=passTD,
      ry=ry[n],car=ca[n],c10=s10[n],c5=s5[n],cy=cy[n],tgt=ts[n],t20=s20[n],t10=st10[n]))
D=pd.DataFrame(out);D['delta']=D.p_new-D.p_old;D.to_csv('wk13_td_old_vs_new.csv',index=False)
k=D[D.etd_old>0.01];print('recon error median %.1f%%'%(100*np.median(np.abs(k.etd_old_recon/k.etd_old-1))))
print(D[D.team=='CLE'][['player','pos','p_old','p_new','etd_old','etd_new','ry','car','c10','c5','cy','tgt','t20','t10','rushTD','passTD']].round(3).to_string(index=False))
print(D.groupby('pos')[['p_old','p_new']].mean().round(3))
print(D.reindex(D.delta.abs().sort_values(ascending=False).index).head(15)[['team','player','pos','p_old','p_new','delta']].round(3).to_string(index=False))
print('n lines',len(D),'mean abs move %.3f'%D.delta.abs().mean())
