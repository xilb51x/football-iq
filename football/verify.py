"""Post-build gate verification: every player name in any output must be gate-passed for that team. Fails loudly (exit 1) -> run.sh does not publish."""
import re,os,sys,glob,json
from gate_lib import load_gate
G,PASS,PNAME=load_gate();OUT=os.environ.get('OUT','week7_build')
import pandas as pd
dn=dict(pd.read_csv('players.csv',low_memory=False)[['gsis_id','display_name']].dropna().values)
# Nov 26 2026: pbp abbreviates the LEGAL first name (Z.Knight = Zonovan 'Bam' Knight; display_name 'Bam Knight' never matched). Alias only for gate-passed gsis ids.
_pl=pd.read_csv('players.csv',low_memory=False)[['gsis_id','first_name','last_name']].dropna();fl={g:f"{a[0]}.{b}" for g,a,b in _pl.values}
pn={t:set(list(v['passed'].values())+list(v['arrivals_passed'].values()))|{dn[g] for g in list(v['passed'])+list(v['arrivals_passed']) if g in dn}|{fl[g] for g in list(v['passed'])+list(v['arrivals_passed']) if g in fl} for t,v in G['teams'].items()}  # names + nflverse display-name aliases of gate-passed gsis ids
def ok(t,n):
    if n.endswith(' defense'): return True
    if n in pn[t]: return True
    if re.match(r'^[A-Z][a-z]?\.[A-Za-z\'-]+$',n):  # abbreviated (Q.Name): unique match among passed
        ini,last=n.split('.');return any(x.split()[0].startswith(ini) and (x.split()[-1]==last or re.sub(r' (Jr\.|Sr\.|II|III|IV)$','',x).split()[-1]==last) for x in pn[t])
    return False
bad=[];n=0
for l in open(f'{OUT}/VOLUME_ALL.md'):
    m=re.match(r'\*\*(\w+)\*\* \(',l)
    if m: t=m.group(1)
    if l.startswith('| ') and not l.startswith('| Player'):
        nm=l.split('|')[1].strip();n+=1
        if not ok(t,nm): bad.append(('VOLUME_ALL',t,nm))
for fn in glob.glob(f'{OUT}/*_at_*.md'):
    if 'VOLUME' in fn: continue
    txt=open(fn).read()
    for l in txt.split('## 11. Player projections')[1].split('## 14.')[0].splitlines():
        m=re.match(r'\| (.+?) \((\w+)\) \|',l)
        if m: n+=1; (None if ok(m.group(2),m.group(1)) else bad.append((fn,m.group(2),m.group(1))))
    for l in txt.split('## 5. Skill matchups')[1].split('## 6.')[0].splitlines():
        m=re.match(r'\*\*(\w+)\*\*',l)
        if m: t=m.group(1)
        m=re.match(r'- ([A-Z][a-z]?\.[\w\'-]+): target share',l)
        if m: n+=1; (None if ok(t,m.group(1)) else bad.append((fn,t,m.group(1))))
t=None
for l in open(f'{OUT}/USER_STATS.md'):
    m=re.match(r'\*\*(\w+)\*\*$',l.strip())
    if m: t=m.group(1)
    if l.startswith('| ') and not l.startswith('| Player') and t:
        nm=l.split('|')[1].strip()
        if nm in pn or nm=='Team': continue
        n+=1
        if not ok(t,nm): bad.append(('USER_STATS',t,nm))
TNM={'ARI':'Arizona','ATL':'Atlanta','BAL':'Baltimore','BUF':'Buffalo','CAR':'Carolina','CHI':'Chicago','CLE':'Cleveland','DAL':'Dallas','GB':'Green Bay','HOU':'Houston','IND':'Indianapolis','JAX':'Jacksonville','KC':'Kansas City','LV':'Las Vegas','LAC':'LA Chargers','LA':'LA Rams','NE':'New England','NO':'New Orleans','NYG':'NY Giants','NYJ':'NY Jets','PHI':'Philadelphia','PIT':'Pittsburgh','SF':'San Francisco','TB':'Tampa Bay','TEN':'Tennessee','WAS':'Washington'}
TNM.update({'CIN': 'Cincinnati', 'DEN': 'Denver', 'DET': 'Detroit', 'MIA': 'Miami', 'MIN': 'Minnesota', 'SEA': 'Seattle'})  # WEEK SETUP Oct 20: teams that were on bye/not playing in Week 6
N2T={v:k for k,v in TNM.items()};t=None;gm=()
# ---- kickoff-order format (user rule Oct 18): headers '## [Day ]H:MM AM/PM ET | Away Full at Home Full', kickoff order, Final skipped, same order in every user-facing file
import pickle as _pk
from order_lib import games as _kog
from pub_lib import load as _pl
_EXP=[g['header'] for g in _kog(_pk.load(open('VP.pkl','rb')).keys())];_H2G={g['header']:(g['a'],g['h']) for g in _kog(_pk.load(open('VP.pkl','rb')).keys())}
for _f in ('THRESHOLDS.md','USER_STATS.md','SLATE_SUMMARY.md','INDEX.md','MESSAGE.md'):
    _hs=[l.rstrip('\n') for l in open(f'{OUT}/{_f}') if re.match(r'^## (?!Biggest data gaps)',l)]
    if _hs!=_EXP: bad.append((_f,'-',f'game headers not in kickoff order/format: {_hs[:3]}... expected {_EXP[:3]}...'))
_J,_PL,_TEAM,_GAME=_pl(OUT)
_WX=lambda l: l.startswith('- Weather:')  # display-only; thresholds.py puts it in THRESHOLDS.md, not graded item lines
_tl=[l.rstrip('\n') for l in open(f'{OUT}/THRESHOLDS.md') if l.startswith('- ') and not _WX(l)]
_pl_lines=[x for it in _J['items'] for x in it.get('display',it['lines'])+it.get('td_display',it.get('td',[]))]  # ROUND 13: anytime-TD display labels
# TRIPLET Oct 26 2026: display lines must keep the graded floor exactly (floor == the floor-form published number), prediction >= floor, ceiling >= prediction
from triplet_lib import TRE as _TRE,strip as _lps,TAG as _LPTAG,LP_ON as _LPON,lp_tag as _lptag,lp_winner as _lpwin,lp_legend as _lpleg,LP_RATE as _LPR
import triplet_lib as _TLV  # ROUND 13 display labels (display_r13): Questionable-then-active suffix, winner star suffix, anytime-TD model tag
# LOWER PROBABILITY flag Oct 26 2026 (display only): graded 'lines' never carry the tag; a tag appears only on the flagged categories /
# the winner line with the configured rate; one legend line under the header; and the grader (backtest/grading.py floor_form, used by
# full_review_w6.parse) reads every THRESHOLDS.md bullet back to exactly the published floor-form line (floor == graded floor).
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'backtest'));import grading as _GRD
for it in _J['items']:
    for _x in it['lines']+it.get('td',[]):
        if _LPTAG in _x: bad.append(('LOWER PROBABILITY',it.get('full'),f'tag in graded line {_x!r}'))
    for _x in it.get('display',[]):
        if _LPTAG not in _x: continue
        n+=1;_tg=_x[len(_lps(_x)):];_m=_TRE.match(_lps(_x));_c=_m.group(2) if _m else next((c for c in _LPR if re.match(rf'^- .+? \d+ {re.escape(c.rstrip("s"))}s?$',_lps(_x)) or (c=='team sacks' and _lps(_x).endswith((' team sack',' team sacks')))),None)
        _sfx=(f" {_TLV.STAR} {_TLV.WST['text']}" if _TLV.WST else None) if _lps(_x).startswith('- Winning margin: ') else (_TLV.q_tag() or None)
        _cut=bool(_sfx) and _tg.endswith(_sfx)
        if _cut: _tg=_tg[:-len(_sfx)]
        if _cut and _tg==_LPTAG: _tg=''  # star with no winner tag in front
        _ok=(_cut and _tg=='') or ((_tg==_lpwin()) if _lps(_x).startswith('- Winning margin: ') else (_c is not None and _tg==_lptag(_c,0.0 if _c=='team sacks' else None)))
        if not _LPON or not _ok: bad.append(('LOWER PROBABILITY',it.get('full'),f'unexpected tag {_x!r}'))
    for _x,_y in zip(it.get('td_display',[]),it.get('td',[])):  # ROUND 13: anytime-TD display = graded td line + optional ' ▽ TD model NN%'
        n+=1
        if _x!=_y and not (_TLV.TDM and _lps(_x)==_y and _x[len(_y):].startswith(f"{_LPTAG} TD model ")): bad.append(('ROUND 13',it.get('full'),f'unexpected TD display {_x!r} for {_y!r}'))
    if 'td_display' in it and len(it['td_display'])!=len(it.get('td',[])): bad.append(('ROUND 13',it.get('full'),'td_display/td length differ'))
_tl_all=[l.rstrip('\n') for l in open(f'{OUT}/THRESHOLDS.md')]
if _LPON and any(_LPTAG in l for l in _tl_all if l.startswith('- ')) and sum(l==_lpleg() for l in _tl_all)!=1: bad.append(('LOWER PROBABILITY','-','legend line missing or repeated in THRESHOLDS.md'))
if not _LPON and any(_LPTAG in l for l in _tl_all): bad.append(('LOWER PROBABILITY','-','tag in THRESHOLDS.md while lower_probability is off'))
_graded={x for it in _J['items'] for x in it['lines']+it.get('td',[])}
for l in _tl_all:
    if not l.startswith('- ') or _WX(l): continue
    _g=_GRD.floor_form(l)
    if _g!=l: n+=1
    if _g not in _graded: bad.append(('GRADED FLOOR',l[2:40],f'grader reads {_g!r}, not a published floor-form line'))
for it in _J['items']:
    if 'display' not in it: continue
    if len(it['display'])!=len(it['lines']): bad.append(('TRIPLET',it.get('full'),'display/lines length differ'));continue
    for _fl_,_d_ in zip(it['lines'],it['display']):
        if _fl_==_d_: continue
        _d_=_lps(_d_)  # LOWER PROBABILITY flag: the display-only tag is stripped before the floor check (tags themselves checked below)
        if _fl_==_d_: continue
        n+=1;_m=_TRE.match(_d_);_mf=re.match(r'^- (.+?) (\d+) (.+)$',_fl_)
        if not _m or not _mf: bad.append(('TRIPLET',it.get('full'),f'unparsable display {_d_!r} for {_fl_!r}'));continue
        _f,_p,_c=int(_m.group(3)),int(_m.group(4)),int(_m.group(5))
        if _m.group(1)!=_mf.group(1) or _f!=int(_mf.group(2)): bad.append(('TRIPLET',it.get('full'),f'floor changed: {_fl_!r} -> {_d_!r}'))
        if not (_f<=_p<=_c): bad.append(('TRIPLET',it.get('full'),f'order floor<=prediction<=ceiling broken: {_d_!r}'))
if sorted(set(_tl))!=sorted(set(_pl_lines)): bad.append(('PUBLISHED.json','-',f'differs from THRESHOLDS.md bullets: {sorted(set(_tl)^set(_pl_lines))[:5]}'))
# USER_STATS must match the published file: medians equal, blanks blank, unpublished cells '—'
_t=None;_hdr=None
for l in open(f'{OUT}/USER_STATS.md'):
    l=l.rstrip('\n')
    if l.startswith('## '): _t=None
    m=re.match(r'^\*\*(\w+)\*\*$',l.strip())
    if m: _t=m.group(1);continue
    if l.startswith('| Player |'): _hdr=[c.strip() for c in l.strip('|').split('|')];continue
    if _t and l.startswith('| ') and not l.startswith('|---'):
        c=[x.strip() for x in l.strip().strip('|').split('|')]
        if (_t,c[0]) not in _PL: bad.append(('USER_STATS',_t,f'{c[0]} not in THRESHOLDS'));continue
        val,bl_,whole,fn=_PL[(_t,c[0])]
        for i,col in enumerate(_hdr[1:],start=1):
            exp='blank' if (whole or col in bl_) else (val.get(col) or '—');got=c[i].split(' / ')[-1]
            if got!=exp: bad.append(('USER_STATS mismatch vs THRESHOLDS',_t,f'{fn} {col}: USER_STATS {c[i]!r} vs THRESHOLDS {exp!r}'))
# MESSAGE.md and SLATE_SUMMARY numbers must be published numbers
_pubnums={(fn,m.group(2)):m.group(1) for (t_,nm),(val,bl_,whole,fn) in _PL.items() for it in _J['items'] if it['team']==t_ and it['name']==nm for x in it['lines'] for m in [re.match(rf'^- {re.escape(fn)} ([\d.]+) (.+)$',x)] if m}
for l in open(f'{OUT}/MESSAGE.md'):
    m=re.match(r'^- (.+?) ((?:\d+ (?:pass|rush|rec) yds(?:, )?)+)',l)
    if m:
        for num,st in re.findall(r'(\d+) ((?:pass|rush|rec) yds)',m.group(2)):
            if _pubnums.get((m.group(1),st))!=num: bad.append(('MESSAGE.md',m.group(1),f'{num} {st} not the published value ({_pubnums.get((m.group(1),st))})'))
_dsp={x for it in _J['items'] for x in it.get('display',[])}
for l in open(f'{OUT}/MESSAGE.md'):
    m=re.match(r'^- (.+?): ((?:pass|rush|rec) yds floor .+?)(?: \(.*\))?$',l.rstrip('\n'))
    if m:
        for seg in m.group(2).split('; '):
            if f"- {m.group(1)}: {seg}" not in _dsp: bad.append(('MESSAGE.md',m.group(1),f'{seg} not a published triplet line'))
for l in open(f'{OUT}/SLATE_SUMMARY.md'):
    if l.startswith('- Key published medians: '):
        for x in l.split(': ',1)[1].strip().split('; '):
            m=re.match(r'^(.+) (\d+) ((?:pass|rush|rec) yds)$',x)
            if m and _pubnums.get((m.group(1),m.group(3)))!=m.group(2): bad.append(('SLATE_SUMMARY',m.group(1),x))
for l in open(f'{OUT}/THRESHOLDS.md'):
    m=re.match(r'^## ',l)
    if m: gm=_H2G.get(l.rstrip('\n'),());t=None
    m=re.match(r'\*\*(.+)\*\*$',l.strip())
    if m and m.group(1) in N2T: t=N2T[m.group(1)]
    if not l.startswith('- '): continue
    b=l[2:].strip()
    if t is None:
        m=re.match(r'(First TD scorer|Most rushing yards|Most receiving yards): (.+) \(\d+%\)$',b)
        if m:
            n+=1
            if not any(m.group(2) in pn[x] for x in gm): bad.append(('THRESHOLDS',gm,m.group(2)))
        continue
    if b.startswith(TNM[t]): continue
    n+=1
    if not any(b.startswith(x+' ') or b.startswith(x+':') for x in pn[t]): bad.append(('THRESHOLDS',t,b[:60]))
# FIX Oct 19 (rulebook §1.5): a player whose gate flag is a pending QUESTIONABLE must carry no number and no pick anywhere user-facing
# PROCESS Oct 20: also players PENDING under the DNP-all-week rule (flag 'PENDING DNP-ALL-WEEK'); their only allowed line is the pending blank
QP={n:t for t,v in G['teams'].items() for g,(n,f) in v['flags'].items() if any(str(x).startswith('QUESTIONABLE') or str(x).startswith('PENDING') for x in f)}
_okq=lambda l:('Questionable' in l) or ('pending official inactives' in l)
for _f in ('THRESHOLDS.md','MESSAGE.md','SLATE_SUMMARY.md'):
    if not os.path.exists(f'{OUT}/{_f}'): continue
    for l in open(f'{OUT}/{_f}'):
        for q,qt in QP.items():
            if q in l and not _okq(l): bad.append((_f,qt,'Q/pending player has a number or pick: '+l.strip()[:90]))
_us=f'{OUT}/USER_STATS.md'
if os.path.exists(_us):
    for l in open(_us):
        for q,qt in QP.items():
            if q in l and (l.startswith('| '+q+' |') and re.search(r'\| [\d.]+ / [\d.]+',l) or re.search(r'(Most|First)[^|]*'+re.escape(q),l)): bad.append(('USER_STATS',qt,'Q/pending: '+l.strip()[:90]))
# PROCESS Oct 20: DNP-all-week rule re-derived independently from inactives/practice_log.csv (practice_rule.py), for every team in this output
from practice_rule import pending as _pend,load_released as _lrel
_REL=_lrel();_PEND=_pend();_teams={t for a_,h_ in _H2G.values() for t in (a_,h_)}
# Oct 23 fix: same designation test as gate.py line ~113 - an ESPN game designation (Q/Out/Doubtful/IR) counts when NFL.com's status column lags
_nsv=lambda s_:re.sub(r'\s+(?:Jr|Sr|II|III|IV|V)\.?$','',str(s_)).strip()  # Dec 11 2026: ESPN 'Kyle Pitts Sr.' vs NFL.com 'Kyle Pitts'
_ED={(r.team,_nsv(r.name)) for r in pd.read_csv('espn_inj_all.csv').itertuples() if r.status in ('Questionable','Out','Doubtful','Injured Reserve')}
for (_t,_nm),_why in _PEND.items():
    if _t not in _teams or (_t,_nsv(_nm)) in _ED: continue
    n+=1;_v=G['teams'][_t];_pas=set(_v['passed'].values())|set(_v['arrivals_passed'].values())
    _pas={_nsv(x) for x in _pas};_fl=[x for g,(nn,f) in _v['flags'].items() if _nsv(nn)==_nsv(_nm) for x in f]
    if _t not in _REL:
        if _nsv(_nm) in _pas and not any(str(x).startswith('PENDING') for x in _fl): bad.append(('PRACTICE RULE',_t,f'{_nm} DNP all week, no designation, inactives not released, but not flagged PENDING by the gate'))
        for l in open(f'{OUT}/THRESHOLDS.md'):
            if re.match(rf'^- {re.escape(_nm)}:? (?:[\d.]+ |.* floor \d)',l) or (_nm in l and re.search(r'\(\d+%\)',l) and 'pending' not in l): bad.append(('PRACTICE RULE',_t,f'{_nm} pending but published: {l.strip()[:80]}'))
    else:
        if any(str(x).startswith('PENDING') for x in _fl): bad.append(('PRACTICE RULE',_t,f'{_nm} still PENDING although {_t} inactives are released'))
n+=len(QP)
for fn in glob.glob(f'{OUT}/*.md'):
    if 'Roster & injury gate' in open(fn).read() or 'REMOVED' in open(fn).read(): bad.append((fn,'-','gate log text in user-facing file'))
# ---- MNF RESCRIPT Oct 19: consistency checks for every published (non-final) game
_RC=json.load(open('RECON.json'))
for _g in _kog(_pk.load(open('VP.pkl','rb')).keys()):
    for _t,_x in _RC[f"{_g['a']}@{_g['h']}"].items():
        n+=1
        if abs(_x['listed_rec_yds']+_x['unlisted_rec_yds']-_x['pass_yds'])>1.0: bad.append(('RECON',_t,f"team receiving yds {_x['listed_rec_yds']+_x['unlisted_rec_yds']:.1f} != pass yds {_x['pass_yds']:.1f}"))
        if _x['tgt_share_sum']>1.0001: bad.append(('RECON',_t,f"active target shares sum {_x['tgt_share_sum']:.3f} > 100% (double counting)"))
_pv={}
for l in open(f'{OUT}/THRESHOLDS.md'):
    m=re.match(r'^- (.+?) (\d+(?:\.\d+)?) (receptions?|rec yds|longest reception|rush att|rush yds|longest rush)$',l.strip())
    if m: _pv[(m.group(1),'receptions' if m.group(3)=='reception' else m.group(3))]=float(m.group(2))
    m=re.match(r'^- (.+?): (receptions|rec yds|rush att|rush yds) floor (\d+) ',l.strip())  # TRIPLET: floor = published number
    if m: _pv[(m.group(1),m.group(2))]=float(m.group(3))
for (_n,_s),_v in list(_pv.items()):
    for _ls,_y,_c in (('longest reception','rec yds','receptions'),('longest rush','rush yds','rush att')):
        if _s==_ls and (_n,_y) in _pv and (_n,_c) in _pv and _pv[(_n,_c)]>0:
            n+=1
            if _v+1e-9<_pv[(_n,_y)]/_pv[(_n,_c)]: bad.append(('THRESHOLDS',_n,f"{_ls} {_v:.0f} < yards per {'catch' if _c=='receptions' else 'carry'} {_pv[(_n,_y)]/_pv[(_n,_c)]:.1f}"))
# DROP Oct 23 (James): with publish_longest_ppr off, no longest/fantasy line or column may appear in any published file
from pub_lib import LONG_PPR as _LPv
if not _LPv:
    for _f in ('THRESHOLDS.md','USER_STATS.md','SLATE_SUMMARY.md','INDEX.md','MESSAGE.md','PUBLISHED.json'):
        if not os.path.exists(f'{OUT}/{_f}'): continue
        n+=1
        for _l in open(f'{OUT}/{_f}'):
            if re.search(r'longest (reception|rush|completion)|fantasy points|PPR|Long rush|Long rec',_l): bad.append(('DROPPED LINE',_f,_l.strip()[:90]));break
# PROCESS Oct 20: window rebuild (run.sh --window): VERIFY_TEAMS = teams of the re-projected games. Findings on games outside the window are
# reported as STALE warnings (their published files are deliberately left untouched; rebuild their own window if a warning matters).
_VT=set(filter(None,os.environ.get('VERIFY_TEAMS','').split(',')))
if _VT:
    _n2t={fn:t_ for (t_,nm),(val,bl_,whole,fn) in _PL.items()}
    def _teamof(b):
        x=b[1]
        if isinstance(x,tuple): return set(x)
        if x in TNM: return {x}
        if x in _n2t: return {_n2t[x]}
        return None
    warn=[b for b in bad if _teamof(b) is not None and not (_teamof(b)&_VT)];bad=[b for b in bad if b not in warn]
    for w in warn: print('  STALE WARNING (outside window, file left untouched):',w)
if bad:
    print('GATE VERIFY FAIL - unverified players in output:');[print(' ',b) for b in bad];sys.exit(1)
print(f'GATE VERIFY OK: {n} player rows checked, all gate-passed')
