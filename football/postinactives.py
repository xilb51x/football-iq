#!/usr/bin/env python3
"""ROUND 19 (Nov 13 2026) POST-INACTIVES REBUILD GATE (process fix, not a model change; football metrics only, NO betting/line data).
Run ~75-90 min before each kickoff window, after the official inactives post:
  /usr/bin/python3 postinactives.py --window early|1pm|late|snf|mnf|tnf|sat [--file inactives/manual_<w>.csv] [--dry-run] [--no-freeze] [--no-fetch]
Steps (real run):
  1. refresh.py + order.py in /workspace/football (fresh injury report + ESPN order), data_refresh.py --files depth.csv.gz,snaps.csv, wx.py (game-time hourly forecast), injury_fresh.py.
  2. Window games = not-final order.json games whose ET kickoff falls in the window (same windows as inactives_fetch.py).
     Per game: a game that has kicked off is skipped (never rebuilt/frozen late; never --force-late); the window's other games still run.
  3. Scratch copy /workspace/football_postinact/<week>_<window>/ (code + inputs, no history dirs) with order.json cut to the window games
     and GAME_COUNT_RELAX=1 -> a CLE/MIN-style full-slate roster or game-count gate elsewhere cannot block the window (TNF-only style).
  4. In the scratch copy: qb_notes_auto.py (ESPN depth chart for teams whose week note is missing or stale; fresh manual notes stay), qb_reconfirm.py --window (ESPN game-roster starter flag + official inactives for the window's teams; refreshes notes/checked timestamps; AUTO-SWAPS the starting QB into notes/week<N>_auto.json when the starter flag names a different QB or the projected QB is inactive (next healthy QB by depth chart), and fails only when the sources conflict or no healthy QB resolves), stale_qb_check --strict, inactives_fetch.py --window (ESPN game roster didNotPlay [+ --file]; fails if a team's list is not out yet),
     gate, gen, volume, user_stats, TD labels, thresholds, slate, published_sync, verify, window_merge (window pulled time stamped in PUBLISHED.json).
  5. Output -> /workspace/football/week<N>/post_inactives/<window>/ (main slate files are not touched); the official inactives rows
     (official_inactives.csv, released.json, last_window.json) are copied back to /workspace/football/inactives/.
  6. Freeze each window game that this run rebuilt: football-db/predict.py --game <id>
     --model-version <live-sha>_post_inactives (first freeze) or <live-sha>_rN_post_inactives (a pre-kickoff
     revision after the official inactives or the game-time forecast changed). The previous frozen row is kept.
     A revision passes --note-file. predict.py itself refuses after kickoff. Then both no-market guards.
--test-build: real scratch build of the window from current pre-inactives inputs (no inactives fetch, no copy-back, no freeze).
--dry-run: no writes anywhere. Lists the window games, minutes to kickoff, whether each team's ESPN inactive list is out yet
  (read-only ESPN probe), the model_version that would be frozen, whether it is already frozen, and the exact commands.
Off switch: this is a separate script; run.sh --window still works as before."""
import os,sys,json,argparse,subprocess,shutil,datetime as dt,urllib.request,urllib.error,time,shlex
from zoneinfo import ZoneInfo
H='/workspace/football';DB='/workspace/football-db';PY='/usr/bin/python3'
os.chdir(H);os.environ.update(TZ='America/New_York',PYTHONHASHSEED='0')
# Windows (ET). Thu: thu_early < 4 PM, thu_late 4-6:59 PM, tnf 7 PM+ (W12 Thanksgiving has 12:30 / 4:30 / 8:20 games);
# Fri (Black Friday, Christmas): fri. Sat: sat. Sun: early < noon, 1pm, late 4-6:59, snf 7 PM+. Mon: mnf.
WINDOWS=['early','1pm','late','snf','mnf','tnf','thu_early','thu_late','fri','sat']
ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--window',required=True,choices=WINDOWS);ap.add_argument('--file')
ap.add_argument('--dry-run',action='store_true');ap.add_argument('--no-freeze',action='store_true');ap.add_argument('--no-fetch',action='store_true')
ap.add_argument('--min',type=int,default=3)
ap.add_argument('--test-build',action='store_true',help='build the window in the scratch copy with the CURRENT (pre-inactives) inputs: no inactives fetch, nothing copied back, nothing frozen')
A=ap.parse_args()
if A.test_build: A.no_freeze=True
# CTO Nov 22 2026: one post-inactives rebuild at a time (box job, manual runs). The box job postinact_auto.py takes the same lock
# and sets POSTINACT_LOCK_HELD=1 for its child run. Held by someone else -> exit 1 (postinact_auto treats it as WAIT and retries).
import fcntl
LOCK_PATH='/workspace/football/.postinact.lock'
_LOCK=open(LOCK_PATH,'a')
if os.environ.get('POSTINACT_LOCK_HELD')!='1':
    try: fcntl.flock(_LOCK,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:
        if A.dry_run: print(f'LOCK: another post-inactives rebuild holds {LOCK_PATH} (dry-run continues, a real run would exit 1)')
        else: sys.exit(f'POST-INACTIVES LOCKED: another rebuild holds {LOCK_PATH}; not starting a second one (retry after it finishes)')
    else:
        if A.dry_run: print(f'LOCK OK: {LOCK_PATH} free (held only while this dry run lasts)')
ET=ZoneInfo('America/New_York');now=dt.datetime.now(ET).replace(tzinfo=None)
WK=json.load(open('week.json'));WEEK=WK['week'];SEASON=WK['season']
def win(k):
    d=k.strftime('%a');h=k.hour
    if d=='Thu': return 'thu_early' if h<16 else 'thu_late' if h<19 else 'tnf'
    if d=='Fri': return 'fri'
    if d=='Sat': return 'sat'
    if d=='Mon': return 'mnf'
    if d=='Sun': return 'early' if h<12 else '1pm' if h<16 else 'late' if h<19 else 'snf'
    return d.lower()
def ko(e): return dt.datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(ET).replace(tzinfo=None)
def sh(cmd,cwd=H,env=None,check=True):
    print('$',cmd,flush=True)
    if A.dry_run: return 0
    r=subprocess.run(cmd,shell=True,cwd=cwd,env={**os.environ,**(env or {})})
    if check and r.returncode: sys.exit(f'POST-INACTIVES FAIL at: {cmd} (exit {r.returncode}); nothing frozen')
    return r.returncode
def jget(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
        except urllib.error.HTTPError as e:
            if e.code==404: return {'_404':True}   # ESPN posts the game roster only once the inactives are out
            err=e;time.sleep(2)
        except Exception as e: err=e;time.sleep(2)
    return {'_error':str(err)}
def gid(a,h): return f'{SEASON}_{WEEK:02d}_{a}_{h}'
sys.path.insert(0,DB);import pred_lib as P
MV=P.flags_version()+'_post_inactives'
if not A.no_fetch: sh(f'{H}/.venv/bin/python refresh.py && {H}/.venv/bin/python order.py && {H}/.venv/bin/python data_refresh.py --files depth.csv.gz,snaps.csv && {H}/.venv/bin/python wx.py')
elif os.environ.get('FORCE_WX')=='1': sh(f'{H}/.venv/bin/python wx.py')
now=dt.datetime.now(ET).replace(tzinfo=None)  # clock refreshed after refresh.py/order.py
O=json.load(open('order.json'));G=[e for e in O['events'] if win(ko(e))==A.window and not e['final']]
if not G: sys.exit(f'POST-INACTIVES: no not-final games in window {A.window} (order.json pulled {O.get("pulled")})')
print(f'POST-INACTIVES {"DRY RUN " if A.dry_run else ""}week {WEEK} window {A.window} at {now:%a %b %d %I:%M %p} ET; model_version {MV}')
late=[]
import duckdb
try: con=duckdb.connect(f'{DB}/football.duckdb',read_only=True);frozen={r[0] for r in con.execute("select pred_id from predictions_frozen").fetchall()};con.close()
except Exception as e: frozen=set();print('  (frozen check skipped:',str(e)[:80],')')
tl=jget('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams')
tid={ {'LAR':'LA','WSH':'WAS'}.get(t['team']['abbreviation'],t['team']['abbreviation']):t['team']['id'] for t in tl['sports'][0]['leagues'][0]['teams']} if 'sports' in tl else {}
for e in G:
    k=ko(e);m=(k-now).total_seconds()/60;g=gid(e['a'],e['h'])
    st=[]
    for t in (e['a'],e['h']):
        r=jget(f"https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/{e['eid']}/competitions/{e['eid']}/competitors/{tid.get(t,'?')}/roster?limit=200") if tid else {'_error':'no team ids'}
        n=sum(1 for x in r.get('entries',[]) if x.get('didNotPlay'))
        st.append(f"{t} {'not released (ESPN game roster 404)' if '_404' in r else 'ESPN error' if '_error' in r else ('list OUT ('+str(n)+')' if n>=A.min else 'not released ('+str(n)+' dnp)')}")
    print(f"  {g}: kickoff {k:%a %I:%M %p} ET ({m:+.0f} min); {'; '.join(st)}; {'ALREADY FROZEN '+MV if g+'|'+MV in frozen else 'not frozen yet'}")
    if m<=0: late.append(g)
# Per-game refusal (CTO review item 4): a game that has kicked off is dropped (never rebuilt or frozen late); the rest of the window still runs.
if late: print(f'  SKIPPED (already kicked off, no late freeze; never --force-late, never retro-freeze): {late}')
G=[e for e in G if gid(e['a'],e['h']) not in late]
if not G: sys.exit(f'POST-INACTIVES REFUSED: every {A.window} game has kicked off ({late}) - nothing to rebuild or freeze')
S=f'/workspace/football_postinact/{SEASON}w{WEEK:02d}_{A.window}';OUTP=f'{H}/week{WEEK}/post_inactives/{A.window}'
EXC=['./backtest','./src_hist','./audit_bak','./week7*','./w6*','./w7*','./scratch*','./week*_build*','./week*_window*','*.log','./round8_prepared']
sh(f"rm -rf {S} && mkdir -p {S} && tar -C {H} {' '.join('--exclude='+repr(x) for x in EXC)} -cf - . | tar -C {S} -xf - && mkdir -p {S}/audit_bak && cp -rp {H}/audit_bak/old {S}/audit_bak/ && mkdir -p {S}/backtest && cp -p {H}/backtest/*.py {S}/backtest/")
keep=[[e['a'],e['h']] for e in G]
code=f"import json;o=json.load(open('order.json'));w={keep!r};o['events']=[e for e in o['events'] if [e['a'],e['h']] in w];o['postinactives_window']='{A.window}';json.dump(o,open('order.json','w'),indent=1);print('order.json cut to',len(o['events']),'window games')"
sh(f'{PY} -c "{code}"',cwd=S)
env=dict(OUT='build',PUB=f'week{WEEK}',GAME_COUNT_RELAX='1',NO_WEEK_CHECK='1')
fa=f" --file {os.path.abspath(A.file)}" if A.file else ''
steps=[f'.venv/bin/python practice_log.py',f'.venv/bin/python injury_fresh.py',f'.venv/bin/python qb_notes_auto.py',f'.venv/bin/python qb_reconfirm.py --window {A.window}{fa}',f'.venv/bin/python stale_qb_check.py --strict',
       (f'.venv/bin/python inactives_fetch.py --window {A.window}{fa} --min {A.min}' if not A.test_build else
        f"{PY} -c \"import json,datetime as d;json.dump(dict(window='{A.window}',pulled=d.datetime.now().strftime('%Y-%m-%d %H:%M'),games={keep!r},teams=[],sources={{}},test_build=True),open('inactives/last_window.json','w'),indent=1)\""),
       'rm -rf build && mkdir -p build','.venv/bin/python gate.py','.venv/bin/python gen.py','.venv/bin/python volume.py > /dev/null','.venv/bin/python user_stats.py',
       f"{PY} td_live.py {SEASON} {WEEK} td_model_probs.csv > /dev/null 2>&1 || {{ echo 'TD MODEL SKIPPED'; rm -f td_model_probs.csv; }}",
       '.venv/bin/python thresholds.py','.venv/bin/python slate.py','.venv/bin/python published_sync.py','.venv/bin/python verify.py',
       f'mkdir -p week{WEEK} && [ -f week{WEEK}/PUBLISHED.json ] || cp build/PUBLISHED.json week{WEEK}/PUBLISHED.json',
       f'rm -rf merged && NEW=build PUB=week{WEEK} MERGED=merged .venv/bin/python window_merge.py','OUT=merged .venv/bin/python published_sync.py',
       f"OUT=merged VERIFY_TEAMS=$(.venv/bin/python -c \"import json;print(','.join(json.load(open('inactives/last_window.json'))['teams']))\") .venv/bin/python verify.py"]
pre=[];post=[];seen=False
for s_ in steps:
    (post if seen else pre).append(s_)
    if 'inactives_fetch.py' in s_ or 'test_build=True' in s_: seen=True
# Dec 21 2026 (game_isolate.py v1.0, Week 15 JAX outage): the team-scoped steps (QB re-confirm, stale-QB gate, official
# inactives) run for the whole window first; if that fails, each game is tried on its own and only the games that fail
# alone are dropped (previous numbers kept, not frozen, retried on the next window tick). The rest of the window goes on.
import game_isolate as GI
TEAM_STEPS=('qb_reconfirm.py','stale_qb_check.py','inactives_fetch.py','test_build=True')
DROPS=[]
def _run_rc(cmd):
    print('$',cmd,flush=True)
    if A.dry_run: return 0
    return subprocess.run(cmd,shell=True,cwd=S,env={**os.environ,**env}).returncode
def isolate(steps_,label):
    global G
    try: kept,dropped=GI.run_isolated(steps_,os.path.join(S,'order.json'),_run_rc,label=f'window {A.window} {label}')
    except GI.IsolationFail as x: sys.exit(f'POST-INACTIVES FAIL ({label}): {x}; nothing frozen')
    if dropped:
        kk={tuple(p) for p in kept}
        for d in dropped:
            e=next((e for e in G if f"{e['a']}@{e['h']}"==d['game']),None)
            mins=(ko(e)-dt.datetime.now(ET).replace(tzinfo=None)).total_seconds()/60 if e else 0
            # An inactive list that is simply not out yet, more than 75 min before kickoff, is the normal wait, not an alarm.
            d['alert']=not ('inactives_fetch.py' in d['step'] and mins>75)
            d['why']=f'{mins:.0f} min to kickoff'
            print(f"{'FOOTBALL ALERT' if d['alert'] else 'WAIT'}: week {WEEK} window {A.window}: {d['game']} dropped at {GI.step_name(d['step'])} ({d['why']}); previous numbers kept, retried next run",flush=True)
        DROPS.extend(dropped)
        if not A.dry_run: GI.record_drops(f'week {WEEK} window {A.window}',dropped)
        G=[e for e in G if (e['a'],e['h']) in kk]
        if not A.dry_run: GI.cut_last_window(os.path.join(S,'inactives','last_window.json'),kept)
for s_ in [x for x in pre if not any(t in x for t in TEAM_STEPS)]: sh(s_,cwd=S,env=env)
isolate([x for x in pre if any(t in x for t in TEAM_STEPS)],'QB/inactives')
# Dec 28 2026 (MNF NYG@DET): stamp every game whose starters and inactives were just re-checked (the games G kept after
# the QB/inactives steps), changed or not. box/push_lineup_check.py merges it into football/lineup_check.json; the dashboard
# refuses slips in the last 45 min before kickoff unless the game's stamp is under 20 min old (lib/slips.mjs lineupGate).
if not A.dry_run and not A.test_build:
    import datetime as _dt
    os.makedirs('/tmp/out',exist_ok=True)
    _now=_dt.datetime.now(_dt.timezone.utc).isoformat(timespec='seconds')
    json.dump({'season':SEASON,'week':WEEK,'window':A.window,'checked_at':_now,
               'games':{gid(e['a'],e['h']):{'checked_at':_now,'window':A.window} for e in G}},open('/tmp/out/lineup_check.json','w'),indent=1)
    print(f"LINEUP CHECK STAMP: {len(G)} game(s) re-checked at {_now} (window {A.window})",flush=True)
# Weekly schedule (FIQ_CHANGED_ONLY=1): every window game already went through qb_reconfirm.
# wx_fresh runs on the full window before any cut, so a missing game-time forecast blocks the
# report even for a game whose inactives did not change. A game is rebuilt when its official
# inactives changed or its forecast crossed freeze_watch.json, including after an earlier freeze.
if os.environ.get('FIQ_CHANGED_ONLY')=='1' and not A.dry_run and not A.test_build:
    sh('.venv/bin/python wx_fresh.py',cwd=S,env=env)
    sh('.venv/bin/python transaction_picture.py',cwd=S,env=env)  # fail-soft: a missed list does not wipe the stored picture
    txp=os.path.join(S,'transactions.json')
    cmd=[PY,os.path.join(H,'changed_games.py'),'filter-window','--order',os.path.join(S,'order.json'),
         '--csv',os.path.join(S,'inactives','official_inactives.csv'),
         '--last-window',os.path.join(S,'inactives','last_window.json'),
         '--fingerprint',os.environ.get('FIQ_FINGERPRINT') or '',
         '--wx',os.path.join(S,'wx.json')]
    if os.path.exists(txp):
        cmd += ['--transactions', txp]
    r=subprocess.run(cmd)
    if r.returncode==3:
        os.makedirs('/tmp/out',exist_ok=True);open('/tmp/out/skip_push','w').write('unchanged inactives, weather, and transactions\n')
        print('POST-INACTIVES UNCHANGED: inactives, game-time weather, and the transaction picture match the last freeze; nothing rebuilt or frozen; live slate kept')
        sys.exit(0)
    if r.returncode: sys.exit(f'POST-INACTIVES FAIL at changed-game filter (exit {r.returncode}); nothing frozen')
# Same per-game isolation for the build steps that stop on one team (roster gate, gen.py QB checks).
BUILD_STEPS=('rm -rf build && mkdir -p build','gate.py','gen.py')
iso=[x for x in post if any(t in x for t in BUILD_STEPS)]
isolate(iso,'gate/gen')
for s_ in [x for x in post if x not in iso]: sh(s_,cwd=S,env=env)
sh(f"grep -rilP '(?<!las )vegas|overUnder|moneyline|spread_line|total_line' {S}/merged && exit 4 || echo 'NO-MARKET WORD CHECK OK'",cwd=S)
if not A.test_build:
    # CTO review blocker 1: every copy-back step is fatal (OUTP is emptied first, so a failed copy can never leave an older PUBLISHED.json
    # for the freeze); only the optional raw ESPN window snapshot may be missing.
    sh(f'rm -rf {OUTP} && mkdir -p {OUTP} && cp -p {S}/merged/* {OUTP}/ && cmp {S}/merged/PUBLISHED.json {OUTP}/PUBLISHED.json')
    sh(f'cp -p {S}/inactives/official_inactives.csv {S}/inactives/released.json {S}/inactives/last_window.json {H}/inactives/')
    sh(f'cp -p {S}/transactions.json {H}/transactions.json 2>/dev/null || true')
    # Auto starter swap (qb_reconfirm.py): keep the _auto notes next to the hand notes so the fingerprint write, the next window run
    # and the slate export see the QB this build used. The hand-written notes/week<N>.json is never overwritten.
    sh(f'mkdir -p {H}/notes && cp -p {S}/notes/week{WEEK}_auto.json {H}/notes/ 2>/dev/null || true')
    sh(f'cp -p {S}/notes/week{WEEK}_auto.json {OUTP}/QB_AUTO.json 2>/dev/null || true')
    sh(f'cp -p {S}/inactives/espn_window_{A.window}_*.json {H}/inactives/ 2>/dev/null || true')
    # Why-these-numbers: the window build's write-ups and metric-layer file live in build/ (merged/ does not carry them).
    # Optional (never fails the window): export_slate.py reads weekN/post_inactives/<window>/WHY.json.
    sh(f'cp -p {S}/build/WHY.json {S}/build/METRICS_APPLIED.json {OUTP}/ 2>/dev/null || true')
if not A.no_freeze:
    import freeze_watch as FW
    rev_path=os.path.join(S,'revision_notes.json')
    rev_notes=json.load(open(rev_path)) if os.path.exists(rev_path) else {}
    changed_only=os.environ.get('FIQ_CHANGED_ONLY')=='1'
    if changed_only and not rev_notes:
        sys.exit('POST-INACTIVES FAIL: changed-only run has no revision notes; nothing frozen')
    fp_path=os.environ.get('FIQ_FINGERPRINT') or ''
    fp_games=(json.load(open(fp_path)).get('games') or {}) if fp_path and os.path.exists(fp_path) else {}
    versions={}
    try:
        con=duckdb.connect(f'{DB}/football.duckdb',read_only=True)
        for g_id,mv in con.execute("select game_id, model_version from predictions_frozen where not coalesce(is_test,false)").fetchall():
            versions.setdefault(g_id, []).append(mv)
        con.close()
    except Exception as e:
        print('  (revision versions skipped:',str(e)[:80],')')
    records={}
    for e in G:
        g=gid(e['a'],e['h']);key=f"{e['a']}@{e['h']}"
        # CTO review nit 5: re-check this game's own kickoff with a fresh clock right before its freeze (predict.py also refuses)
        if dt.datetime.now(ET).replace(tzinfo=None)>=ko(e): print(f"  SKIP FREEZE {g}: kicked off during the rebuild");continue
        if changed_only and key not in rev_notes:
            print(f'  KEEP FROZEN {g}: inactives and weather match the last freeze');continue
        reasons=rev_notes.get(key) or []
        prior=list(versions.get(g) or [])
        hist=(fp_games.get(key) or {}).get('freezes') or []
        prior += [h.get('model_version') for h in hist if isinstance(h, dict)]
        had=bool((fp_games.get(key) or {}).get('inactives')) or any(str(v).endswith('_post_inactives') for v in prior)
        if changed_only:
            mv,is_rev=FW.next_freeze_version(MV, prior, had_baseline=had)
        else:
            mv,is_rev=MV,False
        note=FW.revision_note(reasons) if is_rev else ''
        note_arg=''
        if note:
            nf=os.path.join(S,f'note_{g}.txt');open(nf,'w').write(note);note_arg=f' --note-file {shlex.quote(nf)}'
        sh(f"{PY} predict.py --game {g} --model-version {mv}{note_arg} --source {OUTP}/PUBLISHED.json",cwd=DB)
        if changed_only:
            records[key]={'frozen_at_et':dt.datetime.now(ET).replace(microsecond=0).isoformat(),'model_version':mv,'note':note or 'official inactives'}
    if records:
        os.makedirs(f'{H}/week{WEEK}',exist_ok=True)
        json.dump(records,open(f'{H}/week{WEEK}/freeze_revisions.json','w'),indent=1)
        if not A.test_build and os.path.exists(rev_path):
            shutil.copy(rev_path, os.path.join(OUTP,'revision_notes.json'))
sh(f'{PY} {DB}/no_market_guard.py {DB}/football.duckdb')
sh(f'{H}/.venv/bin/python -c "import market_guard as M;M.check()"')
print(f"POST-INACTIVES v2.1 (game_isolate {GI.VERSION}) {'DRY RUN OK (nothing written)' if A.dry_run else 'TEST BUILD OK (scratch only: '+S+'/merged; nothing copied back or frozen)' if A.test_build else 'OK'}: window {A.window}, {len(G)} games -> {OUTP}{'' if A.no_freeze else ', frozen as '+MV}{'; dropped '+', '.join(d['game'] for d in DROPS)+' (previous numbers kept)' if DROPS else ''}")
