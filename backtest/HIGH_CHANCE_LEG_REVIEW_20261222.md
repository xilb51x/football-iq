# Week 15 High chance legs: why they lost, and is the data really used? (v1.0, Dec 22 2026, Claude)

James, Dec 22 6:54 PM ET: "we didn't win on a single slip even 'high probability' slips lost review the losses and find out
why they failed". 7:01 PM ET: "Do a deep analysis on database data and QA Notte scripts and code to make sure we are Actually
using the data to make a predictive analysis on legs".

Data: NCB bettingdb.trade_slips, settled Week 15 slips (68 slips, 2,260 legs); every leg graded against nflverse weekly stats
(the bot grades only until a combo loses, so 360 of the 665 distinct High legs had no result). Re-scored with chance v2.1
(dashboard/chance_v2.py), walk-forward: only weeks before 15. Script: `backtest/slip_leg_review.py` v1.0. Slip and stake
details stay out of this public repo.

## Answer in one line
The legs were close to honest; the slips were not. High legs hit 81.1% (the page said 86.8%, v2 says 83.7%). But the
High chance slips averaged 40 legs: 40 legs at 85% each all hit 0.15% of the time. The 7 High slips of 2-5 legs won 3 times
(the page expected 3.9, v2 3.0); none of the 35 longer ones won, and the page gave them 2.1 expected wins combined (v2 0.9).

## Legs (distinct, chance given >= 78%)
| group | legs | hit | chance given | v2 chance | Brier given | Brier v2 |
|---|---|---|---|---|---|---|
| ALL | 662 | 0.811 | 0.868 | 0.837 | 0.1526 | 0.1452 |
| group | legs | hit | chance given | v2 chance | Brier given | Brier v2 |
|---|---|---|---|---|---|---|
| anytime TD under | 171 | 0.842 | 0.898 | 0.887 | 0.1275 | 0.1241 |
| receptions under | 155 | 0.877 | 0.875 | 0.877 | 0.1076 | 0.1006 |
| rec yds under | 128 | 0.766 | 0.856 | 0.790 | 0.1887 | 0.1758 |
| rush yds under | 29 | 0.862 | 0.831 | 0.770 | 0.1200 | 0.1416 |
| rush+rec yds under | 25 | 0.920 | 0.871 | 0.837 | 0.0713 | 0.0893 |
| pass yds over | 21 | 0.762 | 0.852 | 0.758 | 0.1815 | 0.2051 |
| INT over | 18 | 0.389 | 0.837 | 0.581 | 0.4382 | 0.2719 |
| rec yds over | 13 | 0.615 | 0.787 | 0.828 | 0.2661 | 0.2718 |
| rush att under | 13 | 0.692 | 0.843 | 0.781 | 0.2401 | 0.2508 |
| pass yds under | 13 | 0.692 | 0.825 | 0.877 | 0.2329 | 0.2422 |
| pass TD under | 13 | 0.846 | 0.878 | 0.862 | 0.1312 | 0.1186 |
| receptions over | 10 | 0.900 | 0.838 | 0.894 | 0.0863 | 0.0827 |
| pass att under | 10 | 0.800 | 0.864 | 0.811 | 0.1788 | 0.1512 |
| completions over | 9 | 0.778 | 0.847 | 0.798 | 0.1759 | 0.1946 |
| pass TD over | 9 | 0.667 | 0.847 | 0.825 | 0.2547 | 0.2460 |
| completions under | 8 | 0.875 | 0.884 | 0.879 | 0.1134 | 0.1085 |
| rush att over | 6 | 0.833 | 0.822 | 0.786 | 0.1336 | 0.1055 |
| INT under | 5 | 0.600 | 0.898 | 0.837 | 0.3288 | 0.2979 |
| pass att over | 3 | 1.000 | 0.820 | 0.712 | 0.0324 | 0.0851 |
| rush yds over | 2 | 1.000 | 0.820 | 0.745 | 0.0326 | 0.0843 |
| anytime TD over | 1 | 1.000 | 0.780 | 0.714 | 0.0484 | 0.0816 |

| slip legs | slips | won (every leg hit) | expected wins, chance given | expected wins, v2 |
|---|---|---|---|---|
| 2-5 | 7 | 3 | 3.89 | 3.01 |
| 6-11 | 8 | 0 | 2.03 | 0.84 |
| 12-39 | 4 | 0 | 0.03 | 0.02 |
| 40+ | 23 | 0 | 0.02 | 0.00 |

What the table shows:
1. **"1+ INT" Yes** (18 legs): said 83.7% for every QB, hit 38.9%. Fixed in PR 186 (merged Dec 21, after these slips). v2
   gives these 58%.
2. **Anytime TD No** (171): said 89.8%, hit 84.2%. QBs were given ~97% No (Caleb, Dak, Rudolph scored). Fixed by chance v2.1
   (PR 189, merged Dec 22) but **not live**: the site has not been deployed since.
3. **Rec yds Under** (128): said 85.6%, hit 76.6%; v2 79.0%. The old curve gave the hardest Under strike the same pooled
   number for every player; v2 uses the player's own recent games.
4. Everything else (467 legs): said 86.0%, hit 81.8%; v2 82.8%.

## Is v2 itself calibrated? (every graded week, not just Week 15)
Walk-forward weeks 10-15, every strike floor..ceiling, both sides: v2 said 81.6% / hit 82.7% in the 78-85% band, 87.6% /
88.8% at 85-90%, 92.7% / 93.7% at 90-95%, 96.8% / 97.4% at 95%+. The High chance pick rule (hardest strike still at 78%+,
Yes first) on those weeks: v2 said 83.3%, hit 83.4% (2,842 legs); the old curve said 84.1%, hit 84.9%, but missed by 14
points on INT and 5 on pass TD. A per-stat Platt recalibration on top of v2 scored worse (Brier 0.1340 -> 0.1356), so no
model change is proposed from this review.

## Slips
| slip legs | slips | won | expected wins, chance given | expected wins, v2 |
|---|---|---|---|---|
| 2-5 | 7 | 3 | 3.89 | 3.01 |
| 6-11 | 8 | 0 | 2.03 | 0.84 |
| 12-39 | 4 | 0 | 0.03 | 0.02 |
| 40+ | 23 | 0 | 0.02 | 0.00 |

Every leg at 85%: 2 legs 72%, 5 legs 44%, 10 legs 20%, 20 legs 3.9%, 40 legs 0.15%, 100 legs about 0. The 27 High slips over
11 legs lost at least 5 legs each. "High chance" is each leg's chance, not the slip's. Same-game legs also lost together
(CHI@BUF: Caleb Williams threw 391 yards against a 260 projection and DJ Moore, Shakir, Burden and Odunze Unders all lost; Mahomes lost 4 Overs at once), which makes a big slip's
outcome lumpy but does not lower its chance below the product.

## QA: does each leg's chance come from the data?
- Page and slip intake: yes. `autoslip.js` legP and `slips.mjs applySlateModel` read the slate line's projection and, since
  PR 189, its chance_at ladder (player's own recent games + our graded misses). No prices are read.
- **Trade bot (Notte, slip_bot_cloud_live.py): no.** `leg_model_p()` throws away the intake's model_p and recomputes every
  leg from the three pooled anchors (p_floor / p_pred / p_ceil): its last line `return p if abs(p - leg["model_p"]) <= 0.02
  else p` returns the recomputed number either way, even with no snap. So model_p, edge and combo_test in result_json are the
  old pooled curve, and after the site deploy they would still be. Fix: this PR sends the chance points to the bot
  (`leg.model.chance_at`); the bot change is in `docs/grok/BOT_CHANCE_AT_PATCH_20261222.md` (Notte deploy via Grok).
- **Bot source backup:** Week 15 slips ran bot 2.6.6; the newest copy in GitHub (box-data-mirror
  notte/football-trade-bot/cloud/slip_bot_cloud_live.py) is 2.6.2, and trading-system's origin file is 2.3.
- **Combo price:** the bot bought big slips at prices far over the model's chance (combo_test unenforced since Nov 22 by
  James's choice). Example: a 59-leg slip the model put at 0.02% filled at 70 cents a contract.
- **Leg results:** a combo settles on its first lost leg, so most legs never get a result in trade_slips. This script grades
  them from nflverse.

Raw run: `python backtest/slip_leg_review.py --legs <export>.csv --season 2026 --week 15 --stats ... --grades ... --week15 ...
--frozen ... --min-p 0.78`.
