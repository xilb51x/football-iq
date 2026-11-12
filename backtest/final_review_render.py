import pickle,collections,sys,csv
sys.path.insert(0,'/workspace/football/backtest')
import final_review_w6 as fw, full_review_w6 as fr
from full_review_render import GROUP,CATORD,tally,reason,tolnote
B=fr.B;R=pickle.load(open(f'{B}/w6final/res.pkl','rb'))
for c in ('2nd-half leader','2nd-quarter leader','3rd-quarter leader','4th-quarter leader'): GROUP[c]='game'
CATORD=CATORD[:4]+['2nd-half leader','2nd-quarter leader','3rd-quarter leader','4th-quarter leader']+CATORD[4:]
CATORD.insert(CATORD.index('longest rush'),'longest completion')
def finalver(a,h): return 'frozen' if (a,h)==('HOU','JAX') else ('mnf_final' if (a,h)==('WAS','SF') else 'post')
VN={'frozen':'frozen Saturday snapshot (Sat Oct 17, 11:42 PM ET)','post':'post-inactives (Sun Oct 18, 11:49 AM ET build)','mnf_final':'final MNF published version (Mon Oct 19, 7:14 PM ET build, locked 7:51 PM ET)'}
def sub(S,f):
    h=sum(v[0] for c,v in S.items() if f(c));n=sum(v[1] for c,v in S.items() if f(c));return f"{h}/{n} ({h/n:.0%})" if n else '—'
def cell(S,c):
    v=S.get(c);return f"{v[0]}/{v[1]} ({v[0]/v[1]:.0%})" if v and v[1] else '—'
out=['# Week 6 final review — every published line, game by game (all 13 Sunday/Monday games)',
"Built Tue Oct 20 2026, ET. Label note: the model and data call this **NFL Week 6** (Sun Oct 18 / Mon Oct 19, 2026); the output folder is named `week7/` and holds the Monday night files. Seattle Seahawks at Denver Broncos (Thursday) is excluded because it was already in the old holdout.",
"Actuals: ESPN box scores (site.api.espn.com summary, cached in backtest/w6track/espn/; MNF event 401873008 pulled Tue Oct 20). Cross-check: nflverse play-by-play has all 14 Week 6 games final; backtest/score_week6.py on that data is in backtest/w6final/WEEK6_SCORE.md. Scored before any model change (clean holdout).",
"**Version shown per game:** the last version published before kickoff — Houston Texans at Jacksonville Jaguars: frozen snapshot (it kicked off before the post-inactives build); 11 Sunday games: post-inactives; Washington Commanders at San Francisco 49ers: final MNF version. Totals for all three versions are at the end.",
"**Hit rules:** LOG.md tolerances — winner straight up; margin ±7, total ±7, team points ±4, team sacks ±1, team total yards ±40, pass yds ±30, rush/rec yds ±15, pass att ±4, completions ±3, rush att ±3, receptions ±1. Lines without a LOG.md tolerance are tagged [provisional tolerance]: team FGs ±1, pass TDs ±1, INTs ±1, rush+rec yds ±15, longest reception/rush/completion ±10, fantasy points ±5. Pick lines (leaders, yes/no, first/most, anytime TD) hit if the pick was right. Blanks show the actual and the model's unpublished would-be number; they are not counted in hit totals. 'Did not play' = no stat in the ESPN box.",'']
rows_final=[];csvrows=[]
for a,h,eid,ko in fw.GAMES:
    ver=finalver(a,h);rows=R[(ver,a,h)];bx=R[('box',a,h)];sc=bx['sc'];rows_final.append(rows)
    out.append(f"## {ko} | {fr.T2FULL[a]} at {fr.T2FULL[h]}")
    out.append(f"Final: {fr.T2FULL[a]} {sc[a]}, {fr.T2FULL[h]} {sc[h]}{' (OT)' if len(bx['ls'][a])>4 else ''}. By quarter: {'-'.join(map(str,bx['ls'][a]))} / {'-'.join(map(str,bx['ls'][h]))}. Version: {VN[ver]}.\n")
    out.append('**Game**');cur=None
    for r in rows:
        if r['team']!=cur and r['team'] is not None: cur=r['team'];out.append(f"\n**{fr.T2FULL[cur]}**")
        t_=fr.fmt(r)
        if r['cat']=='winner': t_=t_.replace('Winning margin:','Winner (straight up):',1)
        out.append('- '+t_)
        csvrows.append(dict(game=f'{a}@{h}',version=ver,team=r['team'] or '',line=r['line'],cat=r['cat'],kind=r['kind'],actual=r['actual'],hit='' if r.get('hit') is None else r['hit'],verdict=r.get('verdict','')))
    S,bl,dnp=tally([rows]);hl=sub(S,lambda c:c not in fr.PROV);hp=sub(S,lambda c:c in fr.PROV)
    out.append(f"\n**{fr.T2FULL[a]} at {fr.T2FULL[h]}: {sub(S,lambda c:True)} hits** — LOG-tolerance and pick lines {hl}, provisional-tolerance lines {hp}. Blanks: {sum(bl.values())} ({bl.get('justified',0)} justified, {bl.get('missed opportunity',0)} missed opportunity, {bl.get('no model number',0)} no model number). Did-not-play lines: {dnp}.\n")
# totals by version
V={'final':rows_final,'frozen':[R[('frozen',a,h)] for a,h,_,_ in fw.GAMES],
   'post':[R[('post',a,h)] for a,h,_,_ in fw.GAMES if ('post',a,h) in R],'mnf_frozen':[R[('frozen','WAS','SF')]],'mnf_post':[R[('post','WAS','SF')]],'mnf_final':[R[('mnf_final','WAS','SF')]]}
T={k:tally(v) for k,v in V.items()}
out+=['## Totals by version','','Columns: **as published** (last pre-kickoff version per game, 13 games) · **frozen Saturday** (13 games) · **post-inactives** (12 games: 11 Sunday + the Sunday-built MNF block; Houston Texans at Jacksonville Jaguars was not in it) · MNF only: frozen / Sunday-built / final.','',
     '| group | stat | as published | frozen Sat | post-inactives | MNF frozen | MNF Sunday | MNF final | tolerance |','|---|---|---|---|---|---|---|---|---|']
for c in CATORD:
    if any(c in T[k][0] for k in T): out.append(f"| {GROUP.get(c,'player')} | {c} | "+' | '.join(cell(T[k][0],c) for k in ('final','frozen','post','mnf_frozen','mnf_post','mnf_final'))+f" | {tolnote(c)} |")
for lab,f in (('Game-level props',lambda c:GROUP.get(c)=='game'),('Team lines',lambda c:GROUP.get(c)=='team'),('Player lines',lambda c:c not in GROUP),('LOG-tolerance numeric lines',lambda c:c in fr.LOGTOL),('Provisional-tolerance lines',lambda c:c in fr.PROV),('Pick lines',lambda c:c not in fr.LOGTOL and c not in fr.PROV),('**All scored lines**',lambda c:True)):
    out.append(f"| | {lab} | "+' | '.join(sub(T[k][0],f) for k in ('final','frozen','post','mnf_frozen','mnf_post','mnf_final'))+' | |')
out.append('');
for k in ('final','frozen','post'):
    S,bl,dnp=T[k];out.append(f"- {k}: blanks {sum(bl.values())} ({bl.get('justified',0)} justified, {bl.get('missed opportunity',0)} missed opportunity, {bl.get('no model number',0)} no model number); did-not-play lines {dnp}.")
open(f'{B}/WEEK6_FINAL_REVIEW.md','w').write('\n'.join(out)+'\n')
w=csv.DictWriter(open(f'{B}/w6final/lines.csv','w'),fieldnames=list(csvrows[0]));w.writeheader();w.writerows(csvrows)
pickle.dump({k:(dict(v[0]),dict(v[1]),v[2]) for k,v in T.items()},open(f'{B}/w6final/tally.pkl','wb'))
print('\n'.join(out[out.index('## Totals by version'):]))
