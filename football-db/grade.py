#!/usr/bin/env python3
"""grade.py - grade frozen predictions against actuals (football-only; NO betting/line data).

Joins predictions_frozen (+ predictions_frozen_lines) to games / team_game / player_week / snaps / injuries / inactives /
espn_games and writes `prediction_grades`: one 'game' row per frozen game (winner right, margin abs error, total abs
error) and one 'line' row per stat line (actual, floor hit, prediction hit, within floor-ceiling range, above ceiling,
anytime-TD hit) with football cause fields for misses (role / injury / script / weather / turnovers).
Re-grading replaces the grade rows of the same pred_id (frozen predictions are never touched).
Live rates exclude is_test rows; test rows are graded and reported in a separate, labelled section.
Usage
  /usr/bin/python3 grade.py --week 7                      # grade every frozen week-7 game whose final score is in
  /usr/bin/python3 grade.py --week 7 --game 2026_07_NE_CHI
  /usr/bin/python3 grade.py --week 7 --model-version retro-w7-test
  /usr/bin/python3 grade.py --week 7 --tuesday-report     # also write reports/week_7_report.md (misses + causes + ONE model change)
Outputs: table prediction_grades; logs/grades_YYYYMMDD.md (appended per run: hit rates by model_version and by game,
margin MAE vs 10.62 and total MAE vs 10.82 baselines); one-paragraph summary on stdout.
Exit: 0 ok, 1 any error (logged in logs/grade_YYYYMMDD.log; other games continue)."""
import sys,os,argparse,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pred_lib as P
DDL="""create table if not exists prediction_grades(
 grade_id varchar primary key, pred_id varchar, line_id varchar, kind varchar, game_id varchar, season integer, week integer,
 model_version varchar, is_test boolean, late boolean, team varchar, player varchar, stat varchar,
 floor double, prediction double, ceiling double, td_prob double, actual double, status varchar,
 floor_hit boolean, pred_hit boolean, within_range boolean, above_ceiling boolean, td_hit boolean,
 pred_winner varchar, actual_winner varchar, winner_right boolean, pred_home_margin double, actual_home_margin double,
 margin_abs_err double, pred_total double, actual_total double, total_abs_err double,
 cause_role boolean, cause_injury boolean, cause_script boolean, cause_weather boolean, cause_turnovers boolean,
 cause_summary varchar, graded_at_et timestamp)"""
PW={'pass att':'attempts','completions':'completions','pass yds':'passing_yards','pass TD':'passing_tds','INT':'passing_interceptions',
    'rush att':'carries','rush yds':'rushing_yards','receptions':'receptions','rec yds':'receiving_yards'}
RUSH={'rush att','rush yds'};PASS={'pass att','completions','pass yds','pass TD','receptions','rec yds'}
def ff(x):
    try: return None if x is None else float(x)
    except Exception: return None
class Ctx:
    def __init__(s,con,gid):
        s.con=con;s.gid=gid
        s.g=con.execute("select season,week,away_team,home_team,home_score,away_score,result,game_total_points,roof,temp,wind from games where game_id=?",[gid]).fetchone()
        s.tg={r[0]:r for r in con.execute("select team,points,fg_made,yards,sacks_taken,ints_thrown,fumbles_lost from team_game where game_id=?",[gid]).fetchall()}
        s.pw=con.execute(f"select player_display_name,player_name,team,{','.join(sorted(set(PW.values())))},rushing_tds,receiving_tds,coalesce(special_teams_tds,0),coalesce(fumble_recovery_tds,0),target_share,coalesce(rushing_fumbles_lost,0)+coalesce(receiving_fumbles_lost,0)+coalesce(sack_fumbles_lost,0) from player_week where game_id=?",[gid]).fetchall()
        s.cols=sorted(set(PW.values()))
        s.wx=con.execute("select temp_f,gust_mph,weather_text from espn_games where game_id=?",[gid]).fetchone()
    def player(s,name,team):
        n=P.norm_name(name);c=[r for r in s.pw if r[2]==team and P.norm_name(r[0])==n]
        if not c:
            parts=n.split();c=[r for r in s.pw if r[2]==team and parts and P.norm_name(r[0]).split()[-1:]==parts[-1:] and P.norm_name(r[0])[:1]==n[:1]]
        return c[0] if len(c)==1 else None
    def actual(s,l):
        st,team=l['stat'],l['team']
        if l['player'] is None:
            t=s.tg.get(team);opp=[v for k,v in s.tg.items() if k!=team]
            if not t: return None,'no_team_game'
            if st=='team points': return ff(t[1]),'ok'
            if st=='team FGs': return ff(t[2]),'ok'
            if st=='team total yards': return ff(t[3]),'ok'
            if st=='team sacks': return (ff(opp[0][4]),'ok') if opp else (None,'no_opp')
            return None,'unknown_stat'
        r=s.player(l['player'],team)
        if r is None: return None,'dnp_or_unmatched'
        d=dict(zip(s.cols,r[3:3+len(s.cols)]));k=3+len(s.cols);rtd,ctd,sttd,frtd=r[k:k+4]
        if st=='rush+rec yds': return ff((d['rushing_yards'] or 0)+(d['receiving_yards'] or 0)),'ok'
        if st=='anytime TD': return ff(int(((rtd or 0)+(ctd or 0)+(sttd or 0)+(frtd or 0))>0)),'ok'
        return ff(d[PW[st]] or 0),'ok'
    def team_margin(s,team):
        season,week,a,h,hs,as_,res=s.g[:7]
        if res is None: return None
        return res if team==h else -res
def causes(con,cx,l,f,actual_status):
    """football cause flags for a missed line. Returns (role,injury,script,weather,turnovers,summary)."""
    season,week=cx.g[0],cx.g[1];team=l['team'];why=[];role=inj=scr=wx=to=False
    if l['player']:
        nm=P.norm_name(l['player'])
        sn=con.execute("select week,offense_pct,player from snaps where season=? and team=? and week<=? and game_type='REG'",[season,team,week]).fetchall()
        sn=[(w,p) for w,p,pl in sn if P.norm_name(pl)==nm]
        cur=[p for w,p in sn if w==week];prev=[p for w,p in sorted(sn) if w<week][-4:]
        if cur and prev:
            avg=sum(prev)/len(prev)
            if cur[0]<=avg-0.15: role=True;why.append(f'role: snaps {cur[0]:.0%} vs {avg:.0%} prior avg')
            if cur[0]<0.5*avg and avg>0.4: inj=True;why.append('injury: left early / limited snaps')
        ij=con.execute("select report_status,practice_status,report_primary_injury,full_name from injuries where season=? and week=? and team=?",[season,week,team]).fetchall()
        ij=[r for r in ij if P.norm_name(r[3])==nm]
        if ij and (ij[0][0] or 'Limited' in (ij[0][1] or '') or 'Not Participate' in (ij[0][1] or '')):
            inj=True;why.append(f'injury: {ij[0][0] or "practice "+(ij[0][1] or "")} ({ij[0][2] or "?"})')
        ia=con.execute("select name from inactives where season=? and week=? and team=? and coalesce(\"window\",'')<>'postgame_dnp'",[season,week,team]).fetchall()  # post-game DNP backfill is not an injury signal
        if any(P.norm_name(x[0])==nm for x in ia): inj=True;why.append('injury: on inactives list')
        if actual_status!='ok' and not inj: why.append('did not play / no stat row')
    tm=cx.team_margin(team);pm=f.get('pred_home_margin')
    if tm is not None and pm is not None:
        ptm=pm if team==f['home_team'] else -pm;d=tm-ptm
        if l['stat'] in RUSH and d<=-10: scr=True;why.append(f'script: trailed ({tm:+d} vs {ptm:+.1f} projected), run game abandoned')
        elif l['stat'] in PASS and l['player'] and d>=10: scr=True;why.append(f'script: led ({tm:+d} vs {ptm:+.1f} projected), clock-killing')
        elif l['player'] is None and l['stat'] in ('team points','team total yards') and d<=-10: scr=True;why.append(f'script: lost by more than projected ({tm:+d} vs {ptm:+.1f})')
        elif abs(d)>=17: scr=True;why.append(f'script: blowout ({tm:+d} vs {ptm:+.1f} projected)')
    roof=(cx.g[8] or '').lower()
    if roof not in ('dome','closed'):
        t,gu,wt=cx.wx if cx.wx else (None,None,None);w=cx.g[10]
        if (gu and gu>=25) or (w and w>=15) or (t is not None and t<=32) or (wt and any(k in wt.lower() for k in ('rain','snow'))):
            wx=True;why.append(f'weather: temp {t}, gusts {gu}, wind {w}, {wt or ""}'.strip())
    t=cx.tg.get(team)
    if t and (ff(t[5]) or 0)+(ff(t[6]) or 0)>=3: to=True;why.append(f'turnovers: team gave it away {int((t[5] or 0)+(t[6] or 0))}x')
    return role,inj,scr,wx,to,'; '.join(why) or 'no football cause flagged (variance / projection level)'
def grade_game(con,f,now):
    cx=Ctx(con,f['game_id']);season,week,a,h,hs,as_,res,tot=cx.g[:8]
    if hs is None: raise ValueError(f"{f['game_id']}: no final score yet")
    aw=h if res>0 else a if res<0 else 'TIE'
    pm=f['pred_home_margin'];base=dict(pred_id=f['pred_id'],game_id=f['game_id'],season=season,week=week,model_version=f['model_version'],
        is_test=f['is_test'],late=f['late'],graded_at_et=now)
    rows=[]
    G=dict(base,grade_id=f"{f['pred_id']}|game",line_id=None,kind='game',pred_winner=f['pred_winner'],actual_winner=aw,
           winner_right=(f['pred_winner']==aw),pred_home_margin=pm,actual_home_margin=ff(res),
           margin_abs_err=abs(pm-res) if pm is not None else None,pred_total=f['pred_total'],actual_total=ff(tot),
           total_abs_err=abs(f['pred_total']-tot) if f['pred_total'] is not None else None,status='ok')
    if not G['winner_right'] or (G['margin_abs_err'] or 0)>=14:
        why=[]
        for tm_ in (a,h):
            t=cx.tg.get(tm_)
            if t and (ff(t[5]) or 0)+(ff(t[6]) or 0)>=3: why.append(f'turnovers: {tm_} gave it away {int(t[5]+t[6])}x');G['cause_turnovers']=True
        r=causes(con,cx,dict(team=h,player=None,stat='game'),f,'ok')
        if r[3]: G['cause_weather']=True;why.append([x for x in r[5].split('; ') if x.startswith('weather')][0])
        G['cause_script']=(G['margin_abs_err'] or 0)>=14
        if G['cause_script']: why.append(f'script: margin off by {G["margin_abs_err"]:.1f}')
        G['cause_summary']='; '.join(why) or 'winner wrong in a close projected game'
    rows.append(G)
    L=con.execute("select line_id,team,player,stat,floor,prediction,ceiling,td_prob from predictions_frozen_lines where pred_id=? order by line_id",[f['pred_id']]).fetchall()
    for lid,team,pl,st,fl,pr,ce,tp in L:
        l=dict(team=team,player=pl,stat=st);act,status=cx.actual(l)
        R=dict(base,grade_id=lid,line_id=lid,kind='line',team=team,player=pl,stat=st,floor=fl,prediction=pr,ceiling=ce,td_prob=tp,actual=act,status=status)
        if act is not None:
            if st=='anytime TD': R['td_hit']=act>=1
            else:
                R['floor_hit']=None if fl is None else act>=fl
                R['pred_hit']=None if pr is None else act>=pr
                R['within_range']=None if (fl is None or ce is None) else fl<=act<=ce
                R['above_ceiling']=None if ce is None else act>ce
        miss=(R.get('floor_hit') is False) or (fl is None and R.get('pred_hit') is False and st!='anytime TD') or status!='ok'
        if miss:
            c=causes(con,cx,l,f,status)
            R.update(cause_role=c[0],cause_injury=c[1],cause_script=c[2],cause_weather=c[3],cause_turnovers=c[4],cause_summary=c[5])
        rows.append(R)
    return rows
COLS=None
def write(con,rows):
    global COLS
    COLS=COLS or [r[0] for r in con.execute("select column_name from information_schema.columns where table_name='prediction_grades' order by ordinal_position").fetchall()]
    pids={r['pred_id'] for r in rows}
    con.execute('begin')
    try:
        for p in pids: con.execute("delete from prediction_grades where pred_id=?",[p])
        con.executemany(f"insert into prediction_grades ({','.join(COLS)}) values ({','.join('?'*len(COLS))})",[[r.get(c) for c in COLS] for r in rows])
        con.execute('commit')
    except Exception: con.execute('rollback');raise
def rate(x):
    import pandas as pd; x=[bool(v) for v in x if not pd.isna(v)]; return (sum(x)/len(x),len(x)) if x else (None,0)
def fmt(r): return '-' if r[0] is None else f'{r[0]:.1%} (n={r[1]})'
def summarize(con,week,season,ids):
    q=f"select * from prediction_grades where season=? and week=? and pred_id in ({','.join('?'*len(ids))})"
    D=con.execute(q,[season,week]+list(ids)).df()
    out=[];para=[]
    for test in (False,True):
        X=D[D.is_test==test]
        if not len(X): continue
        lab='TEST rows (excluded from live rates)' if test else 'LIVE'
        out.append(f'\n### {lab}\n\n| model_version | games | winner right | margin MAE (vs 10.62) | total MAE (vs 10.82) | floor hit | pred hit | within range | TD hit |\n|---|---|---|---|---|---|---|---|---|')
        for mv,Y in X.groupby('model_version'):
            g=Y[Y.kind=='game'];l=Y[Y.kind=='line']
            mm=g.margin_abs_err.mean();tm=g.total_abs_err.mean()
            fh,ph,wr,td=(rate(l[c].tolist()) for c in ('floor_hit','pred_hit','within_range','td_hit'))
            out.append(f'| {mv} | {len(g)} | {g.winner_right.sum()}/{len(g)} | {mm:.2f} ({mm-P.BASE_MARGIN_MAE:+.2f}) | {tm:.2f} ({tm-P.BASE_TOTAL_MAE:+.2f}) | {fmt(fh)} | {fmt(ph)} | {fmt(wr)} | {fmt(td)} |')
            para.append(f"{lab} {mv}: week {week}, {len(g)} games graded, winner right {g.winner_right.sum()}/{len(g)}, margin MAE {mm:.2f} vs 10.62 baseline ({'better' if mm<P.BASE_MARGIN_MAE else 'worse'}), total MAE {tm:.2f} vs 10.82 ({'better' if tm<P.BASE_TOTAL_MAE else 'worse'}), floor hit {fmt(fh)}, prediction hit {fmt(ph)}, within floor-ceiling {fmt(wr)}, anytime TD hit {fmt(td)}; {int((l.status!='ok').sum())} lines had no stat row (DNP/unmatched).")
        out.append(f'\nBy game ({lab}):\n\n| model_version | game | winner pred/actual | margin err | total err | floor hit | pred hit |\n|---|---|---|---|---|---|---|')
        for (mv,gid),Y in X.groupby(['model_version','game_id']):
            g=Y[Y.kind=='game'].iloc[0];l=Y[Y.kind=='line']
            out.append(f"| {mv} | {gid} | {g.pred_winner}/{g.actual_winner} {'OK' if g.winner_right else 'MISS'} | {g.margin_abs_err:.1f} | {g.total_abs_err:.1f} | {fmt(rate(l.floor_hit.tolist()))} | {fmt(rate(l.pred_hit.tolist()))} |")
        out.append(f'\nBy stat ({lab}):\n\n| stat | floor hit | pred hit | within range |\n|---|---|---|---|')
        for st,Y in X[X.kind=='line'].groupby('stat'):
            out.append(f'| {st} | {fmt(rate(Y.floor_hit.tolist()))} | {fmt(rate(Y.pred_hit.tolist()))} | {fmt(rate(Y.within_range.tolist()))} |')
    return D,'\n'.join(out),' '.join(para)
CHANGES={
 'role':'Role-change shrink: when a player\'s offensive snap share in his last game is >=15 points below his prior 4-game average, project volume (att/targets) from 50% last game + 50% prior average instead of the season blend, for {stats}. Walk-forward backtest W2-W7; keep only if floor hit stays >= tau and |actual-pred| improves.',
 'injury':'Injury discount: players on the final injury report as Questionable or with a Limited/DNP Friday practice get volume lines x0.85 (floor and prediction) for {stats}. Walk-forward backtest W2-W7 on the same keep rule.',
 'script':'Script-aware floors: for {stats}, scale the floor k-multiplier by projected game script (team projected margin <= -7: rushing floors x0.9; >= +7: passing/receiving floors x0.9). Walk-forward backtest W2-W7 on the same keep rule.',
 'weather':'Weather adjustment: outdoor games with forecast gusts >= 25 mph or temp <= 32F get pass yds / rec yds / team FGs predictions x0.92 for {stats}. Walk-forward backtest W2-W7 on the same keep rule.',
 'turnovers':'Turnover variance: widen the floor for {stats} on teams whose QB has an INT rate above league average (Poisson lambda +0.2 for INT and team points floor -1). Walk-forward backtest W2-W7 on the same keep rule.',
 'none':'Calibration: lower the floor k-multiplier for {stats} by 0.05 (walk-forward refit), since misses had no football cause and look like projection level. Backtest W2-W7 on the same keep rule.'}
def tuesday(D,week,live_only):
    X=D[~D.is_test] if live_only else D
    lab='LIVE' if live_only else 'TEST/RETRO (rows flagged is_test; not live results)'
    L=X[X.kind=='line'];G=X[X.kind=='game']
    miss=L[(L.floor_hit==False)|((L.floor.isna())&(L.pred_hit==False)&(L.stat!='anytime TD'))|(L.status!='ok')].copy()
    def short(r):
        if r.status!='ok': return 9
        import pandas as pd
        ref=r.floor if not pd.isna(r.floor) else r.prediction
        if pd.isna(ref) or pd.isna(r.actual): return 9
        return (r.actual-ref)/max(ref,1)
    miss['short']=miss.apply(short,axis=1) if len(miss) else []
    o=[f'# Week {week} Tuesday report ({lab})\n',f'Generated {P.now_et():%Y-%m-%d %H:%M} ET by grade.py --tuesday-report. Football metrics only; no betting/line data.\n']
    if not len(X): return '\n'.join(o+['No graded rows.'])
    o.append(f'Games: {len(G)}; winner right {int(G.winner_right.sum())}/{len(G)}; margin MAE {G.margin_abs_err.mean():.2f} (baseline 10.62); total MAE {G.total_abs_err.mean():.2f} (baseline 10.82). Lines graded: {int(L.actual.notna().sum())}; misses: {len(miss)} (floor miss, or prediction miss for median-form lines with no floor, or no stat row).\n')
    o.append('## Games the winner/margin missed\n\n| game | pred | actual | margin err | total err | why |\n|---|---|---|---|---|---|')
    for _,g in G[(G.winner_right==False)|(G.margin_abs_err>=14)].sort_values('margin_abs_err',ascending=False).iterrows():
        o.append(f'| {g.game_id} | {g.pred_winner} by {abs(g.pred_home_margin):.1f}, total {g.pred_total:.0f} | {g.actual_winner} ({g.actual_home_margin:+.0f} home), total {g.actual_total:.0f} | {g.margin_abs_err:.1f} | {g.total_abs_err:.1f} | {g.cause_summary or ""} |')
    cc=collections.Counter()
    for _,r in miss.iterrows():
        fl=[k for k in ('role','injury','script','weather','turnovers') if r.get('cause_'+k) is True or (not __import__('pandas').isna(r.get('cause_'+k)) and bool(r.get('cause_'+k)))]
        for k in fl or ['none']: cc[k]+=1
    o.append('\n## Line misses by football cause\n\n| cause | misses |\n|---|---|'+''.join(f'\n| {k} | {v} |' for k,v in cc.most_common()))
    o.append('\n## What missed and why (worst 40 by shortfall below floor)\n\n| game | team | player | stat | floor / pred / ceiling | actual | why |\n|---|---|---|---|---|---|---|')
    import pandas as pd
    def n(v):
        return '-' if pd.isna(v) else f'{v:g}'
    for _,r in miss.sort_values('short').head(40).iterrows():
        o.append(f'| {r.game_id} | {r.team} | {"(team)" if pd.isna(r.player) else r.player} | {r.stat} | {n(r.floor)} / {n(r.prediction)} / {n(r.ceiling)} | {n(r.actual) if r.status=="ok" else r.status} | {r.cause_summary} |')
    # exactly one proposed change: the most common cause among misses; stats = the categories it hit most
    top=sorted(cc.items(),key=lambda kv:(-kv[1],kv[0]=='none'))[0][0] if cc else 'none'
    sel=miss if top=='none' else miss[miss['cause_'+top].fillna(False).astype(bool)]
    stats=', '.join(sel.stat.value_counts().head(3).index) or 'all categories'
    o.append(f'\n## Proposed model change to test (exactly one)\n\n**{top}** was the most common cause ({cc.get(top,0)} of {len(miss)} misses). Test: '+CHANGES[top].format(stats=stats)+'\n\nNot applied; this is a backtest proposal only (James/CEO decide).')
    return '\n'.join(o)+'\n'
def main():
    ap=P.AP(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--week',type=int,required=True);ap.add_argument('--season',type=int,default=2026);ap.add_argument('--game',action='append')
    ap.add_argument('--model-version');ap.add_argument('--tuesday-report',action='store_true');a=ap.parse_args()
    now=P.now_et();errs=0
    try:
        con=P.connect();P.ensure(con);con.execute(DDL)
    except Exception as e: P.log(f'ERROR open DB: {e}','grade');return 1
    q="select * from predictions_frozen where season=? and week=?";args=[a.season,a.week]
    if a.game: q+=f" and game_id in ({','.join('?'*len(a.game))})";args+=a.game
    if a.model_version: q+=" and model_version=?";args.append(a.model_version)
    F=con.execute(q,args).df().to_dict('records')
    if not F: P.log(f'ERROR no frozen predictions for season {a.season} week {a.week} {a.game or ""} {a.model_version or ""}','grade');return 1
    done=[]
    for f in F:
        try:
            rows=grade_game(con,f,now);write(con,rows);done.append(f['pred_id'])
            P.log(f"GRADED {f['pred_id']}: {len(rows)-1} lines{' TEST' if f['is_test'] else ''}",'grade')
        except Exception as e: errs+=1;P.log(f"ERROR {f['pred_id']}: {e}",'grade')
    if done:
        D,md,para=summarize(con,a.week,a.season,done)
        lp=f'{P.LOGD}/grades_{now:%Y%m%d}.md'
        open(lp,'a').write(f'\n## grade.py --week {a.week} {" ".join("--game "+g for g in a.game or [])} {("--model-version "+a.model_version) if a.model_version else ""} run {now:%Y-%m-%d %H:%M} ET\n'+md+'\n\nSummary: '+para+'\n')
        print('\n'+para+f'\n(log: {lp})')
        if a.tuesday_report:
            os.makedirs(f'{P.H}/reports',exist_ok=True)
            live=bool((~D.is_test).any())
            rp=f'{P.H}/reports/week_{a.week}_report.md' if live else f'{P.H}/reports/week_{a.week}_report_TEST.md'
            open(rp,'w').write(tuesday(D,a.week,live));print(f'tuesday report: {rp}'+('' if live else ' (test rows only; live report not written)'))
    bad=P.guard_ok(con)
    if bad: errs+=1;P.log('ERROR NO-MARKET GUARD FAIL: '+', '.join(bad[:10]),'grade')
    con.close();return 1 if errs else 0
if __name__=='__main__': sys.exit(main())
