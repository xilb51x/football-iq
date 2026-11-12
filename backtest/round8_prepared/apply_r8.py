"""ROUND 8 patcher (prepared Oct 26 2026; apply only AFTER MNF DAL@PHI is final). Usage: python3 apply_r8.py <football_dir>
(a) team total yards conservative k 0.70 -> 0.65 (target label 0.96): backtest every set >= .948 (all .967) vs .933 at 0.70.
(b) winner_elo_blend w 0.15: published winner + winning margin = 0.85 x model + 0.15 x walk-forward Elo margin (89 games: 56 -> 60 winners, no set loses a win).
Exact-string asserts: aborts (no partial write) if any live file has drifted from what was tested."""
import sys,os,json,shutil
D=sys.argv[1] if len(sys.argv)>1 else '/workspace/football';HERE=os.path.dirname(os.path.abspath(__file__))
P={}
def patch(fn,old,new,count=1):
    s=P.get(fn) or open(os.path.join(D,fn)).read()
    if new in s and old not in s: print(f'  {fn}: already applied');P[fn]=s;return
    assert s.count(old)==count,f'{fn}: expected {count} x {old[:70]!r}, found {s.count(old)}'
    P[fn]=s.replace(old,new)
OLD_T="    fav=r['fav'];dog=h if fav==a else a;m=abs(r['margin'])\n    def lead("
NEW_T="    fav,m,_pm,_em=_EP.pub(r);dog=h if fav==a else a  # ROUND 8: published winner/margin = 0.85 model + 0.15 Elo (elo_pick.py); sim/players keep r['margin']\n    def lead("
patch('thresholds.py',OLD_T,NEW_T)
patch('thresholds.py',"if _CK or _CPT: H[:]=","import elo_pick as _EP  # ROUND 8 (Oct 26 2026)\nif _CK or _CPT: H[:]=")
patch('thresholds.py','Winner, margin, total, leaders, first-TD and yes/no picks are unchanged model picks.")',
      'Winner, margin, total, leaders, first-TD and yes/no picks are unchanged model picks."+(f" ROUND 8 (Oct 26 2026): the projected winner and winning margin blend {1-_EP.W:.0%} model margin with {_EP.W:.0%} walk-forward team-rating (Elo) margin, which raised winner accuracy 56/89 -> 60/89 in backtest; the projected score, player stats and game script still use the model margin, so the winner can occasionally differ from the projected-score leader." if _EP.ON else ""))')
patch('user_stats.py',"    r=R[(a,h)];sc=r['sc'];fav=r['fav'];dog=h if fav==a else a;m=abs(r['margin'])",
      "    r=R[(a,h)];sc=r['sc'];fav,m,_pm,_em=_EP.pub(r);dog=h if fav==a else a  # ROUND 8 pick-only Elo blend")
patch('user_stats.py',"ORDK={(g['a'],g['h']):g for g in ko_games(VP.keys())}","import elo_pick as _EP  # ROUND 8\nORDK={(g['a'],g['h']):g for g in ko_games(VP.keys())}")
patch('slate.py',"| margin {r['fav']} by {abs(r['margin']):.1f} |","| margin {_EP.pub(r)[0]} by {_EP.pub(r)[1]:.1f} |")
patch('slate.py',"for o in J['order']:","import elo_pick as _EP  # ROUND 8\nfor o in J['order']:")
# flags
F=json.load(open(os.path.join(D,'model_flags.json')));pc=F['publish_conservative']
if pc['k']['team total yards']!=0.65:
    assert pc['k']['team total yards']==0.7 and pc['tau']['team total yards']==0.92,'model_flags team total yards drifted'
    pc['k']['team total yards']=0.65;pc['tau']['team total yards']=0.96
    pc['_note']+=" ROUND 8 Oct 26 2026 (backtest/IMPROVE_ROUND8_20261026.md): team total yards k 0.70 -> 0.65 (backtest hit .933 -> .967, every set >= .948; mean published 219 -> 203 vs mean actual 333). Stricter alternative 0.62 (.972)."
F['winner_elo_blend']={'w':0.15,'_note':"ROUND 8 Oct 26 2026 (backtest/IMPROVE_ROUND8_20261026.md, elo_pick.py): published WINNER and WINNING MARGIN = (1-w) x model home margin + w x walk-forward Elo home margin (round-5 hist.py ratings, pre-kickoff, scored games only; no market lines). Player stats, projected score, total, script and volume keep the model margin. Backtest 89 games: winners 56 -> 60, no test set loses a win, margin MAE 9.39 -> 9.22. Set w to 0 to turn off."}
for fn,s in P.items(): open(os.path.join(D,fn),'w').write(s);print('  patched',fn)
open(os.path.join(D,'model_flags.json'),'w').write(json.dumps(F,indent=1)+'\n');print('  patched model_flags.json')
shutil.copy(os.path.join(HERE,'elo_pick.py'),os.path.join(D,'elo_pick.py'));print('  copied elo_pick.py')
