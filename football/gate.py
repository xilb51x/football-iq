"""Pre-output roster & injury gate (rulebook §1.5). Run FIRST. Writes gate.json + GATE_LOG.md, and a copy of the log + gate_removed.csv in OUT/audit/.
Source A: ESPN team roster API (live pull; groups offense/defense/specialTeam = active; injuredReserveOrOut/suspended/practiceSquad = fail).
Source B: nflverse weekly rosters 2026, week 6 rows (NFL GSIS feed; status ACT = active), release asset updated 2026-10-16 08:22 ET.
Context (logged, not a pass source): Sleeper players API (live), ESPN transactions since Oct 1 (live).
Injuries: NFL.com official Friday report (nfl_inj.csv) + ESPN injuries (live roster injury field + espn_inj_all.csv). Out/Doubtful/IR = fail; Questionable = flagged.
A player passes only if ACTIVE ON THIS TEAM in BOTH A and B, no unresolved negative transaction, and not Out/Doubtful/IR. Anything unconfirmed fails."""
import json,sys,re,time,urllib.request,pandas as pd,datetime as dt
TEAMS=[t for e in json.load(open('order.json'))['events'] for t in (e['a'],e['h'])]  # WEEK SETUP Oct 20: this week's teams from order.json (was the hard-coded Week 6 list; bye teams excluded)
E2N={'LAR':'LA','WSH':'WAS'}
SL2N={'LAR':'LA','WSH':'WAS'}
def get(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
        except Exception as e: err=e;time.sleep(2)
    raise SystemExit(f'GATE FAIL: cannot fetch {u}: {err}')
now=lambda: dt.datetime.now().strftime('%b %d %H:%M ET')
# INJURY-FIRST Oct 22 (standing rule): no gate on stale injury data. injury_fresh.py checks refresh.py's pull age (<=24 h) and that no newer
# practice report has been posted since; the stale-QB check (stale_qb_check.py) runs at the end of this file.
import injury_fresh as _if
_ok,_ff,_fi=_if.check()
for _x in _fi: print('INJURY FRESHNESS:',_x)
if not _ok: raise SystemExit('GATE FAIL: INJURY FRESHNESS - '+' | '.join(_ff))
import wx_fresh as _wf
_okw,_ffw,_fiw=_wf.check()
for _x in _fiw: print('WEATHER FRESHNESS:',_x)
def _gate_fail(msg, cap=600):
    # Flush stdout first so WEATHER FRESHNESS (stdout) cannot land after this stderr GATE FAIL in the log.
    if len(msg) > cap:
        msg = msg[:cap-3] + '...'
    sys.stdout.flush()
    raise SystemExit(msg)
if not _okw: _gate_fail('GATE FAIL: WEATHER FRESHNESS - '+' | '.join(_ffw))
src={}
# ---- Source A: ESPN rosters
tl=get('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams')['sports'][0]['leagues'][0]['teams']
tid={E2N.get(t['team']['abbreviation'],t['team']['abbreviation']):t['team']['id'] for t in tl}
A={};tA=now()
for t in TEAMS:
    j=get(f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{tid[t]}/roster')
    for g in j['athletes']:
        for x in g['items']:
            A[str(x['id'])]=dict(team=t,name=x['fullName'],group=g['position'],status=x.get('status',{}).get('name'),pos=x.get('position',{}).get('abbreviation'),inj=[i.get('status') for i in x.get('injuries',[])])
# v1.1 (Dec 26 2026, Week 16 ATL Daniel Jones): a practice-squad QB who is his team's ESPN depth-chart QB1 is a starter the
# team named; he plays on a gameday elevation, so he passes with a flag (needs nflverse team = this team, status ACT or DEV).
# Fail-soft: any depth-chart fetch problem leaves PSQB1 empty for that team (old behaviour). Off switch: model_flags.json ps_qb1.enabled=false.
GATE_VERSION='1.1'
PSQB1={}
try:
    import qb_notes_auto as _QNA
    _PSON=(json.load(open('model_flags.json')).get('ps_qb1') or {}).get('enabled',True)
except Exception as _e:
    _QNA=None;_PSON=False;print('PS-QB1: skipped (%s)'%type(_e).__name__)
if _PSON and _QNA:
    for t in TEAMS:
        _ps={x['name'] for x in A.values() if x['team']==t and x['group']=='practiceSquad' and x.get('pos')=='QB'}
        if not _ps: continue
        try:
            _q=_QNA.parse_depth_qbs(json.load(urllib.request.urlopen(urllib.request.Request(_QNA.DEPTH_URL.format(id=tid[t]),headers={'User-Agent':'Mozilla/5.0'}),timeout=30)))
        except Exception as _e:
            print(f'PS-QB1 {t}: depth chart unreadable ({type(_e).__name__}); practice-squad QBs stay removed');continue
        _n=_QNA.ps_qb1(_q or [],_ps)
        if _n: PSQB1[t]=_n;print(f'PS-QB1 {t}: {_n} is ESPN depth-chart QB1 on the practice squad -> passes as an expected gameday elevation')
src['A']=f'ESPN team roster API (site.api.espn.com .../teams/{{id}}/roster), pulled {tA}'
# ---- Source B: nflverse weekly roster wk6
rw=pd.read_csv('gate_src/rw.csv',low_memory=False);wk=json.load(open('week.json'))['week'];rw=rw[rw.week==wk]  # WEEK SETUP: week.json week (was latest week in file)
miss=[t for t in TEAMS if t not in set(rw.team)]
if miss: raise SystemExit(f'GATE FAIL: nflverse weekly roster week {wk} missing teams {miss}')
B={str(r.gsis_id):dict(team=r.team,status=r.status,name=r.full_name,espn=str(int(r.espn_id)) if pd.notna(r.espn_id) else None) for r in rw.itertuples()}
src['B']=f'nflverse weekly_rosters 2026 week {wk} (NFL GSIS feed; downloaded '+json.load(open('gate_src/refresh.json'))['pulled']+')'
# ---- context: Sleeper, transactions
S={};tS=now()
try:
    sj=json.load(open('gate_src/sleeper.json'))
    for v in sj.values():
        if v.get('espn_id'): S[str(v['espn_id'])]=(v.get('team'),v.get('status'))
except Exception: pass
src['C']='Sleeper players API (context only), pulled '+json.load(open('gate_src/refresh.json'))['pulled']
tx=[];p=1;tT=now()
while True:
    j=get(f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/transactions?limit=200&page={p}')
    ok=[x for x in j['transactions'] if x['date']>='2026-10-01']
    tx+=ok
    if len(ok)<len(j['transactions']) or p>=j.get('pageCount',1): break
    p+=1
src['T']=f'ESPN transactions API since Oct 1 ({len(tx)} transactions; latest dated {max(x["date"] for x in tx)[:16]}Z; Oct 17 moves/elevations posted: {sum(x["date"]>="2026-10-17" for x in tx)}), pulled {tT}'
# ---- injuries
nfl=pd.read_csv('nfl_inj.csv');RJ=json.load(open('gate_src/refresh.json'));src['I']='NFL.com official injury report (reg6, pulled '+RJ['pulled']+') + ESPN roster injury status (live, '+tA+')'
# ---- Official 90-minute inactives (Sun Oct 18, 1 PM ET games). Each skill-player entry carries 2+ same-day sources (beat writers / team sites / CBS / ESPN).
# Not listed inactive on a released list = active (rule from the Sunday re-check order).
import os as _os
OFFI=pd.read_csv('inactives/official_inactives.csv') if _os.path.exists('inactives/official_inactives.csv') else pd.DataFrame(columns=['team','name','pos','sources','season','week'])
_WK=json.load(open('week.json'));OFFI=OFFI[(OFFI.season==_WK['season'])&(OFFI.week==_WK['week'])]  # PROCESS Oct 20: inactives are per week
from practice_rule import load_released,pending as _pending
REL=load_released();INACT_RELEASED=set(REL)  # PROCESS Oct 20: was a hard-coded set; now inactives/released.json (written by inactives_fetch.py per kickoff window)
PEND=_pending()  # PROCESS Oct 20: DNP every logged practice day + no game designation -> pending until inactives clear him
# Dec 11 2026 (P0): practice_log.csv uses NFL.com names ("Kyle Pitts") while the ESPN roster name carries the suffix ("Kyle Pitts Sr."),
# so the exact (team,name) lookup missed him and his lines were published (full publish failed GATE VERIFY PRACTICE RULE). Match suffix-free.
_NSX=lambda s_:re.sub(r'\s+(?:Jr|Sr|II|III|IV|V)\.?$','',str(s_)).strip()
_NPEND=len(PEND)
PEND={**PEND,**{(t_,_NSX(n_)):v_ for (t_,n_),v_ in PEND.items()}}
class _PendView(dict):
    def __contains__(self,k): return dict.__contains__(self,k) or dict.__contains__(self,(k[0],_NSX(k[1])))
    def __getitem__(self,k): return dict.__getitem__(self,k) if dict.__contains__(self,k) else dict.__getitem__(self,(k[0],_NSX(k[1])))
PEND=_PendView(PEND)
INACT={(r.team,r.name):r.sources for r in OFFI.itertuples()}
src['X']=f"Official 90-min inactives, week {_WK['week']}: {len(OFFI)} players for released teams "+(', '.join(f"{t} ({v['released_at']}, {v['source'][:40]})" for t,v in sorted(REL.items())) or 'none')+'; file inactives/official_inactives.csv. Teams not listed: inactives not yet released, latest injury news used'
src['P']=f'Practice-status rule (DNP every logged practice day + no game designation -> pending): {_NPEND} players qualify (inactives/practice_log.csv)'
NEG=re.compile(r'releas|waiv|trad|injured reserve|to the practice squad|to practice squad|suspend|terminat|reserve/|non-football|PUP',re.I)
POS=re.compile(r'activat|promot|elevat|claimed|from the practice squad|re-?signed|signed(?! .{0,60}practice squad)|reinstat',re.I)
_IRR=(json.load(open('model_flags.json')).get('ir_return_resolve') or {}).get('enabled',True)
try: _BPULL=dt.datetime.fromisoformat(str(json.load(open('gate_src/refresh.json'))['pulled'])[:19])
except Exception: _BPULL=dt.datetime.now()
from gate_reasons import ir_move_resolved as _ir_ok
def txcheck(t,name):
    last=None
    ln=name.split()[-1] if not re.search(r'(Jr\.|Sr\.|II|III|IV)$',name) else name.split()[-2]
    for x in sorted(tx,key=lambda x:x['date']):
        d=x['description']
        if name.split()[0] in d and ln in d and E2N.get(x['team']['abbreviation'],x['team']['abbreviation'])==t:
            # judge the clause containing the name
            cl=[c for c in re.split(r'(?<=\.)\s|;',d) if ln in c] or [d]
            c=cl[0];last=('NEG' if NEG.search(c) and not POS.search(c) else 'POS' if POS.search(c) else 'NEG' if NEG.search(c) else 'NEU',x['date'][:10],d)
    return last
pl=pd.read_csv('players.csv',low_memory=False)[['gsis_id','espn_id','display_name','position']]
g2e={r.gsis_id:str(int(r.espn_id)) for r in pl.itertuples() if pd.notna(r.espn_id)}
P=pd.read_pickle('all.pkl')
ESPNEWS=pd.read_csv('espn_inj_all.csv');ESPNEWS['team']=ESPNEWS.team.replace({'LAR':'LA','WSH':'WAS'})
# ROUND 19 (Nov 13 2026, R19-02, backtest/IMPROVE_ROUND19_20261113.md): stale Out tag. ESPN live list says Out but the NFL.com report for the week
# does not (no Out/Doubtful game status) -> UNCONFIRMED: before inactives the player is held out AND his position group's lines on that team are held
# blank (we do not know whose backfield/targets it is); after his team's official inactives are released and he is NOT on them, he passes as active
# (his share comes back in the rebuild). W8-W10 backtest: 4 of 11 ESPN-Out skill players played; all 4 had this contradiction. Off switch:
# model_flags.json stale_out_hold.enabled=false (old behaviour: any ESPN Out removes him, also after inactives).
_SOHD=json.load(open('model_flags.json')).get('stale_out_hold') or {};_SOH=_SOHD.get('enabled',False);_SOHG=_SOHD.get('hold_group',True)
STALE={}
def stale_out(t,a,nst,ei):
    if not _SOH or 'Out' not in ei or 'Injured Reserve' in ei or nst in ('Out','Doubtful'): return None
    pr=nfl[(nfl.team==t)&(nfl.name==a['name'])].practice.dropna() if 'practice' in nfl.columns else []
    return f"ESPN Out but NFL.com game status {nst or 'none'}"+(f", practice '{pr.iat[0]}'" if len(pr) else ', not on NFL.com report')
def check(t,gid,name):
    """returns (ok, reason, flags)"""
    b=B.get(gid);e=(b or {}).get('espn') or g2e.get(gid);a=A.get(e) if e else None
    if a is None:
        # ESPN id not on any of the 26 pulled rosters
        return False,f'Source A (ESPN roster): not on {t} roster (not found on any pulled roster)' + (f'; Source B: {b["team"]} {b["status"]}' if b else '; Source B: not found'),[]
    if a['team']!=t: return False,f'Source A: on {a["team"]} roster, not {t} (traded/claimed); former-team stats context only',[]
    _ps1=a['group']=='practiceSquad' and PSQB1.get(t)==a['name']
    if a['group'] in ('injuredReserveOrOut','suspended','practiceSquad') and not _ps1: return False,f'Source A: ESPN group {a["group"]}',[]
    if b is None: return False,f'Source B (nflverse weekly roster wk{wk}): not found -> cannot confirm',[]
    if b['team']!=t or b['status']!=('ACT' if not _ps1 or b['status']=='ACT' else 'DEV'): return False,f'Source B: {b["team"]} status {b["status"]} (not ACT on {t})',[]
    st=nfl[(nfl.team==t)&(nfl.name==a['name'])].game_status.dropna()
    nst=st.iat[0] if len(st) else None
    ei=[i for i in a['inj'] if i]
    if (t,a['name']) in INACT: return False,f'OFFICIAL INACTIVE (90-min list; sources: {INACT[(t,a["name"])]})',[]
    _so=stale_out(t,a,nst,ei)
    if _so and t not in INACT_RELEASED:
        STALE.setdefault(t,[]).append((a['name'],a.get('pos'),_so));return False,f'UNCONFIRMED STALE-OUT ({_so}); held with his position group until official inactives',[]
    if t not in INACT_RELEASED and nst in ('Out','Doubtful') or t not in INACT_RELEASED and any(i in ('Out','Doubtful','Injured Reserve') for i in ei): return False,f'Injury: NFL.com {nst or "not listed"}, ESPN {ei or "none"}',[]
    tr=txcheck(t,a['name'])
    if tr and tr[0]=='NEG':
        # AM Oct 18: a later ESPN news item (injuries API comment) reporting elevation/activation/signing to the active roster resolves an older negative move,
        # but only when Source A (ESPN roster, active group) AND Source B (nflverse ACT) already agree -> ESPN + one other current source.
        nw=ESPNEWS[(ESPNEWS.team==t)&(ESPNEWS.name==a['name'])&(ESPNEWS.date.astype(str).str[:10]>=tr[1])]
        nw=nw[nw.comment.astype(str).str.contains(r'elevat|activat|signed .{0,40}(to the active roster|off (their|the) practice squad)',case=False,regex=True)]
        if len(nw): tr=('POS',str(nw.date.iat[-1])[:10],'ESPN news: '+str(nw.comment.iat[-1])[:120]+' (resolves earlier: '+tr[2][:60]+')')
    # P1 item 4 (Dec 18 2026): an injured-reserve move (placed on IR / designated to return from IR) is resolved when, a day or more
    # later, BOTH current rosters list him active for this team: ESPN roster active group (checked above) AND nflverse week-{wk} ACT.
    # ESPN's transaction feed often omits the 'activated from IR' line, so these starters were removed (Week 14 Jordan Addison,
    # Week 15 Jordan Addison, Isiah Pacheco, RJ Harvey). Releases, waivers, trades and suspensions still fail. Injury report Out/Doubtful
    # was already checked above. Off switch: model_flags.json ir_return_resolve.enabled=false.
    if _ps1 and tr and tr[0]=='NEG':  # v1.1: the practice-squad signing itself is not a negative for a named starter
        _c=[c for c in re.split(r'(?<=\.)\s|;',tr[2]) if a['name'].split()[-1] in c] or [tr[2]]
        if re.search(r'practice squad',_c[0],re.I) and not re.search(r'releas|waiv|trad|injured reserve|suspend|terminat|reserve/|non-football|PUP',_c[0],re.I):
            tr=('POS',tr[1],'practice-squad signing, named starter (PS-QB1): '+_c[0][:100])
    if tr and tr[0]=='NEG' and _IRR and _ir_ok(tr[2],tr[1],a['name'],_BPULL):
        tr=('POS',tr[1],f'IR move resolved: ESPN roster active + nflverse week {wk} ACT after "{tr[2][:100]}"')
    if tr and tr[0]=='NEG': return False,f'Transaction {tr[1]}: "{tr[2][:140]}" (both rosters active but transaction unresolved -> cannot confirm)',[]
    if _so and t in INACT_RELEASED:  # R19-02 (CTO review fix): only after the transaction check
        return True,'A active + B ACT'+(f'; last transaction {tr[1]} {tr[0]}' if tr else ''),[f'was STALE-OUT -> ACTIVE (not on official inactive list; {_so})']
    fl=[]
    if tr and str(tr[2]).startswith('IR move resolved'): fl.append(tr[2][:200])
    if t in INACT_RELEASED and (nst in ('Out','Doubtful') or any(i in ('Out','Doubtful','Injured Reserve') for i in ei)):
        return False,f'Injury: NFL.com {nst or "not listed"}, ESPN {ei or "none"} (not on official inactive list, but injury report says out -> cannot confirm active)',[]
    if t in INACT_RELEASED and (nst=='Questionable' or 'Questionable' in ei): fl.append('was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)')
    elif nst=='Questionable' or 'Questionable' in ei: fl.append('QUESTIONABLE (inactives not yet released)')
    elif (t,a['name']) in PEND and not any(i in ('Questionable','Out','Doubtful','Injured Reserve') for i in ei):  # no game designation on NFL.com (nst is None here) and none on ESPN
        fl.append(('was PENDING (DNP all week) -> ACTIVE (not on official inactive list)') if t in INACT_RELEASED else ('PENDING DNP-ALL-WEEK: '+PEND[(t,a['name'])]))
    sc=S.get(e)
    if sc and SL2N.get(sc[0],sc[0])!=t: fl.append(f'Sleeper lists {sc[0]} (context; A+B agree on {t})')
    if _ps1: fl.append('PRACTICE-SQUAD QB1: ESPN depth chart names him the starter; expected gameday elevation (gate v1.1)')
    return True,'A active + B ACT'+(f'; last transaction {tr[1]} {tr[0]}' if tr else ''),fl
G=dict(built=dt.datetime.now().isoformat(),sources=src,teams={})
for t in TEAMS:
    x=P[P.posteam==t]
    ids={}
    for c_i,c_n in (('passer_player_id','passer_player_name'),('rusher_player_id','rusher_player_name'),('receiver_player_id','receiver_player_name')):
        for i,n in x[[c_i,c_n]].dropna().drop_duplicates().values: ids[i]=n
    # also current ESPN offensive skill players without stats for this team (arrivals) -> checked, context only
    arr=[(gid,a) for gid,e in g2e.items() for a in [A.get(e)] if a and a['team']==t and (a['group']=='offense' or PSQB1.get(t)==a['name']) and a['pos'] in ('QB','RB','WR','TE','FB') and gid not in ids]
    passed={};removed={};flags={}
    for gid,abbr in ids.items():
        nm=(A.get(g2e.get(gid,''),{}) or {}).get('name') or B.get(gid,{}).get('name') or abbr
        ok,why,fl=check(t,gid,nm)
        if ok: passed[gid]=nm
        else: removed[gid]=(nm,why)
        if fl: flags[gid]=(nm,fl)
    arrp={}
    for gid,a in arr:  # current-team players with no 2026 stats for this team (arrivals/backups): gate-checked too; former-team stats are context only
        ok,why,fl=check(t,gid,a['name'])
        if ok: arrp[gid]=a['name']
        else: removed[gid]=(a['name'],why+' [no current-team stats]')
        if fl: flags[gid]=(a['name'],fl)
    G['teams'][t]=dict(passed=passed,removed=removed,flags=flags,arrivals_passed=arrp,n_checked=len(ids)+len(arr))
    if STALE.get(t) and _SOHG:  # R19-02: hold the stale-Out player's position group (RB/FB together, WR/TE together, QB -> his passing game: QB, WR, TE)
        _grp=lambda p:{'RB':'RB','FB':'RB','WR':'REC','TE':'REC','QB':'QB'}.get(p)
        _pos={nm:(A.get(g2e.get(g,''),{}) or {}).get('pos') for g,nm in list(passed.items())+list(arrp.items())}
        sh={}
        for snm,spos,why in STALE[t]:
            gg=_grp(spos);want={'RB':('RB','FB'),'REC':('WR','TE'),'QB':('QB','WR','TE')}.get(gg,())
            for nm,p in _pos.items():
                if p in want: sh[nm]=f'{snm} ({spos}) {why}'
        G['teams'][t]['stale_hold']=sh
json.dump(G,open('gate.json','w'),indent=1)
tot=sum(v['n_checked'] for v in G['teams'].values());rem=sum(len(v['removed']) for v in G['teams'].values())
print(f'GATE built: {tot} players checked, {rem} removed, {sum(len(v["passed"])+len(v["arrivals_passed"]) for v in G["teams"].values())} passed')
# P1 item 4 (Dec 18 2026): every removal is printed with its exact reason, grouped, and saved to OUT/gate_removed.csv
from gate_reasons import category as _gcat
_RM=[(t,gid,n,_gcat(w),w) for t,v in G['teams'].items() for gid,(n,w) in v['removed'].items()]
_RC={};[_RC.__setitem__(c,_RC.get(c,0)+1) for *_,c,_ in _RM]
print('GATE REMOVALS by reason: '+'; '.join(f'{c} {k}' for c,k in sorted(_RC.items(),key=lambda x:-x[1])))
for t,gid,n,c,w in sorted(_RM): print(f'GATE REMOVED {t} {n} [{c}]: {w}')

# ---- GATE_LOG.md
import os
OUT=os.environ.get('OUT','week7');os.makedirs(OUT,exist_ok=True)
L=[f"# GATE LOG - roster & injury gate (rulebook §1.5), built {now()}","Rule: a player is output only if ACTIVE on this team in BOTH Source A and Source B, has no unresolved negative transaction since Oct 1, and is not Out/Doubtful/IR. Unconfirmed = removed and his share redistributed. Former-team stats = context only.","","Sources:"]+[f"- {k}: {v}" for k,v in src.items()]
L.append(f"\nTotals: {tot} players checked (every player with a 2026 pass/rush/target for the team, plus current offensive skill players on the ESPN roster), {sum(len(v['removed']) for v in G['teams'].values())} removed, {sum(len(v['passed'])+len(v['arrivals_passed']) for v in G['teams'].values())} passed.\n")
for t,v in G['teams'].items():
    L.append(f"## {t}: checked {v['n_checked']}, passed {len(v['passed'])} with 2026 {t} stats + {len(v['arrivals_passed'])} without, removed {len(v['removed'])}")
    for gid,(n,w) in sorted(v['removed'].items(),key=lambda x:x[1][0]): L.append(f"- REMOVED {n} ({gid}): {w}")
    for gid,(n,f) in v['flags'].items(): L.append(f"- FLAG {n}: {'; '.join(f)}")
# INJURY-FIRST Oct 22: stale/drifting QB check (depth QB1 hasn't thrown in the last 2 games, or projected QB != last-2-games passer) - FAIL without a dated QB note
from stale_qb_check import run as _qbrun,identity_text as _qbtxt,summary as _qbsum,annotations as _qbann
_QR=_qbrun();L.append(f"\n## Stale-QB check ({_QR['checked']}): {_qbsum(_QR)}")
L+=[f"- {t}: {_qbtxt(t,_QR)}" for t,v in _QR['teams'].items() if v['status']!='ok']+[f"- {len([v for v in _QR['teams'].values() if v['status']=='ok'])} other teams ok (projected QB = depth QB1 = last-2-games passer)"]
L.insert(1,f"Injury freshness: {' | '.join(_fi)}")
open('GATE_LOG.md','w').write('\n'.join(L))
# P1 item 4: a copy ships with the build files, in OUT/audit/ (Dec 18 2026: a copy in OUT/ itself failed verify.py's "no gate log
# text in a user-facing .md" check and stopped the Week 15 publish, run 50397697208). Subfolders are kept in the published snapshot.
_AUD=os.path.join(OUT,'audit');os.makedirs(_AUD,exist_ok=True)
if os.path.exists(os.path.join(OUT,'GATE_LOG.md')): os.remove(os.path.join(OUT,'GATE_LOG.md'))  # a copy left by an older run in the same folder
open(os.path.join(_AUD,'GATE_LOG.md'),'w').write('\n'.join(L))
import csv as _csv
with open(os.path.join(_AUD,'gate_removed.csv'),'w',newline='') as _f:
    _w=_csv.writer(_f);_w.writerow(['team','gsis_id','name','reason_group','reason']);_w.writerows(sorted(_RM))
for _a in _qbann(_QR): print(_a)
print('STALE-QB CHECK',_qbsum(_QR))
if _QR['fails']: raise SystemExit('GATE FAIL: stale/drifting QB with no valid dated QB note: '+'; '.join(f"{t} ({', '.join(_QR['teams'][t]['why'])})" for t in _QR['fails']))
