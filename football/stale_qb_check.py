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
gen.py also calls run() itself and stops on any FAIL, so a projection cannot be built around a stale or drifting QB."""
import json,os,sys,re,datetime as dt,pandas as pd
from zoneinfo import ZoneInfo
DATE=re.compile(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}|\d{4}-\d{2}-\d{2}')
def note_checked_iso(t,NJ):
    """Per-team QB_CHECKED timestamp if present, else the file-level checked_iso."""
    qbc=NJ.get('QB_CHECKED') or {}
    if t in qbc and qbc[t]: return qbc[t]
    return NJ.get('checked_iso')
def run(write=True):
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
    R=dict(checked=now.strftime('%b %d %H:%M ET'),checked_iso=now.isoformat(),week=WK,teams=out,fails=[t for t,v in out.items() if v['status']=='FAIL'])
    if write: json.dump(R,open('qb_check.json','w'),indent=1)
    return R
def identity_text(t,R):
    """One-line real check result for the game file (replaces the old fixed 'schedule + depth QB1 agree' text)."""
    if t not in R['teams']: return f"stale-QB check {R['checked']}: not checked (game Final; Oct 23 fix)"
    v=R['teams'][t];tags=[k for k,f in (('STALE',v['stale']),('DRIFT',v['drift']),('SCHED',v['sched_mismatch'])) if f]
    return (f"stale-QB check {R['checked']}: {v['status'].upper()}{' ('+', '.join(tags)+')' if tags else ''} - projected {v['projected']}; depth-chart QB1 {v['depth_qb1']} "
            f"(threw {v['qb1_att_l2']} passes in wks {v['l2_weeks']}); last-2-games passers {v['l2_passers']}; nflverse schedule QB {v['sched_qb']}"
            +(f"; QB note notes/week{R['week']}.json" if v['note'] else '; no QB note')+(f"; FAIL: {'; '.join(v['why'])}" if v['why'] else ''))
if __name__=='__main__':
    R=run()
    for t,v in R['teams'].items():
        if v['status']!='ok' or '-v' in sys.argv: print(t,'|',identity_text(t,R))
    print('STALE-QB CHECK','FAIL: '+', '.join(R['fails']) if R['fails'] else 'OK')
    sys.exit(1 if R['fails'] and '--strict' in sys.argv else 0)
