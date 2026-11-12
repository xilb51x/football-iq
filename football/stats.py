import pandas as pd, numpy as np, json
import market_guard as _MG;P=_MG.strip_df(pd.read_csv('pbp.csv.gz',low_memory=False))  # vegas_*/spread_line/total_line dropped (betting data barred by James, Oct 27 2026)
P=P[P.season_type=='REG']
PULL='Oct 16 19:57 ET'
p=P[(P.play_type.isin(['pass','run']))&(P.qb_kneel!=1)&(P.qb_spike!=1)].copy()
p['garbage']=((p.qtr==4)&((p.wp<0.05)|(p.wp>0.95)))|((p.wp<0.02)|(p.wp>0.98))
c=p[~p.garbage].copy()
c['db']=(c.qb_dropback==1)
c['expl']=((c.rush==1)&(c.yards_gained>=10))|((c.pass_attempt==1)&(c.yards_gained>=20))
c['succ']=c.epa>0
def agg(g):
    db=g[g.db];ru=g[g.rush==1]
    return pd.Series(dict(plays=len(g),epa=g.epa.mean(),pass_epa=db.epa.mean(),rush_epa=ru.epa.mean(),sr=g.succ.mean(),expl=g.expl.mean(),
        run10=(ru.yards_gained>=10).mean(),pass20=(g[g.pass_attempt==1].yards_gained>=20).mean(),
        sack=db.sack.mean(),hit=((db.qb_hit==1)|(db.sack==1)).mean(),proe=db.pass_oe.mean() if len(db) else np.nan,
        ypa=g[(g.pass_attempt==1)&(g.sack!=1)].yards_gained.mean(), ypc=ru.yards_gained.mean(),
        stuff=(ru.yards_gained<=0).mean(), int_rate=g[g.pass_attempt==1].interception.mean()))
off=c.groupby('posteam').apply(agg);de=c.groupby('defteam').apply(agg)
# neutral pass rate, early-down run rate
n=c[(c.wp.between(.2,.8))&(c.down.isin([1,2]))&(c.qtr<=3)]
off['neutral_pass']=n.groupby('posteam').db.mean()
e=c[c.down.isin([1,2])];off['early_run']=1-e.groupby('posteam').db.mean()
# games & plays/g (all plays)
G=p.groupby('posteam').game_id.nunique();off['games']=G;off['ppg_plays']=p.groupby('posteam').size()/G
# sec/play: offensive plays per game time of possession approximate -> NOT computed
# drives: points per drive
d=P[P.drive.notna()&P.posteam.notna()].groupby(['game_id','posteam','fixed_drive']).agg(res=('fixed_drive_result','first'),start=('yardline_100','first'),rz=('yardline_100','min'),defteam=('defteam','first'),week=('week','first')).reset_index()
pts={'Touchdown':6.95,'Field goal':3,'Opp touchdown':-7,'Safety':-2}
d['pts']=d.res.map(pts).fillna(0)
d['to']=d.res.isin(['Turnover','Opp touchdown'])
off['ppd']=d.groupby('posteam').pts.mean();de['ppd']=d.groupby('defteam').pts.mean()
off['drives_pg']=d.groupby('posteam').size()/d.groupby('posteam').game_id.nunique()
off['start_fp']=d.groupby('posteam').start.mean();de['start_fp']=d.groupby('defteam').start.mean()
rzd=d[d.rz<=20];off['rz_td']=rzd.groupby('posteam').res.apply(lambda s:(s=='Touchdown').mean());de['rz_td']=rzd.groupby('defteam').res.apply(lambda s:(s=='Touchdown').mean())
off['rz_trips']=rzd.groupby('posteam').size()
# 3rd down
t3=c[c.down==3];t3['dist']=pd.cut(t3.ydstogo,[0,3,6,99],labels=['1-3','4-6','7+'])
off['3d']=t3.groupby('posteam').first_down.mean()
off['3d_split']=t3.groupby(['posteam','dist']).first_down.mean().unstack().round(2).apply(lambda r:'/'.join(f'{k}:{v:.0%}' for k,v in r.items() if pd.notna(v)),axis=1)
de['3d']=t3.groupby('defteam').first_down.mean()
# giveaways last 3 games & takeaways
P['give']=((P.interception==1)|(P.fumble_lost==1)).astype(int)
gw=P.groupby(['posteam','week']).give.sum().reset_index()
last3=gw.sort_values('week').groupby('posteam').tail(3)
off['give_l3_pg']=last3.groupby('posteam').give.mean();off['give_pg']=gw.groupby('posteam').give.mean()
de['take_pg']=P.groupby('defteam').give.sum()/P.groupby('defteam').game_id.nunique()
de['int_pg']=P.groupby('defteam').interception.sum()/P.groupby('defteam').game_id.nunique()
# fumble recovery %: fumbles where team recovered (either side)
f=P[P.fumble==1]
rec={}
for t in off.index:
    inv=f[(f.posteam==t)|(f.defteam==t)]
    rec[t]=( (inv.fumble_recovery_1_team==t).sum(), len(inv))
off['fum_rec']=[rec[t][0]/rec[t][1] if rec[t][1] else np.nan for t in off.index];off['fum_n']=[rec[t][1] for t in off.index]
# halves
off['epa_1h']=c[c.qtr<=2].groupby('posteam').epa.mean();off['epa_2h']=c[c.qtr>=3].groupby('posteam').epa.mean()
de['epa_1h']=c[c.qtr<=2].groupby('defteam').epa.mean();de['epa_2h']=c[c.qtr>=3].groupby('defteam').epa.mean()
# two minute (last 120s of half): yards per game
tm=P[(P.half_seconds_remaining<=120)&P.play_type.isin(['pass','run'])]
off['2min_ypg']=tm.groupby('posteam').yards_gained.sum()/G;de['2min_ypg']=tm.groupby('defteam').yards_gained.sum()/G
# 4th down go rate
f4=P[(P.down==4)&(P.wp.between(.1,.9))]
off['go4']=f4.groupby('posteam').apply(lambda g:g.play_type.isin(['pass','run']).mean())
# short yardage
sy=c[((c.down>=3)&(c.ydstogo<=2))|((c.goal_to_go==1)&(c.yardline_100<=3))]
off['sy_conv']=sy.groupby('posteam').apply(lambda g:((g.first_down==1)|(g.touchdown==1)).mean());off['sy_n']=sy.groupby('posteam').size()
de['sy_stop']=1-sy.groupby('defteam').apply(lambda g:((g.first_down==1)|(g.touchdown==1)).mean())
# penalties: false starts road
fs=P[P.penalty_type=='False Start'];road=P[P.posteam==P.away_team]
off['fs_road_pg']=fs[fs.penalty_team==fs.away_team].groupby('penalty_team').size()/road.groupby('posteam').game_id.nunique()
off['sack_road']=c[(c.db)&(c.posteam==c.away_team)].groupby('posteam').sack.mean();off['sack_home']=c[(c.db)&(c.posteam==c.home_team)].groupby('posteam').sack.mean()
de['sack_home']=c[(c.db)&(c.defteam==c.home_team)].groupby('defteam').sack.mean();de['sack_road']=c[(c.db)&(c.defteam==c.away_team)].groupby('defteam').sack.mean()
# run direction allowed
ru=c[c.rush==1].copy();ru['gap']=np.where(ru.run_location=='middle','inside',np.where(ru.run_gap=='end','outside','off-tackle'))
de['run_dir']=ru.groupby(['defteam','gap']).yards_gained.mean().unstack().round(1).apply(lambda r:', '.join(f'{k} {v}' for k,v in r.items()),axis=1)
off['run_dir']=ru.groupby(['posteam','gap']).size().unstack().apply(lambda r:', '.join(f'{k} {v/r.sum():.0%}' for k,v in r.items()),axis=1)
# ST
fg=P[P.field_goal_attempt==1].copy();fg['band']=pd.cut(fg.kick_distance,[0,39,49,99],labels=['<40','40-49','50+'])
def kst(g):
    s=[]
    for b in ['40-49','50+']:
        x=g[g.band==b];s.append(f"{b}: {(x.field_goal_result=='made').sum()}/{len(x)}")
    mk=g[g.field_goal_result=='made']
    return f"{g.kicker_player_name.mode().iat[0]}; {'; '.join(s)}; total {(g.field_goal_result=='made').sum()}/{len(g)}; long {int(mk.kick_distance.max()) if len(mk) else 'NA'}"
st=pd.DataFrame(index=off.index);st['kicker']=fg.groupby('posteam').apply(kst)
pu=P[P.punt_attempt==1]
st['punt_net']=pu.groupby('posteam').apply(lambda g:(g.kick_distance.fillna(0)-g.return_yards.fillna(0)).mean() - 20*g.touchback.fillna(0).mean())
st['punt_i20']=pu.groupby('posteam').punt_inside_twenty.mean()
kr=P[(P.kickoff_attempt==1)&(P.return_yards>0)];st['kr_avg']=kr.groupby('defteam').return_yards.mean();st['kr_allowed']=kr.groupby('posteam').return_yards.mean()
pr=P[(P.punt_attempt==1)&(P.return_yards>0)];st['pr_avg']=pr.groupby('defteam').return_yards.mean();st['pr_allowed']=pr.groupby('posteam').return_yards.mean()
st['ret_td']=P[((P.kickoff_attempt==1)|(P.punt_attempt==1))&(P.return_touchdown==1)].groupby('defteam').size()
# refs penalties: n/a
# league means
LG=dict(epa=c.epa.mean(),pass_epa=c[c.db].epa.mean(),rush_epa=c[c.rush==1].epa.mean(),sack=c[c.db].sack.mean(),hit=((c[c.db].qb_hit==1)|(c[c.db].sack==1)).mean(),ppd=d.pts.mean(),ypa=c[(c.pass_attempt==1)&(c.sack!=1)].yards_gained.mean(),ypc=c[c.rush==1].yards_gained.mean(),int=c[c.pass_attempt==1].interception.mean(),drives=off.drives_pg.mean(),expl=c.expl.mean(),rz=(rzd.res=='Touchdown').mean())
off.to_pickle('off.pkl');de.to_pickle('de.pkl');st.to_pickle('st.pkl');json.dump(LG,open('lg.json','w'))
c.to_pickle('clean.pkl');P.to_pickle('all.pkl')
print(LG);print(off[['games','epa','sack','hit','ppd','drives_pg','give_l3_pg']].round(3).to_string())
