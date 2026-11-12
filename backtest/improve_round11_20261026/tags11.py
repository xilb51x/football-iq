import pandas as pd,numpy as np
T=pd.read_pickle('TDU.pkl');pl=pd.read_csv('../../players.csv',low_memory=False)[['gsis_id','display_name','position']].drop_duplicates('gsis_id')
A=pd.read_pickle('td_oot_logit.pkl')
# season-to-date 2025-26 window (last 17 games) so rookies/2026 roles count
T=T.sort_values(['pid','season','week']);W=T[T.season>=2025].groupby('pid').tail(17)
cols=['car','c20','c10','c5','rtd','ryd','cout','des','tgt','t20','t10','tez','tmid','tdeep','ay','ptd','yac']
S=W.groupby('pid')[cols].sum();S['g']=W.groupby('pid').size();S['team']=W.groupby('pid').posteam.last()
S['sh_c5']=W.groupby('pid').sh_c5.mean();S['sh_t20']=W.groupby('pid').sh_t20.mean();S['sh_tgt']=W.groupby('pid').sh_tgt.mean()
S=S.join(pl.set_index('gsis_id'));S=S[(S.index.isin(T[T.season==2026].pid))&((S.car+S.tgt)/S.g>=4)&(S.g>=3)]
S['ypc']=S.ryd/S.car.replace(0,np.nan);S['out_rate']=S.cout/S.car.replace(0,np.nan);S['adot']=S.ay/S.tgt.replace(0,np.nan)
S['mid_rate']=S.tmid/S.tgt.replace(0,np.nan);S['deep_rate']=S.tdeep/S.tgt.replace(0,np.nan);S['ez_rate']=S.tez/S.tgt.replace(0,np.nan)
S['gl_frac']=S.c5/S.car.replace(0,np.nan);S['yac_rec']=S.yac/S.tgt.replace(0,np.nan)
def tags(r):
    t=[];P=r.position
    if P in('RB','FB'):
        if (r.sh_c5>=.45) or (r.c5>=6 and r.gl_frac>=.06): t.append('goal-line/power back')
        if r.out_rate>=.45 and r.ypc>=4.6: t.append('space/outside back')
        if r.tgt/r.g>=3.5: t.append('receiving back')
        if r.sh_c5<.25 and r.car/r.g>=8: t.append('between-20s back (GL vulture risk)')
    if P=='QB':
        if r.des/r.g>=4: t.append('designed QB runner')
        if r.c5>=3: t.append('QB sneak/GL runner')
    if P in('WR','TE'):
        if r.ez_rate>=.12 or r.sh_t20>=.22: t.append('RZ/end-zone target')
        if r.adot>=13 or r.deep_rate>=.3: t.append('deep/vertical')
        if r.mid_rate>=.45 and r.adot<9: t.append('slot/middle short')
        if r.yac_rec>=4.5: t.append('YAC/space')
        if P=='TE' and r.adot>=8.5 and r.mid_rate>=.4: t.append('TE seam')
        if P=='TE' and r.tgt/r.g<3: t.append('TE blocking/low-volume')
    return '; '.join(t) or 'volume/no strong style'
S['tags']=S.apply(tags,axis=1)
lp=A[A.season==2026].sort_values(['season','week']).groupby('pid').tail(1).set_index('pid')[['week','p']]
S=S.join(lp.rename(columns={'week':'last_wk','p':'last_model_p'}))
S['td_rate']=(S.rtd+S.ptd)/S.g
o=S[['display_name','position','team','g','car','c5','tgt','t20','tez','adot','ypc','out_rate','sh_c5','sh_t20','td_rate','last_model_p','tags']].sort_values('last_model_p',ascending=False)
o.round(3).to_csv('td_style_tags_2026.csv');print(len(o));print(o.head(45).round(2).to_string())
