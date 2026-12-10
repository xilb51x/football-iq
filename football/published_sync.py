"""Single source of truth = THRESHOLDS.md (structured copy PUBLISHED.json, written by thresholds.py).
After thresholds.py: (1) rewrites USER_STATS.md so every median equals the published number and every THRESHOLDS blank is blank here too
(reasons listed under each team); (2) writes INDEX.md (game files in kickoff order); (3) writes MESSAGE.md, the only text routine chat
messages should be built from. verify.py re-checks all of this and fails the run on any mismatch."""
import json,re,os
OUT=os.environ.get('OUT','week7')
from pub_lib import STAT,ALL,parse_player,load
from triplet_lib import strip as _lps,LP_ON as _LPON,lp_legend as _lpleg  # LOWER PROBABILITY flag Oct 26 2026: display-only ' ▽' tag, stripped before any parse
J,PL,TEAM,GAME=load(OUT)
# IMPROVE ROUND 3 Oct 25 (conservative publishing, model_flags publish_conservative): the published number can sit below the 20th-pct floor;
# show floor = min(floor, published) so 'floor / published' never reads backwards. Model medians: PUBLISHED_MEDIANS.md.
_CONS=bool((json.load(open('model_flags.json')).get('publish_conservative') or {}) if os.path.exists('model_flags.json') else {})
def _fl(f,new):
    if not _CONS: return f
    try: return f if float(f)<=float(new) else new
    except ValueError: return f
def tval(t,kind):
    for l in TEAM.get(t,[]):
        m=re.match(rf"- .+? ([\d.]+) team {kind}s?$",_lps(l))
        if m: return m.group(1)
    return 'blank'
def gval(k,lab):
    for l in GAME.get(k,[]):
        l=_lps(l)
        if l.startswith(f'- {lab}: '): return l[len(lab)+4:]
    return None
# ---- USER_STATS.md
src=open(f'{OUT}/USER_STATS.md').read().split('\n');out=[];t=None;gk=None;hdr=None;blank_notes=[]
_s2=[]  # PROCESS Oct 20: idempotent - drop 'Blanks (TEAM):' notes written by an earlier sync (they are regenerated below); needed for window merges
for _l in src:
    if _l.startswith('Blanks (') and re.match(r'^Blanks \(\w+\): ',_l):
        if _s2 and _s2[-1]=='': _s2.pop()
        continue
    _s2.append(_l)
src=_s2
ORD={o['header']:(o['a'],o['h']) for o in J['order']}
def flush():
    global blank_notes
    if blank_notes: out.append('');out.append(f'Blanks ({t}): '+'; '.join(blank_notes));blank_notes=[]
for l in src:
    if l.startswith('## '):
        flush();gk=ORD.get(l);t=None
        if gk is None: raise SystemExit(f'SYNC FAIL: USER_STATS header not in published order: {l}')
        out.append(l);continue
    m=re.match(r'^\*\*(\w+)\*\*$',l.strip())
    if m: flush();t=m.group(1);out.append(l);continue
    if gk and l.startswith('**Game:**'):
        a,h=gk;out.append(f"**Game:** total points {gval(gk,'Total points')} | winning margin: {gval(gk,'Winning margin')} | first team to score a TD: {gval(gk,'First team to score a TD')}");continue
    if gk and l.startswith('**Most rushing yards'):
        out.append(f"**Most rushing yards:** {gval(gk,'Most rushing yards')} | **Most receiving yards:** {gval(gk,'Most receiving yards')}\n");continue
    if l.startswith('| Player |'): hdr=[c.strip() for c in l.strip('|').split('|')];out.append(l);continue
    if l.startswith('| Team |'): thdr=[c.strip() for c in l.strip('|').split('|')];out.append(l);continue
    if gk and t is None and re.match(r'^\| [A-Z]{2,3} \|',l):
        c=[x.strip() for x in l.strip().strip('|').split('|')];tm=c[0]
        def med(cell,new): return (_fl(cell.split(' / ')[0],new)+' / '+new) if (' / ' in cell and new!='blank') else new
        c[1]=tval(tm,'point');c[2]=med(c[2].split(' (')[0],tval(tm,'FG'));c[3]=med(c[3].split(' (')[0],tval(tm,'sack'));c[6]=med(c[6],tval(tm,'total yard'));c[4]=str(int(5*round(float(c[4])/5)));c[5]=str(int(5*round(float(c[5])/5)))
        out.append('| '+' | '.join(c)+' |');continue
    if t and l.startswith('| ') and not l.startswith('|---'):
        c=[x.strip() for x in l.strip().strip('|').split('|')];nm=c[0]
        if (t,nm) not in PL: raise SystemExit(f'SYNC FAIL: USER_STATS player {t} {nm} has no THRESHOLDS entry')
        val,bl,whole,fn=PL[(t,nm)]
        for i,col in enumerate(hdr[1:],start=1):
            if whole: c[i]='blank'
            elif col in bl: c[i]='blank'
            elif col in val: c[i]=(_fl(c[i].split(' / ')[0],val[col])+' / '+val[col]) if ' / ' in c[i] else val[col]
            else: c[i]='—'
        if whole: blank_notes.append(f'{fn}: {whole}')
        else:
            for rsn in dict.fromkeys(bl.values()): blank_notes.append(f"{fn} ({', '.join(k for k,v in bl.items() if v==rsn).lower()}): {rsn}")
        out.append('| '+' | '.join(c)+' |');continue
    out.append(l)
flush()
if _CONS and out and not any(x.startswith(('CONSERVATIVE PUBLISHING','LEGACY CONSERVATIVE NUMBERS')) for x in out[:6]): out.insert(1,'LEGACY CONSERVATIVE NUMBERS (Oct 25 2026 publish_conservative; Fix F Dec 5 2026 relabel): the second number in each cell is the THRESHOLDS.md conservative number, NOT the dashboard prediction. The dashboard floor / prediction / ceiling are the model range (10th percentile / model median x football factors / 90th percentile, Nov 30 2026 rule): see PUBLISHED.json and PUBLISHED_MEDIANS.md. This file does not feed the TD model (US.pkl is built from the volume-model medians before this rewrite).')
open(f'{OUT}/USER_STATS.md','w').write(re.sub(r'(\*\*Most rushing yards:\*\*[^\n]*\n)\n+',r'\1\n\n','\n'.join(out)))  # PROCESS Oct 20: idempotent (one blank line after the leaders row)
# ---- INDEX.md
from pub_lib import week_label as _wl
I=[f'# {_wl()[0]} game files — kickoff order (ET), away team first; finished games dropped','']
for o in J['order']: I+= [o['header'],f"- Game file: {o['a']}_at_{o['h']}.md | volume detail: VOLUME_ALL.md ({o['a']} / {o['h']} sections)",'']
open(f'{OUT}/INDEX.md','w').write('\n'.join(I))
# ---- MESSAGE.md: compact routine-message source, copied verbatim from published lines (no recomputation)
M=['# Message source — copied verbatim from THRESHOLDS.md (build any chat/routine message from this file or THRESHOLDS.md only; blanks stay blanks)','']
# TRIPLET Oct 26 2026: when PUBLISHED.json items carry 'display' (publish_triplet on), message lines copy the floor / prediction / ceiling text verbatim
_DP={(it['team'],it['name']):dict(zip(it['lines'],it['display'])) for it in J['items'] if 'display' in it and not (it['team'] is None and it['name'] is None)}
_DG={(it['a'],it['h']):dict(zip(it['lines'],it['display'])) for it in J['items'] if 'display' in it and it['team'] is None and it['name'] is None}  # game items: winner tag (LOWER PROBABILITY flag)
if _LPON and any(_lps(y)!=y for d_ in list(_DP.values())+list(_DG.values()) for y in d_.values()): M.insert(1,_lpleg())  # one legend line when any tag is shown
if _DP: M.insert(1,'Stat lines: floor / prediction / ceiling (floor = graded conservative number, hit = actual >= floor; prediction = model median; ceiling = high end, actual at or under it ~85% of the time).')
for o in J['order']:
    k=(o['a'],o['h']);M.append(o['header'])
    if o.get('weather'):
        _w=o['weather'];M.append(_w if str(_w).startswith('- ') else f'- {_w}')
    M+= [_DG.get(k,{}).get(l,l) for l in GAME[k] if any(l.startswith(f'- {x}:') for x in ('Weather','Winning margin','Total points','First TD scorer','Most rushing yards','Most receiving yards'))]
    for t in k:
        M+= [_DP.get((t,None),{}).get(l,l) for l in TEAM.get(t,[]) if 'team points' in l]
        for (tt,nm),(val,bl,whole,fn) in PL.items():
            if tt!=t: continue
            if whole: M.append(f'- {fn}: blank, {whole}');continue
            key=[f"{val[c]} {n}" for c,n in (('Pass yds','pass yds'),('Rush yds','rush yds'),('Rec yds','rec yds')) if c in val]
            _dk=[_DP.get((tt,nm),{}).get(f"- {fn} {x}",'') for x in key];_dk=[x.split(': ',1)[1] for x in _dk if x.startswith(f'- {fn}: ')]
            if key and len(_dk)==len(key): M.append(f"- {fn}: "+'; '.join(_dk)+(' ('+'; '.join(sorted({f'{k_.lower()} blank: {v}' for k_,v in bl.items() if k_ in ('Pass yds','Rush yds','Rec yds')}))+')' if any(k_ in ('Pass yds','Rush yds','Rec yds') for k_ in bl) else ''))
            elif key: M.append(f"- {fn} "+', '.join(key)+(' ('+'; '.join(sorted({f'{k_.lower()} blank: {v}' for k_,v in bl.items() if k_ in ('Pass yds','Rush yds','Rec yds')}))+')' if any(k_ in ('Pass yds','Rush yds','Rec yds') for k_ in bl) else ''))
            elif any(k_ in ('Rush yds','Rec yds') for k_ in bl): M.append(f"- {fn}: "+'; '.join(sorted({f'{k_.lower()} blank, {v}' for k_,v in bl.items() if k_ in ('Rush yds','Rec yds')})))
    M.append('')
open(f'{OUT}/MESSAGE.md','w').write('\n'.join(M))
print('SYNC OK: USER_STATS/INDEX/MESSAGE built from PUBLISHED.json')
