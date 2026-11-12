"""Cand 2: first-TD-scorer backtest (walk-forward). League role base rates from pbp 2021-2025 (league prior, user-directed; all pre-2026 so no look-ahead).
Player/team inputs from 2026 weeks < W only. Scored on 2026 games in TUNE/HOLD/W6/W7 sets: top-pick hit and mean log-prob of the actual scorer."""
import pandas as pd,numpy as np,os,sys,json
os.chdir('/workspace/fb_improve')
PL=pd.read_csv('players.csv',low_memory=False);g2pos=dict(zip(PL.gsis_id,PL.position));g2n=dict(zip(PL.gsis_id,PL.display_name))
COLS=['game_id','play_id','season','season_type','week','posteam','defteam','home_team','away_team','td_team','td_player_id','touchdown','pass_touchdown','rush_touchdown',
      'rusher_player_id','receiver_player_id','passer_player_id','rush_attempt','pass_attempt','qb_scramble','rushing_yards','receiving_yards','yardline_100','fixed_drive','fixed_drive_result','drive','sack']
def first_td(df):
    t=df[(df.touchdown==1)&df.td_player_id.notna()].sort_values(['game_id','play_id']).groupby('game_id').head(1)
    t=t.assign(kind=np.where((t.pass_touchdown==1)&(t.td_team==t.posteam),'pass',np.where((t.rush_touchdown==1)&(t.td_team==t.posteam),'rush','other')))
    return t.set_index('game_id')[['td_team','td_player_id','kind','posteam']]
ROLES=['RB1','RB2','WR1','WR2','WR3','TE1','TE2','QB']
def roles(prior,t):
    """role map gid->role for team t from usage in prior weeks (same season)"""
    x=prior[prior.posteam==t];R={}
    ru=x[(x.rush_attempt==1)&x.rusher_player_id.notna()];ru=ru[ru.rusher_player_id.map(lambda g:g2pos.get(g)!='QB')]
    for i,g in enumerate(ru.rusher_player_id.value_counts().index[:2]): R.setdefault(g,f'RB{i+1}')
    tg=x[(x.pass_attempt==1)&x.receiver_player_id.notna()];vc=tg.receiver_player_id.value_counts()
    w=[g for g in vc.index if g2pos.get(g)=='WR'][:3];te=[g for g in vc.index if g2pos.get(g)=='TE'][:2]
    for i,g in enumerate(w): R.setdefault(g,f'WR{i+1}')
    for i,g in enumerate(te): R.setdefault(g,f'TE{i+1}')
    qb=x[x.pass_attempt==1].passer_player_id.value_counts()
    if len(qb): R.setdefault(qb.index[0],'QB')
    return R
def base_rates():
    fn='backtest/ftd/base_rates.json'
    if os.path.exists(fn): return json.load(open(fn))
    cnt={r:0 for r in ROLES+['other']};kinds={'pass':0,'rush':0,'other':0};n=0
    for yr in range(2021,2026):
        df=pd.read_parquet(f'pbp_{yr}.parquet',columns=[c for c in COLS if c!='season']);df=df[df.season_type=='REG']
        F=first_td(df);kc=F.kind.value_counts()
        for k in kinds: kinds[k]+=int(kc.get(k,0))
        for W in sorted(df.week.unique()):
            if W<2: continue
            prior=df[df.week<W]
            for gid,r in F[F.index.isin(df[df.week==W].game_id.unique())].iterrows():
                if r.kind=='other': continue
                R=roles(prior,r.td_team);cnt[R.get(r.td_player_id,'other')]+=1;n+=1
    out=dict(role={k:v/n for k,v in cnt.items()},n=n,kinds=kinds,p_pass=kinds['pass']/(kinds['pass']+kinds['rush']))
    json.dump(out,open(fn,'w'),indent=1);return out
if __name__=='__main__':
    print(json.dumps(base_rates(),indent=1))

def evaluate26():
    BR=base_rates();rate=BR['role'];pp=BR['p_pass']
    P=pd.read_pickle('backtest/w7data/all_w7.pkl');P=P[P.season_type=='REG'];SCH=pd.read_csv('sched.csv');SCH=SCH[(SCH.season==2026)&(SCH.game_type=='REG')]
    F=first_td(P);rows=[]
    for W in range(2,8):
        prior=P[P.week<W];cur=P[P.week==W]
        Fp=F[F.index.isin(prior.game_id.unique())];npz=(Fp.kind=='pass').sum();nrz=(Fp.kind=='rush').sum();pp26=(npz+pp*50)/(npz+nrz+50)
        d=prior[prior.drive.notna()&prior.posteam.notna()].groupby(['game_id','posteam','fixed_drive']).agg(res=('fixed_drive_result','first'),de=('defteam','first')).reset_index();d['td']=d.res.eq('Touchdown')
        lg=d.td.mean();tdr=lambda t,o:lg+0.6*(d[d.posteam==t].td.mean()-lg)+0.6*(d[d.de==o].td.mean()-lg)
        for gid in cur.game_id.unique():
            if gid not in F.index: continue
            g=cur[cur.game_id==gid];a,h=g.away_team.iat[0],g.home_team.iat[0]
            if W==7 and not (a=='NE' and h=='CHI'): continue
            st='TUNE' if W<=4 else ('HOLD' if W==5 or (W==6 and a=='SEA') else ('W6' if W==6 else 'W7'))
            pA=tdr(a,h)/(tdr(a,h)+tdr(h,a));played=set(g.rusher_player_id.dropna())|set(g.receiver_player_id.dropna())
            cand={}
            for t,pt in ((a,pA),(h,1-pA)):
                x=prior[prior.posteam==t];R=roles(prior,t)
                ng=x.game_id.nunique()
                ru=x[(x.rush_attempt==1)&x.rusher_player_id.notna()];tg=x[(x.pass_attempt==1)&x.receiver_player_id.notna()]
                gpl=pd.concat([ru[['rusher_player_id','week']].rename(columns={'rusher_player_id':'g'}),tg[['receiver_player_id','week']].rename(columns={'receiver_player_id':'g'})]).drop_duplicates().groupby('g').size()
                el=[gg for gg in played if gg in gpl.index and gpl[gg]>=min(3,W-1) and g2pos.get(gg)!='QB' and (g[g.rusher_player_id==gg].posteam.eq(t).any() or g[g.receiver_player_id==gg].posteam.eq(t).any())]
                if not el: continue
                ry=ru.groupby('rusher_player_id').rushing_yards.sum()/ng;cy=tg.groupby('receiver_player_id').receiving_yards.sum()/ng
                rz=ru[ru.yardline_100<=10].rusher_player_id.value_counts(normalize=True);rzt=tg[tg.yardline_100<=20].receiver_player_id.value_counts(normalize=True)
                tdp=x[(x.touchdown==1)&(x.td_team==t)];shp=(tdp.pass_touchdown==1).sum()/max(1,len(tdp))
                rt=sum(ry.get(e,0) for e in el) or 1;ct=sum(cy.get(e,0) for e in el) or 1;rzs=sum(rz.get(e,0) for e in el);rzts=sum(rzt.get(e,0) for e in el)
                pyd=x[(x.pass_attempt==1)].passing_yards.sum() if 'passing_yards' in x else ct;pshare=0.5*shp+0.5*ct/(ct+rt)
                for pm,pshare_ in (('M0',pshare),('M3',0.5*shp+0.5*pp),('M4',pp),('M5',pp26),('M6',0.5*pshare+0.5*pp26)):
                    for e in el:
                        rs=0.5*ry.get(e,0)/rt+0.5*(rz.get(e,0)/rzs if rzs else ry.get(e,0)/rt);cs=0.5*cy.get(e,0)/ct+0.5*(rzt.get(e,0)/rzts if rzts else cy.get(e,0)/ct)
                        cand.setdefault(pm,{})[(t,e)]=pt*((1-pshare_)*max(0,rs)+pshare_*max(0,cs))
                for e in el: cand.setdefault('M1',{})[(t,e)]=pt*rate.get(R.get(e,'other'),0)*(1 if R.get(e) else 0)+ (pt*0.01 if not R.get(e) else 0)
            for e in list(cand.get('M0',{})): cand.setdefault('M2',{})[e]=0.5*cand['M0'][e]+0.5*cand['M1'].get(e,0)
            act=F.loc[gid];ak=(act.td_team,act.td_player_id)
            for m,c in cand.items():
                pk=max(c,key=c.get);pa_=c.get(ak,0.0)
                rows.append(dict(set=st,W=W,gid=gid,m=m,pick=g2n.get(pk[1],pk[1]),pick_pos=g2pos.get(pk[1]),p=c[pk],hit=float(pk==ak),lp=np.log(max(pa_,0.005)),act=g2n.get(act.td_player_id,act.td_player_id),kind=act.kind))
    return pd.DataFrame(rows)
if __name__=='__main__' and len(sys.argv)>1:
    D=evaluate26();D.to_pickle('backtest/ftd/ftd_eval.pkl')
    S=D.groupby(['m','set']).agg(n=('hit','size'),hit=('hit','mean'),logp=('lp','mean'),pexp=('p','mean')).unstack('set').round(3);print(S.to_string())
    print(D.groupby(['m','pick_pos']).size().unstack().fillna(0).astype(int))
    print(D[D.m=='M0'].groupby('set').kind.value_counts().unstack().fillna(0))
