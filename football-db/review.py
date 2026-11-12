#!/usr/bin/env python3
"""review.py - READ-ONLY season review of graded predictions (football-only; NO betting/line data).

Opens football.duckdb read-only and writes /workspace/football/backtest/REVIEW_YYYYMMDD.md:
season hit rates (by week, by stat, by model_version), trend of margin MAE vs the 10.62 baseline and total MAE vs the
10.82 baseline (per week and cumulative), and the worst misses (games and player/team lines) with grade causes and
game_script context (turnovers, pressure, PROE). Live rows only by default (is_test rows excluded).
Usage
  /usr/bin/python3 review.py                       # live review, season 2026 -> backtest/REVIEW_<today>.md
  /usr/bin/python3 review.py --season 2026 --top 25
  /usr/bin/python3 review.py --test-only           # ONLY is_test rows -> backtest/REVIEW_<today>_TEST.md (never mixed with live)
  /usr/bin/python3 review.py --out /path/x.md
Exit: 0 ok (also when nothing is graded yet - the file says so), 1 any error (logged to logs/review_YYYYMMDD.log)."""
import sys,os,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pred_lib as P
import pandas as pd
def pct(s):
    s=s.dropna().astype(bool); return '-' if not len(s) else f'{s.mean():.1%} (n={len(s)})'
def n(v): return '-' if pd.isna(v) else f'{v:g}'
def main():
    ap=P.AP(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--season',type=int,default=2026);ap.add_argument('--top',type=int,default=15)
    ap.add_argument('--test-only',action='store_true');ap.add_argument('--out');a=ap.parse_args()
    now=P.now_et()
    out=a.out or f"{P.F}/backtest/REVIEW_{now:%Y%m%d}{'_TEST' if a.test_only else ''}.md"
    try:
        con=P.connect(read_only=True)
        have={r[0] for r in con.execute("select table_name from information_schema.tables").fetchall()}
        lab='TEST rows only (is_test=true; NOT live results)' if a.test_only else 'LIVE rows only (is_test rows excluded)'
        o=[f'# Football IQ prediction review - season {a.season}\n',f'Generated {now:%Y-%m-%d %H:%M} ET by review.py (read-only). {lab}. Football metrics only.\n']
        D=con.execute("select * from prediction_grades where season=? and is_test=?",[a.season,a.test_only]).df() if 'prediction_grades' in have else pd.DataFrame()
        if not len(D):
            o.append('No graded predictions yet for this selection. Freeze with predict.py before kickoff, grade with grade.py after games.\n')
            nf=con.execute("select count(*) from predictions_frozen where season=? and is_test=?",[a.season,a.test_only]).fetchone()[0] if 'predictions_frozen' in have else 0
            o.append(f'Frozen predictions awaiting grades: {nf}.\n')
        else:
            G=D[D.kind=='game'];L=D[D.kind=='line']
            o.append(f"## Season to date\n\nGames graded: {len(G)} (weeks {', '.join(str(w) for w in sorted(G.week.unique()))}); winner right {int(G.winner_right.sum())}/{len(G)} ({G.winner_right.mean():.1%}); margin MAE {G.margin_abs_err.mean():.2f} vs 10.62 baseline ({G.margin_abs_err.mean()-P.BASE_MARGIN_MAE:+.2f}); total MAE {G.total_abs_err.mean():.2f} vs 10.82 baseline ({G.total_abs_err.mean()-P.BASE_TOTAL_MAE:+.2f}). Lines graded: {int(L.actual.notna().sum())}; floor hit {pct(L.floor_hit)}; prediction hit {pct(L.pred_hit)}; within floor-ceiling {pct(L.within_range)}; above ceiling {pct(L.above_ceiling)}; anytime TD hit {pct(L.td_hit)}.\n")
            o.append('## Trend by week (baselines: margin 10.62, total 10.82)\n\n| week | games | winner right | margin MAE | vs 10.62 | cum. margin MAE | total MAE | vs 10.82 | cum. total MAE | floor hit | pred hit |\n|---|---|---|---|---|---|---|---|---|---|---|')
            cg=pd.DataFrame()
            for w in sorted(G.week.unique()):
                g=G[G.week==w];l=L[L.week==w];cg=pd.concat([cg,g])
                o.append(f'| {w} | {len(g)} | {int(g.winner_right.sum())}/{len(g)} | {g.margin_abs_err.mean():.2f} | {g.margin_abs_err.mean()-P.BASE_MARGIN_MAE:+.2f} | {cg.margin_abs_err.mean():.2f} | {g.total_abs_err.mean():.2f} | {g.total_abs_err.mean()-P.BASE_TOTAL_MAE:+.2f} | {cg.total_abs_err.mean():.2f} | {pct(l.floor_hit)} | {pct(l.pred_hit)} |')
            o.append('\n## By model_version\n\n| model_version | games | margin MAE | total MAE | floor hit | pred hit |\n|---|---|---|---|---|---|')
            for mv,g in G.groupby('model_version'):
                l=L[L.model_version==mv];o.append(f'| {mv} | {len(g)} | {g.margin_abs_err.mean():.2f} | {g.total_abs_err.mean():.2f} | {pct(l.floor_hit)} | {pct(l.pred_hit)} |')
            o.append('\n## By stat\n\n| stat | lines | floor hit | pred hit | within range |\n|---|---|---|---|---|')
            for st,l in L.groupby('stat'): o.append(f'| {st} | {len(l)} | {pct(l.floor_hit)} | {pct(l.pred_hit)} | {pct(l.within_range)} |')
            GS=con.execute("select game_id,team,turnovers,pfr_pressure_rate_faced,proe,explosive_plays from game_script where season=?",[a.season]).df() if 'game_script' in have else pd.DataFrame()
            def ctx(gid):
                if not len(GS): return ''
                return '; '.join(f'{r.team}: TO {int(r.turnovers)}, press {r.pfr_pressure_rate_faced:.0%}, PROE {r.proe:+.1%}, expl {int(r.explosive_plays)}' for r in GS[GS.game_id==gid].itertuples() if pd.notna(r.pfr_pressure_rate_faced))
            o.append(f'\n## Worst game misses (top {a.top} by margin error)\n\n| week | game | pred | actual | margin err | total err | cause | game script |\n|---|---|---|---|---|---|---|---|')
            for r in G.sort_values('margin_abs_err',ascending=False).head(a.top).itertuples():
                o.append(f'| {r.week} | {r.game_id} | {r.pred_winner} by {abs(r.pred_home_margin):.1f}, total {r.pred_total:.0f} | {r.actual_winner} ({r.actual_home_margin:+.0f} home), {r.actual_total:.0f} | {r.margin_abs_err:.1f} | {r.total_abs_err:.1f} | {r.cause_summary if isinstance(r.cause_summary,str) else ""} | {ctx(r.game_id)} |')
            M=L[(L.floor_hit==False)&L.actual.notna()].copy()
            M['short']=(M.actual-M.floor)/M.floor.clip(lower=1)
            o.append(f'\n## Worst line misses (top {a.top} by shortfall below floor)\n\n| week | game | team | player | stat | floor / pred / ceiling | actual | cause |\n|---|---|---|---|---|---|---|---|')
            for r in M.sort_values(['short','floor'],ascending=[True,False]).head(a.top).itertuples():
                o.append(f"| {r.week} | {r.game_id} | {r.team} | {r.player if isinstance(r.player,str) else '(team)'} | {r.stat} | {n(r.floor)} / {n(r.prediction)} / {n(r.ceiling)} | {n(r.actual)} | {r.cause_summary} |")
            cc=[c for c in M.columns if c.startswith('cause_') and c!='cause_summary']
            cz={c[6:]:int(M[c].fillna(False).astype(bool).sum()) for c in cc}
            none=int((~M[cc].fillna(False).astype(bool).any(axis=1)).sum())
            o.append('\nFloor-miss causes (a miss can have several): '+', '.join(f'{k} {v}' for k,v in cz.items())+f'; no cause flagged {none} of {len(M)}.')
        con.close()
        os.makedirs(os.path.dirname(out),exist_ok=True);open(out,'w').write('\n'.join(o)+'\n')
        P.log(f'WROTE {out} ({lab})','review');return 0
    except Exception as e:
        P.log(f'ERROR {e}','review');return 1
if __name__=='__main__': sys.exit(main())
