import pickle,json,collections,re,sys
sys.path.insert(0,'/workspace/football/backtest')
from full_review_w6 import GAMES,TN,T2FULL,LOGTOL,PROV,fmt,norm
B='/workspace/football/backtest'
RES,RESF=pickle.load(open(f'{B}/w6review/res.pkl','rb'))
GROUP={'winner':'game','margin':'game','1st-half leader':'game','1st-quarter leader':'game','total':'game','HT/FT leader':'game','both teams score':'game','both score every quarter':'game','overtime':'game','def/ST TD':'game','first TD team':'game','first TD scorer':'game','most rushing yds':'game','most receiving yds':'game',
       'team points':'team','team FGs':'team','team sacks':'team','team total yards':'team'}
CATORD=list(GROUP)+['pass att','completions','pass yds','pass TD','INT','rush att','rush yds','receptions','rec yds','rush+rec yds','longest rush','longest reception','fantasy points','anytime TD']
def tolnote(c): return 'LOG.md' if c in LOGTOL or c=='winner' else ('provisional' if c in PROV else 'pick right/wrong')
def tally(rowsets):
    S=collections.defaultdict(lambda:[0,0]);bl=collections.Counter();dnp=0
    for rows in rowsets:
        for r in rows:
            if r['kind']=='pub' and r['hit'] is not None: S[r['cat']][0]+=r['hit'];S[r['cat']][1]+=1
            elif r['kind']=='blank': bl[r['verdict'].split(' (')[0]]+=1
            elif r['kind']=='dnp': dnp+=1
    return S,bl,dnp
def reason(r,rows,bx):
    c=r['cat'];who=r.get('who');t=r['team']
    pv=lambda st:next((x['pred'] for x in rows if x.get('who')==who and x['cat']==st and x['kind']=='pub'),None)
    q=bx['P'].get((t,norm(who))) if who else None
    sc=bx['sc'];opp=[x for x in sc if x!=t][0] if t else None
    if c in ('pass att','completions','pass yds') and q:
        pa=pv('pass att');aa=q.get('pass att',0)
        if pa and aa-pa>4: return f"threw far more than projected ({aa} att vs {pa:.0f}){', trailing script' if sc[t]<sc[opp] else ''}"
        if pa and pa-aa>4: return f"threw far less than projected ({aa} att vs {pa:.0f})"
        return f"efficiency: {q.get('pass yds',0)/max(1,aa):.1f} yds/att"
    if c in ('rush yds','rush att') and q:
        pa=pv('rush att');aa=q.get('rush att',0)
        if pa and abs(aa-pa)>3: return f"volume: {aa} carries vs {pa:.0f} projected".replace(' 1 carries',' 1 carry')
        return f"efficiency: {q.get('rush yds',0)/max(1,aa):.1f} yds/carry on {aa} carries"
    if c in ('rec yds','receptions') and q:
        pr=pv('receptions');ar=q.get('receptions',0)
        if pr and abs(ar-pr)>1: return f"catches: {ar} vs {pr:.0f} projected"
        return f"yards per catch {q.get('rec yds',0)/max(1,ar):.1f}"
    if c=='team points': return f"{T2FULL[t]} scored {sc[t]}, offense gained {bx['T'][t]['yds']} yds"
    if c=='total': return f"final {sc[bx['a']]}-{sc[bx['h']]}"
    if c=='margin': return 'game script went the other way' if (r['pred']>0)!=(r['act']>0) else 'right side, wrong size'
    if c=='team total yards': return f"{bx['T'][t]['yds']} yds actual"
    if c=='team sacks': return f"{bx['T'][t]['sacks']} sacks actual"
    return ''
out=['# Week 6 full review — every published projection, line by line',
"Built Mon Oct 19 2026, 3:55 AM ET. Scored against ESPN box scores (site.api.espn.com summary endpoint; the same cached files as backtest/week6_tracking.md, Dallas Cowboys at Green Bay Packers pulled 3:53 AM ET). No model changes (the Tuesday review owns that).",
"**Version scored:** the post-inactives file (week7/THRESHOLDS.md: 11:49 AM ET build, reformatted at 1:05 PM with no number changes) for 11 games. Houston Texans at Jacksonville Jaguars uses the frozen snapshot (backtest/week6_published/THRESHOLDS.md), because it kicked off at 9:30 AM and was dropped from the post-inactives file. Washington Commanders at San Francisco 49ers (MNF) has not been played yet.",
"**Hit rules:**",
"- Numeric lines use the fixed tolerances in LOG.md: margin ±7, total ±7, team points ±4, team sacks ±1, team total yards ±40, pass yds ±30, rush/rec yds ±15, pass att ±4, completions ±3, rush att ±3, receptions ±1. Winner = straight-up pick.",
"- Lines with no LOG.md tolerance are tagged **[provisional tolerance]** and use: team FGs ±1, pass TDs ±1, INTs ±1 (same rule as LOG's Poisson-count team sacks), rush+rec yds ±15, longest reception/rush ±10, fantasy points ±5. They are reported separately from the LOG-tolerance totals.",
"- Pick lines are hit if the pick was right: winner, 1H/1Q leader (\"even\" = a pick of a tie), HT/FT (both halves must be right), both teams score, both score every quarter, OT, def/ST TD, first TD team, first TD scorer, most rushing/receiving yards (ties count) and anytime TD.",
"**Blanks:** each blank lists the actual, plus the model's would-be (unpublished) number from the same build, rounded the way it would have been published. Verdicts:",
"- **Missed opportunity:** at least half the would-be numbers would have hit.",
"- **Justified:** the result was volatile and the would-be number would have missed.",
"- **Blank by necessity:** no model number existed (for example, no games with the team).",
"Blanks are not counted in the hit totals.",
"**Did not play:** the player had no stat in the ESPN box score. This can also include players who were active but never touched the ball.",'']
allrows=[]
short=['# Week 6 short review (for chat)','']
for a,h,eid,ko in GAMES:
    ver,ko_,bx,rows=RES[(a,h)];allrows.append(rows);sc=bx['sc']
    out.append(f"## {ko} | {T2FULL[a]} at {T2FULL[h]}")
    out.append(f"Final: {T2FULL[a]} {sc[a]}, {T2FULL[h]} {sc[h]}{' (OT)' if len(bx['ls'][a])>4 else ''}. Version scored: {'frozen snapshot' if ver=='frozen' else 'post-inactives'}.\n")
    cur=object()
    for r in rows:
        if r['team']!=cur:
            cur=r['team'];out.append('' if cur is None else f"\n**{T2FULL[cur]}**") if cur is not None else out.append('**Game**')
        t_=fmt(r)
        if r['cat']=='winner': t_=t_.replace('Winning margin:','Winner (straight up):',1)
        out.append('- '+t_)
    S,bl,dnp=tally([rows]);h_=sum(v[0] for v in S.values());n_=sum(v[1] for v in S.values())
    hl=sum(v[0] for c,v in S.items() if c not in PROV);nl=sum(v[1] for c,v in S.items() if c not in PROV)
    hp=sum(v[0] for c,v in S.items() if c in PROV);np_=sum(v[1] for c,v in S.items() if c in PROV)
    out.append(f"\n**{T2FULL[a]} at {T2FULL[h]}: {h_}/{n_} hits ({h_/n_:.0%})** — LOG-tolerance and pick lines {hl}/{nl} ({hl/nl:.0%}), provisional-tolerance lines {hp}/{np_}. Blanks: {sum(bl.values())} ({bl.get('justified',0)} justified, {bl.get('missed opportunity',0)} missed opportunity, {bl.get('no model number',0)} by necessity). Lines on players who did not play: {dnp}.\n")
    # short
    tp={r['team']:r['pred'] for r in rows if r['cat']=='team points'}
    KEY=('margin','total','team points','team total yards','team sacks','pass yds','rush yds','rec yds')
    cand=[r for r in rows if r['kind']=='pub' and r['hit']==0 and r['cat'] in KEY and 'err' in r]
    cand.sort(key=lambda r:-abs(r['err'])/LOGTOL[r['cat']])
    seen=set();big=[]
    for r in cand:
        k=(r.get('who') or r['team'] or 'game')
        if k in seen: continue
        seen.add(k);big.append(r)
        if len(big)==3: break
    dn=sorted({r['line'].split(' ')[0]+' '+r['line'].split(' ')[1] for r in rows if r['kind']=='dnp'})
    wn=[r for r in rows if r['cat']=='winner'][0]
    short.append(f"**{T2FULL[a]} at {T2FULL[h]}** ({ko}): projected {TN[a]} {tp.get(a,0):.0f}, {TN[h]} {tp.get(h,0):.0f}; final {sc[a]}-{sc[h]} — winner {'right' if wn['hit'] else 'wrong'}. Hits {h_}/{n_} ({h_/n_:.0%}).")
    for r in big:
        lab=(r.get('who')+' ' if r.get('who') else (T2FULL[r['team']]+' ' if r['team'] else ''))+r['cat']
        pv=r['pred'];av=r['act']
        short.append(f"- Miss: {lab} {pv:g} vs {av:g} actual ({reason(r,rows,bx)})")
    if dn: short.append(f"- Listed but did not play: {', '.join(dn)} (inactives miss)")
    short.append('')
# totals
S,bl,dnp=tally(allrows)
out+=['## Totals (12 games: post-inactives for 11, frozen for Houston Texans at Jacksonville Jaguars)','','| group | stat | hits/n | rate | tolerance |','|---|---|---|---|---|']
for c in CATORD:
    if c in S: out.append(f"| {GROUP.get(c,'player')} | {c} | {S[c][0]}/{S[c][1]} | {S[c][0]/S[c][1]:.0%} | {tolnote(c)} |")
def sub(f): h=sum(v[0] for c,v in S.items() if f(c));n=sum(v[1] for c,v in S.items() if f(c));return f"{h}/{n} ({h/n:.0%})"
out+=['',f"- Game-level props: {sub(lambda c:GROUP.get(c)=='game')}",f"- Team lines: {sub(lambda c:GROUP.get(c)=='team')}",f"- Player lines: {sub(lambda c:c not in GROUP)}",
      f"- LOG-tolerance numeric lines only: {sub(lambda c:c in LOGTOL)}",f"- Provisional-tolerance lines: {sub(lambda c:c in PROV)}",f"- Pick lines (winner, leaders, yes/no, first/most, anytime TD): {sub(lambda c:c not in LOGTOL and c not in PROV)}",
      f"- **Overall: {sub(lambda c:True)}**",f"- Blanks: {sum(bl.values())} ({bl.get('justified',0)} justified, {bl.get('missed opportunity',0)} missed opportunity, {bl.get('no model number',0)} blank by necessity). Lines on players who did not play: {dnp} (Cam Skattebo, Gunnar Helm and DJ Moore were in the post-inactives file but did not play).",'']
# frozen vs post (11 shared games)
shared=[(a,h) for a,h,_,_ in GAMES if (a,h)!=('HOU','JAX')]
SP,blp,dp=tally([RES[k][3] for k in shared]);SF,blf,df=tally([RESF[k] for k in shared])
out+=['## Frozen (Sat 11:40 PM) vs post-inactives (Sun 11:49 AM), same 11 games','','| stat | frozen | post-inactives |','|---|---|---|']
for c in CATORD:
    if c in SP or c in SF:
        f_=SF.get(c,[0,0]);p_=SP.get(c,[0,0]);out.append(f"| {c} | {f_[0]}/{f_[1]}"+(f" ({f_[0]/f_[1]:.0%})" if f_[1] else '')+f" | {p_[0]}/{p_[1]}"+(f" ({p_[0]/p_[1]:.0%})" if p_[1] else '')+' |')
tf=(sum(v[0] for v in SF.values()),sum(v[1] for v in SF.values()));tp_=(sum(v[0] for v in SP.values()),sum(v[1] for v in SP.values()))
out.append(f"| **all lines** | {tf[0]}/{tf[1]} ({tf[0]/tf[1]:.0%}) | {tp_[0]}/{tp_[1]} ({tp_[0]/tp_[1]:.0%}) |")
lf={(k,r['line']) for k in shared for r in RESF[k]};lp={(k,r['line']) for k in shared for r in RES[k][3]}
out+=['',f"Lines that differ between the two files: {len(lp-lf)} only in post-inactives, {len(lf-lp)} only in frozen. Blanks: frozen {sum(blf.values())}, post-inactives {sum(blp.values())}. Did-not-play lines: frozen {df}, post-inactives {dp}."]
# change impact: lines whose text changed - hit rate of changed lines
chP=[r for k in shared for r in RES[k][3] if (k,r['line']) in lp-lf and r['kind']=='pub' and r['hit'] is not None]
chF=[r for k in shared for r in RESF[k] if (k,r['line']) in lf-lp and r['kind']=='pub' and r['hit'] is not None]
out.append(f"Changed lines only: post-inactives {sum(r['hit'] for r in chP)}/{len(chP)} hit vs frozen {sum(r['hit'] for r in chF)}/{len(chF)}.")
open(f'{B}/WEEK6_FULL_REVIEW.md','w').write('\n'.join(out)+'\n');open(f'{B}/w6review/short.md','w').write('\n'.join(short))
print('\n'.join(out[-45:]));print('\n'.join(short))
