"""R16 test 6: book features (football.duckdb book_features, pre-game trailing-8) for WINNER and MARGIN.
History 2015-25: walk-forward (train 2006..S-1) margin ~ Elo pm (base) vs ridge margin ~ pm + home-minus-away feature diffs.
2026 (89 published games W2-W7): published = .85 model + .15 Elo; candidates swap in feature-augmented Elo, or add lam x feature residual.
KEEP: winners >= live on every set (TUNE W2-4, W5, W6, W7) and better somewhere; history acc >= base every season; MAE not worse."""
import sys,os,numpy as np,pandas as pd,duckdb
sys.path.insert(0,'/workspace/football');os.chdir('/workspace/football')
from elo_pick import elo_table
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
c=duckdb.connect('/workspace/football-db/football.duckdb',read_only=True)
B=c.sql('select * from book_features').df()
# descriptive check of the book's +2 explosive rule (IN-GAME, not predictive)
E=c.sql("""with t as (select game_id,posteam,sum(case when (pass=1 or rush=1) and yards_gained>=20 then 1 else 0 end) x from pbp where posteam is not null and play_type<>'no_play' group by 1,2)
 select g.game_id,g.season,g.home_score-g.away_score mg,h.x-a.x xd from games g join t h on h.game_id=g.game_id and h.posteam=g.home_team join t a on a.game_id=g.game_id and a.posteam=g.away_team where g.home_score is not null""").df()
c.close()
E=E[E.mg!=0];E['w']=np.where(E.xd>0,E.mg>0,E.mg<0);t=E[E.xd.abs()>=2]
print(f'IN-GAME +2 explosive rule (descriptive, 2005-26): team with >=2 more 20+ plays won {t.w.mean():.3f} of {len(t)} games ({len(t)/len(E):.2f} of games); >=1: {E[E.xd.abs()>=1].w.mean():.3f}')
S=elo_table();S=S[S.home_score.notna()|(S.season==2026)]
FE=[x for x in B if x.startswith('bf_') and x!='bf_games']
h=B[B.is_home==1].set_index('game_id');a=B[B.is_home==0].set_index('game_id')
D=S.set_index('game_id')[['season','week','away_team','home_team','home_score','away_score','pm']].join((h[FE]-a[FE]).add_prefix('d_'),how='inner')
D=D.join(h[['game_type']]);D=D[D.game_type=='REG'];D['mg']=D.home_score-D.away_score
FAM={'all':[f'd_{x}' for x in FE],
     'core(tov,ypp,xp)':['d_bf_tov_margin_pg','d_bf_ypp_diff','d_bf_ypp_diff_adj','d_bf_xp20_diff_pg'],
     'tov':['d_bf_tov_lost_pg','d_bf_tov_forced_pg'],'ypp':['d_bf_ypp_diff','d_bf_ypp_diff_adj'],'xp':['d_bf_xp20_diff_pg','d_bf_run12_rate','d_bf_pass16_rate','d_bf_shot25_rate'],
     'pyth':['d_bf_pyth','d_bf_win_minus_pyth','d_bf_margin_pg'],'press':['d_bf_press_def','d_bf_press_allowed'],'travel':['d_bf_tz_shift','d_bf_west_early','d_bf_altitude'],
     'qb':['d_bf_backup_qb'],'3d/rz':['d_bf_3d_conv','d_bf_fd_from_3d_share','d_bf_rz_trips_pg','d_bf_rz_td_rate','d_bf_drive_start_y100'],
     'neutral':['d_bf_neutral_ypp','d_bf_neutral_epa','d_bf_neutral_ypp_def'],'short':['d_bf_short_yd_rate','d_bf_short_yd_conv','d_bf_short_yd_ypc'],
     'sos':['d_bf_sos'],'ret':['d_bf_ret_yds_pg']}
def wf(cols,alpha=50.):
    out=pd.Series(np.nan,index=D.index);base=pd.Series(np.nan,index=D.index)
    for yr in range(2015,2027):
        tr=D[(D.season<yr)&(D.season>=2006)&D.mg.notna()];te=D[D.season==yr]
        Xtr=tr[cols].fillna(0);sc=StandardScaler().fit(Xtr)
        m=Ridge(alpha=alpha).fit(np.c_[tr.pm,sc.transform(Xtr)],tr.mg);out[te.index]=m.predict(np.c_[te.pm,sc.transform(te[cols].fillna(0))])
        m0=Ridge(alpha=1e-6).fit(tr[['pm']],tr.mg);base[te.index]=m0.predict(te[['pm']])
    return out,base
def acc(p,y):k=y!=0;return float(((p[k]>0)==(y[k]>0)).mean())
H=D[(D.season<=2025)&(D.season>=2015)]
P=pd.read_csv('backtest/improve_round10_20261026/win10_2026_tier.csv');P['w']=P.wk.str.extract(r'W(\d)').astype(int)
P[['a','h']]=P.game.str.split('@',expand=True);P=P.replace({'a':{'LAR':'LA'},'h':{'LAR':'LA'}})
Z=D[D.season==2026].reset_index().merge(P[['w','a','h','b15','set']],left_on=['week','away_team','home_team'],right_on=['w','a','h'])
Z['model']=(Z.b15-.15*Z.pm)/.85;Z['grp']=Z.set.replace({'W7 1PM':'W7','W7 4PM':'W7','W7 PIT@NO':'W7','W7 SNF':'W7','W7 TNF':'W7','HOLD':'W5'})
Z.loc[(Z.set=='HOLD')&(Z.w==6),'grp']='W6'
live_w=int(((Z.b15>0)==(Z.mg>0)).sum());print(f'2026 published set: {len(Z)} games, live winners {live_w}/{len(Z)}, MAE {np.mean(np.abs(Z.b15-Z.mg)):.2f}')
rows=[]
for fam,cols in FAM.items():
    for al in (10.,100.,1000.):
        p,b=wf(cols,al);ph=p[H.index];bh=b[H.index]
        per={yr:(acc(bh[H.season==yr],H.mg[H.season==yr]),acc(ph[H.season==yr],H.mg[H.season==yr])) for yr in range(2015,2026)}
        hok=all(c2>=c1 for c1,c2 in per.values());mae0=np.mean(np.abs(bh-H.mg));mae1=np.mean(np.abs(ph-H.mg))
        pz=p.reindex(Z.game_id).values;rz=pz-b.reindex(Z.game_id).values
        for var,lam in [('swap-elo',None),('add',.15),('add',.5),('add',1.)]:
            cand=.85*Z.model+.15*pz if var=='swap-elo' else Z.b15+lam*rz
            sets={g:(int(((Z.b15[Z.grp==g]>0)==(Z.mg[Z.grp==g]>0)).sum()),int(((cand[Z.grp==g]>0)==(Z.mg[Z.grp==g]>0)).sum()),int((Z.grp==g).sum())) for g in ('TUNE','W5','W6','W7')}
            w26=sum(v[1] for v in sets.values());ok26=all(v[1]>=v[0] for v in sets.values()) and w26>live_w
            rows.append(dict(fam=fam,alpha=al,var=f'{var}{"" if lam is None else lam}',hist_acc0=round(acc(bh,H.mg),4),hist_acc=round(acc(ph,H.mg),4),hist_min_gain=round(min(c2-c1 for c1,c2 in per.values()),3),
                 hist_mae0=round(mae0,3),hist_mae=round(mae1,3),hist_ok=hok and mae1<=mae0,w26=w26,sets=' '.join(f'{g}:{v[0]}->{v[1]}/{v[2]}' for g,v in sets.items()),
                 mae26=round(np.mean(np.abs(cand-Z.mg)),2),ok26=ok26,PASS=bool(hok and mae1<=mae0 and ok26)))
R=pd.DataFrame(rows);pd.set_option('display.width',260);pd.set_option('display.max_rows',300)
print(R.to_string(index=False))
print('PASSING:',R[R.PASS].to_dict('records'))
R.to_pickle('backtest/improve_round16_20261029/t6.pkl')
