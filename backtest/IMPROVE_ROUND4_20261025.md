# Improvement round 4: Oct 25 2026, 3:42–~4:45 PM ET ("Keep optimizing")
Grading (James's rule): every stat line is a HIT if actual ≥ published, MISS if under. No tolerance, and no flipping for INTs or sacks. Margin and total are graded only against the model's own numbers, never market lines. Winners and yes/no picks are right/wrong. Longest-play and PPR lines are dropped. All fits are walk-forward on pre-kickoff data only.

## STATUS (progress log)
- 4:26 PM ET: all 7 1 PM games final (NYG@HOU went to OT and finished 27-21). Graded. 274 rows appended to backtest/week7_tracking.csv with run label "2026-10-25 16:27 ET round-4 review (W7 1PM, 11:39 AM ET version)", for 375 lines in total. Backup: w7_1pm/week7_tracking.csv.bak_pre_append_20261025 (+ a copy in audit_bak/pre_improve_round4_20261025/).
- 4:30 PM ET: harness rerun with W7E. LIVE3 = LIVE + {"ppd_nk":8,"to_w":0.9}. I checked it: the non-W7E rows reproduce round 3 exactly.
- 4:31 PM ET: scratch build fb_improve/backtest/r4/bld_r4 → GATE VERIFY OK, 2455 player rows, SYNC OK. Picks/margins are the same as the round-3 scratch build bld_r3c. Only the stat numbers changed, apart from small injury-refresh and Monte Carlo noise.
- **4:32 PM ET LIVE:** model_flags.json publish_conservative refit (fit_through_week 7, new tau/k). The thresholds.py header text now says "k refit round 4 through week 7". Nothing else changed. Backup: audit_bak/pre_improve_round4_20261025/ (model_flags.json, thresholds.py, gen.py, published_sync.py, LOG.md, CATEGORY_HIT_RATES.md, tracking csv). I did not run ./run.sh and did not touch week7/. The ~6:55 PM ET window rebuild picks this up. window_merge.py copies blocks for games that already kicked off or finished byte-for-byte, so none of those change.
- Rollback: copy model_flags.json and thresholds.py back from audit_bak/pre_improve_round4_20261025/.

## 1. Week 7 1 PM games graded (11:39 AM ET post-inactives version, i.e. calibrated medians, before conservative publishing)
Source: audit_bak/window_20261025_150201/ (the 1 PM blocks are byte-identical to week7/; the script asserts this). Actuals come from the ESPN summary box score. Script: backtest/review_w7_1pm.py (it adds the team names CIN/DEN/DET/MIA/MIN/SEA that full_review_w6's map was missing). Output: w7_1pm/lines.csv, res.pkl.

| Category | Hit (James) | | Category | Hit |
|---|---|---|---|---|
| Pass att | 5/12 (42%) | | Winner | 3/7 (43%) |
| Completions | 5/12 (42%) | | Margin at-or-above own number | 2/7 (29%) |
| Pass yds | 7/12 (58%) | | Total at-or-above own number | 6/7 (86%) |
| Pass TD | 8/12 (67%) | | 1st-half leader | 0/7 |
| INT | 7/12 (58%) | | 2nd-half leader | 3/7 |
| Rush att | 7/18 (39%) | | Quarter leaders Q1/Q2/Q3/Q4 | 0/7, 2/7, 2/7, 3/7 |
| Rush yds | 8/17 (47%) | | HT/FT | 0/7 |
| Receptions | 45/76 (59%) | | Yes/no (BTTS 7/7, every-qtr 7/7, OT 6/7, D/ST TD 6/7) | 26/28 (93%) |
| Rec yds | 25/64 (39%) | | First TD team / scorer | 2/7, 2/7 |
| Rush+rec yds | 17/40 (43%) | | Anytime TD | 5/12 |
| Team points | 9/14 (64%) | | Most rush / rec yds | 4/7, 4/7 |
| Team FGs | 6/14 (43%) | | | |
| Team sacks | 9/14 (64%) | | | |
| Team total yards | 9/14 (64%) | | | |
Numeric stat rows in the tracking csv: 129/253 (51%). Blanks: 41 "missed opportunity", 30 justified (volatile).

**True out-of-sample test of round-3 live k (fit through wk6) on these games** (w7_1pm/live_k_oos.csv; the k is applied to the 11:39 numbers):
completions .42→.75, pass att .42→.75, pass yds .58→.67, rush att .39→.72, rush yds .47→.71, receptions .59→.80, rec yds .39→.72, rush+rec .43→.73, team points .64→.86, team sacks .64→.71, team total yards .64→.86. **None of these reached 90% on this slate**, so the round-3 k was too loose for QB volume in particular.

**Root causes of the biggest misses**
1. **Script and upset games:** TB@CAR (model CAR by 8.4, TB won by 30). TB threw only 11 passes (projection 37 att / 225 yds) and ran the game out, while CAR's passing, team yards and sacks all came in far under. NYG@HOU (model HOU by 11.6, NYG won by 6 in OT). IND@MIN went 26 total points against 48 projected, and IND attempted 22 passes against 39 projected. One wrong game script takes out every volume line on both teams at once, so misses come in clusters, not one at a time.
2. **Coin-flip winners:** three games had a projected margin ≤0.8 (SF@ATL, CLE@TEN, MIA@NYJ), and the model went 1/3 on them.
3. **QB volume over-projected:** pass att and completions hit only 5/12 at the median, and only .75 even with the round-3 k.
4. **"Even" period calls:** at cut 0.5, most 1 PM quarters/halves were called even, and real ties are rare. That produced 0/7 on 1st half, Q1 and HT/FT.
5. **Low-volume receivers:** 1-catch/10–15 yd lines on depth WRs came up 0. This is the zero-floor problem (below).

## 2. Conservative-publishing refit (90% target)
Sets: TUNE wk2–4, HOLD wk5+SEA@DEN, W6, W7 (TNF), PNO (PIT@NO), W7E (1 PM games). OOS = HOLD+W6+W7+PNO+W7E. Harness rows = LIVE3 + calA. Method: walk-forward, k = largest k ≤1 whose prior-week hit rate ≥ tau. Count floor 1 applies.
**Warm-up fix:** minrows 30 meant weeks with <30 prior rows published at k=1, which is what held the QB categories near .75 OOS. minrows 20 lets the fit start one week earlier. This only matters for backtest honesty; the live fit uses all weeks ≤7.

Per category, walk-forward (all rows / OOS / W7E), with published÷median (OOS) and zero-line share:

| Category | Median pub (all/OOS) | Round 3 live (tau, mr30) | **Round 4 live** (tau, mr20) | R4 pub/med | All-90% option (not live) |
|---|---|---|---|---|---|
| Completions | .57/.54 | .73/.76/.75 | **.84/.92/.75** (.90, k .66) | .68 | same |
| Pass att | .56/.52 | .73/.76/.75 | **.85/.94/.83** (.92, k .72) | .69 | same |
| Pass yds | .61/.62 | .69/.73/.67 | **.81/.89/.67** (.92, k .59) | .60 | same |
| Rush att | .48/.48 | .78/.88/.88 | **.80/.90/.94** (.92, k .47) | .45 | same |
| Team points | .54/.53 | .84/.88/.86 | **.86/.91/.86** (.90, k .50) | .47 | same |
| Team total yards | .59/.58 | .80/.84/.79 | **.84/.90/.86** (.92, k .70) | .72 | same |
| Rush yds | .44/.45 | .68/.77/.80 | .68/.77/.80 (.75, k .50) | .46 | .78/.91/.95 at k .29 (0.27× median) |
| Receptions | .65/.63 | .80/.83/.80 | .80/.83/.80 (.85, k .50) | .53 | .82/.86/.86 (floor caps it; 0.44×) |
| Rec yds | .52/.50 | .74/.81/.73 | .74/.81/.73 (.80, k .49) | .42 (14% zero) | .80/.89/.86 at k .16 (0.18×, 28% zero) |
| Rush+rec yds | .53/.54 | .64/.68/.82 | .69/.75/.82 (.75, k .69) | .61 | .78/.87/1.0 at k .38 (0.38×) |
| Team sacks | .67/.67 | .73/.78/.79 | .73/.78/.79 (.75, k .74) | .66 | .84/.84/.86 at k .25 (74% zero lines) |
| **Pooled stat rows** | — | **.758 / .808** | **.779 / .838** | | .817 / .886 |
INT / pass TD / team FG stay at Poisson 75%. Note that INT publishes 0 almost everywhere, so its hit rate is trivially 100%.

The all-rows figures include TUNE wk2–4, where there was no prior data and k=1. OOS is the honest number. W7E is only 12–18 rows per QB/rush category, so it is noisy. Its QB numbers (.67–.83) are a warning that the 1 PM slate ran under on volume.

**Live in-build effect (scratch bld_r4 vs bld_r3c, mean published):** team points 13.0→11.4 (model median ~22), team total yards 230→217 (~313), pass att 26.9→24.8 (~34), completions 15.9→14.5 (~21.5), pass yds 166→129 (~218), rush att 6.4→5.6 (~11). Receiving and rushing yards are essentially unchanged.

**Other fits tried (cons4*.py; none gave a better usefulness/hit tradeoff than one multiplier per category):** sqrt-variance family (reaches 90% only with far more zero lines), per-player CV family, per-position k, a cap at the player's 2nd-lowest prior game, publishing only big projections (size threshold), and Poisson/constant rules for sacks (constant "1" = .84 OOS; Poisson at a higher tau reaches 90% only with mostly 0/1 lines).

### Categories that cannot honestly reach 90% with a useful number
- **Receptions:** 10.7% of listed receivers finish with 0 catches. Any rule that never publishes 0 tops out near 89%, and with the count floor the best walk-forward result is ~.86. **Best honest figure ≈ 85% (live .83 OOS).**
- **Rec yds:** the same zero problem, plus a wide spread. 90% needs about 0.18× the median and 28% zero lines. **Best useful ≈ 80–81%.**
- **Rush yds:** 90% needs 0.27× the median (a 70-yd back would be published at 20). **Best useful ≈ 77%.**
- **Rush+rec yds:** 0.38× at the 90% level. **Best useful ≈ 75%.**
- **Team sacks:** 16.5% of team-games have 0 sacks, so every "≥1" line caps at ~84%. **Best honest = 84% with a flat "1".** Live stays at k .74 (.78 OOS), which keeps multi-sack lines informative.
- **Picks:** winners (3/7 today), period leaders (~.45–.55 at best) and first-TD scorer cannot be made conservative at all. They are right/wrong calls.
- Pass yds (.89 OOS) and team total yards (.90) are right at the line. Completions, pass att, rush att and team points clear 90% OOS.
The k values that would reach 90% in the flagged categories are stored, inactive, in model_flags publish_conservative.alt_k_tau90_not_live, so James can switch to them if he accepts those numbers.

## 3. Model-side ideas tested (keep rule: nMAE better on all of TUNE/HOLD/W6/W7/PNO/W7E, winners not lowered)
Base LIVE3 nMAE: TUNE 1.6662, HOLD 1.6582, W6 1.3998, W7 1.4527, PNO 1.3352, W7E 1.8660. Winners 31/10/8/1/0/3 (53).
| Variant | Result |
|---|---|
| drive model drv_m .10 k4 | reject (HOLD +.0036, ALL +.0005) |
| drive model drv_m .25 k32 | reject (HOLD +.0038; better on TUNE/W6/W7/PNO/W7E) |
| sacks model sack_w .25 | reject (W6/W7/PNO worse; TUNE/HOLD/W7E better) |
| completions cr_k 40 | reject (TUNE +.0026) |
| previous LIVE (no ppd_nk/to_w) | reject (W7 +.0134, winners 53→51) |
| period "even" cut 0.05 vs 0.5 | right/wrong rate ALL .386→.484 (86 games), W7E .286→.357, HOLD .448→.542, W6 .359→.513, TUNE .385→.490. It is worse only on the single games W7 (.50→.33) and PNO (.33→.00), so it **fails the strict all-sets rule again** and is not live. I recommend James decide on it: it gains ~10 points over 86 games. |
The drive model fails HOLD in every variant in rounds 3 and 4. Team total yards and completions had no variant that passed.

## 4. Next ideas
1. Game-script-conditional volume: shrink pass/rush volume toward a blowout scenario when the margin is projected over 7. Today's TB@CAR and NYG@HOU misses show the problem.
2. Treat the period-leader 0.05 cut as a decision for James, or loosen the keep rule so single games don't veto a gain spread over 80+ games.
3. Per-week k drift: QB volume ran under on the W7 1 PM slate. Test a recency-weighted k (last 2 weeks weighted 2×) once W7 is complete (4 PM, SNF, MNF).
4. Participation-probability model for depth receivers (P(0 catches)), so 1-catch lines can be blanked instead of floored at 1. This is the only honest route above ~86% for receptions.
5. Refit with fit_through_week 8 after MNF Oct 26 and after the Week 8 slate (cons_r4_refit.py).
6. The 4 PM games (DEN@ARI, GB@DET, LA@LV) and SNF KC@SEA were not final at 4:33 PM ET and are not graded here. They should be graded with review_w7_1pm.py-style scoring against the version actually published for them.

Scripts: backtest/improve_round4_20261025/ (cons4*.py, cons_r4_refit.py, cons_r4_final.py, q3.py, live_k_oos.csv). Harness pickles: fb_improve/backtest/r3b/D_{LIVE3,d10,d25k32,sw25,crk40,base}.pkl (W7E included), r4/refit_r4.pkl, r4/cons_r4_final.pkl.
