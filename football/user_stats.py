"""USER_STATS.md (user-facing): per game plain-English read + game/team projections + per-player floor/median table.
Sources: volume model (VP.pkl), game model (R.pkl, Poisson rows in game files §11), nflverse 2026 pbp (team per-drive rates, per-game longest plays). Only gate-verified players appear (VP is gate-filtered)."""
import pickle,os,re,numpy as np,pandas as pd
from order_lib import games as ko_games
from scipy.stats import poisson
OUT=os.environ.get('OUT','week7')
R={(r['a'],r['h']):r for r in pickle.load(open('R.pkl','rb'))};VP=pickle.load(open('VP.pkl','rb'))
P=pd.read_pickle('all.pkl');c=pd.read_pickle('clean.pkl');off=pd.read_pickle('off.pkl');de=pd.read_pickle('de.pkl')
dn=dict(pd.read_csv('players.csv',low_memory=False)[['gsis_id','display_name']].dropna().values)
import td_share as _TS  # FIX A (Dec 5 2026): TD share model v2, backtest/FIX_A_TD_SHARE_20261205.md
_PO={'QB':0,'RB':1,'FB':1,'WR':2,'TE':3};_pp=pd.read_csv('players.csv',low_memory=False)
_pp=_pp[_pp.position.isin(list(_PO))].dropna(subset=['display_name']).assign(o=lambda d:d.position.map(_PO)).sort_values('o')
POSN=_pp.drop_duplicates('display_name').set_index('display_name').position.replace({'FB':'RB'}).to_dict()
# drive-level rates
d=P[P.drive.notna()&P.posteam.notna()].groupby(['game_id','posteam','fixed_drive']).agg(res=('fixed_drive_result','first'),defteam=('defteam','first')).reset_index()
fgd=d.assign(fg=d.res.eq('Field goal'),td=d.res.eq('Touchdown'))
LGfg,LGtd=fgd.fg.mean(),fgd.td.mean()
# TD-FACTS (Dec 5 2026, James: TD write-ups must show the football, not generalizations): season-to-date red-zone facts per team,
# offense and defense, with league ranks. Recording only; no number below feeds a projection.
_rzd=P[P.drive.notna()&P.posteam.notna()].groupby(['game_id','posteam','fixed_drive']).agg(minyl=('yardline_100','min'),res=('fixed_drive_result','first'),defteam=('defteam','first')).reset_index()
_rzd=_rzd[_rzd.minyl<=20]
def _rz_table(col):
    g=P[P.posteam.notna()].groupby(col).game_id.nunique()
    x=_rzd.groupby(col).agg(trips=('res','size'),td=('res',lambda r:(r=='Touchdown').sum()))
    x['games']=g;x['trips_pg']=x.trips/x.games;x['td_rate']=x.td/x.trips
    return x
RZO=_rz_table('posteam');RZD=_rz_table('defteam')
RZO['rank_td_rate']=RZO.td_rate.rank(ascending=False,method='min').astype(int);RZO['rank_trips']=RZO.trips_pg.rank(ascending=False,method='min').astype(int)
RZD['rank_td_rate']=RZD.td_rate.rank(ascending=True,method='min').astype(int);RZD['rank_trips']=RZD.trips_pg.rank(ascending=True,method='min').astype(int)  # defense rank 1 = allows the fewest
_rtd=P[(P.rush_touchdown==1)&(P.qb_scramble!=1)&P.defteam.notna()].groupby('defteam').size()
RZD['rush_td_pg']=(_rtd.reindex(RZD.index).fillna(0)/RZD.games);RZD['rank_rush_td']=RZD.rush_td_pg.rank(ascending=True,method='min').astype(int)
def td_facts(t,o,nm):
    """Season-to-date football facts for one player's TD write-up (counts from 2026 pbp in all.pkl)."""
    c=P[P.posteam==t];r=c[c.rush_attempt==1];q=c[(c.pass_attempt==1)&c.receiver_player_id.notna()]
    rn=r.rusher_player_id.map(dn);qn=q.receiver_player_id.map(dn)
    def cnt(m,yl): return int(((m==nm)&(yl)).sum())
    out=dict(games=int(c.game_id.nunique()),player_games=int(pd.concat([r.loc[rn==nm,'game_id'],q.loc[qn==nm,'game_id']]).nunique()),
        car=int((rn==nm).sum()),tgt=int((qn==nm).sum()),
        car20=cnt(rn,r.yardline_100<=20),car10=cnt(rn,r.yardline_100<=10),car5=cnt(rn,r.yardline_100<=5),
        tgt20=cnt(qn,q.yardline_100<=20),tgt10=cnt(qn,q.yardline_100<=10),
        team_car20=int((r.yardline_100<=20).sum()),team_car10=int((r.yardline_100<=10).sum()),team_car5=int((r.yardline_100<=5).sum()),
        team_tgt20=int((q.yardline_100<=20).sum()),team_tgt10=int((q.yardline_100<=10).sum()),
        tds=int(((c.td_player_id.map(dn)==nm)&((c.rush_touchdown==1)|(c.pass_touchdown==1))&(c.td_team==t)).sum()),
        gl_leader=(r[r.yardline_100<=5].rusher_player_id.map(dn).value_counts().head(1).to_dict()),
        team_tds=int(((c.touchdown==1)&(c.td_team==t)&((c.rush_touchdown==1)|(c.pass_touchdown==1))).sum()))
    if t in RZO.index: out['off']={k_:float(RZO.loc[t,k_]) for k_ in ('trips_pg','td_rate','rank_td_rate','rank_trips')}
    if o in RZD.index: out['opp']=dict(team=o,**{k_:float(RZD.loc[o,k_]) for k_ in ('trips_pg','td_rate','rank_td_rate','rank_trips','rush_td_pg','rank_rush_td')})
    out['n_teams']=int(len(RZO))
    return out
def rate(t,o,col):
    a=fgd[fgd.posteam==t][col];b=fgd[fgd.defteam==o][col];lg=fgd[col].mean()
    return lg+0.6*(a.mean()-lg)+0.6*(b.mean()-lg)
# team yards per game distribution
ty=P[P.play_type.isin(['pass','run'])].groupby(['posteam','game_id']).yards_gained.sum()
tya=P[P.play_type.isin(['pass','run'])].groupby(['defteam','game_id']).yards_gained.sum()
def tsec(fn,t):
    """Poisson rows kept in game file: pass TD / INTs (QB of team t) and sacks by t defense."""
    out={}
    for l in open(fn):
        m=re.match(r'\| (.+?) \| (pass TD|INTs thrown|sacks) \| (\d+) \| (\d+) \| (\d+) \| — \| Poisson λ=([\d.]+)',l)
        if m:
            nm,st=m.group(1),m.group(2)
            if st=='sacks' and nm==f'{t} defense': out['sacks']=(int(m.group(3)),int(m.group(4)),float(m.group(6)))
            if st!='sacks' and nm.endswith(f'({t})'): out[st]=(int(m.group(3)),int(m.group(4)),float(m.group(6)))
    return out
def longest(t,nm,kind):
    col='receiver_player_id' if kind=='rec' else 'rusher_player_id'
    x=P[(P.posteam==t)&P[col].notna()&((P.complete_pass==1) if kind=='rec' else (P.rush_attempt==1))]
    x=x[x[col].map(lambda g:dn.get(g))==nm]
    if not len(x): return None
    g=x.groupby('week').yards_gained.max().values
    return (np.percentile(g,20),np.median(g),len(g))
from pub_lib import week_label as _wl;_WL=_wl()
H=[f"# {_WL[0]} projections ({_WL[1]}, 2026) — games in kickoff order (ET); finished games dropped",
"Built from 2026 game data only. Format is **floor / median**: floor ≈ a bad-script game (about the 20th percentile), median = most likely. Players listed are confirmed on current active rosters and not ruled out. Every median here is the published THRESHOLDS.md number, and anything THRESHOLDS.md leaves blank (Questionable players, small samples, volatile roles) is blank here too, with the reason listed under each team.",
"Fantasy scoring (PPR): 1 per reception, 0.1 per rushing/receiving yard, 0.04 per passing yard, 4 per passing TD, 6 per rushing/receiving TD, −2 per interception. Fantasy floor = floors with no TDs; fantasy median = medians plus expected TDs (team TD projection split pass/rush by the team's 2026 TD mix and projected yards, then to players 50/50 by 2026 red-zone share and projected yards share). Longest reception/rush = his 2026 per-game longest play (20th pct / median), not scaled to this matchup. TDs, INTs, sacks, FGs: Poisson medians (counts). Rush+rec yards for QBs = rushing yards. Team yards = QB passing median + sum of each listed rusher's carries × YPC (method-b mean path; individual player rush medians use the lower of two methods, so they can sum a little below the team figure); team floor = median × (1 − 0.84 × the team's game-to-game coefficient of variation).\n"]
from pub_lib import LONG_PPR as _LP,DROPPED_COLS as _DC
if not _LP: H=[x for x in H if not x.startswith('Fantasy scoring (PPR)')]  # DROP Oct 23
US={'T':{}};BLK={}
import elo_pick as _EP  # ROUND 8
ORDK={(g['a'],g['h']):g for g in ko_games(VP.keys())}
for (a,h),rows in VP.items():  # all games computed (US.pkl feeds THRESHOLDS); output written in kickoff order below, Final games skipped
    r=R[(a,h)];sc=r['sc'];fav,m,_pm,_em=_EP.pub(r);dog=h if fav==a else a  # ROUND 8 pick-only Elo blend
    fn=f'{OUT}/{a}_at_{h}.md';T={}
    for t,o in ((a,h),(h,a)):
        dr=sc[t]['drives'];fg=dr*rate(t,o,'fg');pts=sc[t]['score']
        tds=max(0.5,(pts-3*fg)/6.95);ks=tsec(fn,t)
        tdr=rate(t,o,'td')
        # team yards reconciled to player lines: pass = QB pass yds median; rush = sum of listed rush yds medians (carries x YPC); floor = median x (1 - 0.84 x team game-to-game CV)
        rws=[x for x in rows if x[0]==t]
        pyd=sum(x[4] for x in rws if x[2]=='pass yds');VPB=pickle.load(open('VPB.pkl','rb'));ryd=sum(VPB.get((t,x[1],'rush yds'),x[4]) for x in rws if x[2]=='rush yds')
        cv=0.5*(ty.loc[t].std()/ty.loc[t].mean()+tya.loc[o].std()/tya.loc[o].mean());yy=pyd+ryd
        T[t]=dict(fg=fg,tds=tds,ks=ks,tdr=tdr,yds=(max(0,yy*(1-0.84*cv)),yy),pts=pts,pyd=pyd,ryd=ryd)
    US['T'].update(T);US.setdefault('first',{})[(a,h)]=None
    pA=T[a]['tdr']/(T[a]['tdr']+T[h]['tdr'])
    first=a if pA>=0.5 else h;pf=max(pA,1-pA)
    why=[]
    for t in (a,h):
        s,fl,p33,q=r['iq'][t]
        if s>=2: why.append(f"{t}'s offense grades poorly against this defense")
        if p33=='decline': why.append(f"{q}'s efficiency has dropped over his last 3 starts")
        elif p33: why.append(f"{q} faces a pass-rush mismatch")
    if not why: why=['the efficiency gap between the two offenses and defenses']
    tone='a close game where either script is live' if m<7 else (f'{fav} in control, so {fav} leans on the run late and {dog} has to throw' if m>=10 else f'{fav} ahead more often than not')
    L=[ORDK[(a,h)]['header'] if (a,h) in ORDK else None,f"The model expects {tone}; projected {a} {T[a]['pts']:.0f}, {h} {T[h]['pts']:.0f}. Main reasons: {'; '.join(why[:2])}."+(" Wind may trim passing and kicking." if r.get('windy') else "")+f" Treat {('both scripts' if m<7 else 'the '+fav+'-lead script')} as the base case.\n"]
    L.append(f"**Game:** total points {r['total']:.1f} | projected winner {fav} by {m:.1f} | first TD likelier: {first} ({pf:.0%}, from each offense's opponent-adjusted TD-per-drive rate) ")
    pl={}
    for tt,nm,st,fl,md in rows: pl.setdefault((tt,nm),{})[st]=(fl,md)
    gm_r=max(((k,v['rush yds'][1]) for k,v in pl.items() if 'rush yds' in v),key=lambda x:x[1])
    gm_c=max(((k,v['rec yds'][1]) for k,v in pl.items() if 'rec yds' in v),key=lambda x:x[1])
    L.append(f"**Most rushing yards (median):** {gm_r[0][1]} ({gm_r[0][0]}) {gm_r[1]:.0f} | **Most receiving yards (median):** {gm_c[0][1]} ({gm_c[0][0]}) {gm_c[1]:.0f}\n")
    L.append("| Team | Points | Field goals (floor / median) | Sacks by defense (floor / median) | Pass yds (median) | Rush yds (median) | Total yards (floor / median) |\n|---|---|---|---|---|---|---|")
    for t in (a,h):
        k=T[t];s=k['ks'].get('sacks')
        L.append(f"| {t} | {k['pts']:.1f} | {poisson.ppf(.2,k['fg']):.0f} / {poisson.ppf(.5,k['fg']):.0f} (λ {k['fg']:.1f}) | "+(f"{s[0]} / {s[1]} (λ {s[2]:.1f})" if s else "NOT FOUND")+f" | {k['pyd']:.0f} | {k['ryd']:.0f} | {k['yds'][0]:.0f} / {k['yds'][1]:.0f} |")
    COLS=['Pass att','Comp','Pass yds','Pass TD','INT','Rush att','Rush yds','Long rush','Rec','Rec yds','Long rec','Rush+rec yds','PPR pts'];_KEEP=[i for i,c_ in enumerate(COLS) if _LP or c_ not in _DC];COLS=[COLS[i] for i in _KEEP]  # DROP Oct 23
    for t in (a,h):
        k=T[t];pt=k['ks'].get('pass TD');it=k['ks'].get('INTs thrown')
        mine={nm:v for (tt,nm),v in pl.items() if tt==t}
        rush_tot=sum(v['rush yds'][1] for v in mine.values() if 'rush yds' in v) or 1
        rec_tot=sum(v['rec yds'][1] for v in mine.values() if 'rec yds' in v) or 1
        # TD split: pass share = 50% team 2026 pass-TD share + 50% projected pass-yds share; player share = 50% 2026 red-zone share (rush inside 10 / targets inside 20) + 50% projected yards share
        tp=P[(P.posteam==t)&(P.touchdown==1)&(P.td_team==t)];shp=(tp.pass_touchdown==1).sum()/max(1,len(tp))
        passTD=k['tds']*(0.5*shp+0.5*k['pyd']/max(1,k['pyd']+k['ryd']));rushTD=max(0.1,k['tds']-passTD)
        _passTD_raw=passTD;_qbcap=False  # WHY-RECORD (Dec 5 2026): recording only, no model change
        _p33=r['iq'][t][2];_qb=r['iq'][t][3]
        if _p33 or r['iq'][t][0]>=2:  # FIX Oct 19: 3.3/§10 'remove passing-TD upside (at or below his median TDs)' was applied only to the unpublished game-file row
            _g=P[(P.posteam==t)&(P.passer_player_name==_qb)&(P.pass_attempt==1)&(P.sack!=1)].groupby('week').agg(a=('pass_attempt','sum'),td=('pass_touchdown','sum'));_g=_g[_g.a>=10]
            if len(_g):
                passTD=min(passTD,max(float(_g.td.median()),0.8));_qbcap=passTD<_passTD_raw-1e-9
        from scipy.stats import poisson as _po
        pt=(int(_po.ppf(.2,passTD)),int(_po.median(passTD)),passTD)  # FIX Oct 19: pass TD floor/median from the published team-TD model (was the legacy game-file RZ-ratio λ, e.g. Purdy λ 4.70)
        _fn=f'{OUT}/{a}_at_{h}.md'
        if os.path.exists(_fn):
            _s=open(_fn).read();_s=re.sub(r'(\| [^|]+ \('+t+r'\) \| pass TD \| )\d+ \| \d+ \| \d+ \| — \| Poisson λ=[\d.]+ \| b \| (\w+) \| [^|]*\|',lambda m_:f"{m_.group(1)}{pt[0]} | {pt[1]} | {int(_po.ppf(.8,passTD))} | — | Poisson λ={passTD:.2f} | b | {m_.group(2)} | team TD model (USER_STATS: team TDs split by 2026 pass-TD mix and projected yards){'; 3.3/§10 capped at his 2026 median TDs' if (_p33 or r['iq'][t][0]>=2) else ''}; low confidence (TDs) |",_s);open(_fn,'w').write(_s)
        rz=P[(P.posteam==t)&(P.yardline_100<=10)&(P.rush_attempt==1)].rusher_player_id.map(dn).value_counts(normalize=True)
        rzt=P[(P.posteam==t)&(P.yardline_100<=20)&(P.pass_attempt==1)].receiver_player_id.map(dn).value_counts(normalize=True)
        rzs=sum(rz.get(nm,0) for nm in mine);rzts=sum(rzt.get(nm,0) for nm in mine)
        # FIX A v2 shares (season-to-date usage among this team's listed players; projected carries from the volume model)
        _r5=P[(P.posteam==t)&(P.yardline_100<=5)&(P.rush_attempt==1)].rusher_player_id.map(dn).value_counts()
        _t10=P[(P.posteam==t)&(P.yardline_100<=10)&(P.pass_attempt==1)].receiver_player_id.map(dn).value_counts()
        _tg=P.loc[(P.posteam==t)&(P.pass_attempt==1)&P.receiver_player_id.notna(),['week','receiver_player_id']].copy();_tg['n_']=_tg.receiver_player_id.map(dn);_tgp=(_tg.n_.value_counts()/_tg.groupby('n_').week.nunique()).fillna(0)
        def _sh(d):
            _s=sum(d.values());return {k_:(v_/_s if _s>0 else 0.0) for k_,v_ in d.items()}
        _V2=dict(car=_sh({n_:max(0.0,float(v_.get('rush att',(0,0))[1])) for n_,v_ in mine.items()}),c5=_sh({n_:float(_r5.get(n_,0)) for n_ in mine}),
                 t10=_sh({n_:float(_t10.get(n_,0)) for n_ in mine}),tgt=_sh({n_:float(_tgp.get(n_,0)) for n_ in mine}))
        US.setdefault('tdsplit',{})[t]=(passTD,rushTD)
        L.append(f"\n**{t}**\n\n| Player | "+' | '.join(COLS)+" |\n|---|"+'---|'*len(COLS))
        for nm,v in mine.items():
            g=lambda s,f='{:.1f}':(f.format(v[s][0])+' / '+f.format(v[s][1])) if s in v else '—'
            isqb='pass att' in v
            lr=longest(t,nm,'rush') if 'rush att' in v else None;lc=longest(t,nm,'rec') if 'receptions' in v else None
            ry=v.get('rush yds',(0,0));cy=v.get('rec yds',(0,0));rc=v.get('receptions',(0,0));py=v.get('pass yds',(0,0))
            rr=v.get('rush+rec yds',(ry[0]+cy[0],ry[1]+cy[1]) if not isqb else ry)
            etd=rushTD*(0.5*ry[1]/rush_tot+0.5*(rz.get(nm,0)/rzs if rzs else ry[1]/rush_tot))+(passTD*(0.5*cy[1]/rec_tot+0.5*(rzt.get(nm,0)/rzts if rzts else cy[1]/rec_tot)) if not isqb else 0)
            if _TS.enabled():  # FIX A (Dec 5 2026): v2 weights + calibration; the old etd is kept in US['etd_v1']
                US.setdefault('etd_v1',{})[(t,nm)]=etd
                _s2=dict(proj_rush_yds_share=ry[1]/rush_tot,proj_carry_share=_V2['car'][nm],inside10_carry_share=(rz.get(nm,0)/rzs if rzs else ry[1]/rush_tot),inside5_carry_share=(_V2['c5'][nm] if sum(_V2['c5'].values()) else ry[1]/rush_tot),
                         proj_rec_yds_share=cy[1]/rec_tot,target_share=_V2['tgt'][nm],inside20_target_share=(rzt.get(nm,0)/rzts if rzts else cy[1]/rec_tot),inside10_target_share=(_V2['t10'][nm] if sum(_V2['t10'].values()) else cy[1]/rec_tot))
                _pos='QB' if isqb else POSN.get(nm,'other');_rp,_cp,_raw=_TS.raw_etd(rushTD,passTD,_s2,isqb);_p2=_TS.calibrated_p(_raw,_pos)
                US.setdefault('td_v2',{})[(t,nm)]=dict(version=_TS.VERSION,pos=_pos,rushTD=float(rushTD),passTD=float(passTD),shares={k_:float(v_) for k_,v_ in _s2.items()},rush_part=float(_rp),rec_part=float(_cp),raw_etd=float(_raw),p=float(_p2),p_v1=float(1-np.exp(-etd)))
                etd=_TS.etd_equiv(_p2)
            US.setdefault('etd',{})[(t,nm)]=etd
            # WHY-RECORD (Dec 5 2026): every input of this etd, so the dashboard can show the arithmetic (recording only, no model change)
            _rs=(ry[1]/rush_tot);_rzs=(rz.get(nm,0)/rzs if rzs else ry[1]/rush_tot);_cs=(cy[1]/rec_tot);_rzts=(rzt.get(nm,0)/rzts if rzts else cy[1]/rec_tot)
            US.setdefault('etd_why',{})[(t,nm)]=dict(pts=float(k['pts']),fg=float(k['fg']),tds=float(k['tds']),shp=float(shp),pyd=float(k['pyd']),ryd=float(k['ryd']),
                pass_yd_share=float(k['pyd']/max(1,k['pyd']+k['ryd'])),pass_share=float(_passTD_raw/k['tds']) if k['tds'] else 0.0,passTD_raw=float(_passTD_raw),passTD=float(passTD),rushTD=float(rushTD),qb_cap=bool(_qbcap),
                is_qb=bool(isqb),ry=float(ry[1]),rush_tot=float(rush_tot),ry_share=float(_rs),rz_share=float(_rzs),cy=float(cy[1]),rec_tot=float(rec_tot),cy_share=float(_cs),rzt_share=float(_rzts),
                rush_part=float(rushTD*(0.5*_rs+0.5*_rzs)),rec_part=float(0 if isqb else passTD*(0.5*_cs+0.5*_rzts)),etd=float(etd),  # with v2 on, rush_part/rec_part are the v1 pieces and etd is the v2-equivalent
               
                blank_teammates=int(sum(1 for _n,_v in mine.items() if 'pass att' not in _v and _v.get('rush yds',(0,0))[1]==0 and _v.get('rec yds',(0,0))[1]==0 and _n!=nm)),
                v2=US.get('td_v2',{}).get((t,nm)),etd_v1=float(US.get('etd_v1',{}).get((t,nm),etd)),facts=td_facts(t,(h if t==a else a),nm))
            fl_=rc[0]+0.1*(ry[0]+cy[0])+0.04*py[0]+((4*pt[0]-2*(it[1] if it else 0)) if isqb and pt else 0)
            md_=rc[1]+0.1*(ry[1]+cy[1])+0.04*py[1]+6*etd+((4*passTD-2*(it[2] if it else 0.7)) if isqb else 0)
            US.setdefault('fant',{})[(t,nm)]=md_;US.setdefault('long',{})[(t,nm)]=(lr,lc)
            cells=[g('pass att'),g('completions'),g('pass yds','{:.0f}'),(f"{pt[0]} / {pt[1]}" if isqb and pt else '—'),(f"{it[0]} / {it[1]}" if isqb and it else '—'),
                   g('rush att'),g('rush yds','{:.0f}'),(f"{lr[0]:.0f} / {lr[1]:.0f}" if lr else '—'),g('receptions'),g('rec yds','{:.0f}'),(f"{lc[0]:.0f} / {lc[1]:.0f}" if lc else '—'),
                   f"{rr[0]:.0f} / {rr[1]:.0f}",f"{fl_:.1f} / {md_:.1f}"]
            cells=[cells[i] for i in _KEEP];L.append(f"| {nm} | "+' | '.join(cells)+' |')
    BLK[(a,h)]=L+['']
for k in ORDK: H+=BLK[k]
open(f'{OUT}/USER_STATS.md','w').write('\n'.join(H))
pickle.dump(US,open('US.pkl','wb'))
print('USER_STATS written')
