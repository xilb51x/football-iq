#!/usr/bin/env python3
"""predict.py - freeze OUR published pre-game projections into football.duckdb (football-only; NO betting/line data).

One row per game in `predictions_frozen` (winner, margin, total, p_win, kickoff, source file + as-of time) and its
stat lines (player/team floor / prediction / ceiling, anytime TD) in `predictions_frozen_lines`. View `predictions`
= live (non-test) lines joined to their game row (read-only consumers, e.g. Parlay Bot cycle.py, use this).

Rules
  * Never overwrites: (game_id, model_version) is unique. A second freeze of the same pair is refused (logged SKIP,
    exit 0; with --strict exit 1). Use a new --model-version to freeze a revised projection.
  * Pre-kickoff only: refuses (exit 1) if kickoff has passed, unless --force-late (row marked late=true).
    The source file's as-of time (window 'pulled' time, else file mtime) must be before kickoff; otherwise refused.
  * --test marks rows is_test=true (excluded from the `predictions` view, grade.py live rates and review.py);
    model_version must contain 'test'. Test rows may be frozen after kickoff (retro back-tests) and get late=true.
Usage
  /usr/bin/python3 predict.py --game 2026_08_CAR_GB                    # freeze one game from football/week8/PUBLISHED.json
  /usr/bin/python3 predict.py --week 8                                 # freeze every week-8 game not yet kicked off / frozen
  /usr/bin/python3 predict.py --game 2026_08_CAR_GB --dry-run          # parse + checks, write nothing
  /usr/bin/python3 predict.py --week 7 --test --model-version retro-w7-test \
        --source '/workspace/football/week7_window_*/PUBLISHED.json'   # retro back-test rows
  /usr/bin/python3 predict.py --purge-test retro-w7-test               # delete test rows of that version (refuses non-test)
Options: --model-version V (default live-<sha12 of football/model_flags.json>), --source GLOB, --force-late, --strict.
Exit: 0 ok (incl. SKIP already frozen), 1 any error (each game logged to logs/predict_YYYYMMDD.log; other games continue)."""
import sys,os,json,argparse,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pred_lib as P
def phi(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
def bt_floors(con,away,home,lines,wkprefix):
    """retro only: fill floor for pre-triplet (median) lines from backtest_lines (our harness floors)."""
    try: B=con.execute("select who,tm,cat,floor from backtest_lines where wk like ? and game=?",[wkprefix+'%',f'{away}@{home}']).fetchall()
    except Exception: return 0
    m={(P.norm_name(w) if w else None,t,c):f for w,t,c,f in B};n=0
    for l in lines:
        k=(P.norm_name(l['player']) if l['player'] else None,l['team'],l['stat'])
        if l['floor'] is None and k in m and m[k] is not None: l['floor']=float(m[k]);n+=1
    return n
def freeze(con,gid,a,now):
    r=con.execute("select season,week,away_team,home_team,gameday,gametime from games where game_id=?",[gid]).fetchone()
    if not r: raise ValueError(f'{gid}: not in games table')
    season,week,away,home,gd,gt=r;ko=P.kickoff_dt(gd,gt)
    late=now>=ko
    if late and not (a.force_late or a.test): raise ValueError(f'{gid}: kickoff {ko:%Y-%m-%d %H:%M} ET has passed; refusing (use --force-late to freeze marked late)')
    pid=f'{gid}|{a.model_version}'
    have=con.execute("select count(*) from information_schema.tables where table_name='predictions_frozen'").fetchone()[0]
    if have and con.execute("select 1 from predictions_frozen where pred_id=?",[pid]).fetchone():
        P.log(f'SKIP {pid}: already frozen; never overwritten');return 'skip'
    cands=[]
    for p,pulled,games,d in P.pub_files(week,a.source):
        if games is not None and f'{away}@{home}' not in games: continue
        asof=pulled or P.datetime.datetime.fromtimestamp(os.path.getmtime(p)).replace(microsecond=0)
        if not any(i.get('a')==away and i.get('h')==home for i in d.get('items',[])): continue
        cands.append((asof,p,d))
    if not cands: raise ValueError(f'{gid}: no published projection for {away}@{home} in {a.source or "football/week%d/PUBLISHED.json"%week}')
    pre=[c for c in cands if c[0]<ko]
    if pre: asof,p,d=max(pre,key=lambda c:c[0])
    elif a.force_late: asof,p,d=max(cands,key=lambda c:c[0]);late=True
    else: raise ValueError(f'{gid}: every source is as-of after kickoff ({", ".join(f"{c[1]} {c[0]}" for c in cands)}); refusing (post-kickoff data)')
    g,lines=P.parse_game(d,away,home)
    if g and g.get('skipped'):
        P.log(f"WARN {gid}: {len(g['skipped'])} published lines the freeze could not read (not frozen): "+' || '.join(x[:90] for x in g['skipped'][:5]))
    if g is None or g['pred_winner'] is None or g['pred_total'] is None: raise ValueError(f'{gid}: winner/margin/total not found in {p}')
    nbt=bt_floors(con,away,home,lines,f'W{week}') if (a.test and g['line_form']=='median') else 0
    pw=None if g['pred_winner']=='TIE' else round(phi(g['pred_margin']/P.P_WIN_SD),3)
    note=(a.note or '').strip() or None
    if nbt:
        extra=f'floors from backtest_lines for {nbt} median-form lines'
        note=f'{note}; {extra}' if note else extra
    row=dict(pred_id=pid,game_id=gid,season=season,week=week,model_version=a.model_version,created_at_et=now,kickoff_et=ko,
             source_file=p,source_sha=P.sha(p),source_asof_et=asof,away_team=away,home_team=home,pred_winner=g['pred_winner'],
             pred_margin=g['pred_margin'],pred_home_margin=g['pred_home_margin'],pred_total=g['pred_total'],p_win=pw,
             winner_lower_prob_flag=g['winner_lower_prob_flag'],line_form=g['line_form'],n_lines=len(lines),
             game_props_json=json.dumps(g['game_props']),late=late,is_test=a.test,note=note)
    snap=P.freeze_snapshot(p,d,away,home)
    _npub=sum(len(x['lines'])+len(x['td']) for x in snap['published'])
    msg0=f"snapshot {_npub} published lines, {len(snap['anytime_td_all'])} anytime-TD prices, {len(snap['why'])} WHY + {len(snap['line_math'])} LINE_MATH records"
    msg=f'{"DRY " if a.dry_run else ""}FREEZE {pid}: {g["pred_winner"]} by {g["pred_margin"]}, total {g["pred_total"]}, p_win {pw}, {len(lines)} lines ({g["line_form"]} form), source {p} as-of {asof:%m-%d %H:%M} ET, kickoff {ko:%m-%d %H:%M} ET{" LATE" if late else ""}{" TEST" if a.test else ""}'
    if a.dry_run: P.log(msg+'; '+msg0);return 'dry'
    con.execute('begin')
    try:
        con.execute(f"insert into predictions_frozen ({','.join(row)}) values ({','.join('?'*len(row))})",list(row.values()))
        L=[[f'{pid}|{i:03d}',pid,gid,season,week,a.model_version,l['team'],l['player'],l['stat'],l['floor'],l['prediction'],l['ceiling'],
            l['td_prob'],l['lower_prob_flag'],l['line_text'],late,a.test] for i,l in enumerate(lines)]
        if L: con.executemany("insert into predictions_frozen_lines values ("+','.join('?'*17)+")",L)
        con.execute("insert into predictions_frozen_snapshot values (?,?,?,?,?,?,?,?)",[pid,gid,now,_npub,len(snap['anytime_td_all']),len(snap['why']),
                    len(snap['line_math']),json.dumps(snap,default=str)])
        con.execute('commit')
    except Exception:
        con.execute('rollback');raise
    P.log(msg+'; '+msg0);return 'ok'
def main():
    ap=P.AP(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--game',action='append');ap.add_argument('--week',type=int);ap.add_argument('--season',type=int,default=2026)
    ap.add_argument('--model-version');ap.add_argument('--source');ap.add_argument('--note');ap.add_argument('--note-file')
    ap.add_argument('--force-late',action='store_true')
    ap.add_argument('--test',action='store_true');ap.add_argument('--dry-run',action='store_true');ap.add_argument('--strict',action='store_true')
    ap.add_argument('--purge-test',metavar='MODEL_VERSION');a=ap.parse_args()
    try:
        con=P.connect(read_only=a.dry_run)
        if not a.dry_run: P.ensure(con)
    except Exception as e: P.log(f'ERROR open DB: {e}');return 1
    if a.purge_test:
        v=a.purge_test
        if 'test' not in v: P.log(f'ERROR purge refused: {v} is not a test model_version');return 1
        n=con.execute("select count(*) from predictions_frozen where model_version=? and is_test",[v]).fetchone()[0]
        try: con.execute("delete from predictions_frozen_snapshot where pred_id in (select pred_id from predictions_frozen where model_version=? and is_test)",[v])
        except Exception as e:
            if 'does not exist' not in str(e): raise
        for t in ['prediction_grades','predictions_frozen_lines','predictions_frozen']:
            try: con.execute(f"delete from {t} where model_version=? and is_test",[v])
            except Exception as e:
                if 'does not exist' not in str(e): raise
        P.log(f'PURGE test rows model_version={v}: {n} games (+lines, grades)');return 0
    if not (a.game or a.week): ap.error('give --game GAME_ID or --week N')
    if a.test and not a.model_version: ap.error('--test needs --model-version containing "test"')
    if a.test and 'test' not in a.model_version: ap.error('--test model_version must contain "test"')
    if not a.test and a.model_version and 'test' in a.model_version: ap.error('model_version containing "test" needs --test')
    a.model_version=a.model_version or P.flags_version()
    if a.note_file:
        a.note=open(a.note_file).read().strip()
    now=P.now_et()
    gids=a.game or [r[0] for r in con.execute("select game_id from games where season=? and week=? and game_type='REG' order by gameday,gametime,game_id",[a.season,a.week]).fetchall()]
    errs=0;res={}
    for gid in gids:
        try:
            if a.week and not a.game and not (a.test or a.force_late):
                r=con.execute("select gameday,gametime from games where game_id=?",[gid]).fetchone()
                if now>=P.kickoff_dt(*r): P.log(f'PASS {gid}: already kicked off (week mode skips it)');res[gid]='past';continue
            res[gid]=freeze(con,gid,a,now)
            if res[gid]=='skip' and a.strict: errs+=1
        except Exception as e:
            errs+=1;res[gid]='error';P.log(f'ERROR {e}')
    if not a.dry_run:
        bad=P.guard_ok(con)
        if bad: P.log('ERROR NO-MARKET GUARD FAIL: '+', '.join(bad[:10]));errs+=1
    con.close()
    P.log(f'done model_version={a.model_version}: '+', '.join(f'{k}={sum(v==k for v in res.values())}' for k in ['ok','skip','dry','past','error']))
    return 1 if errs else 0
if __name__=='__main__': sys.exit(main())
