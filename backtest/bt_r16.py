"""Walk-forward backtest of the core projection model (mirrors gen.py score model + volume.py volume/share model).
To predict week W only pbp with week < W is used; actives = nflverse weekly roster status ACT for week W (game-day inactives = INA, known ~90 min pre-kickoff)
minus players listed Out/Doubtful on that week's official injury report; QB = week-W starter (proxy: known pre-kickoff; flagged).
Not reproducible walk-forward (excluded from backtest): hand QB notes, weather, travel, IQ audit / 3.3 pressure check (manual context), 2-source gate."""
import pandas as pd,numpy as np,json,sys,os
from scipy.stats import poisson
os.chdir('/workspace/football')
PB=pd.read_pickle('all.pkl');PB=PB[PB.season_type=='REG']
SN=pd.read_csv('snaps.csv');PL=pd.read_csv('players.csv',low_memory=False)
g2p=dict(zip(PL.gsis_id,PL.pfr_id));g2n=dict(zip(PL.gsis_id,PL.display_name));g2pos=dict(zip(PL.gsis_id,PL.position))
RW=pd.read_csv('gate_src/rw.csv',low_memory=False);INJ=pd.read_csv('inj.csv.gz',low_memory=False)
SCH=pd.read_csv('sched.csv');SCH=SCH[(SCH.season==2026)&(SCH.game_type=='REG')]
LGCR={'WR':0.63,'TE':0.70,'RB':0.78,'FB':0.75};LGYT={'WR':8.3,'TE':7.2,'RB':5.6,'FB':5}
DEF=dict(pick='lower',shrink=0.6,home=1.5,script=0.006,backup=0.02,funnel=0.015,cap=0.25,notch=0.1,leadf=0.03,
         ppd_w=None,share_kt=0,share_k=0,team_k=0,ypa_lgf=0.95,pr_off=False,drives='avg',cp_prior=150,ypa_prior=100,ypc_prior=50,sackfix=False,redis=0.8,recon=True,qbadj=True,
         l4w=0.6,td_form=True,plays='median',ypa_w=0.5,share_l3=None,tm_def_w=0.5,yds_b=True)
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
        s.off['drives_pg']=d.groupby('posteam').size()/d.groupby('posteam').game_id.nunique()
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
    def qbstats(s,t,qid):
        P=s.P;full=P[(P.posteam==t)&(P.passer_player_id==qid)&(P.pass_attempt==1)&(P.sack!=1)]
        gl=full.groupby('week').agg(comp=('complete_pass','sum'),att=('pass_attempt','sum'),yds=('passing_yards','sum'))
        gl=gl[gl.att>=10];db=s.c[(s.c.posteam==t)&((s.c.passer_player_id==qid)|(s.c.rusher_player_id==qid))&(s.c.qb_dropback==1)]
        return dict(gl=gl,n_db=len(db),epa=db.epa.mean(),sack=db.sack.mean(),scr=db.qb_scramble.mean(),
                    epa_l2=db[db.week.isin(gl.index[-2:])].epa.mean() if len(gl) else np.nan)
    def base_pr(s,t):
        w=s.nfw.loc[t];sv=w.db.sum()/w.plays.sum();l4=w.tail(4);r4=l4.db.sum()/l4.plays.sum();return s.p['l4w']*r4+(1-s.p['l4w'])*sv
    def score(s,a,h,qa,qh):
        p=s.p;off,de,LG=s.off,s.de,s.LG;sc={}
        for t,o,q,home in ((a,h,qa,False),(h,a,qh,True)):
            drives=(off.loc[t].drives_pg+off.loc[o].drives_pg)/2
            ppd=LG['ppd']+p['shrink']*(off.loc[t].ppd-LG['ppd'])+p['shrink']*(de.loc[o].ppd-LG['ppd'])
            base=drives*ppd;qs=s.qbstats(t,q);adj=0
            te=s.c[(s.c.posteam==t)&(s.c.qb_dropback==1)].epa.mean()
            new=qs['n_db']<0.6*len(s.c[(s.c.posteam==t)&(s.c.qb_dropback==1)])  # not the team's primary passer so far
            if new and p['qbadj']:
                dq=(qs['epa']-te) if qs['n_db']>=30 else -0.10;adj+=max(-3,min(3,dq*35*0.6))
            if len(qs['gl'])>=3 and p['td_form']: adj+=max(-1.5,min(1.5,(qs['epa_l2']-qs['epa'])*35*0.5))
            adj+=max(-2,min(2,(de.loc[t].take_pg-off.loc[t].give_pg)*0.5*1.5))
            if home: adj+=p['home']
            sc[t]=dict(score=base+adj,drives=drives,new=new,qs=qs)
        return sc
    def team(s,t,o,margin_t,q,new,mod=True):
        p=s.p;LG=s.LG;de=s.de
        pl=0.5*(s.tw.loc[t].median()+s.dpl.loc[o].median()) if p['plays']=='median' else 0.5*(s.tw.loc[t].mean()+s.dpl.loc[o].mean())
        pr=s.base_pr(t)+(s.prgap if p['pr_off'] else 0)
        if p['team_k']:
            ng=s.tw.loc[t].size;k=p['team_k'];pr=(ng*pr+k*s.lg_pr)/(ng+k);pl=(ng*pl+k*s.lg_pl)/(ng+k)
        if mod:
            pr+=max(-0.06,min(0.06,-p['script']*margin_t))
            if new: pr-=p['backup']
            D=de.loc[o];runweak=(D.rush_epa-LG['rush_epa'])>(D.pass_epa-LG['pass_epa']);pr+=(-1 if runweak else 1)*p['funnel']
        db=pl*pr;rush=pl-db;qs=s.qbstats(t,q)
        sr=((qs['sack'] if qs['n_db']>=40 else LG['sack'])+de.loc[o].sack)/2
        scr_rate=qs['scr'] if qs['n_db']>=40 else 0.04
        sacks=db*sr;scr=db*scr_rate;att=db-sacks-scr;gl=qs['gl'];out={}
        sdg=gl.att.std(ddof=1) if len(gl)>1 else att*0.15
        A,_=two(gl.att.values,att,sdg if np.isfinite(sdg) else att*.15,pick=p['pick']);out['pass att']=A
        cp=(gl.comp.sum()+0.64*p['cp_prior'])/(gl.att.sum()+p['cp_prior']) if len(gl) else 0.62
        cm=A[1]*cp;C,_=two(gl.comp.values*(A[1]/max(1,gl.att.mean())) if len(gl) else [],cm,(gl.comp.std(ddof=1) if len(gl)>1 else cm*.2),pick=p['pick']);out['completions']=C
        ypa_s=gl.yds.sum()/max(1,gl.att.sum());ypa_l2=gl.tail(2).yds.sum()/max(1,gl.tail(2).att.sum())
        ypa=(1-p['ypa_w'])*ypa_s+p['ypa_w']*ypa_l2 if len(gl) else LG['ypa']*0.92
        n_att=gl.att.sum();ypa=(ypa*n_att+LG['ypa']*p['ypa_lgf']*p['ypa_prior'])/(n_att+p['ypa_prior'])
        mf=de.loc[o].ypa/LG['ypa'];ym=A[1]*ypa*mf
        Y,_=two(gl.yds.values*(A[1]/max(1,gl.att.mean()))*mf if len(gl) else [],ym,(gl.yds.std(ddof=1) if len(gl)>1 else ym*.25),count=False,pick=p['pick']);out['pass yds']=Y
        P=s.P;qr=P[(P.posteam==t)&(P.rusher_player_id==q)&(P.rush_attempt==1)];qrg=qr.groupby('week').agg(att=('rush_attempt','sum'),yds=('rushing_yards','sum'))
        des=qr[qr.qb_scramble!=1].groupby('week').size().reindex(qrg.index).fillna(0).mean() if len(qrg) else 0
        qrush=None
        if len(qrg) and (qrg.yds.mean()>=20 or qrg.att.mean()>=5):
            qra=des+scr;ypc=(qrg.yds.sum()+5*20)/(qrg.att.sum()+20);m=qra*ypc
            Ry,_=two(qrg.yds.values,m,qrg.yds.std(ddof=1) if len(qrg)>1 else m*.4,count=False,pick=p['pick']);qrush=(Ry,m)
        return dict(plays=pl,db=db,rush=rush,sacks=sacks,att=A,out=out,des=des,qrush=qrush,nq=len(gl),lam_sack_by_opp=sacks)
    def players(s,t,o,margin_t,q,V,mod=True):
        p=s.p;P=s.P;LG=s.LG;de=s.de;rows={}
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
            cand.append(dict(gid=gid,pos=pos,wk=wk,pt=pt,pr=pr_,out=(t,gid) not in s.act,tpg=pt.tgt.mean(),cpg=pr_.car.mean()))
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
        if p['share_k'] or p['share_kt']:
            for key,isx,kk in (('cs',lambda c:c['cpg']>=2,p['share_k']),('ts',lambda c:c['tpg']>=2,p['share_kt'])):
                if not kk: continue
                grp=[c for c in cand if not c['out'] and isx(c)]
                if grp:
                    mu=sum(c[key] for c in grp)/len(grp)
                    for c in grp: n_=len(c['wk']);c[key]=(n_*c[key]+kk*mu)/(n_+kk)
        for key in ('ts','cs'):
            vac=sum(c[key] for c in cand if c['out']);act=[c for c in cand if not c['out']];tot=sum(c[key] for c in act)
            for c in act:
                if tot>0 and vac>0: c[key]+=p['redis']*vac*c[key]/tot
            s_=sum(c[key] for c in act)
            if s_>1:
                for c in act: c[key]/=s_
        A=V['att'];rb_pool=V['rush']-V['des'];tgt_pool=A[1]*0.97
        lead=margin_t>0
        for c in [c for c in cand if not c['out']]:
            n=len(c['wk']);pos=c['pos'];isrb=pos in('RB','FB') and c['cpg']>=2;isrec=c['tpg']>=2
            if not(isrb or isrec): continue
            r={}
            if isrb:
                cm_=rb_pool*c['cs'];Cr,_=two(c['pr'].car.values*(cm_/max(.5,c['pr'].car.mean())),cm_,c['pr'].car.std(ddof=1) if n>1 else cm_*.3,pick=p['pick']);r['rush att']=Cr
                ypc=(c['pr'].yds.sum()+LG['ypc']*p['ypc_prior'])/(c['pr'].car.sum()+p['ypc_prior'])
                f_=de.loc[o].ypc/LG['ypc'];notch=1.0
                if mod: notch=1+p['notch'] if de.loc[o].rush_epa>LG['rush_epa']+.05 else (1-p['notch'] if de.loc[o].rush_epa<LG['rush_epa']-.05 else 1)
                lf=(1+p['leadf'] if lead else 1-p['leadf']) if mod else 1
                ym_=Cr[1]*ypc*f_*notch*lf;ys=c['pr'].yds*(Cr[1]/max(.5,c['pr'].car.mean()))*f_*notch*lf
                Yr,_=two(ys.values,ym_,ys.std(ddof=1) if n>1 else ym_*.35,count=False,pick=p['pick']);r['rush yds']=Yr;r['_rushb']=ym_
            tm=tgt_pool*c['ts'];cr=(c['pt'].rec.sum()+LGCR.get(pos,.65)*20)/(c['pt'].tgt.sum()+20);rm=tm*cr
            rs=c['pt'].rec*(tm/max(.3,c['pt'].tgt.mean()));Rc,_=two(rs.values,rm,rs.std(ddof=1) if n>1 else rm*.4,pick=p['pick']);r['receptions']=Rc;r['_recall']=rm
            ypt=(c['pt'].yds.sum()+LGYT.get(pos,7)*20)/(c['pt'].tgt.sum()+20);yf_=de.loc[o].ypa/LG['ypa'];rym=tm*ypt*yf_
            rys=c['pt'].yds*(tm/max(.3,c['pt'].tgt.mean()))*yf_;Ry,_=two(rys.values,rym,rys.std(ddof=1) if n>1 else rym*.45,count=False,pick=p['pick']);r['rec yds']=Ry
            r['_n']=n;r['_isrb']=isrb;r['_pos']=pos;rows[c['gid']]=r
        # receptions reconciled to completions (volume.py R2): listed rec scaled so listed + unlisted expected = QB comp median
        if p['recon']:
            allr={c['gid']:tgt_pool*c['ts']*(c['pt'].rec.sum()+LGCR.get(c['pos'],.65)*20)/(c['pt'].tgt.sum()+20) for c in cand if not c['out']}
            unl=sum(v for g,v in allr.items() if g not in rows);sl=sum(r['receptions'][1] for r in rows.values());comp=V['out']['completions'][1]
            if sl>0:
                k=max(.5,min(1.6,(comp-unl)/sl))
                for r in rows.values(): r['receptions']=r['receptions']*k
        return rows
def run(W,games,p):
    m=Model(W,p);res=[]
    for a,h in games:
        g=PB[(PB.week==W)&(PB.away_team==a)&(PB.home_team==h)]
        qa=g[(g.posteam==a)&(g.pass_attempt==1)].passer_player_id.value_counts().idxmax();qh=g[(g.posteam==h)&(g.pass_attempt==1)].passer_player_id.value_counts().idxmax()
        sc=m.score(a,h,qa,qh);mg=sc[h]['score']-sc[a]['score']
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
            T[t]['sacks_def']=poisson.median(T[o]['V']['sacks'])
        res.append(dict(W=W,a=a,h=h,T=T,margin=mg))
    return res
