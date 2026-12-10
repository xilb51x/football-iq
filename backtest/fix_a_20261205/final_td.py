import pandas as pd,numpy as np,json,math
from bt_td import season,feats,fit,X,cal_fit,RF,PF,POSL
S={y:season(y) for y in range(2019,2026)};S[2026]=season(2026,12)
lg=np.mean([(S[y].groupby(['game_id','posteam'])[['Tptd','Trtd']].first().sum(axis=1)).mean() for y in range(2019,2026)])
F=pd.concat([feats(S[y],lg) for y in S]);w=fit(F);F['etd_new']=X(F)@w;lr=cal_fit(F,'etd_new')
cfg=dict(version='td_share_v2',fit='NNLS on player TD counts, 2019-2026 wk1-12 nflverse REG pbp, season-to-date (prior weeks only) features',
 rush_weights=dict(zip(['proj_rush_yds_share','proj_carry_share','inside10_carry_share','inside5_carry_share'],w[:4].round(4).tolist())),
 rec_weights=dict(zip(['proj_rec_yds_share','target_share','inside20_target_share','inside10_target_share'],w[4:].round(4).tolist())),
 calibration=dict(form='p = 1/(1+exp(-(a + b*ln(e) + c*e + pos_offset))), e = max(etd,0.005)',a=float(lr.intercept_[0]),b=float(lr.coef_[0][0]),c=float(lr.coef_[0][1]),pos_offset=dict(zip(POSL,[float(x) for x in lr.coef_[0][2:]])),other_pos_offset=0.0),
 backtest='backtest/FIX_A_TD_SHARE_20261205.md')
json.dump(cfg,open('td_share_v2.json','w'),indent=1);print(json.dumps(cfg,indent=1))
