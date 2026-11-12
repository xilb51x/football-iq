# Improvement round 6 — Oct 26 2026 ~10:05–10:25 AM ET (scheduled self-improvement run)

**New games since last review:** none. All Week 7 games except MNF (tonight) were already graded (TNF, PIT@NO, 1 PM, 4 PM, SNF in week7_tracking.csv, 531 rows). MNF goes in after it is final, together with the planned fit_through_week 8 refit.

**Data:** triplet_backtest_lines_20261026.csv (W2–W7 SNF, model medians `pred`, actuals), the 11 publish_conservative categories, live tau per category and count floor 1. Walk-forward per slate (W2…W6, W7 TNF, PIT@NO, 1 PM, 4 PM, SNF), no look-ahead, minrows 20. OOS sets W5, W6, W7 early (TNF+PIT@NO+1PM), W7 late (4PM+SNF). Scripts: improve_round6_20261026/rec_k.py, script_k.py.

## Candidate A — recency-weighted k (next-idea #3)
| scheme | W5 hit | W6 | W7 early | W7 late | ALL hit | ALL floor/median |
|---|---|---|---|---|---|---|
| equal weight (live) | .831 | .871 | .814 | .848 | .842 | .563 |
| last 2 wks ×1.5 | .831 | .871 | .814 | .848 | .842 | .565 |
| last 2 wks ×2 | .829 | .871 | .814 | .848 | .842 | .566 |
| last 2 wks ×3 | .829 | .869 | .814 | .848 | .841 | .567 |
| half-life 2 wks | .832 | .876 | .814 | .854 | .845 | .557 |
| half-life 3 wks | .834 | .876 | .814 | .854 | .846 | .557 |
Verdict: REJECT. ×1.5 only ties on hits. The half-life versions gain a little hit rate by publishing lower numbers (ratio .563→.557), and team points/pass yds get worse (.905→.893, .901→.887). No real per-week drift to exploit.

## Candidate B — game-script-conditional k (next-idea #1, publishing side)
Separate k for the projected favourite, close game, and underdog (margin from the same build's team-points medians), with fallback to the category k.
| variant | W5 | W6 | W7 early | W7 late | ALL hit | ratio |
|---|---|---|---|---|---|---|
| base (live) | .831 | .871 | .814 | .848 | .842 | .563 |
| lead/trail | .842 | .871 | .803 | .836 | .842 | .562 |
| 3-way cut 3 | .823 | .862 | .814 | .836 | .835 | .572 |
| 3-way cut 5 | .829 | .865 | .803 | .836 | .836 | .574 |
| 3-way cut 7 | .827 | .873 | .809 | .848 | .840 | .566 |
| rush cats only, cut 3 | .827 | .867 | .820 | .848 | .841 | .566 |
| pass cats only, cut 3 | .831 | .873 | .814 | .854 | .843 | .560 |
| volume cats, cut 5 | .834 | .869 | .814 | .848 | .843 | .563 |
Verdict: REJECT. No variant improves every set; pass-only trades lower numbers for its +.001. The script effect is already absorbed by the single multiplier, which matches the round-5 finding that home/road and venue splits don't hold up.

## State
Nothing went live. model_flags.json, thresholds.py, gen.py and week7/ untouched; no ./run.sh (MNF inactives rebuild pending ~6:50 PM ET). Per-category OOS hit rates unchanged: completions .93, pass att .92, rush att .92, team points .91, pass yds .90, team total yds .89, receptions .85, rec yds .81, team sacks .79, rush yds .77, rush+rec .74.

## Next ideas
1. After MNF is final: grade it, append to week7_tracking.csv, refit publish_conservative and the triplet z with fit_through_week 7 complete (cons_r4_refit.py style), then refit again after Week 8.
2. Model-side game-script volume (bt.py harness, not publishing-side): blowout scenario mixture for pass/rush volume when |margin| > 7.
3. P(0 catches) participation model, only if James relaxes the publish-minor-role rule (the only route above ~86% for receptions).
4. Team total yards: OOS .893 against a .92 target; check whether a tau .93 fit lifts it to .90+ without hurting the ratio much.
