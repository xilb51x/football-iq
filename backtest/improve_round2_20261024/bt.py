"""Walk-forward backtest of the core projection model (mirrors gen.py score model + volume.py volume/share model).
To predict week W only pbp with week < W is used; actives = nflverse weekly roster status ACT for week W (game-day inactives = INA, known ~90 min pre-kickoff)
minus players listed Out/Doubtful on that week's official injury report; QB = week-W starter (proxy: known pre-kickoff; flagged).
Not reproducible walk-forward (excluded from backtest): hand QB notes, weather, travel, IQ audit / 3.3 pressure check (manual context), 2-source gate."""
import pandas as pd,numpy as np,json,sys,os
from scipy.stats import poisson
os.chdir('/workspace/fb_improve')
PB=pd.read_pickle(os.environ.get('BT_PBP','all.pkl'));PB=PB[PB.season_type=='REG']
SN=pd.read_csv('snaps.csv');PL=pd.read_csv('players.csv',low_memory=False)
g2p=dict(zip(PL.gsis_id,PL.pfr_id));g2n=dict(zip(PL.gsis_id,PL.display_name));g2pos=dict(zip(PL.gsis_id,PL.position))
RW=pd.read_csv('gate_src/rw.csv',low_memory=False);INJ=pd.read_csv('inj.csv.gz',low_memory=False)
SCH=pd.read_csv('sched.csv');SCH=SCH[(SCH.season==2026)&(SCH.game_type=='REG')]
OVLLOG={}
DEP=pd.read_csv('depth.csv.gz',low_memory=False);DEP['day']=DEP.dt.str[:10]
LGCR={'WR':0.63,'TE':0.70,'RB':0.78,'FB':0.75};LGYT={'WR':8.3,'TE':7.2,'RB':5.6,'FB':5}
DEF=dict(trb_k=0,trb_cap=0.25,trb_sd=0,trb_add=False,adj=None,opp_k=3,pick='lower',shrink=0.6,home=1.5,script=0.006,backup=0.02,funnel=0.015,cap=0.25,notch=0.1,leadf=0.03,
         ppd_w=None,share_kt=0,share_k=0,team_k=0,ypa_lgf=0.95,pr_off=False,drives='avg',cp_prior=150,ypa_prior=100,ypc_prior=50,sackfix=False,redis=0.8,recon=True,qbadj=True,
         l4w=0.6,td_form=True,plays='median',ypa_w=0.5,share_l3=None,tm_def_w=0.5,yds_b=True,rb_redis=False,trail_x=0.0,rb1_script=0.0,smalln_k=0.0,recy=False,qbrun_trail=0.0,
         scr_sd=0.0,sack_w=0.0,rusher_cut=0.0,sack_mean=False,tdr_k=0.0,pts_yds=0.0,pl_k=0.0,travel=False,neutral=False,home_div=0.0,mshrink=0.0,cs_l2=0.0,cs_snap=0.0,inact_pts=False,pr_bias=0.0,cp_lg=False,lead_k=1.0,ypt_k=20,cr_k=20,ts_snap=0.0,ovl=False,ovl_cap=0.0,ovl_dec_cut=None,rb_lead_f=0.0,lb_k=0.0,lb_max=2,cb_k=0.0,cb_scale=False,cb_max=3,rest_k=0.25,rest_cap=1.5,to_w=1.0,epa_w=0.0,epa_sh=0.5,ppd_nk=0.0,ypc_tm=False,ypt_air=0.0,ays_w=0.0,home_x=None,jl_k=0.0,streak_k=0.0,ret_cut=0.0)  # refine r2 params (all off = previous model)
from scipy.stats import norm as _norm
_Z=_norm.ppf((np.arange(41)+0.5)/41)
WEST={'SEA','SF','LA','LAC','LV','ARI'};EAST={'ATL','BAL','BUF','CAR','CIN','CLE','DET','IND','JAX','MIA','NE','NYG','NYJ','PHI','PIT','TB','WAS'}
TZ={**{t:-3 for t in WEST},'DEN':-2,**{t:0 for t in EAST},**{t:-1 for t in ('CHI','GB','MIN','KC','DAL','HOU','NO','TEN')}}
def two(vals,mean,sdg,count=True,pick='lower'):
    v=np.array(vals,float);sd=max(sdg,np.sqrt(max(mean,.01))) if count else max(sdg,mean*0.25)
    if not np.isfinite(sd): sd=mean*0.3
    if len(v)<3: sd=max(sd,mean*0.35)
    b=np.array([max(0,mean-0.84*sd),mean,mean+0.84*sd])
    if len(v)<3 or pick=='b': return b,(len(v)<3)
    a=np.maximum(np.percentile(v,[20,50,80]),0)
    if pick=='avg': m=0.5*(a[1]+b[1]);return np.array([min(a[0],b[0]),m,max(a[2],b[2])]),False
    if a[1]>b[1]: return b,False
    if (a[1]-a[0])<0.25*(b[1]-b[0]): a=a.copy();a[0]=max(0,a[1]-0.5*(b[1]-b[0]))
    return a,False
class Model:
    def __init__(s,W,p):
        s.W=W;s.p=p;P=PB[PB.week<W].copy();s.P=P
        pp=P[P.play_type.isin(['pass','run'])&(P.qb_kneel!=1)&(P.qb_spike!=1)].copy()
        pp['garbage']=((pp.qtr==4)&((pp.wp<0.05)|(pp.wp>0.95)))|((pp.wp<0.02)|(pp.wp>0.98))
        c=pp[~pp.garbage].copy();c['db']=c.qb_dropback==1;s.c=c;s.pp=pp
        def agg(g):
            db=g[g.db];ru=g[g.rush==1]
            return pd.Series(dict(pass_epa=db.epa.mean(),rush_epa=ru.epa.mean(),sack=db.sack.mean(),ypa=g[(g.pass_attempt==1)&(g.sack!=1)].yards_gained.mean(),ypc=ru.yards_gained.mean(),epa=db.epa.mean()))
        s.off=c.groupby('posteam').apply(agg);s.de=c.groupby('defteam').apply(agg)
        d=P[P.drive.notna()&P.posteam.notna()].groupby(['game_id','posteam','fixed_drive']).agg(res=('fixed_drive_result','first'),defteam=('defteam','first'),week=('week','first')).reset_index()
        d['pts']=d.res.map({'Touchdown':6.95,'Field goal':3,'Opp touchdown':-7,'Safety':-2}).fillna(0);s.d=d
        s.off['ppd']=d.groupby('posteam').pts.mean();s.de['ppd']=d.groupby('defteam').pts.mean()
        s.off['epa_all']=c.groupby('posteam').epa.mean();s.de['epa_all']=c.groupby('defteam').epa.mean();s.LG_epa=c.epa.mean()
        s.off['drives_pg']=d.groupby('posteam').size()/d.groupby('posteam').game_id.nunique()
        if p['tdr_k']:  # r2: shrink each offense's TD share of scoring drives (red-zone finishing) toward league
            td=(d.res=='Touchdown').groupby(d.posteam).sum();fg=(d.res=='Field goal').groupby(d.posteam).sum();nd=d.groupby('posteam').size()
            lgf=td.sum()/(td.sum()+fg.sum());f=(td+p['tdr_k']*lgf)/(td+fg+p['tdr_k'])
            s.off['ppd']=s.off['ppd']+((td+fg)/nd)*((f*6.95+(1-f)*3)-(td*6.95+fg*3)/(td+fg).clip(lower=1))
        sc_=P.groupby('game_id')[['total_home_score','total_away_score']].max().sum().sum()
        s.ypp=P[P.play_type.isin(['pass','run'])].yards_gained.sum()/max(1,sc_)  # league yards per point, prior weeks
        # r2: defender share of sacks+QB hits (prior weeks) for the proportional missing-rusher cut
        ev_=[]
        for col,wt in (('sack_player_id',1.0),('half_sack_1_player_id',0.5),('half_sack_2_player_id',0.5),('qb_hit_1_player_id',0.5),('qb_hit_2_player_id',0.5)):
            x=P[P[col].notna()][['defteam',col]].rename(columns={col:'gid'});x['w']=wt;ev_.append(x)
        ev_=pd.concat(ev_);num=ev_.groupby(['defteam','gid']).w.sum();den=ev_.groupby('defteam').w.sum();s.rsh=num/num.index.get_level_values(0).map(den).values
        P['give']=((P.interception==1)|(P.fumble_lost==1)).astype(int)
        s.off['give_pg']=P.groupby(['posteam','week']).give.sum().groupby('posteam').mean()
        s.de['take_pg']=P.groupby('defteam').give.sum()/P.groupby('defteam').game_id.nunique()
        s.LG=dict(ppd=d.pts.mean(),ypa=c[(c.pass_attempt==1)&(c.sack!=1)].yards_gained.mean(),ypc=c[c.rush==1].yards_gained.mean(),sack=c[c.db].sack.mean(),rush_epa=c[c.rush==1].epa.mean(),pass_epa=c[c.db].epa.mean())
        nf=pp[(pp.score_differential.abs()<=7)&(pp.half_seconds_remaining>120)&~((pp.qtr==4)&(pp.game_seconds_remaining<=240)&(pp.score_differential>0))]
        s.nfw=nf.groupby(['posteam','week']).agg(db=('qb_dropback','sum'),plays=('play_id','size'))
        s.prgap=pp.qb_dropback.mean()-nf.qb_dropback.mean()  # league all-situation minus neutral-state dropback rate (prior weeks only)
        s.lg_pr=nf.qb_dropback.mean();s.lg_pl=pp.groupby(['posteam','week']).size().mean()
        s.tw=pp.groupby(['posteam','week']).size();s.dpl=pp.groupby(['defteam','week']).size()
        rw=RW[(RW.week==W)];inj=INJ[(INJ.week==W)&INJ.report_status.isin(['Out','Doubtful'])]
        s.act=set(zip(rw[rw.status=='ACT'].team,rw[rw.status=='ACT'].gsis_id))-set(zip(inj.team,inj.gsis_id))
        s.SN=SN[SN.week<W]
        s.p=p
        # ---- automated opponent tables (weeks < W only)
        s.ngames_def=P.groupby('defteam').game_id.nunique();s.ngames_off=P.groupby('posteam').game_id.nunique()
        ru=c[c.rush==1];pa=c[(c.pass_attempt==1)&(c.sack!=1)]
        s.D_ypc=ru.groupby('defteam').yards_gained.mean()/ru.yards_gained.mean()
        s.D_repa=ru.groupby('defteam').epa.mean()-ru.epa.mean()
        s.D_ypa=pa.groupby('defteam').yards_gained.mean()/pa.yards_gained.mean()
        s.D_cmp=pa.groupby('defteam').complete_pass.mean()/pa.complete_pass.mean()
        pa2=pa[pa.receiver_player_id.notna()].copy();pa2['rpos']=pa2.receiver_player_id.map(lambda g:{'FB':'RB'}.get(g2pos.get(g),g2pos.get(g)))
        lgt=pa2.groupby('rpos').receiving_yards.apply(lambda x:x.fillna(0).mean())
        s.D_ypt=pa2.groupby(['defteam','rpos']).receiving_yards.apply(lambda x:x.fillna(0).mean())/pa2.rpos.map(lgt).groupby([pa2.defteam,pa2.rpos]).mean()
        s.D_pace=s.dpl.groupby('defteam').median()/s.tw.groupby('posteam').median().mean() if False else pp.groupby(['defteam','week']).size().groupby('defteam').median()
        s.D_prf=nf.groupby('defteam').qb_dropback.mean()-nf.qb_dropback.mean()
        dbb=c[c.db];s.D_sack=dbb.groupby('defteam').sack.mean()/dbb.sack.mean()
        s.D_exr=(ru.yards_gained>=10).groupby(ru.defteam).mean()/(ru.yards_gained>=10).mean()
        s.D_exp=(pa.yards_gained>=20).groupby(pa.defteam).mean()/(pa.yards_gained>=20).mean()
        s.wx=PB[PB.week==W].groupby('game_id')[['temp','wind','roof']].first()
        # TNF-fix candidates: walk-forward depth chart (latest snapshot >= 2 days before the week's first game) + production 3.3/IQ inputs
        gd=SCH[SCH.week==W].gameday.min();lim=(pd.Timestamp(gd)-pd.Timedelta(days=2)).strftime('%Y-%m-%d')
        days=sorted(d_ for d_ in DEP.day.unique() if d_<=lim);s.dep=DEP[DEP.day==days[-1]] if days else DEP.iloc[0:0];s.dep_day=days[-1] if days else None
        s.rwW=RW[RW.week==W];s.injW=INJ[(INJ.week==W)&INJ.report_status.isin(['Out','Doubtful'])]
        dbc=c[c.db].copy();dbc['hs']=((dbc.qb_hit==1)|(dbc.sack==1)).astype(float)
        s.O_hit=dbc.groupby('posteam').hs.mean();s.O_sack=dbc.groupby('posteam').sack.mean();s.D_hit=dbc.groupby('defteam').hs.mean();s.D_sackr=dbc.groupby('defteam').sack.mean();s.dbc=dbc
        gw=P.groupby(['posteam','week']).give.sum().reset_index().sort_values('week');s.give_l3=gw.groupby('posteam').tail(3).groupby('posteam').give.mean()
        s.ovl_log={}
        s._air=None
        if p['ypt_air']:
            q_=pa[pa.receiver_player_id.notna()&pa.air_yards.notna()];x=q_.air_yards.values;y=q_.receiving_yards.fillna(0).values
            b_=np.polyfit(x,y,1) if len(q_)>50 else None
            if b_ is not None:
                rp=q_.receiver_player_id.map(lambda g:{'FB':'RB'}.get(g2pos.get(g),g2pos.get(g)))
                s._air=(b_[1],b_[0],q_.air_yards.groupby(rp).mean().to_dict())
    def sh(s,o,raw,add=False):
        n=s.ngames_def.get(o,0);w=n/(n+s.p['opp_k'])
        if raw is None or not np.isfinite(raw): return 0.0 if add else 1.0
        return raw*w if add else 1+(raw-1)*w
    def rcut(s,o):
        if not s.p['rusher_cut'] or o not in s.rsh.index.get_level_values(0): return 1.0
        x=s.rsh.loc[o];out=sum(v for g,v in x.items() if (o,g) not in s.act)
        return max(0.6,1-s.p['rusher_cut']*out)
    def travel_flags(s,t,a,h):
        r=SCH[(SCH.week==s.W)&(SCH.away_team==a)&(SCH.home_team==h)]
        if not len(r): return 0
        r=r.iloc[0];away=(t==a);f=0
        if r.location=='Neutral': return 0
        if away and t in WEST and str(r.gametime)<'14:00': f+=1
        if away and t in EAST and h in WEST and str(r.gametime)>='16:00': f+=1
        if away and h=='DEN': f+=1
        rest=r.away_rest if away else r.home_rest
        if away and rest<=4 and abs(TZ.get(t,0)-TZ.get(h,0))>=2: f+=1
        prev=SCH[(SCH.week<s.W)&((SCH.away_team==t)|(SCH.home_team==t))].sort_values('week').tail(2)
        if away and len(prev)==2 and (prev.away_team==t).all(): f+=1
        return min(3,f)
    def on(s,k): return s.p['adj'] is not None and k in s.p['adj']
    def on2(s,k): return s.on(k) and getattr(s,'_mod',True)
    def wxf(s):
        if not s.on2('wx') or s._g is None: return 1.0
        g=s._g;return 1.02 if g['dome'] else 1-0.006*max(0,(g['wind'] or 0)-10)
    def gwx(s,a,h):
        g=s.wx.reindex([f"2026_{s.W:02d}_{a}_{h}"])
        if not len(g) or g.isna().all(axis=None): return None
        r=g.iloc[0];return dict(temp=r.temp,wind=r.wind,dome=str(r.roof) in ('dome','closed'))
    def qbstats(s,t,qid):
        P=s.P;full=P[(P.posteam==t)&(P.passer_player_id==qid)&(P.pass_attempt==1)&(P.sack!=1)]
        gl=full.groupby('week').agg(comp=('complete_pass','sum'),att=('pass_attempt','sum'),yds=('passing_yards','sum'))
        gl=gl[gl.att>=10];db=s.c[(s.c.posteam==t)&((s.c.passer_player_id==qid)|(s.c.rusher_player_id==qid))&(s.c.qb_dropback==1)]
        return dict(gl=gl,n_db=len(db),epa=db.epa.mean(),sack=db.sack.mean(),scr=db.qb_scramble.mean(),
                    epa_l2=db[db.week.isin(gl.index[-2:])].epa.mean() if len(gl) else np.nan)
    def base_pr(s,t):
        w=s.nfw.loc[t];sv=w.db.sum()/w.plays.sum();l4=w.tail(4);r4=l4.db.sum()/l4.plays.sum();return s.p['l4w']*r4+(1-s.p['l4w'])*sv
    def outdef(s,o,slots,maxrank=1):
        x=s.dep[(s.dep.team==o)&s.dep.pos_abb.isin(slots)&(s.dep.pos_rank<=maxrank)]
        ids=set(x.gsis_id.dropna());onr=set(s.rwW[s.rwW.team==o].gsis_id)
        return sorted(g for g in ids if (o,g) not in s.act and g in onr)
    def qb33(s,t,o,q,a,h):
        # production gen.py 3.3 pressure check + 4.2 decline + IQ audit (F1,F3,F4,F6 automatable; F2/F5 scored 0 in production; 4.3 'firsts' need hand QB notes -> omitted)
        P=s.P;dbq=s.dbc[(s.dbc.posteam==t)&((s.dbc.passer_player_id==q)|(s.dbc.rusher_player_id==q))]
        full=P[(P.posteam==t)&(P.passer_player_id==q)&(P.pass_attempt==1)&(P.sack!=1)];att=full.groupby('week').size();gwk=att[att>=10].index
        sk=P[(P.posteam==t)&(P.passer_player_id==q)].groupby('week').sack.sum().reindex(gwk).fillna(0)
        hit=dbq[dbq.hs==1];epa_g=dbq.groupby('week').epa.mean().reindex(gwk)
        cond=[]
        if s.O_hit.get(t,0)>=0.18 or s.O_sack.get(t,0)>=0.065: cond.append('OL')
        if s.D_hit.get(o,0)>=0.18 or s.D_sackr.get(o,0)>=0.065: cond.append('D')
        if (sk.tail(3)>=3).sum()>=2: cond.append('sack3')
        if len(hit)>=8 and hit.epa.mean()<=-0.60: cond.append('epa_hit')
        dec=False
        if len(gwk)>=3:
            e=epa_g.tail(3).values;dec=bool((e[0]-e[-1])>=0.15)
        p33=True if len(cond)>=2 else ('decline' if dec else False)
        iq=0
        ol=s.outdef(t,['LT','LG','C','RG','RT'])
        if ol or (s.O_hit.get(t,0)>=0.18 and s.D_hit.get(o,0)>=0.18): iq+=1
        rk=s.D_hit.rank(ascending=False).get(o,99)
        if rk<=11 and (p33 or dec): iq+=1
        l2=sorted(P[P.posteam==t].week.unique())[-2:];rec2=P[(P.posteam==t)&P.week.isin(l2)];used=set(rec2.rusher_player_id.dropna())|set(rec2.receiver_player_id.dropna())
        if len(s.injW[(s.injW.team==t)&s.injW.position.isin(['RB','TE'])&s.injW.gsis_id.isin(used)]): iq+=1
        r=SCH[(SCH.week==s.W)&(SCH.away_team==a)&(SCH.home_team==h)]
        if t==a and len(r) and r.away_rest.iat[0]<7 and s.give_l3.get(t,0)>=2: iq+=1
        s.ovl_log[(t,o)]=dict(p33=p33,cond=cond,dec=dec,iq=iq,ol=ol);OVLLOG[(s.W,t,o)]=s.ovl_log[(t,o)]
        return p33,iq
    def score(s,a,h,qa,qh):
        p=s.p;off,de,LG=s.off,s.de,s.LG;sc={}
        for t,o,q,home in ((a,h,qa,False),(h,a,qh,True)):
            if p['adj'] is None:
                drives=(off.loc[t].drives_pg+off.loc[o].drives_pg)/2
                ppd=LG['ppd']+p['shrink']*(off.loc[t].ppd-LG['ppd'])+p['shrink']*(de.loc[o].ppd-LG['ppd'])
            else:
                nd=s.ngames_def.get(o,0);w=nd/(nd+p['opp_k'])
                drives=(off.loc[t].drives_pg+off.loc[o].drives_pg)/2 if s.on('pace') else off.loc[t].drives_pg
                shk=p['shrink'] if not p['ppd_nk'] else s.ngames_off.get(t,0)/(s.ngames_off.get(t,0)+p['ppd_nk'])  # R2 cand: games-based ppd shrink (Pythagorean-shrink idea)
                ppd=LG['ppd']+shk*(off.loc[t].ppd-LG['ppd'])+(0.6*w*(de.loc[o].ppd-LG['ppd']) if s.on('pts') else 0)
            base=drives*ppd;qs=s.qbstats(t,q);adj=0
            if p['epa_w']:  # R2 cand: EPA/play-based points blend (OSF: EPA more predictive than points)
                plt=s.tw.loc[t].median();ee=p['epa_sh']*(off.loc[t].epa_all-s.LG_epa)+p['epa_sh']*w*(de.loc[o].epa_all-s.LG_epa)
                base=(1-p['epa_w'])*base+p['epa_w']*(drives*LG['ppd']+plt*ee)
            if s.on('rest'):
                r=SCH[(SCH.week==s.W)&(SCH.away_team==a)&(SCH.home_team==h)]
                if len(r): rt,ro=(r.home_rest.iat[0],r.away_rest.iat[0]) if home else (r.away_rest.iat[0],r.home_rest.iat[0]);adj+=max(-p['rest_cap'],min(p['rest_cap'],p['rest_k']*(rt-ro)))
            if s.on('wx'):
                g=s.gwx(a,h)
                if g:
                    if g['dome']: adj+=0.5
                    else: adj-=0.15*max(0,(g['wind'] or 0)-10)+(0.5 if (g['temp'] or 70)<40 else 0)
            te=s.c[(s.c.posteam==t)&(s.c.qb_dropback==1)].epa.mean()
            new=qs['n_db']<0.6*len(s.c[(s.c.posteam==t)&(s.c.qb_dropback==1)])  # not the team's primary passer so far
            if new and p['qbadj']:
                dq=(qs['epa']-te) if qs['n_db']>=30 else -0.10;adj+=max(-3,min(3,dq*35*0.6))
            if len(qs['gl'])>=3 and p['td_form']: adj+=max(-1.5,min(1.5,(qs['epa_l2']-qs['epa'])*35*0.5))
            adj+=p['to_w']*max(-2,min(2,(de.loc[t].take_pg-off.loc[t].give_pg)*0.5*1.5))
            if home:
                r_=SCH[(SCH.week==s.W)&(SCH.away_team==a)&(SCH.home_team==h)]
                neu=p['neutral'] and len(r_) and r_.location.iat[0]=='Neutral'
                if not neu: adj+=(p['home'] if p['home_x'] is None else p['home_x'])-(p['home_div'] if (len(r_) and r_.div_game.iat[0]==1) else 0)
            if p['travel']: adj-=float(p['travel'])*s.travel_flags(t,a,h)
            if p['jl_k'] and not home:  # R2 cand: DiFilippo et al. 2014 jet lag (MacLean & Ziemba ch10): west->east >=2 zones, day game, non-division
                r_=SCH[(SCH.week==s.W)&(SCH.away_team==a)&(SCH.home_team==h)]
                if len(r_) and r_.location.iat[0]!='Neutral' and r_.div_game.iat[0]!=1 and str(r_.gametime.iat[0])<'17:00' and TZ.get(h,0)-TZ.get(t,0)>=2: adj-=p['jl_k']
            if p['streak_k']:  # R2 cand: HMM-thesis momentum (838507996): +k per game of current win streak, -k per loss streak (cap 3)
                g_=SCH[(SCH.week<s.W)&((SCH.away_team==t)|(SCH.home_team==t))&SCH.home_score.notna()].sort_values('week');st_=0
                for _,rr in g_.iloc[::-1].iterrows():
                    wn=(rr.home_score>rr.away_score)==(rr.home_team==t)
                    if rr.home_score==rr.away_score: break
                    if st_==0: st_=1 if wn else -1
                    elif (st_>0)==wn: st_+=1 if wn else -1
                    else: break
                adj+=p['streak_k']*max(-3,min(3,st_))
            if p['inact_pts']: adj+=s.inact_pts(t)
            sc[t]=dict(score=base+adj,drives=drives,new=new,qs=qs)
        return sc
    def inact_pts(s,t):
        # r2: Monday fix 7.4 offensive cascade (gen.py inact_delta part a): each inactive skill player with 5+ touches for t -> tpg*(teammates EPA/tgt - his, 30-play shrink) + cpg*(same for carries), each capped +-2
        P=s.P;full=P[(P.posteam==t)&P.play_type.isin(['pass','run'])];tot=0.0
        tgall=full[(full.pass_attempt==1)&full.receiver_player_id.notna()];ruall=full[(full.rush_attempt==1)&full.rusher_player_id.notna()&(full.qb_scramble!=1)]
        ids=(set(tgall.receiver_player_id)|set(ruall.rusher_player_id))
        for g in ids:
            if (t,g) in s.act or g2pos.get(g)=='QB': continue
            rw=RW[(RW.week==s.W)&(RW.gsis_id==g)]
            if not len(rw) or rw.team.iat[0]!=t: continue  # only players still on t's roster this week (inactive/injured), not departed players
            tg=tgall[tgall.receiver_player_id==g];ru=ruall[ruall.rusher_player_id==g]
            if len(tg)+len(ru)<5: continue
            gp=max(1,len(set(tg.week)|set(ru.week)))
            otg=tgall[tgall.receiver_player_id!=g];oru=ruall[(ruall.rusher_player_id!=g)&(ruall.rusher_player_id.map(lambda x:g2pos.get(x)!='QB'))]
            eot=otg.epa.mean();eor=oru.epa.mean() if len(oru) else 0
            eht=(tg.epa.sum()+eot*30)/(len(tg)+30);ehr=(ru.epa.sum()+eor*30)/(len(ru)+30)
            tot+=max(-2,min(2,len(tg)/gp*(eot-eht)+len(ru)/gp*(eor-ehr)))
        return tot
    def team(s,t,o,margin_t,q,new,mod=True):
        p=s.p;LG=s.LG;de=s.de
        s._mod=mod;s._g=getattr(s,'_g',None)
        if p['adj'] is None: pl=0.5*(s.tw.loc[t].median()+s.dpl.loc[o].median()) if p['plays']=='median' else 0.5*(s.tw.loc[t].mean()+s.dpl.loc[o].mean())
        else: pl=s.tw.loc[t].median()+(0.5*(s.D_pace.get(o,s.lg_pl)-s.lg_pl)*s.ngames_def.get(o,0)/(s.ngames_def.get(o,0)+p['opp_k']) if s.on2('pace') else 0)
        pr=s.base_pr(t)+(s.prgap if p['pr_off'] else 0)
        if p['team_k']:
            ng=s.tw.loc[t].size;k=p['team_k'];pr=(ng*pr+k*s.lg_pr)/(ng+k);pl=(ng*pl+k*s.lg_pl)/(ng+k)
        if p['pl_k']:
            ng=s.tw.loc[t].size;pl=(ng*pl+p['pl_k']*s.lg_pl)/(ng+p['pl_k'])
        pr+=p['pr_bias']
        if mod:
            if p['scr_sd']:  # r2: expected script shift over a N(margin, scr_sd) distribution of game scripts
                ms=margin_t+p['scr_sd']*_Z
                pr+=float(np.mean(np.clip(-p['script']*ms,-0.06,0.06)+(np.minimum(0.05,p['trail_x']*np.maximum(0,-ms)) if p['trail_x'] else 0)))
            else:
                pr+=max(-0.06,min(0.06,-p['script']*margin_t))*(p['lead_k'] if margin_t>0 else 1)  # var: lead-side script strength
                if p['trail_x'] and margin_t<0: pr+=min(0.05,p['trail_x']*(-margin_t))
            if new: pr-=p['backup']
            if p['adj'] is None:
                D=de.loc[o];runweak=(D.rush_epa-LG['rush_epa'])>(D.pass_epa-LG['pass_epa']);pr+=(-1 if runweak else 1)*p['funnel']
        if s.on2('pace'): pr+=s.sh(o,s.D_prf.get(o,0),add=True)
        db=pl*pr;rush=pl-db;qs=s.qbstats(t,q)
        if p['adj'] is None: sr=((qs['sack'] if qs['n_db']>=40 else LG['sack'])+de.loc[o].sack)/2
        else: sr=(qs['sack'] if qs['n_db']>=40 else LG['sack'])*(s.sh(o,s.D_sack.get(o,1)) if s.on2('sack') else 1)
        if p['sack_w'] or p['rusher_cut']:  # r2: blend QB sack rate with the defense's (shrunk) sack rate; missing pass rushers cut by their pressure share
            qr_=(qs['sack'] if qs['n_db']>=40 else LG['sack']);dr_=LG['sack']*s.sh(o,s.D_sack.get(o,1))*s.rcut(o)
            sr=(1-p['sack_w'])*qr_*(s.rcut(o) if not p['sack_w'] else 1)+p['sack_w']*dr_
        scr_rate=qs['scr'] if qs['n_db']>=40 else 0.04
        sacks=db*sr;scr=db*scr_rate;att=db-sacks-scr;gl=qs['gl'];out={}
        sdg=gl.att.std(ddof=1) if len(gl)>1 else att*0.15
        A,_=two(gl.att.values,att,sdg if np.isfinite(sdg) else att*.15,pick=p['pick']);out['pass att']=A
        _lgcp=(s.c[(s.c.pass_attempt==1)&(s.c.sack!=1)].complete_pass.mean() if p['cp_lg'] else 0.64)  # r3: current-season league completion rate instead of the fixed 0.64 prior
        cp=(gl.comp.sum()+_lgcp*p['cp_prior'])/(gl.att.sum()+p['cp_prior']) if len(gl) else (_lgcp-0.02 if p['cp_lg'] else 0.62)
        if s.on2('pass'): cp*=s.sh(o,s.D_cmp.get(o,1))
        cm=A[1]*cp;C,_=two(gl.comp.values*(A[1]/max(1,gl.att.mean())) if len(gl) else [],cm,(gl.comp.std(ddof=1) if len(gl)>1 else cm*.2),pick=p['pick']);out['completions']=C
        ypa_s=gl.yds.sum()/max(1,gl.att.sum());ypa_l2=gl.tail(2).yds.sum()/max(1,gl.tail(2).att.sum())
        ypa=(1-p['ypa_w'])*ypa_s+p['ypa_w']*ypa_l2 if len(gl) else LG['ypa']*0.92
        n_att=gl.att.sum();ypa=(ypa*n_att+LG['ypa']*p['ypa_lgf']*p['ypa_prior'])/(n_att+p['ypa_prior'])
        mf=de.loc[o].ypa/LG['ypa'] if p['adj'] is None else (s.sh(o,s.D_ypa.get(o,1)) if s.on2('pass') else 1)*((1+0.5*(s.sh(o,s.D_exp.get(o,1))-1)) if s.on2('expl') else 1)*s.wxf()
        ym=A[1]*ypa*mf
        Y,_=two(gl.yds.values*(A[1]/max(1,gl.att.mean()))*mf if len(gl) else [],ym,(gl.yds.std(ddof=1) if len(gl)>1 else ym*.25),count=False,pick=p['pick']);out['pass yds']=Y
        if mod and p['ovl']:  # production 3.3/4.2/IQ QB overlay (volume.py): comp x0.98; IQ>=2 yds x0.9; 3.3 or IQ>=2 median pulled halfway to floor band
            p33,iq=s.qb33(t,o,q,*s._ah);s._ovl[t]=(p33,iq);Y0=out['pass yds'].copy();Y=Y0.copy()
            if p33 or iq>=2: out['completions']=out['completions']*0.98
            if iq>=2: Y=Y*0.9
            if p33 or iq>=2:
                if p33=='decline' and iq<2 and p['ovl_dec_cut'] is not None: Y=Y*(1-p['ovl_dec_cut'])  # TNF fix 1b: decline-only trigger -> fixed small cut
                else: Y=Y.copy();Y[1]=Y[0]+0.5*(Y[1]-Y[0])
            if p['ovl_cap']>0 and Y[1]<Y0[1]*(1-p['ovl_cap']): Y=Y*(Y0[1]*(1-p['ovl_cap'])/Y[1])  # TNF fix 1a: cap on stacked overlay cuts
            out['pass yds']=Y
        P=s.P;qr=P[(P.posteam==t)&(P.rusher_player_id==q)&(P.rush_attempt==1)];qrg=qr.groupby('week').agg(att=('rush_attempt','sum'),yds=('rushing_yards','sum'))
        des=qr[qr.qb_scramble!=1].groupby('week').size().reindex(qrg.index).fillna(0).mean() if len(qrg) else 0
        qrush=None
        if len(qrg) and (qrg.yds.mean()>=20 or qrg.att.mean()>=5):
            qra=des*(max(0.5,1-p['qbrun_trail']*max(0,-margin_t)) if mod else 1)+scr;ypc=(qrg.yds.sum()+5*20)/(qrg.att.sum()+20);m=qra*ypc
            Ry,_=two(qrg.yds.values,m,qrg.yds.std(ddof=1) if len(qrg)>1 else m*.4,count=False,pick=p['pick']);qrush=(Ry,m)
        return dict(plays=pl,db=db,rush=rush,sacks=sacks,att=A,out=out,des=des,qrush=qrush,nq=len(gl),lam_sack_by_opp=sacks)
    def players(s,t,o,margin_t,q,V,mod=True):
        s._mod=mod;p=s.p;P=s.P;LG=s.LG;de=s.de;rows={}
        tg=P[(P.posteam==t)&(P.pass_attempt==1)&P.receiver_player_id.notna()];ru=P[(P.posteam==t)&(P.rush_attempt==1)&P.rusher_player_id.notna()]
        ruNQ=ru[ru.rusher_player_id.map(lambda x:g2pos.get(x)!='QB')]
        taw=tg.groupby('week').size();trw=ruNQ.groupby('week').size();cand=[]
        for gid in set(tg.receiver_player_id)|set(ru.rusher_player_id):
            pos=g2pos.get(gid,'?')
            if gid==q or pos=='QB': continue
            pf=g2p.get(gid);sn=s.SN[(s.SN.team==t)&(s.SN.pfr_player_id==pf)&(s.SN.offense_snaps>=8)] if isinstance(pf,str) else s.SN.iloc[0:0]
            wk=sorted(sn.week.unique())
            if not wk: continue
            pt=tg[tg.receiver_player_id==gid].groupby('week').agg(tgt=('pass_attempt','size'),rec=('complete_pass','sum'),yds=('receiving_yards','sum')).reindex(wk).fillna(0)
            pr_=ru[ru.rusher_player_id==gid].groupby('week').agg(car=('rush_attempt','size'),yds=('rushing_yards','sum')).reindex(wk).fillna(0)
            cand.append(dict(gid=gid,pos=pos,wk=wk,pt=pt,pr=pr_,out=(t,gid) not in s.act,tpg=pt.tgt.mean(),cpg=pr_.car.mean(),snp=sn.groupby('week').offense_pct.max().reindex(wk)))
        if p['ret_cut']:  # R2 cand: first game back from a missed game (853639079 return-from-injury idea): share x (1-ret_cut)
            tw_=set(P[P.posteam==t].week.unique())
            for c in cand:
                if (s.W-1) in tw_ and c['wk'] and max(c['wk'])<s.W-1 and max(c['wk'])>=s.W-4: c['ret']=True
        core=sorted([c for c in cand if not c['out']],key=lambda c:-c['tpg'])[:3]
        cwk=set.intersection(*[set(c['wk']) for c in core]) if core else set()
        def wsh(sh):
            sm=sh.mean();l3=sh.tail(3).mean()
            if p['share_l3'] is not None: return (1-p['share_l3'])*sm+p['share_l3']*l3
            return 0.5*sm+0.5*l3 if abs(l3-sm)>=0.05 else 0.75*sm+0.25*l3
        for c in cand:
            twk=[w for w in c['wk'] if w in cwk]
            if len(twk)<2: twk=c['wk']
            c['ts']=wsh(c['pt'].tgt.reindex(twk)/taw.reindex(twk).fillna(1));c['cs']=wsh(c['pr'].car/trw.reindex(c['wk']).fillna(1))
            if p['ts_snap'] and c['snp'].notna().sum()>=2:  # var: target share x (last-2 snap share / season)^k
                c['ts']*=float(np.clip(c['snp'].tail(2).mean()/max(.05,c['snp'].mean()),0.6,1.6))**p['ts_snap']
            if p['cs_l2']: c['cs']=(1-p['cs_l2'])*c['cs']+p['cs_l2']*(c['pr'].car/trw.reindex(c['wk']).fillna(1)).tail(2).mean()  # r2: carry-share recency
            if p['cs_snap'] and c['pos'] in ('RB','FB') and c['snp'].notna().sum()>=2:  # r2: carry share x (last-2 snap share / season snap share)^k
                c['cs']*=float(np.clip(c['snp'].tail(2).mean()/max(.05,c['snp'].mean()),0.6,1.6))**p['cs_snap']
        if p['ret_cut']:
            for c in cand:
                if c.get('ret'): c['ts']*=1-p['ret_cut'];c['cs']*=1-p['ret_cut']
        if p['ays_w']:  # R2 cand: WOPR-style blend of target share with air-yards share (same weeks)
            ta=tg.groupby('week').air_yards.apply(lambda x:x.fillna(0).clip(lower=0).sum())
            for c in cand:
                pa_=tg[tg.receiver_player_id==c['gid']].groupby('week').air_yards.apply(lambda x:x.fillna(0).clip(lower=0).sum()).reindex(c['wk']).fillna(0)
                den=ta.reindex(c['wk']).fillna(0).sum()
                if den>0: c['ts']=(1-p['ays_w'])*c['ts']+p['ays_w']*float(pa_.sum()/den)
        if p['share_k'] or p['share_kt']:
            for key,isx,kk in (('cs',lambda c:c['cpg']>=2,p['share_k']),('ts',lambda c:c['tpg']>=2,p['share_kt'])):
                if not kk: continue
                grp=[c for c in cand if not c['out'] and isx(c)]
                if grp:
                    mu=sum(c[key] for c in grp)/len(grp)
                    for c in grp: n_=len(c['wk']);c[key]=(n_*c[key]+kk*mu)/(n_+kk)
        if p['smalln_k']:
            for c in cand:
                n_=len(c['wk'])
                if n_<=2: c['cs']*=n_/(n_+p['smalln_k']);c['ts']*=n_/(n_+p['smalln_k'])
        for key in ('ts','cs'):
            vac=sum(c[key] for c in cand if c['out']);act=[c for c in cand if not c['out']]
            if key=='cs' and p['rb_redis']: act=[c for c in act if c['pos'] in ('RB','FB')]
            tot=sum(c[key] for c in act)
            if key=='cs' and p['rb_lead_f'] and vac>0:  # TNF fix 2: vacated carries mostly to the lead active RB (rest pro-rata among active RBs)
                rbx=[c for c in act if c['pos'] in ('RB','FB')];tr=sum(c['cs'] for c in rbx)
                if rbx and tr>0:
                    ld=max(rbx,key=lambda c:c['cs']);pool=p['redis']*vac
                    for c in rbx: c['cs']+=pool*(1-p['rb_lead_f'])*c['cs']/tr
                    ld['cs']+=pool*p['rb_lead_f']
                    vac=0
            for c in act:
                if tot>0 and vac>0: c[key]+=p['redis']*vac*c[key]/tot
            s_=sum(c[key] for c in act)
            if s_>1:
                for c in act: c[key]/=s_
        A=V['att'];rb_pool=V['rush']-V['des'];tgt_pool=A[1]*0.97
        if mod and p['trb_k']:  # IMPROVE 2026-10-24 cand 1: extra trailing-script carry cut, scaled by projected deficit (or expected deficit over N(margin,trb_sd))
            dfc=float(np.mean(np.maximum(0,-(margin_t+p['trb_sd']*_Z)))) if p['trb_sd'] else max(0,-margin_t)
            cut=min(p['trb_cap'],p['trb_k']*dfc);rb_pool*=1-cut
            if p['trb_add']: tgt_pool+=cut*(V['rush']-V['des'])*0.5
        lead=margin_t>0
        rbs=sorted([c for c in cand if not c['out'] and c['pos'] in('RB','FB')],key=lambda c:-c['cs']);rb1=rbs[0]['gid'] if rbs else None
        wrs=sorted([c for c in cand if not c['out'] and c['pos']=='WR'],key=lambda c:-c['ts']);wr1=wrs[0]['gid'] if wrs else None
        for c in [c for c in cand if not c['out']]:
            n=len(c['wk']);pos=c['pos'];isrb=pos in('RB','FB') and c['cpg']>=2;isrec=c['tpg']>=2
            if not(isrb or isrec): continue
            r={}
            if isrb:
                cm_=rb_pool*c['cs']*((1+max(-0.15,min(0.15,p['rb1_script']*margin_t))) if (mod and c['gid']==rb1 and p['rb1_script']) else 1);Cr,_=two(c['pr'].car.values*(cm_/max(.5,c['pr'].car.mean())),cm_,c['pr'].car.std(ddof=1) if n>1 else cm_*.3,pick=p['pick']);r['rush att']=Cr
                ypc0=(ruNQ.rushing_yards.sum()/max(1,len(ruNQ))) if p['ypc_tm'] else LG['ypc']  # R2 cand: shrink toward team non-QB YPC (OL/scheme) instead of league
                ypc=(c['pr'].yds.sum()+ypc0*p['ypc_prior'])/(c['pr'].car.sum()+p['ypc_prior'])
                if p['adj'] is None:
                    f_=de.loc[o].ypc/LG['ypc'];notch=1.0
                    if mod: notch=1+p['notch'] if de.loc[o].rush_epa>LG['rush_epa']+.05 else (1-p['notch'] if de.loc[o].rush_epa<LG['rush_epa']-.05 else 1)
                else:
                    f_=(s.sh(o,s.D_ypc.get(o,1))*(1+np.clip(s.sh(o,s.D_repa.get(o,0),add=True),-.1,.1)) if s.on2('rush') else 1)*((1+0.5*(s.sh(o,s.D_exr.get(o,1))-1)) if s.on2('expl') else 1);notch=1.0
                lf=(1+p['leadf'] if lead else 1-p['leadf']) if mod else 1
                ym_=Cr[1]*ypc*f_*notch*lf;ys=c['pr'].yds*(Cr[1]/max(.5,c['pr'].car.mean()))*f_*notch*lf
                Yr,_=two(ys.values,ym_,ys.std(ddof=1) if n>1 else ym_*.35,count=False,pick=p['pick']);r['rush yds']=Yr;r['_rushb']=ym_
            tm=tgt_pool*c['ts'];cr=(c['pt'].rec.sum()+LGCR.get(pos,.65)*p['cr_k'])/(c['pt'].tgt.sum()+p['cr_k'])*(s.sh(o,s.D_cmp.get(o,1)) if s.on2('pass') else 1);rm=tm*cr
            rs=c['pt'].rec*(tm/max(.3,c['pt'].tgt.mean()));Rc,_=two(rs.values,rm,rs.std(ddof=1) if n>1 else rm*.4,pick=p['pick'])
            yt0=LGYT.get(pos,7)
            if p['ypt_air'] and s._air is not None:  # R2 cand: YPT prior from the player's (shrunk) aDOT via league YPT~aDOT fit, blended ypt_air
                ga=tg[tg.receiver_player_id==c['gid']].air_yards;adot=(ga.fillna(0).sum()+s._air[2].get(pos,8)*10)/(len(ga)+10);yt0=(1-p['ypt_air'])*yt0+p['ypt_air']*(s._air[0]+s._air[1]*adot)
            ypt=(c['pt'].yds.sum()+yt0*p['ypt_k'])/(c['pt'].tgt.sum()+p['ypt_k']);yf_=de.loc[o].ypa/LG['ypa'] if p['adj'] is None else (s.sh(o,s.D_ypt.get((o,{'FB':'RB'}.get(pos,pos)),1)) if s.on2('pass') else 1)*((1+0.5*(s.sh(o,s.D_exp.get(o,1))-1)) if s.on2('expl') else 1)*s.wxf()
            rym=tm*ypt*yf_
            if mod:
                chk=p['ovl'] and (lambda z:bool(z[0]) or z[1]>=2)(s._ovl.get(t,(False,0)))
                if chk and pos in ('RB','TE'): rm*=1.1;Rc=Rc*1.1  # production 3.7 check-down: RB/TE receptions +10%
                if chk and pos=='WR': rym*=0.9  # production 3.7: WR yds -1 notch
                if p['lb_k'] and pos in ('RB','FB','TE'):  # TNF fix 3: opposing starting LB(s) out -> small TE/RB receiving boost
                    nlb=min(p['lb_max'],len(s.outdef(o,['WLB','SLB','MLB','LILB','RILB'])))
                    rm*=1+p['lb_k']*nlb;Rc=Rc*(1+p['lb_k']*nlb);rym*=1+p['lb_k']*nlb
                if p['cb_k'] and c['gid']==wr1:  # TNF fix 4: CB-out notch to the primary WR, flat (1 notch if a starter is out) or scaled by corners out
                    ncb=len(s.outdef(o,['LCB','RCB','NB'],maxrank=(3 if p['cb_scale'] else 1)))
                    k_=min(p['cb_max'],ncb) if p['cb_scale'] else (1 if ncb else 0)
                    rym*=1+p['cb_k']*k_
            rys=c['pt'].yds*(tm/max(.3,c['pt'].tgt.mean()))*yf_*(rym/max(1e-9,tm*ypt*yf_));Ry,_=two(rys.values,rym,rys.std(ddof=1) if n>1 else rym*.45,count=False,pick=p['pick']);r['rec yds']=Ry
            r['receptions']=Rc;r['_recall']=rm
            r['_n']=n;r['_isrb']=isrb;r['_pos']=pos;r['_tgt']=tm;rows[c['gid']]=r
        # receptions reconciled to completions (volume.py R2): listed rec scaled so listed + unlisted expected = QB comp median
        if p['recon']:
            allr={c['gid']:tgt_pool*c['ts']*(c['pt'].rec.sum()+LGCR.get(c['pos'],.65)*20)/(c['pt'].tgt.sum()+20) for c in cand if not c['out']}
            unl=sum(v for g,v in allr.items() if g not in rows);sl=sum(r['receptions'][1] for r in rows.values());comp=V['out']['completions'][1]
            if sl>0:
                k=max(.5,min(1.6,(comp-unl)/sl))
                for r in rows.values(): r['receptions']=r['receptions']*k
        if p['recy']:
            ally={c['gid']:tgt_pool*c['ts']*(c['pt'].yds.sum()+LGYT.get(c['pos'],7)*20)/(c['pt'].tgt.sum()+20) for c in cand if not c['out']}
            unl=sum(v for g,v in ally.items() if g not in rows);sl=sum(r['rec yds'][1] for r in rows.values());py=V['out']['pass yds'][1]
            if sl>0:
                k=max(.5,min(1.6,(py-unl)/sl))
                for r in rows.values(): r['rec yds']=r['rec yds']*k
        return rows
def run(W,games,p):
    m=Model(W,p);res=[]
    for a,h in games:
        g=PB[(PB.week==W)&(PB.away_team==a)&(PB.home_team==h)]
        qa=g[(g.posteam==a)&(g.pass_attempt==1)].passer_player_id.value_counts().idxmax();qh=g[(g.posteam==h)&(g.pass_attempt==1)].passer_player_id.value_counts().idxmax()
        m._g=m.gwx(a,h);m._ah=(a,h);m._ovl={};sc=m.score(a,h,qa,qh);mg=sc[h]['score']-sc[a]['score']
        T={}
        for t,o,q in ((a,h,qa),(h,a,qh)):
            mt=mg if t==h else -mg
            V=m.team(t,o,mt,q,sc[t]['new']);Vc=m.team(t,o,mt,q,sc[t]['new'],mod=False)
            rows=m.players(t,o,mt,q,V);rc=m.players(t,o,mt,q,Vc,mod=False)
            # two-notch cap vs core
            for gid,r in rows.items():
                for st in ('rush att','rush yds','receptions','rec yds'):
                    if st in r and gid in rc and st in rc[gid] and rc[gid][st][1]>0.5:
                        ratio=r[st][1]/rc[gid][st][1]
                        if abs(ratio-1)>p['cap']: r[st]=r[st]*(rc[gid][st][1]*(1+p['cap']*np.sign(ratio-1))/r[st][1])
            for st in ('pass att','completions','pass yds'):
                c0=Vc['out'][st][1];r_=V['out'][st][1]/c0
                if abs(r_-1)>p['cap']: V['out'][st]=V['out'][st]*(c0*(1+p['cap']*np.sign(r_-1))/V['out'][st][1])
            T[t]=dict(score=sc[t]['score'],V=V,rows=rows,q=q,o=o,new=sc[t]['new'])
        for t in (a,h):
            o=T[t]['o'];V=T[t]['V']
            ryd=sum((r['_rushb'] if p['yds_b'] else r['rush yds'][1]) for r in T[t]['rows'].values() if 'rush yds' in r)+(V['qrush'][1] if V['qrush'] else 0)
            T[t]['tyds']=V['out']['pass yds'][1]+ryd
            T[t]['sacks_def']=T[o]['V']['sacks'] if p['sack_mean'] else poisson.median(T[o]['V']['sacks'])
        if p['pts_yds']:  # r2: points-from-yards consistency
            for t in (a,h): T[t]['score']=(1-p['pts_yds'])*T[t]['score']+p['pts_yds']*T[t]['tyds']/m.ypp
        if p['mshrink']:  # r2: shrink margin toward 0 (total unchanged)
            mu=(T[a]['score']+T[h]['score'])/2
            for t in (a,h): T[t]['score']=mu+(1-p['mshrink'])*(T[t]['score']-mu)
        mg=T[h]['score']-T[a]['score']
        res.append(dict(W=W,a=a,h=h,T=T,margin=mg))
    return res
