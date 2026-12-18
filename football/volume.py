import pandas as pd, numpy as np, json, pickle, os
src=open('gen.py').read().split('GAMES=')[0]; exec(src)
R={ (r['a'],r['h']):r for r in pickle.load(open('R.pkl','rb'))}
# TNF FIX 1 (backtest Oct 23, kept; backtest/TNF_FIXES_BACKTEST.md): config flags in model_flags.json
_MF=json.load(open('model_flags.json')) if os.path.exists('model_flags.json') else {}
QB_OVL_CAP=float(_MF.get('qb_overlay_cap') or 0)  # cap on the stacked IQ-fade (x0.9) + 3.3 floor-band pull cut to the QB pass-yds median (0 = off)
QB_OVL_DEC_CUT=_MF.get('qb_overlay_decline_cut')  # 3.3 fired only via 4.2 decline (IQ<2): fixed cut instead of floor-band pull (None = off)
# IMPROVE Oct 24 2026 (backtest/IMPROVE_20261024.md cand 3, kept): disclosed published-number calibration. Walk-forward per-category multiplier
# (2026 rows of earlier weeks only, shrunk toward 1 with 50 rows, never above 1) applied to the published floor/median/ceiling of player
# rush att / rush yds / receptions / rec yds AFTER team reconciliation. Method b column keeps the uncalibrated mean. null/{} = off.
PUB_CAL={k:float(v) for k,v in ((_MF.get('publish_calibration') or {}).get('k') or {}).items()}
GL=list(R.keys())  # WEEK SETUP Oct 20: every game gen.py built this week, kickoff order (was the hard-coded Week 6 list)
SN=pd.read_csv('snaps.csv');PL=pd.read_csv('players.csv',low_memory=False)[['gsis_id','pfr_id','display_name','position']]
g2p=dict(zip(PL.gsis_id,PL.pfr_id));g2n=dict(zip(PL.gsis_id,PL.display_name));g2pos=dict(zip(PL.gsis_id,PL.position))
DEPIDS=PASS  # GATE (§1.5): only gate-passed players (both roster sources active, not Out/Doubtful/IR)
SNT=f"nflverse snap_counts 2026 (PFR), pulled {__import__('datetime').datetime.fromtimestamp(os.path.getmtime('snaps.csv')).strftime('%b %d %H:%M')} ET"
pp=P[P.play_type.isin(['pass','run'])&(P.qb_kneel!=1)&(P.qb_spike!=1)].copy()
# F14.17 score-state filter (|score diff|<=7, no 2-minute/4-minute snaps) + F14.22/F14.26 recent window (60% last 4 games / 40% season)
nf=pp[(pp.score_differential.abs()<=7)&(pp.half_seconds_remaining>120)&~((pp.qtr==4)&(pp.game_seconds_remaining<=240)&(pp.score_differential>0))]
nfw=nf.groupby(['posteam','week']).agg(db=('qb_dropback','sum'),plays=('play_id','size'))
def base_pr(t):
    w=nfw.loc[t];s=w.db.sum()/w.plays.sum();l4=w.tail(4);r4=l4.db.sum()/l4.plays.sum()
    return 0.6*r4+0.4*s,s,r4,int(w.plays.sum())
tw=pp.groupby(['posteam','week']).agg(plays=('play_id','size'),db=('qb_dropback','sum'),rush=('rush_attempt','sum'),att=('pass_attempt','sum'))
dpl=pp.groupby(['defteam','week']).size().groupby('defteam').median()
NGD=pp.groupby('defteam').week.nunique()  # R17: opponent defensive games played (shrink weight n/(n+3))
OPPK=3
DPRF=nf.groupby('defteam').qb_dropback.mean()-nf.qb_dropback.mean()  # R17 pace: neutral-state dropback rate faced minus league
LGPR=nf.qb_dropback.mean();LGPL=pp.groupby(['posteam','week']).size().mean()  # F14.61 median
LGCP=c[(c.pass_attempt==1)&(c.sack!=1)].complete_pass.mean()  # 2026 league completion rate (clean plays), user-approved Oct 20
PRGAP=pp.qb_dropback.mean()-nf.qb_dropback.mean()  # REFINE R1 (Oct 20, kept): league all-situation minus neutral-state dropback rate, added to the neutral base (current season)
def active_weeks(team,gid):
    pf=g2p.get(gid);s=SN[(SN.team==team)&(SN.pfr_player_id==pf)&(SN.offense_snaps>=8)] if isinstance(pf,str) else SN.iloc[0:0]
    return sorted(s.week.unique()), (s.groupby('week').offense_pct.first() if len(s) else pd.Series(dtype=float))
def sd_floor(m,sd): return max(sd, np.sqrt(max(m,0.01)))
def two(vals,scale,mean,sdg,count=True):
    """method a: percentiles of scaled game log; method b: mean±0.84sd. returns (a,b,pick,label)"""
    v=np.array(vals,float)*scale
    sd=sd_floor(mean,sdg) if count else max(sdg,mean*0.25)
    if len(v)<3: sd=max(sd,mean*0.35)
    b=np.array([max(0,mean-0.84*sd),mean,mean+0.84*sd])
    if len(v)==0: return None,b,b,'b (n=0)'
    a=np.maximum(np.percentile(v,[20,50,80]),0)  # R2 FIX: no negative floors
    if len(v)<3: return a,b,b,'b (n<3)'
    if PICK=='b': return a,b,b,'b (backtest R2: mean path; lower-of-two biased low)'
    if a[1]>b[1]: return a,b,b,'b'
    if (a[1]-a[0])<0.25*(b[1]-b[0]) or (a[2]-a[1])<0.25*(b[2]-b[1]):
        # AUDIT FIX: collapsed small-n percentiles (e.g. 1.2/1.2/1.2): keep method-a median, widen only the collapsed side by half the method-b spread
        f0=a[0] if (a[1]-a[0])>=0.25*(b[1]-b[0]) else max(0,a[1]-0.5*(b[1]-b[0]))
        c0=a[2] if (a[2]-a[1])>=0.25*(b[2]-b[1]) else a[1]+0.5*(b[2]-b[1])
        return a,b,np.array([f0,a[1],c0]),'a (collapsed side widened)'
    return a,b,a,'a'
PICK=os.environ.get('PICK','b')  # BACKTEST R2: 'b' = method-b mean path (overrides rulebook 11.2 lower-of-two); PICK=lower restores the rulebook rule
import json as _j,os as _o
M73=_j.load(open('mods73.json')) if _o.path.exists('mods73.json') else {}
MOD=True  # R2: False = core run (no script/backup/funnel/wind/IQ/3.3/check-down/3.9/lead modifiers) used for the 2-notch cap
LGCR={'WR':0.63,'TE':0.70,'RB':0.78,'FB':0.75};LGYT={'WR':8.3,'TE':7.2,'RB':5.6,'FB':5}
def team_vol(t,o,margin_t,qbn,iq,p33,windy,lam_s):
    wo=NGD.get(o,0)/(NGD.get(o,0)+OPPK)
    pace_pl=0.5*(dpl.get(o,LGPL)-LGPL)*wo  # BACKTEST R17 'pace' (kept: MAE better on tune AND holdout): opp plays-allowed delta, shrunk by opp games
    plays=tw.loc[t].plays.median()+(pace_pl if MOD else 0)  # F14.61 team median; core (MOD=False) has no opponent term
    w=tw.loc[t];pr0,prs,pr4,nn=base_pr(t)
    pr0=pr0+PRGAP  # REFINE R1 pr_off
    ng=len(w);pr0=(ng*pr0+2*LGPR)/(ng+2);plays=(ng*plays+2*LGPL)/(ng+2)  # BACKTEST R9: shrink team plays and base pass rate toward league with 2 pseudo-games
    plays=(ng*plays+2*LGPL)/(ng+2)  # REFINE R2 pl_k=2 (kept): second plays shrink toward league, 2 pseudo-games
    adj=[];pr=pr0
    if not MOD:
        db=plays*pr;return dict(plays=plays,pr0=pr0,pr=pr,db=db,rush=plays-db,adj=['core: no modifiers'])
    s=max(-0.06,min(0.06,-0.006*margin_t))*(0.5 if margin_t>0 else 1);pr+=s;adj.append(f'script {s:+.3f}'+(' (lead side at half strength, VARIANCE fix Oct 20)' if margin_t>0 else ''))  # VARIANCE (kept): favourites kept passing more than modeled
    if MOD and margin_t<0: _tx=min(0.05,0.003*(-margin_t));pr+=_tx;adj.append(f'trail pass boost {_tx:+.3f} (backtest W6 review K1)')
    if backup(t): pr-=0.02;adj.append('4.4 backup/new QB -0.02')  # INJURY-FIRST Oct 22: returning starters (QB note role 'returning') excluded
    fz=DPRF.get(o,0)*wo;pr+=fz;adj.append(f"R17 pace: {o} pass rate faced {fz:+.3f} (shrunk, replaces ±0.015 funnel); plays {pace_pl:+.1f}")
    if windy: pr-=0.02;adj.append('8.1 wind -0.02')
    db=plays*pr;rush=plays-db
    adj.insert(0,f'base = F14.17 neutral-state dropback rate {prs:.1%} season / {pr4:.1%} last 4 (n={nn} snaps), F14.26 60/40')
    return dict(plays=plays,pr0=pr0,pr=pr,db=db,rush=rush,adj=adj)
def player_rows(a,h):
    r=R[(a,h)];out=[]
    windy=r['windy']
    tv={}
    for t,o in ((a,h),(h,a)):
        margin_t=r['margin'] if t==h else -r['margin']
        iq,trig,p33,qbn=r['iq'][t]
        CF=0.93 if (MOD and r.get('circ',{}).get(t)) else 1.0  # 8.2 circadian efficiency lean (gen.py CIRC_EFF); core run excludes it so the 11.4 cap sees it
        IE=float(r.get('ieff',{}).get(t,1.0)) if MOD else 1.0  # MNF RESCRIPT Oct 19: 7.3/7.4 official-inactives efficiency factor (gen.py inact_delta), modifier so the 11.4 cap sees it
        if not MOD: iq,p33,windy=0,False,False
        else: windy=r['windy']
        oq=r['iq'][o]
        qs=qbstats(t,qbn)
        # sacks λ (same as main file 3.4)
        att0=np.nanmean([qs['att_s'],qs['att_l2']]) if qs['starts'] else 32
        sr=(qs['sack'] if qs['n_db']>=40 else LG['sack'])  # R17: opponent sack-rate term dropped (automated 'sack' adj hurt MAE on both splits)
        V=team_vol(t,o,margin_t,qbn,iq,p33,windy,None)
        outs=out_names(t)
        rows=[];L=rows.append
        lead='LEAD' if margin_t>0 else 'TRAIL'
        # QB
        qid=P[(P.posteam==t)&(P.passer_player_name==qbn)].passer_player_id.mode()
        qid=qid.iat[0] if len(qid) else None
        if not ((qid and (t,qid) in PASS) or (t in QB and (t,QB[t][1]) in PNAME)): raise SystemExit(f'GATE FAIL: {t} QB {qbn} not confirmed by roster gate')
        scr_rate=qs['scr'] if qs['n_db']>=40 else 0.04
        sacks=V['db']*sr; scr=V['db']*scr_rate
        att=V['db']-sacks-scr
        gl=qs['gl'];tvol=tw.loc[t]
        scale=att/gl.att.mean() if len(gl) else 1
        sdg=gl.att.std(ddof=1) if len(gl)>1 else att*0.15
        A=two(gl.att.values if len(gl) else [],1.0,att,sdg if not np.isnan(sdg) else att*0.15)
        drv=f"plays {V['plays']:.1f} x pass rate {V['pr']:.1%} (base {V['pr0']:.1%}; {', '.join(V['adj'])}) = {V['db']:.1f} db - sacks {sacks:.1f} - scr {scr:.1f}"
        L((qbn,'pass att',A,len(gl),drv))
        cp=(gl.comp.sum()+LGCP*300)/(gl.att.sum()+300) if len(gl) else LGCP-0.02  # REFINE R2 prior 300 att; user-approved Oct 20: 2026 league completion rate instead of fixed 64%
        if p33 or iq>=2: cp*=0.98
        cm=A[2][1]*cp
        C=two(gl.comp.values if len(gl) else [],A[2][1]/max(1,gl.att.mean()) if len(gl) else 1,cm,(gl.comp.std(ddof=1) if len(gl)>1 else cm*0.2))
        L((qbn,'completions',C,len(gl),f'att median x comp% {cp:.1%} (shrunk to 2026 league {LGCP:.1%} w/300 att prior){"; 3.3/IQ -2%" if (p33 or iq>=2) else ""}'))
        ypa=(0.5*qs['ypa_s']+0.5*qs['ypa_l2']) if len(gl) else LG['ypa']*0.92  # REFINE R2 (kept): L2 weight 0.25 -> 0.5 (was 0.5 before R13)
        n_att=gl.att.sum() if len(gl) else 0;ypa=(ypa*n_att+LG['ypa']*1.0*100)/(n_att+100)  # BACKTEST R5: prior = league YPA (was 95%)
        mf=1.0;yf=mf*(0.9 if iq>=2 else 1)*(0.95 if windy else 1)
        ym=A[2][1]*ypa*yf*CF*IE
        Y=two(gl.yds.values if len(gl) else [],A[2][1]/max(1,gl.att.mean())*yf*CF*IE if len(gl) else 1,ym,(gl.yds.std(ddof=1) if len(gl)>1 else ym*0.25),count=False)
        pick=Y[2].copy();_ref=pick[1]/(0.9 if iq>=2 else 1);_ovn='';_pull=''
        if p33 or iq>=2:
            if p33=='decline' and iq<2 and QB_OVL_DEC_CUT is not None: pick=pick*(1-float(QB_OVL_DEC_CUT));_ovn=f'; 3.3 via 4.2 decline only: fixed -{float(QB_OVL_DEC_CUT):.0%} (TNF fix 1, replaces floor-band pull)'
            else: _pre=float(pick[1]);pick[1]=pick[0]+0.5*(pick[1]-pick[0]);_pull=f' {_pre:.0f} -> {float(pick[1]):.0f} ({float(pick[1])/_pre-1:+.0%})' if _pre>0 else ''  # FIX D: size of the pull
        if QB_OVL_CAP>0 and pick[1]<_ref*(1-QB_OVL_CAP): pick=pick*(_ref*(1-QB_OVL_CAP)/pick[1]);_ovn+=f'; IQ+3.3 stacked cut capped at -{QB_OVL_CAP:.0%} (TNF fix 1)'
        Y=(Y[0],Y[1],pick,Y[3])
        L((qbn,'pass yds',Y,len(gl),f'att x YPA {ypa:.2f} (75/25 season/L2 per backtest R13, shrunk) {mf:.2f}{"; IQ fade -10%" if iq>=2 else ""}{"; 8.2 circadian x0.93" if CF<1 else ""}{f"; 7.3/7.4 official inactives x{IE:.3f}" if abs(IE-1)>1e-6 else ""}{("; 3.3 median pulled to floor band"+_pull) if ((p33 or iq>=2) and not _ovn.startswith('; 3.3 via')) else ""}{_ovn}{"; wind -5%" if windy else ""}'))
        # QB rushing
        qr=P[(P.posteam==t)&(P.rusher_player_id==qid)&(P.rush_attempt==1)] if qid else P.iloc[0:0]
        qrg=qr.groupby('week').agg(att=('rush_attempt','sum'),yds=('rushing_yards','sum'))
        qrg=qrg[qrg.index.isin(gl.index)] if len(gl) else qrg
        running = len(qrg)>0 and (qrg.yds.mean()>=20 or qrg.att.mean()>=5)
        des=qr[qr.qb_scramble!=1].groupby('week').size().reindex(qrg.index).fillna(0).mean() if len(qrg) else 0
        qra=des+scr
        if running:
            Ra=two(qrg.att.values,1.0,qra,qrg.att.std(ddof=1) if len(qrg)>1 else qra*0.3)
            L((qbn,'rush att',Ra,len(qrg),f'designed runs {des:.1f}/g + scrambles {scr:.1f} (scramble rate {scr_rate:.1%} x db)' + ('; 3.5 mobile vs strong rush +1 notch' if (p33 is True or (bool(p33) and p33!='decline')) else '')))
            ypc=(qrg.yds.sum()+5.0*20)/(qrg.att.sum()+20)
            m=Ra[2][1]*ypc*CF*(1.1 if (bool(p33) and p33!='decline') else 1)  # 3.5 applies only to a strong-rush 3.3 trigger, not the 4.2-decline route
            Ry=two(qrg.yds.values,1.0,m,qrg.yds.std(ddof=1) if len(qrg)>1 else m*0.4,count=False)
            L((qbn,'rush yds',Ry,len(qrg),f'rush att {Ra[2][1]:.2f} x YPC {ypc:.2f} (shrunk toward 5.0 over 20 att)'+(f'; 8.2 circadian x{CF:.2f}' if CF<1 else '')+('; 3.5 mobile vs strong rush +10%' if (bool(p33) and p33!='decline') else '')))  # P0 Dec 18 2026: print every factor so the write-up can show it (numbers unchanged)
        # skill players
        tg=P[(P.posteam==t)&(P.pass_attempt==1)&P.receiver_player_id.notna()]
        ru=P[(P.posteam==t)&(P.rush_attempt==1)&P.rusher_player_id.notna()]
        ruNQ=ru[ru.rusher_player_id.map(lambda x:g2pos.get(x)!='QB')]  # AUDIT FIX: non-QB rushes for share denominator
        ids=set(tg.receiver_player_id)|set(ru.rusher_player_id)
        team_att_w=tg.groupby('week').size();team_ru_w=ruNQ.groupby('week').size()
        cand=[];dropped=[]
        for gid in ids:
            if gid==qid: continue
            gone=(t,gid) not in DEPIDS  # AUDIT FIX: not on current depth chart (traded/released/practice squad) -> treated like Out (share redistributed, not listed)
            pos=g2pos.get(gid,'?')
            if pos=='QB': continue
            nm=g2n.get(gid,gid)
            wk,_=active_weeks(t,gid)
            if not wk: continue
            pt=tg[tg.receiver_player_id==gid].groupby('week').agg(tgt=('pass_attempt','size'),rec=('complete_pass','sum'),yds=('receiving_yards','sum')).reindex(wk).fillna(0)
            pr_=ru[ru.rusher_player_id==gid].groupby('week').agg(car=('rush_attempt','size'),yds=('rushing_yards','sum')).reindex(wk).fillna(0)
            isout=(nm in outs) or gone
            if gone: dropped.append(nm)
            cand.append(dict(gid=gid,nm=nm,pos=pos,wk=wk,pt=pt,pr=pr_,out=isout,tpg=pt.tgt.mean(),cpg=pr_.car.mean()))
        # R2 FIX: target shares measured only in weeks where the current top-3 active pass-catchers all played (fallback: own active weeks if <2 such weeks)
        core=sorted([c for c in cand if not c['out'] and len(c['wk'])>=1],key=lambda c:-c['tpg'])[:3]
        cwk=set.intersection(*[set(c['wk']) for c in core]) if core else set()
        V['core_rec']=[c['nm'] for c in core];V['core_wk']=sorted(cwk)
        V['rec_log']={c['nm']:[float(x) for x in c['pt'].yds.values] for c in cand}  # R20 Nov 26 2026: the player's own active-game receiving yards (this season, game order) for the per-player rec-yds floor (thresholds.py)
        def wsh(sh):
            s=sh.mean();l3=sh.tail(3).mean()
            return (0.5*s+0.5*l3,'L3-weighted (role change)') if abs(l3-s)>=0.05 else (0.75*s+0.25*l3,'season-weighted')
        for c in cand:
            wk=c['wk'];twk=[w for w in wk if w in cwk]
            if len(twk)<2: twk=wk;c['twin']='own active games'
            else: c['twin']=f'{len(twk)} games with current top-3 receivers active'
            tsh=c['pt'].tgt.reindex(twk)/team_att_w.reindex(twk).fillna(1);csh=c['pr'].car/team_ru_w.reindex(wk).fillna(1)
            c['ts'],c['tnote']=wsh(tsh);c['cs'],c['cnote']=wsh(csh)
        # injury redistribution: 80% of vacated share to active players proportionally (rest to unlisted depth)
        for key,pool in (('ts',None),('cs',None)):
            vac=sum(c[key] for c in cand if c['out']);act=[c for c in cand if not c['out']]
            # Oct 18 inactives fix [JUDGMENT]: vacated CARRY share goes only to active RB/FB (not WR jet sweeps or punter fakes); if no active RB with team carries, it goes to the backup-RB pool below
            rcp=[c for c in act if c['pos'] in ('RB','FB')] if key=='cs' else act
            tot=sum(c[key] for c in rcp)
            for c in act:
                c[key+'_raw']=c[key]
            if key=='ts' and tot>0 and (vac>0 or tot>1):
                # MNF RESCRIPT Oct 19 (7.4, no double counting): every target goes to an ACTIVE player. Active raw shares (each measured in his own active games) are
                # normalized to sum exactly 100%, which hands the vacated share out proportionally once (the old +80% vacated on top of shares measured in games
                # the out player missed, then a >100% trim, counted the vacancy twice)
                for c in act: c['ts']=c['ts']/tot;c['ts_norm']=1/tot
            for c in rcp:
                if key=='cs' and tot>0 and vac>0: c[key]=c[key]+0.8*vac*c[key]/tot
            if key=='cs': V['no_rb_rcp']=(tot<=0 and vac>0)
            for c in act: c[key+'_vac']=vac
            s_=sum(c[key] for c in act);capv=1.0
            if s_>capv:  # AUDIT FIX: shares from different active-week windows + redistribution summed >100% (PHI/WAS carries > team rushes)
                for c in act: c[key]*=capv/s_
                for c in act: c[key+'_norm']=capv/s_
        V['comp_med']=C[2][1];V['ts_sum']=sum(c['ts'] for c in cand if not c['out'])
        V['rec_all']={}
        for c in cand:
            if c['out']: continue
            cr0=(c['pt'].rec.sum()+LGCR.get(c['pos'],0.65)*20)/(c['pt'].tgt.sum()+20)
            V['rec_all'][c['nm']]=A[2][1]*0.97*c['ts']*cr0*(1.1 if ((p33 or iq>=2) and c['pos'] in ('RB','TE')) else 1.0)
            V.setdefault('ry_all',{})[c['nm']]=A[2][1]*0.97*c['ts']*(c['pt'].yds.sum()+LGYT.get(c['pos'],7)*20)/(c['pt'].tgt.sum()+20)*CF
        # Gate-passed RBs with no 2026 snaps for this team (arrivals/backups, e.g. PHI Carson Steele) get the unredistributed 20% of vacated carry share [JUDGMENT]; former-team stats context only
        vac_c=sum(c['cs'] for c in cand if c['out']) if any(c['out'] for c in cand) else 0
        vac_c=max([c.get('cs_vac',0) for c in cand if not c['out']]+[0])
        arr=[(g,n) for g,n in GATE['teams'][t]['arrivals_passed'].items() if g2pos.get(g) in ('RB','FB')] if vac_c>=0.25 else []
        if V.get('no_rb_rcp'):  # no active RB with qualifying team snaps: gate-passed RBs without qualifying snaps (e.g. CLE McLaughlin) join the pool and it takes the full vacated share
            cids={c['gid'] for c in cand}
            arr+=[(g,n) for g,n in GATE['teams'][t]['passed'].items() if g2pos.get(g) in ('RB','FB') and g not in cids and (g,n) not in arr]
        V['arr_rb']=[(n,(1.0 if V.get('no_rb_rcp') else 0.2)*vac_c/len(arr)) for g,n in arr] if arr else []
        _as=sum(s for _,s in V['arr_rb']);_act=[c for c in cand if not c['out']];_tot=sum(c['cs'] for c in _act)
        if _as and _tot+_as>1:
            for c in _act: c['cs']*= (1-_as)/_tot
        rb_pool=V['rush']-des  # non-QB designed carries (team rushes minus QB designed; scrambles counted as dropbacks)
        tgt_pool=A[2][1]*0.97  # AUDIT FIX: tie targets to the reported QB attempt median (was the unreported mean), so receptions reconcile with completions
        for c in sorted([c for c in cand if not c['out']],key=lambda c:-(c['cpg']*1.0+c['tpg'])):
            n=len(c['wk']);nm=c['nm'];pos=c['pos']
            isrb=pos in ('RB','FB') and (c['cpg']>=2 or rb_pool*c['cs']>=2)  # Oct 18: also list a backup RB whose PROJECTED carries reach 2 after an RB1 goes inactive (e.g. CLE McLaughlin)
            isrec=c['tpg']>=2
            if not (isrb or isrec): continue
            red=(f"; +{0.8*c['cs_vac']*100:.0f}pp vacated carry share redistributed" if (isrb and c['cs_vac']>0) else '')+(f"; shares scaled x{c['cs_norm']:.2f} so team sum<=100%" if 'cs_norm' in c else '')
            redt=(f"; vacated tgt share {c['ts_vac']:.0%} redistributed once (active shares normalized to 100%)" if c['ts_vac']>0 else '')+(f"; shares scaled x{c['ts_norm']:.2f} so team sum<=100%" if 'ts_norm' in c else '')
            chk = (p33 or iq>=2)
            if isrb:
                cm_=rb_pool*c['cs']
                sc_=cm_/max(0.5,c['pr'].car.mean())
                Cr=two(c['pr'].car.values,sc_,cm_,c['pr'].car.std(ddof=1) if n>1 else cm_*0.3)
                L((nm,'rush att',Cr,n,f"team non-QB-designed rushes {rb_pool:.1f} x non-QB carry share {c['cs']:.1%} ({c['cnote']}{red})"))
                ypc=(c['pr'].yds.sum()+LG['ypc']*50)/(c['pr'].car.sum()+50)
                f_=1.0;notch=1.0  # R17: opponent YPC factor and 3.9 rush-EPA notch dropped (automated 'rush' adj hurt MAE on both splits)
                lf=(0.92 if iq>=2 else 1.0)*((1.03 if lead=='LEAD' else 0.97) if MOD else 1.0)*CF
                ym_=Cr[2][1]*ypc*f_*notch*lf
                ys=c['pr'].yds*(Cr[2][1]/max(0.5,c['pr'].car.mean()))*f_*notch*lf
                Yr=two(ys.values,1.0,ym_,ys.std(ddof=1) if n>1 else ym_*0.35,count=False)
                L((nm,'rush yds',Yr,n,f"carries x YPC {ypc:.2f} (shrunk 50 car) (no opponent YPC factor: backtest R17); script {lead} x{((1.03 if lead=='LEAD' else 0.97) if MOD else 1.0):.2f}{'; IQ lead-cut x0.92' if iq>=2 else ''}{'; 8.2 circadian x0.93' if CF<1 else ''}"))  # FIX D Dec 5 2026: every modifier prints its number
            # targets -> receptions (+ rec yds)
            tm=tgt_pool*c['ts']
            cr=(c['pt'].rec.sum()+LGCR.get(pos,0.65)*20)/(c['pt'].tgt.sum()+20)
            cdf=1.1 if (chk and pos in ('RB','TE')) else 1.0
            m73=(M73.get(t,{}).get(nm,[1.0,''])) if MOD else [1.0,''];cdf*=m73[0]  # 7.3 coverage-defender cascade (mods73.json, sourced)
            rm=tm*cr*cdf
            rs=c['pt'].rec*(tm/max(0.3,c['pt'].tgt.mean()))*cdf
            Rc=two(rs.values,1.0,rm,rs.std(ddof=1) if n>1 else rm*0.4)
            L((nm,'receptions',Rc,n,f"team targets {tgt_pool:.1f} x tgt share {c['ts']:.1%} ({c['tnote']}, {c['twin']}{redt}) x catch% {cr:.0%}{'; 3.7 check-down +10%' if (chk and pos in ('RB','TE')) else ''}{'; '+m73[1] if m73[0]!=1 else ''}"))
            ypt=(c['pt'].yds.sum()+LGYT.get(pos,7)*40)/(c['pt'].tgt.sum()+40)  # VARIANCE (kept): yards/target prior 20 -> 40 targets
            yf_=1.0*(0.9 if (chk and pos=='WR') else 1)*(0.95 if windy else 1)*m73[0]*CF
            rym=tm*ypt*yf_
            rys=c['pt'].yds*(tm/max(0.3,c['pt'].tgt.mean()))*yf_
            Ry=two(rys.values,1.0,rym,rys.std(ddof=1) if n>1 else rym*0.45,count=False)
            if pos in ('RB','FB') and not isrb:
                L((nm,'rec yds',Ry,n,f'targets x yds/tgt {ypt:.2f} (targets {tm:.2f}) (<2 carries/g: rush+rec = rec)'+('; wind x0.95' if windy else '')+(f'; 7.3 coverage x{m73[0]:.2f}' if m73[0]!=1 else '')+(f'; 8.2 circadian x{CF:.2f}' if CF<1 else '')))
            elif isrb:
                L((nm,'rec yds',Ry,n,f'targets x yds/tgt {ypt:.2f} (targets {tm:.2f})'+('; wind x0.95' if windy else '')+(f'; 7.3 coverage x{m73[0]:.2f}' if m73[0]!=1 else '')+(f'; 8.2 circadian x{CF:.2f}' if CF<1 else '')))
                fl=Yr[2][0]+Ry[2][0]*0.7;md=max(Yr[2][1],Yr[2][1]+Ry[2][1]*0.85);ce=Yr[2][2]+Ry[2][2]
                tot=(c['pr'].yds+c['pt'].yds)
                L((nm,'rush+rec yds',(np.percentile(tot,[20,50,80]) if n else None,np.array([fl,md,ce]),np.array([max(fl,Yr[2][0]),max(md,Yr[2][1]),max(ce,Yr[2][2])]),'sum (floored at rush)'),n,'rush yds + rec yds medians (partial covariance), never below rush median'))
            elif pos in ('WR','TE'):
                L((nm,'rec yds',Ry,n,f"targets x yds/tgt {ypt:.2f} (targets {tm:.2f}){'; 3.7 outside WR -10%' if (chk and pos=='WR') else ''}"+('; wind x0.95' if windy else '')+(f'; 7.3 coverage x{m73[0]:.2f}' if m73[0]!=1 else '')+(f'; 8.2 circadian x{CF:.2f}' if CF<1 else '')))
        for nm_,sh_ in V.get('arr_rb',[]):
            cm_=rb_pool*sh_;Cr=two([],1.0,cm_,cm_*0.4)
            L((g2n.get(nm_,nm_),'rush att',Cr,0,f"no qualifying 2026 {t} snaps/carries; on active roster (2 sources); share = {'full' if V.get('no_rb_rcp') else 'unredistributed 20% of'} vacated carry share split among such backs ({sh_:.1%} of {rb_pool:.1f}) [JUDGMENT]"))
            ym_=cm_*LG['ypc']*CF;Yr=two([],1.0,ym_,ym_*0.45,count=False)
            L((g2n.get(nm_,nm_),'rush yds',Yr,0,f"carries x league YPC {LG['ypc']:.2f} (no current-team sample)"))
        V['dropped']=dropped
        V['mods']=[x for x in V['adj'] if not x.startswith('core')]+(['8.2 circadian efficiency x0.93 (YPA/YPC/yds per tgt)'] if CF<1 else [])+(['§10 IQ fade (QB yds -10%, RB lead-cut -8%)'] if iq>=2 else [])+(['3.3/§10 QB yds median pulled to floor band; comp -2%; 3.7 check-down'] if (p33 or iq>=2) else [])+(['8.1 wind'] if windy else [])+([f'script {lead} (RB yds x{1.03 if lead=="LEAD" else 0.97})'])
        out.append((t,o,V,rows,lead,iq,p33,qbn))
    return out
VCR={}
CAP=0.25  # R2: two notches (~12.5% each) of total modifier movement vs the core (unmodified) median, rulebook 11.4
VP={}
def capped(a,h):
    global MOD
    MOD=False;core=player_rows(a,h);MOD=True;blocks=player_rows(a,h)
    cm={(t,nm,st):K[1] for t,o,V,rows,*_ in core for nm,st,(A_,B_,K,lab),n,drv in rows}
    out=[]
    for t,o,V,rows,lead,iq,p33,qbn in blocks:
        nr=[]
        for nm,st,(A_,B_,K,lab),n,drv in rows:
            K=np.array(K,float).copy();c0=cm.get((t,nm,st))
            if c0 and c0>0.5 and K[1]>0:
                r_=K[1]/c0
                if abs(r_-1)>CAP+1e-9:
                    tgt=c0*(1+CAP*np.sign(r_-1));K=K*(tgt/K[1])
                    drv+=f"; 11.4 TWO-NOTCH CAP: modifiers moved median {r_-1:+.0%} vs core {c0:.1f}, trimmed to {CAP*np.sign(r_-1):+.0%} (modifiers in play: {', '.join(V['mods'])})"
                    lab+=' + cap'
            if c0 and c0>0.5 and K[1]>0: VCR[(t,nm,st)]=float(K[1]/c0)  # after the 11.4 cap, before reconciliation/calibration
            nr.append([nm,st,(A_,B_,K,lab),n,drv])
        ry={x[0]:x[2][2] for x in nr if x[1]=='rush yds'}
        for x in nr:
            if x[1]=='rush+rec yds' and x[0] in ry: A_,B_,K,lab=x[2];x[2]=(A_,B_,np.maximum(K,ry[x[0]]),lab)  # keep rush+rec >= rush after cap
        # R2 FIX: listed receptions reconciled so team receptions = QB completions median (unlisted players keep their expected share)
        lst={x[0] for x in nr if x[1]=='receptions'}
        unl=sum(v_ for k_,v_ in V['rec_all'].items() if k_ not in lst)
        sl=sum(x[2][2][1] for x in nr if x[1]=='receptions')
        comp=[x for x in nr if x[1]=='completions'][0][2][2][1]
        if sl>0:
            k=max(0.5,min(1.6,(comp-unl)/sl))
            for x in nr:
                if x[1]=='receptions' and abs(k-1)>0.005:
                    A_,B_,K,lab=x[2];x[2]=(A_,B_,K*k,lab);x[4]+=f"; team-reconciled x{k:.2f} (team rec = QB comp median {comp:.1f}; unlisted {unl:.1f})"
        V['rec_k']=k if sl>0 else 1
        # MNF RESCRIPT Oct 19: team receiving yards = QB pass-yds median (listed rec yds scaled; unlisted active players keep their expected yards); rush+rec moves with rec
        py=[x for x in nr if x[1]=='pass yds'][0][2][2][1]
        lry={x[0] for x in nr if x[1]=='rec yds'};unly=sum(v_ for k_,v_ in V.get('ry_all',{}).items() if k_ not in lry)
        sly=sum(x[2][2][1] for x in nr if x[1]=='rec yds');ky=1
        if sly>0:
            ky=max(0.5,min(1.6,(py-unly)/sly))
            for x in nr:
                if x[1]=='rec yds' and abs(ky-1)>0.005:
                    A_,B_,K,lab=x[2];K2=K*ky;dlt=K2-K;x[2]=(A_,B_,K2,lab);x[4]+=f"; team-reconciled x{ky:.2f} (team rec yds = QB pass yds median {py:.0f}; unlisted {unly:.0f})"
                    for y in nr:
                        if y[0]==x[0] and y[1]=='rush+rec yds': A2,B2,K3,l2=y[2];y[2]=(A2,B2,np.maximum(K3+dlt,ry.get(x[0],0)),l2)
        V['recy_k']=ky;V['recon']=dict(pass_yds=float(py),listed_rec_yds=float(sum(x[2][2][1] for x in nr if x[1]=='rec yds')),unlisted_rec_yds=float(unly),comp=float(comp),listed_rec=float(sum(x[2][2][1] for x in nr if x[1]=='receptions')),unlisted_rec=float(unl),tgt_share_sum=float(V.get('ts_sum',0)),unlisted={k_:[round(float(v_),2),round(float(V.get('ry_all',{}).get(k_,0)),1)] for k_,v_ in V['rec_all'].items() if k_ not in lst})
        if PUB_CAL:  # IMPROVE Oct 24 cand 3: calibrated published number (RECON above stays on the uncalibrated median, which reconciles to the QB lines)
            dl={}
            for x in nr:
                kc=PUB_CAL.get(x[1])
                if kc and abs(kc-1)>1e-9:
                    A_,B_,K,lab=x[2];K2=np.array(K,float)*kc
                    if x[1] in ('rush yds','rec yds'): dl[x[0]]=dl.get(x[0],0)+(K2-K)
                    x[2]=(A_,B_,K2,lab);x[4]+=f"; published calibration x{kc:.2f} (uncalibrated median {K[1]:.1f}; walk-forward 2026 fit)"
            nry={x[0]:x[2][2] for x in nr if x[1]=='rush yds'}
            for x in nr:
                if x[1]=='rush+rec yds' and x[0] in dl: A_,B_,K,lab=x[2];x[2]=(A_,B_,np.maximum(K+dl[x[0]],nry.get(x[0],0)),lab)
            V['recon']['publish_cal']=PUB_CAL
        # FIX E (Dec 5 2026): rush+rec median = rush yds median + rec yds median (the published parts). The old 'rush + 0.85 x rec'
        # partial-covariance haircut ran the wrong way: for RBs 2023-25 the median of the sum is 1.07x the sum of the medians (nflverse),
        # and on graded 2026 weeks 8-11 the sum of parts matched the mean actual (56.8 vs 56.8; old 54.2). The whole band shifts by the same amount, so the spread is unchanged.
        _ry={x[0]:float(x[2][2][1]) for x in nr if x[1]=='rush yds'};_cy={x[0]:float(x[2][2][1]) for x in nr if x[1]=='rec yds'}
        for x in nr:
            if x[1]=='rush+rec yds' and x[0] in _ry and x[0] in _cy:
                A_,B_,K,lab=x[2];K=np.array(K,float);_old=K[1];_d=_ry[x[0]]+_cy[x[0]]-_old;K=K+_d;K[0]=max(0.0,K[0])  # whole band shifts, spread kept
                x[2]=(A_,B_,K,lab);x[4]+=f"; median = rush {_ry[x[0]]:.1f} + rec {_cy[x[0]]:.1f} = {K[1]:.1f} (was {_old:.1f}; Fix E sum of parts)"
        out.append((t,o,V,nr,lead,iq,p33,qbn))
    return out
def table(a,h):
    blocks=capped(a,h);r=R[(a,h)];txt=[];VP[(a,h)]=blocks
    txt.append(f"## {a} @ {h} — projected {a} {r['sc'][a]['score']:.1f} – {h} {r['sc'][h]['score']:.1f} ({r['fav']} by {abs(r['margin']):.1f})")
    for t,o,V,rows,lead,iq,p33,qbn in blocks:
        txt.append(f"\n**{t}** ({lead}; IQ score {iq}; 3.3 {'TRIGGERED' if p33 else 'no'}; team plays {V['plays']:.1f}, pass rate {V['pr']:.1%}, dropbacks {V['db']:.1f}, rushes {V['rush']:.1f})\n")
        txt.append("| Player | Stat | Floor | Median | Ceiling | n | Method used | Method a (20/50/80) | Method b (mean±0.84sd) | Key driver |\n|---|---|---|---|---|---|---|---|---|---|")
        for nm,stat,(A_,B_,K,lab),n,drv in rows:
            fmt=(lambda x:f'{x:.1f}') if stat in ('pass att','completions','rush att','receptions') else (lambda x:f'{x:.0f}')
            aa='/'.join(fmt(x) for x in A_) if A_ is not None else '—'
            bb='/'.join(fmt(x) for x in B_)
            txt.append(f"| {nm} | {stat} | {fmt(K[0])} | {fmt(K[1])} | {fmt(K[2])} | {n} | {lab} | {aa} | {bb} | {drv} |")
    return '\n'.join(txt)
CALT=(" PUBLISHED CALIBRATION (backtest Oct 24, kept): player floor/median/ceiling for "+", ".join(f"{k} x{v:.2f}" for k,v in PUB_CAL.items())+" (walk-forward 2026 fit of actual vs projected, shrunk toward 1; never raises a number). Applied after team reconciliation, so listed receivers sum to slightly less than the QB line by design; Method b column = uncalibrated mean.") if PUB_CAL else ""
HDR=f"""Volume projections, {__import__('pub_lib').week_label()[0]} 2026 (folder {OUT}). Built {pd.Timestamp.now().strftime('%b %d %H:%M')} ET.
Sources: {NV}; {SNT} (active game = 8+ offensive snaps, so missed/DNP games are excluded and create no zero floors); {INJT}; team score/margin/IQ/3.3 from the game file.
All listed players verified on current active rosters (two sources) and not Out/Doubtful/IR. Method: team plays = median team off plays/g + 0.5 x (opp def plays allowed/g − league), shrunk by opp games n/(n+3) (F14.61; backtest R17 pace); pass rate = F14.17 neutral-score-state dropback rate weighted 60% last 4 games / 40% season (F14.22/F14.26) + script (−0.6pp per projected point of lead, cap ±6pp; trailing teams +0.3pp more per point behind, cap +5pp, backtest W6 K1) + 4.4 backup QB (−2pp) + opponent neutral pass rate faced vs league, shrunk n/(n+3) (backtest R17 pace) + wind (−2pp). Attempts = dropbacks − projected sacks − scrambles. Player volume = team volume × share; share = 75% season/25% last-3 active games, or 50/50 when last-3 differs by ≥5pp (role change); 80% of Out/Doubtful players' share redistributed proportionally; carry shares are of non-QB rushes; team share sums capped at 100%. Method a = active-game log scaled to projected volume, 20/50/80 pct; method b = projected mean ± 0.84 SD (SD ≥ √mean for counts; widened ≥35% when n<3). Reported band = method b, the projected mean path (backtest R2, documented override of the rulebook 11.2 lower-of-two rule). Target shares use only games where the team's current top-3 receivers were all active. Total modifier movement on any median capped at two notches (±25%) vs the core projection (11.4); team receptions reconciled to the QB completions median.{CALT} Negative floors clamped to 0. Floors ≈20th pct, ceilings ≈80th (script-dependent, low confidence). Pass-catchers listed = every WR/TE/RB with 2+ targets per active game; RBs with 2+ carries per active game (rush att, rush yds, receptions, rec yds, rush+rec).
"""
def sec11(a,h):
    """R2: game-file §11 rebuilt from the volume model (single source); Poisson TD/sack/INT rows kept from gen.py."""
    fn=f'{OUT}/{a}_at_{h}.md';txt=open(fn).read();pre,rest=txt.split('\n## 11. Player projections',1);old,post=rest.split('\n## 14.',1)
    keep={}
    for l in old.splitlines():
        if l.startswith('| ') and any(s in l for s in ('| pass TD |','| sacks |','| INTs thrown |')):
            m=l.split('|')[1].strip();keep.setdefault(m,[]).append(l)
    L=["\n## 11. Player projections","Single source: these rows are the volume model (VOLUME_ALL.md, same build). Method a = active-game log scaled to projected volume (20/50/80 pct); method b = projected mean ± 0.84 SD. Picked band = method b (backtest R2 replaced the rulebook 11.2 lower-of-two rule, which biased medians low). Medians capped at two notches (±25%) of modifier movement vs the core projection (11.4); team receptions reconciled to the QB completions median. Pass TD, defense sacks and INTs are Poisson rows from the game model. Samples = 2026 games only (n stated).\n",
       "| Player | Stat | Floor | Median | Ceiling | Method a (20/50/80) | Method b (mean±) | Lower | Script tag | Modifiers [rules] |\n|---|---|---|---|---|---|---|---|---|---|"]
    for t,o,V,rows,lead,iq,p33,qbn in VP[(a,h)]:
        for nm,st,(A_,B_,K,lab),n,drv in rows:
            fmt=(lambda x:f'{x:.1f}') if st in ('pass att','completions','rush att','receptions') else (lambda x:f'{x:.0f}')
            aa='/'.join(fmt(x) for x in A_) if A_ is not None else '—'
            L.append(f"| {nm} ({t}) | {st} | {fmt(K[0])} | {fmt(K[1])} | {fmt(K[2])} | {aa} | {'/'.join(fmt(x) for x in B_)} | {lab} | {lead} | {drv} (n={n}) |")
        for k_,ls in keep.items():
            if k_.endswith(f'({t})') or k_==f'{t} defense': L+=ls
    open(fn,'w').write(pre+'\n'.join(L)+'\n\n## 14.'+post)
if __name__=='__main__':
    if ('BAL','CLE') in R:  # WEEK SETUP Oct 20: Week-6-only single-game file; skipped in other weeks
        t=table('BAL','CLE')
        open(f'{OUT}/VOLUME_BAL_at_CLE.md','w').write('# VOLUME — BAL @ CLE\n'+HDR+'\n'+t)
    allt=[table(a,h) for a,h in GL]
    open(f'{OUT}/VOLUME_ALL.md','w').write('# VOLUME — ALL GAMES\n'+HDR+'\n\n'+'\n\n'.join(allt))
    for a,h in GL: sec11(a,h)
    vp={}
    for (a,h),bl in VP.items():
        for t,o,V,rows,*_ in bl:
            for nm,st,(A_,B_,K,lab),n,drv in rows: vp.setdefault((a,h),[]).append((t,nm,st,float(K[0]),float(K[1])))
    pickle.dump(vp,open('VP.pkl','wb'))
    json.dump({f'{a}@{h}':{t:V.get('recon') for t,o,V,*_ in bl} for (a,h),bl in VP.items()},open('RECON.json','w'),indent=1)
    vpb={(t,nm,st):float(B_[1]) for bl in VP.values() for t,o,V,rows,*_ in bl for nm,st,(A_,B_,K,lab),n,drv in rows}
    pickle.dump(vpb,open('VPB.pkl','wb'))
    pickle.dump({(t,nm):l for bl in VP.values() for t,o,V,*_ in bl for nm,l in (V.get('rec_log') or {}).items()},open('VPG.pkl','wb'))  # R20: per-player rec-yds game logs
    pickle.dump({(t,nm,st):n for bl in VP.values() for t,o,V,rows,*_ in bl for nm,st,_x,n,drv in rows},open('VPN.pkl','wb'))
    # MODEL RANGE (James t236u, Nov 30 2026): the picked band (p20, p50, p80) per line, same stage as VP.pkl, so thresholds.py can
    # publish the model's own 10th/90th percentiles (football/model_range.py) instead of a hit-rate-tuned floor.
    try: pickle.dump({(t,nm,st):tuple(float(x) for x in K) for bl in VP.values() for t,o,V,rows,*_ in bl for nm,st,(A_,B_,K,lab),n,drv in rows},open('VPS.pkl','wb'))
    except Exception as _e: print('VPS.pkl not written:',_e)
    try: pickle.dump(VCR,open('VPC.pkl','wb'))  # R21 (CTO PR #56): volume modifier ratio vs core median, for the shared 11.4 cap in thresholds.py
    except Exception as _e: print('VPC.pkl not written:',_e)

    try:
        import explain as _EX
        _EX.dump_volume(VP, R, os.path.join(OUT, 'WHY_VOLUME.json'))
    except Exception as _e:
        print('explain: WHY_VOLUME.json skipped:', _e)
    print(t)
