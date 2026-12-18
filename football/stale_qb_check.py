"""STALE-QB gate rule (INJURY-FIRST Oct 22 2026; moved from scratch_week7_check/sandbox, where it was proposed Oct 21).
For every team on the built slate (order.json games not Final):
  QB1   = nflverse/ESPN depth chart QB rank 1 (latest dt)
  L2    = the team's last 2 games played (bye weeks skipped) in 2026 pbp
  STALE = QB1 threw 0 passes in both L2 games (QB1 hasn't thrown in 2+ recent games)
  DRIFT = the QB gen.py would project (notes/week<N>.json QB entry, else season-most attempts, as gen.py qbname() does)
          is not the passer with the most attempts over L2
  SCHED = nflverse schedule QB name disagrees with the L2 passer (context only)
Result per team: FAIL = STALE or DRIFT and no notes/week<N>.json QB entry for the team.
                 Publish fills that hole before this gate: qb_notes_auto.py writes the ESPN depth-chart starter when the note is missing, undated, or older than QB_NOTE_MAX_AGE_H. A fresh dated manual note is left alone. This gate still FAILs if that fill did not happen.
                 FAIL = a QB note exists but has no dated source text, or the notes file 'checked_iso' is older than QB_NOTE_MAX_AGE_H (default 48).
                 FLAG = STALE/DRIFT/SCHED covered by a valid note (or SCHED alone); ok otherwise.
Writes qb_check.json (read by gen.py for the per-game 'QB identity' line). CLI: python stale_qb_check.py [--strict] (exit 1 on any FAIL with --strict).
gen.py also calls run() itself and stops on any FAIL, so a projection cannot be built around a stale or drifting QB.

v2.0 (2026-12-18) ESPN reconcile. A STALE or DRIFT flag no longer prints a bare OK. For each flagged team the projected QB
is checked against ESPN: the game-roster starter flag when ESPN has posted the game roster, else the first available QB
on the ESPN depth chart (Out, Doubtful and IR skipped, as qb_notes_auto.py does).
  match    -> status stays FLAG, espn='confirmed' (summary: "OK, N flags confirmed by ESPN")
  conflict -> status FAIL with the ESPN name and source (gate.py and gen.py stop; ::error:: line in Actions)
  ESPN down-> status FLAG, espn='unverified'; summary prints UNVERIFIED and a ::warning:: line, never a bare OK
Set QB_ESPN_RECONCILE=0 to skip (tests, offline runs); the summary then says the flags were not checked against ESPN."""
import json,os,sys,re,datetime as dt,pandas as pd
from zoneinfo import ZoneInfo
DATE=re.compile(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}|\d{4}-\d{2}-\d{2}')
def note_checked_iso(t,NJ):
    """Per-team QB_CHECKED timestamp if present, else the file-level checked_iso."""
    qbc=NJ.get('QB_CHECKED') or {}
    if t in qbc and qbc[t]: return qbc[t]
    return NJ.get('checked_iso')
VERSION='2.0'
def _espn_lookup(teams,events=None,get=None):
    """{team: dict(name, source) or dict(error)} from ESPN for the given teams. Lazy imports: qb_notes_auto imports this file."""
    import qb_notes_auto as NA, qb_reconfirm as QR
    fetch=lambda url: QR.http_json(url,get)  # get(url)->dict replaces HTTP in tests
    ids,names=NA.parse_teams(fetch(NA.TEAMS_URL))
    if not ids: return {t:dict(error='ESPN team list could not be fetched') for t in teams}
    league=NA.parse_league_injuries(fetch(NA.INJ_URL),names)
    ev={}
    for e in events or []:
        eid=e.get('eid') or e.get('event_id') or e.get('id')
        if eid and not e.get('final'):
            for k in ('a','h'): ev[e.get(k)]=str(eid)
    out={}
    for t in teams:
        tid=ids.get(t)
        if not tid: out[t]=dict(error='not on the ESPN team list'); continue
        if t in ev:   # game-roster starter flag, posted by ESPN about 90 minutes before kickoff
            names_={}
            ro=fetch(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{tid}/roster")
            for g in (ro.get('athletes') or []) if isinstance(ro,dict) else []:
                for x in g.get('items') or []:
                    names_[str(x.get('id'))]=dict(name=x.get('fullName') or x.get('displayName'),pos=(x.get('position') or {}).get('abbreviation'))
            room=QR.espn_qb_room(ev[t],tid,names_,opener=get)
            st=[q for q in (room or []) if q.get('starter')]
            if len(st)==1: out[t]=dict(name=st[0]['full'],source=f"ESPN game-roster starter flag (event {ev[t]})"); continue
            if len(st)>1: out[t]=dict(conflict=[q['full'] for q in st],source=f"ESPN game-roster starter flag (event {ev[t]})"); continue
        qbs=NA.parse_depth_qbs(fetch(NA.DEPTH_URL.format(id=tid)))
        if qbs is None: out[t]=dict(error='ESPN depth chart could not be fetched'); continue
        if not qbs: out[t]=dict(error='ESPN depth chart has no QB'); continue
        starter,skipped=NA.choose_starter(qbs,(league or {}).get(t))
        sk=', '.join(f"{q['full']} {why}" for q,why in skipped)
        src='ESPN depth chart'+(' with the ESPN injury report' if league is not None else ' (injury report not reachable)')+(f'; skipped {sk}' if sk else '')
        out[t]=dict(name=starter['full'],source=src) if starter else dict(error=f'every ESPN depth-chart QB is unavailable ({sk})')
    return out
def espn_reconcile(R,events=None,get=None):
    """Check every STALE/DRIFT team that is not already FAIL against ESPN (see module doc). Mutates and returns R."""
    if os.environ.get('QB_ESPN_RECONCILE','1')=='0':
        R['espn']='skipped';return R
    import qb_reconfirm as QR
    flag=[t for t,v in R['teams'].items() if v['status']=='FLAG' and (v['stale'] or v['drift'])]
    R['espn']='checked'
    if not flag: return R
    try: E=_espn_lookup(flag,events,get)
    except Exception as e: E={t:dict(error=f'ESPN lookup failed ({str(e)[:120]})') for t in flag}
    for t in flag:
        v=R['teams'][t];x=E.get(t) or dict(error='no ESPN answer')
        if 'error' in x:
            v['espn']='unverified';v['espn_why']=x['error']
        elif 'conflict' in x:
            v['espn']='conflict';v['status']='FAIL';v['why'].append(f"ESPN lists more than one starting QB ({', '.join(x['conflict'])}) - {x['source']}")
        elif QR.same_qb(v['projected'],x['name']) or QR.same_qb(QR.short_name(x['name']),v['projected']):
            v['espn']='confirmed';v['espn_qb']=x['name'];v['espn_source']=x['source']
        else:
            v['espn']='conflict';v['espn_qb']=x['name'];v['espn_source']=x['source'];v['status']='FAIL'
            v['why'].append(f"projected {v['projected']} but {x['source']} names {x['name']} - real starter conflict, update notes/week{R['week']}.json")
    R['fails']=[t for t,v in R['teams'].items() if v['status']=='FAIL']
    R['unverified']=[t for t,v in R['teams'].items() if v.get('espn')=='unverified']
    R['confirmed']=[t for t,v in R['teams'].items() if v.get('espn')=='confirmed']
    return R
def summary(R):
    """One line for logs. Never a bare OK while a STALE/DRIFT flag is unverified."""
    flags=[t for t,v in R['teams'].items() if v['status']=='FLAG' and (v['stale'] or v['drift'])]
    if R['fails']: return 'FAIL: '+', '.join(R['fails'])
    if R.get('unverified'): return 'UNVERIFIED: '+', '.join(f"{t} ({R['teams'][t].get('espn_why')})" for t in R['unverified'])+' - ESPN could not confirm the projected QB'
    if R.get('espn')=='skipped' and flags: return f"OK with {len(flags)} STALE/DRIFT flags NOT checked against ESPN (QB_ESPN_RECONCILE=0): "+', '.join(flags)
    if R.get('confirmed'): return f"OK, {len(R['confirmed'])} STALE/DRIFT flags confirmed by ESPN: "+', '.join(f"{t} {R['teams'][t]['espn_qb']}" for t in R['confirmed'])
    return 'OK'
def annotations(R):
    """GitHub Actions ::error:: / ::warning:: lines so a conflict shows on the run page, not only deep in the log."""
    out=[f"::error title=QB starter conflict {t}::{'; '.join(R['teams'][t]['why'])}" for t in R['fails']]
    out+=[f"::warning title=QB not verified {t}::{R['teams'][t].get('espn_why')}" for t in R.get('unverified') or []]
    return out
def run(write=True,espn=True,get=None):
    W=json.load(open('week.json'));WK=W['week'];now=dt.datetime.now(ZoneInfo('America/New_York'))
    A=pd.read_pickle('all.pkl');A=A[(A.season==W['season'])&(A.pass_attempt==1)&A.passer_player_name.notna()];P=A[A.sack!=1]  # P = real throws; A = qbname() basis (sacks coded pass_attempt=1)
    dep=pd.read_csv('depth.csv.gz',low_memory=False);ddt=dep.dt.max();dep=dep[(dep.dt==ddt)&(dep.pos_abb=='QB')]
    pl=pd.read_csv('players.csv',low_memory=False)[['gsis_id','display_name']]
    s=pd.read_csv('sched.csv');s=s[(s.season==W['season'])&(s.week==WK)]
    SQ={**dict(zip(s.away_team,s.away_qb_name)),**dict(zip(s.home_team,s.home_qb_name))}
    teams=sorted({t for e in json.load(open('order.json'))['events'] if not e['final'] for t in (e['a'],e['h'])})
    nf=f'notes/week{WK}.json';import notes_lib as _NL;NJ=_NL.load_notes_path(nf);NOTE=NJ.get('QB',{})  # hand notes + auto starter swap (notes/week<N>_auto.json), newer stamp wins
    mx=float(os.environ.get('QB_NOTE_MAX_AGE_H',48));out={}
    for t in teams:
        g=P[P.posteam==t];wks=sorted(g.week.unique())[-2:];l2=g[g.week.isin(wks)]
        q1=dep[dep.team==t].sort_values('pos_rank').head(1)
        q1id=q1.gsis_id.iat[0] if len(q1) else None;q1n=q1.player_name.iat[0] if len(q1) else 'NOT FOUND'
        q1att=int((l2.passer_player_id==q1id).sum()) if q1id else 0
        top=l2.groupby('passer_player_name').size().sort_values(ascending=False)
        l2qb=top.index[0];l2full=pl[pl.gsis_id==l2[l2.passer_player_name==l2qb].passer_player_id.mode().iat[0]].display_name.iat[0]
        proj=NOTE[t][0] if t in NOTE else A[A.posteam==t].groupby('passer_player_name').size().idxmax()
        stale=q1att==0;drift=proj!=l2qb;sched=str(SQ.get(t))!=l2full;why=[]
        if t in NOTE:
            if not DATE.search(str(NOTE[t][2] if len(NOTE[t])>2 else '')): why.append('QB note has no dated source')
            iso=note_checked_iso(t,NJ);nage=None
            if iso:
                nage=(now-dt.datetime.fromisoformat(iso)).total_seconds()/3600
            if nage is None: why.append(f'{nf} has no checked_iso timestamp' + (f' for {t}' if (NJ.get('QB_CHECKED') or {}) else ''))
            elif nage>mx: why.append(f'{nf} {t} checked {nage:.0f} h ago (> {mx:g} h) - re-confirm starters')
        elif stale or drift: why.append('STALE/DRIFT with no QB note')
        st='FAIL' if why else ('FLAG' if (stale or drift or sched) else 'ok')
        out[t]=dict(status=st,why=why,depth_qb1=q1n,depth_dt=str(ddt),qb1_att_l2=q1att,l2_weeks=[int(w) for w in wks],l2_passers={k:int(v) for k,v in top.items()},
                    l2_qb=l2qb,l2_qb_full=l2full,projected=proj,sched_qb=str(SQ.get(t)),stale=stale,drift=drift,sched_mismatch=sched,note=t in NOTE)
    R=dict(checked=now.strftime('%b %d %H:%M ET'),checked_iso=now.isoformat(),week=WK,teams=out,fails=[t for t,v in out.items() if v['status']=='FAIL'],version=VERSION)
    if espn: espn_reconcile(R,json.load(open('order.json'))['events'],get)
    else: R['espn']='skipped'
    if write: json.dump(R,open('qb_check.json','w'),indent=1)
    return R
def identity_text(t,R):
    """One-line real check result for the game file (replaces the old fixed 'schedule + depth QB1 agree' text)."""
    if t not in R['teams']: return f"stale-QB check {R['checked']}: not checked (game Final; Oct 23 fix)"
    v=R['teams'][t];tags=[k for k,f in (('STALE',v['stale']),('DRIFT',v['drift']),('SCHED',v['sched_mismatch'])) if f]
    return (f"stale-QB check {R['checked']}: {v['status'].upper()}{' ('+', '.join(tags)+')' if tags else ''} - projected {v['projected']}; depth-chart QB1 {v['depth_qb1']} "
            f"(threw {v['qb1_att_l2']} passes in wks {v['l2_weeks']}); last-2-games passers {v['l2_passers']}; nflverse schedule QB {v['sched_qb']}"
            +(f"; QB note notes/week{R['week']}.json" if v['note'] else '; no QB note')
            +({'confirmed':f"; ESPN confirms {v.get('espn_qb')} ({v.get('espn_source')})",'unverified':f"; NOT VERIFIED by ESPN ({v.get('espn_why')})"}.get(v.get('espn'),''))
            +(f"; FAIL: {'; '.join(v['why'])}" if v['why'] else ''))
if __name__=='__main__':
    R=run()
    for t,v in R['teams'].items():
        if v['status']!='ok' or '-v' in sys.argv: print(t,'|',identity_text(t,R))
    for a in annotations(R): print(a)
    print(f'STALE-QB CHECK v{VERSION}',summary(R))
    sys.exit(1 if R['fails'] and '--strict' in sys.argv else 0)
