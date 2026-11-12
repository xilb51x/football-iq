#!/usr/bin/env python3
"""Builds baseline_report.md from metrics.csv, bootstrap.csv, calibration.csv, live_89.csv, run_info.json."""
import json, pandas as pd
M = pd.read_csv('metrics.csv'); B = pd.read_csv('bootstrap.csv'); C = pd.read_csv('calibration.csv'); L = pd.read_csv('live_89.csv'); I = json.load(open('run_info.json'))
def tbl(df): 
    cols = list(df.columns); s = '| ' + ' | '.join(cols) + ' |\n|' + '---|' * len(cols) + '\n'
    for r in df.itertuples(index=False): s += '| ' + ' | '.join(f'{v:.4f}' if isinstance(v, float) else str(v) for v in r) + ' |\n'
    return s
def mt(sn):
    d = M[M.set == sn].drop(columns='set').copy(); d['acc'] = d.acc.round(4); return tbl(d)
b = B.copy(); b['ci95'] = b.apply(lambda r: f'[{r.ci_lo:+.4f}, {r.ci_hi:+.4f}]', axis=1); b['diff'] = b.diff_vs_EP.map(lambda v: f'{v:+.4f}')
b = b[['set', 'model', 'metric', 'diff', 'ci95', 'excludes_zero', 'clusters']]
c = C[C.model.isin(['EP (elo_pick, current)', 'M3 ENS+rest+injury'])][['model', 'bucket', 'n', 'mean_p', 'home_win']].round(3)
w26 = I['weights_by_season']['2026']
m3 = B[(B.set == '2012-2025 pooled') & (B.model == 'M3 ENS+rest+injury')].set_index('metric')
r = f"""# Baseline football game model: walk-forward backtest (Oct 29 2026)
Football data only. No betting/market columns read into any model frame (asserted with the no_market_guard pattern; baseline.duckdb guard exit 0).

## Verdict
**No replacement.** Best new model (M3 = Elo/SRS average + rest + injury) vs current elo_pick (EP) on 2012-2025 pooled ({int(M[(M.set=='2012-2025 pooled')].games.iloc[0])} games, 299 week clusters):
- Winner accuracy {m3.loc['acc','diff_vs_EP']*100:+.2f} pp, 95% CI [{m3.loc['acc','ci_lo']*100:+.2f}, {m3.loc['acc','ci_hi']*100:+.2f}] pp: **not significant**.
- Brier {m3.loc['brier','diff_vs_EP']:+.4f}, CI [{m3.loc['brier','ci_lo']:+.4f}, {m3.loc['brier','ci_hi']:+.4f}]: **better, CI excludes zero** (about 0.9% of Brier; small).
- Margin MAE {m3.loc['margin_mae','diff_vs_EP']:+.3f} pts, CI [{m3.loc['margin_mae','ci_lo']:+.3f}, {m3.loc['margin_mae','ci_hi']:+.3f}]: not significant.
- 2026 to date (106 non-tie games, 7 weeks, small n): M3 is WORSE on winners (58.5% vs EP 62.3%, CI includes zero), slightly better Brier (CI includes zero).
- Against the live published winner rule (live model + .15 Elo blend, 60/89) M3 gets 52/89. The live rule stays.
Only the probability (Brier/log loss) gain is real, and it is small. It could be used for win-probability display, not for picks. Nothing was changed in the live gate or model_flags.json.

## Method
- Data: /workspace/football/sched.csv, read with usecols-style keep list (game_id, season, game_type, week, gameday, gametime, teams, scores, location, result, total, overtime, rest, roof, qb ids); everything else dropped on load. Injuries: /workspace/r11data/inj_2009..2026.parquet (official weekly reports). Seasons 2002+ for ratings.
- M1 Elo: 538-style, MOV multiplier, carryover to 1500, HFA = mean home margin of prior 3 seasons (2.5 if none) x 25 Elo pts. K and carryover grid-tuned on 2005-2011 only: K {I['elo']['K']}, carryover {I['elo']['carryover']}. Margin = b x Elo diff, b refit on prior seasons. Totals: online offense/defense points ratings (KP {I['elo']['KP']}), same as elo_pick.
- M2 SRS ridge: before each game date, weighted ridge on completed games in the prior 700 days, weights 0.5^(age/{I['srs']['half_life_days']} days), lambda {I['srs']['lam']} (shrink to mean), HFA column unpenalized. Totals: team offense/defense ridge (lambda {I['srs']['lam_tot']}). Tuned on 2005-2011 only.
- ENS = (M1+M2)/2 (pre-specified, no weight search).
- M3 = ENS + rest diff (clipped +-7 days) + injury features, ridge (lambda 50) on ENS residuals of seasons 2009..s-1 only, then applied to season s. Features (home minus away for margin, sum for total): previous-game starting QB Out/Doubtful, same QB Questionable, Out/Doubtful counts for OL, WR/TE, RB, DL, LB, DB.
- 2026 weights (fit 2009-2025, n {w26['n_train']}): margin {json.dumps({k:v for k,v in w26['margin'].items() if k!='icpt'})}; total {json.dumps({k:v for k,v in w26['total'].items() if k!='icpt'})}.
- Win prob for every model (incl. EP) = Phi(a x margin), a by MLE on that model's prior-season predictions.
- EP = /workspace/football/elo_pick.py elo_table() imported read-only (K .06, KP .05, carryover .67), probit added the same way.
- Eval: all completed games (REG + playoffs) 2012-2025 pooled, and 2026 weeks 1-7. Ties excluded from accuracy/Brier/log loss, kept for MAE.
- Bootstrap: 2000 paired resamples of season-week clusters; diff = model minus EP (negative Brier/MAE = better).

## Leakage checks
- Ratings: Elo updated only after a game is final; within one kickoff slot games share no team, so no rating leak (league mean total moves by 0.4% per game, negligible; elo_pick has the same order). SRS uses only games on earlier dates.
- HFA, margin scale, probit slope, rest and injury weights: fit on prior seasons only.
- Starting QB = starter of the team's previous game (not this game's actual starter).
- Injury rows: {I['inj_rows_dated']} of {I['inj_rows_matched']} matched rows carry date_modified; {I['inj_rows_dropped_after_kickoff']} dated after kickoff were dropped. 2009 and 2025-2026 rows have no timestamp: they are official final reports (published before kickoff by rule) but unverified by timestamp.
- Tuning window 2005-2011 is before every evaluated season; no parameter was chosen on 2012+.
- Guard: no_market_guard.py baseline.duckdb exit 0; assert on schedule, injuries, model input frame and predictions.

## Metrics: 2012-2025 pooled
{mt('2012-2025 pooled')}
## Metrics: 2026 to date (weeks 1-7, 107 games, small n)
{mt('2026 to date')}
## Bootstrap differences vs EP (current elo_pick)
{tbl(b)}
## Same 89 graded 2026 games as IMPROVE_ROUND7/8 (triplet_backtest_picks_20261026.csv)
{tbl(L.round(3))}
Reproduces the reported live numbers (56/89 model, 60/89 with .15 Elo blend, margin MAE 9.39 / 9.22).

## Calibration, 2012-2025 pooled (home win prob buckets)
{tbl(c)}
Both are well calibrated in the 0.2-0.9 range; extreme buckets are tiny.

## Comparison to existing numbers
- IMPROVE_ROUND5 history baseline (eval 2015-2026 wk6, n 3121): margin MAE 10.16, total MAE 10.79. Here 2012-2025: EP 10.28 / 10.82, M3 10.25 / 10.80 (different years, same ballpark).
- record_check: the only record_check is /workspace/betting/tools/record_check.py, a Kalshi-leg calibration check (betting side). It has no game winner or margin numbers, so it is not comparable and was not used.
- Winner/margin "current" = live published rule 60/89 (.674), margin MAE 9.22 (IMPROVE_ROUND8, model_flags winner_elo_blend w .15).

## Caveats
- Gains are small; NFL game outcomes are noisy (margin SD about 13). 14 seasons give about +-0.9 pp CI on accuracy, so small accuracy edges cannot be detected.
- Injury features are a proxy: starter status is known only for QB (previous-game starter); other groups count all Out/Doubtful players, not starters (no historical snap counts on the box; snaps.csv is 2026 only). Players on IR are not on reports, so long absences are already in ratings.
- 2026: 7 weeks, 106 non-tie games, 7 clusters; any 2026 number is weak evidence.
- EP's totals and M1 totals use the same algorithm, so total MAE is nearly identical.
- EP has no native win probability; its Brier uses the same walk-forward probit added here, so the Brier edge is vs that conversion.
- The live harness model itself has no history before 2026 here, so it can only be compared on the 89 games.

## Files
baseline.py, make_report.py, README.md, predictions.parquet/.csv (per game, no betting columns), metrics.csv, bootstrap.csv, calibration.csv, live_89.csv, run_info.json, baseline.duckdb (all in /workspace/football-db/backtest/).
"""
open('baseline_report.md', 'w').write(r)
