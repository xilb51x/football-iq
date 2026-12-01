# Football IQ Bot rulebook (from the library), started Oct 27 2026 12:25 PM ET
Status: DONE (Oct 27 2026). 39 of 40 football-bot books covered in 6 batches; #124 Fixed Odds Sports Betting skipped (needs OCR, betting-only). The 80 small research files were skipped per the order.
Order: /workspace/knowledge/BOOK-RULES-ORDER-2026-10-27.md. Sources cite library doc id + page (`libsearch --page DOCID PAGE`).

## James's standing rules (these win over any book)
- NB-1 HARD RULE (Oct 27 2026): never look at, test, cite or use betting or line data (spreads, totals, odds, market lines, DraftKings) in projections, backtests, picks or messages. Football metrics only.
- Every stat line is published as floor / prediction / ceiling. The floor is the graded "yes, at or above" line. No unders.
- (Nov 30 2026, James t236u: "No hit rates it's flawed and you block things that may not be true".) Floor = the model's own 10th percentile, ceiling = its 90th, fixed; never tuned to a hit-rate target, and nothing is blocked, dropped or demoted because of hit-rate history. Hit rates are information only (no ▽ "floor reached NN%" tags).
- Every factor is backtested before it affects numbers (KEEP rule). Nothing goes live without passing.
- Injuries and the starting QB come first.
- Analyze people, place, players, referees, fans/crowd and matchups for every game.
- Model every metric from the football behind it (usage, designed plays, opponent weaknesses), never as random noise hedged with lower floors.
- This rulebook changes no rule, model file or flag. Concepts below are queued as R15 rows in /workspace/football/backtest/HYPOTHESES.md and go live only through the KEEP rule.

## 1. RULES
Format: rule. Source. Why it helps James.

### Batch 1 (Backtest Overfit #135, Untangling Skill and Luck #127, Football Analytics HMM thesis #57, NFL predictive model paper #61, Feeling the Pressure #63)
- R-01 Count every trial. Every PASS in HYPOTHESES.md must state how many variants of that family were tried (e.g. "tau grid, 6 trials"). Source: #135 p4-5, p7 (backtests that hide the number of trials are "highly probable" false positives; with more than one configuration tried, overfitting "is always present"). Why: stops lucky grid winners from reaching his floors; costs one column, $0, no Grok.
- R-02 Never trust a single small hold-out. Validate on several splits (per week sets plus 2022-25 history), never one slate. Source: #135 p7 (hold-out is unreliable under ~1,000 observations; a weekly strategy would need 20 years). Why: a Week 7 slate is ~14 games; more accurate floors, scripted, $0.
- R-03 Before adopting the best of a parameter grid, compute the probability of backtest overfitting (PBO) with combinatorially symmetric cross-validation (CSCV) over weeks; prefer PBO under 0.2, reject at 0.5 or above. Source: #135 p11 (Algorithm 2.3), p13 (PBO = chance the in-sample best lands below the median out of sample). Why: one Python script, runs offline, no Grok; protects the 90% target from fake gains.
- R-04 Shrink every rate toward a prior in proportion to its luck share: heavy shrink for luck-heavy stats (TDs, INTs, sacks, fumbles, turnover margin), light shrink for skill-heavy volume stats (snaps, targets, attempts, carries). Source: #127 p3-4 (outcomes mixing skill and luck revert to the mean, and faster when luck is bigger). Why: more accurate medians and floors; pure math, automated.
- R-05 Set those shrink weights from data: var(skill) = var(observed) - var(luck), with luck variance from the binomial/Poisson model for the sample size. Source: #127 p9 (Tango method). Why: replaces hand-picked k with a measured number; scripted, $0.
- R-06 Use only information known before kickoff. Never feed final same-game stats (points, yards, turnovers of that game) into a predictor or a backtest. Source: #61 p9 (the 79-83% accuracy came from final game stats; the authors admit it cannot predict without them). Why: keeps backtest hit rates honest so the 90% floors hold live.
- R-07 When a complex layer overrides the simple baseline (Elo pick, trailing mean), log the override rate and the override hit rate; keep the layer only if overrides win out of sample. Source: #57 p12-13 (chain override success fell from .71-.76 in the tuning season to .47-.63 the next). Why: catches layers that only add noise; scripted.
- R-08 Model sacks from pressure, not sack counts: pressure (hurry, hit, sack) is the stable process, the sack is one outcome. Source: #63 p1, p3, p16. Why: sacks are his lowest-hit team metric; play-by-play on the box already has qb_hit (hits + sacks as a pressure proxy); free nflverse PFR pressure data can be added later, $0. (ftn.csv.gz on the box is a failed download.)
### Batch 2 (Combine paper #101, Play Calling #133, Smart Football #170, Ultimate Guide to Football Defense #177, Football Scouting Methods #165)
- R-09 Build an automatic tendency card for every opponent from free play-by-play: pass rate by down and distance, run direction (run_location/gap), pass depth and location, shotgun vs under center. Source: #165 p40 (Ch 9 offensive analysis: play distribution by formation, down-and-yardage tendencies, run and pass charts), p32 (Ch 7 defensive analysis). Why: feeds the people/place/matchups note with no Grok reading; one script, $0.
- R-10 Start every matchup note with the opponent's "studs" and its "soft spot": name the best defenders to avoid and the weakest area to attack, then check where each player's usage points. Source: #133 p3-4 (Rule 1 attack the studs, Rule 2 attack the soft spot). Why: sharper matchup notes for the per-game edge list James asked for.
- R-11 Describe a defense by what it allows (depth, field location, run gap), not by its label. Every coverage shell has a known give: two-high shells give underneath and run lanes, single-high shells are open to play action and spread looks. Source: #177 p9, p26, p42, p57. Why: turns scheme knowledge into numbers the model can test from pbp; $0.
- R-12 Judge plays and players by process, not only results: yards and who made the tackle do not say why a play worked. Source: #133 p1. Why: process stats (success rate, EPA per play, targets, air yards) are steadier inputs for floors than raw yards.
- R-13 Do not use NFL Combine drills as priors for QB or WR production; for running backs speed carries a little signal only. Source: #101 p4 (QB/WR: 4 of 80 correlations significant, about chance; RB sprint time tracked pay, games and yards). Why: avoids wasted tests and false precision on rookies.
### Batch 3 (Sports Analytics A to Z #102, Sports Analytics MacLean/Ziemba #68, Data Science for Sports Analytics #64, Football Game Analysis #89; skimmed Big Data Event Analytics #54 and Coaching Football #88)
- R-14 Before choosing a count distribution for a floor (receptions, sacks, TDs, FGs), log each metric's variance-to-mean ratio; above ~1.2 the count is overdispersed and a negative binomial floor should be tested against the live Poisson one. Source: #102 p169 (negative binomial as the GLM for event counts). Why: Poisson floors understate spread on overdispersed counts, which is where 90% floors miss; scripted, $0.
- R-15 Any simulation (scenario probabilities, season sims) must carry the uncertainty of its inputs (team strength, player roles); never publish 0% or 100%. Source: #102 p163-164 ("Misadventures in Monte Carlo": treating estimated inputs as exact gives false certainty). Why: honest scenario numbers in his game messages.
- R-16 Keep Elo's season carryover near two-thirds (shrink one-third to the mean each offseason). Source: #68 p177 (538 NFL Elo: 0.7 x last rating + 0.3 x mean). Why: the live elo_pick.py already uses carryover .67, so this is confirmation, no change.
- R-17 Weight position losses in this order: QB first, then WR and RB; on defense the boundary corner, the MIKE linebacker and the edge rusher. Source: #102 p183-184 (position importance on expected points). Why: backs James's "injuries and starting QB first" rule and gives a tested order for defensive injury notes.
- R-18 Keep red-zone, low-red-zone and goal-line opportunity shares as the core anytime-TD drivers; zones follow the field-position grouping (+20 to +13 high red zone, +12 to +4 low red zone, +3 to +1 goal line). Source: #89 p32, p34. Why: confirms the live td_live.py design (i20/i10/i5 shares); no change.
### Batch 4 (Predictive Analytics and Data Mining, Elkan #4; Fundamentals of ML for Predictive Data Analytics #16; Data Mining for Business Analytics #34; Analytics/Data Science/AI #49; Applying Predictive Analytics #43; ML Projects Python #42. The last four are mostly table-of-contents excerpts in the library, so only #4 gave page-level guidance)
- R-19 Tune inside the walk-forward loop: any grid (k, tau, weights) is chosen using only weeks before the week being graded, and the reported hit rate comes from weeks the grid never saw. Source: #4 p20 (searching many alternatives "is likely to overfit substantially" the set it wins on), p25 and p37 (nested cross-validation). Why: the reported 90% is the live 90%; scripted.
- R-20 Fit every preprocessing step (league means, scaling, shrink priors) on training weeks only. Source: #4 p23 (preprocessing on combined data is "information leakage from the test set"). Why: same honest-backtest benefit as R-06; $0.
- R-21 Calibrate every published probability (anytime TD, scenario odds, ▽ measured hit rates) with walk-forward isotonic regression and grade it with the Brier score. Source: #4 p43-44 (well-calibrated probabilities, Brier score, pool-adjacent-violators algorithm). Why: when the bot says 60%, it should hit 60%; one scikit-learn call, no Grok.
- R-22 Every new model layer must beat a simple baseline (trailing mean / Elo) on every test set before it counts. Source: #16 p8 (Ch 10.4.1 baseline models before the full model); #49 p7 ("Ensembles are not Perfect", Ch 5 summary). Why: matches the KEEP rule and stops complexity that adds no accuracy.
### Batch 5 (Finding the Winning Edge, Walsh/Billick #67; skimmed Championship Football, Bible 1947 #73; Banking on Football #93; Big Book Playbook #1893)
- R-23 Judge an offense first by early downs: first-down efficiency (share of 1st-and-10 plays gaining 4+ yards) and 1st/2nd-down conversions, not third-down rate. Source: #67 p207 (65-75% of first downs come on 1st and 2nd down; the 4+ yard first-down ratio is "one of the major determinants" of the outcome). Why: a stable, pbp-computable driver for team yards and winners; $0.
- R-24 Track explosive plays (runs 10+, passes 20+) for offense and defense allowed as a football driver of points, yards and WR ceilings, but keep it context-only until it passes the keep rule. Source: #67 p207 (a +2 explosive-play margin wins 80-85%; even top teams sustain 10+ play drives only 15-20% of the time). Why: gen.py already prints this as context (F14.36); a backtest decides if it earns weight.
- R-25 Model red-zone offense and defense by 5-10 yard sub-zones, since defenses set red-zone calls by ball location. Source: #67 p209, p267. Why: consistent with R-18 and the live td_live.py zones; no change.
### Batch 6 (betting books read only for transferable, line-free ideas: The Logic of Sports Betting, Miller/Davidow #70; Sharp Sports Betting, Wong #71; Probability and Risk Management for Sports Betting #56; Kanemoto #91; Makers and Takers: Kalshi, Burgi et al. #150; Who Wins and Who Loses in Prediction Markets: Polymarket, Akey et al. #106; skimmed Betting to Win #82, 12 Ways to Beat Your Bookie #69, Bookie Buster #79, Sport Gambling 101 #96, Z-Code Bible #119, Big Mike Masterclass #72, Kalshi API docs #189)
- R-26 Treat legs from the same game as correlated: a parlay's hit probability is the measured joint hit rate of those floors, not the product of each leg's rate. Source: #70 p166-167 (parlay math "assumes one doesn't affect the other"; same-event legs break that). Why: honest parlay probabilities for his Kalshi/Coinbase multi-leg picks using only model floors and results; scripted.
- R-27 Before calling a hit rate better than another, check it with a binomial significance test for its sample size; small samples can look great by luck. Source: #71 Ch 8 (testing W-L records for significance; p35, p38 record rarity by sample size); #91 p52 (do not rely on small-sample angles). Why: stops false "improvements" from tiny sets; one scipy call.
- R-28 Build one team-strength score from football inputs (injuries, rest, depth, weather) and map it to win probability through a calibrated logistic curve. Source: #56 p34-36. Why: this is the live Elo-plus-model design; confirms calibration (R-21) as the step that matters.
- R-29 When grading the bot's own process, use its own calibration (Brier, reliability buckets, measured hit rate) as the leading indicator. The books' indicator is closing line value, which is banned here (see C-02). Source: #70 p117-118, #91 p121. Why: keeps a quality signal without any line data.

### Batch 7 (Naked Statistics #1988, Bookey chapter-summary edition, added Oct 28 2026 ET)
- R-30 Grade survivors and non-survivors alike: count every projected player (early exits, late scratches, benchings) under one fixed VOID/miss policy. Dropping the ones who left early flatters the hit rate (survivorship bias). Source: #1988 p37, p117. Concept R15-20.
- R-31 Break the ~10% of floor misses into causes (injury or early exit, blowout script, weather, role change, variance). A 90% floor still misses one in ten, and the tail is where the damage is. Source: #1988 p32, p108 (VaR false precision, tail risk). Concept R15-21.
- R-32 Name the football mechanism before testing a variable and cap the number of inputs. Too many variables produce significance by chance, and regression only finds the shape it assumes. Source: #1988 p144, p58.
- R-33 Don't chase outlier weeks: extreme weeks regress to the mean, so one big miss or hit is not a reason to change a rule. Source: #1988 p110.
- R-34 Treat legs and events as dependent unless shown otherwise; don't multiply probabilities of linked outcomes. Source: #1988 p109 (independence misuse). Supports R-26.

### Batch 8 (Fixed Odds Sports Betting #124, rating chapter p53-73 only; the value-betting part goes to C-05)
- R-35 Rate teams on recent form (last ~6 games) rather than head-to-head history; head-to-head samples are small and stale. Source: #124 p55-57.
- R-36 Map a team rating to win probability empirically: bucket past games by rating difference, read the actual win share per bucket (minimum games per bucket) and don't extrapolate past the last full bucket. Source: #124 p61-67. Concept R15-22.
- R-37 Early in a season, lean on the prior (last season's carried rating) until enough current games exist; ratings from a few games are noise. Source: #124 p61 (6-match ratings need 6 games played). Supports R-16.

## 2. CONCEPTS to test (queued in HYPOTHESES.md, football metrics only)
- R15-01 (team sacks): Poisson lambda = projected opponent dropbacks x blend(defense hit+sack rate, opponent OL hit+sack-allowed rate, from pbp qb_hit) x league sack-per-pressure (shrunk). Source #63 p3, p16; #127 p4.
- R15-02 (TD, INT, sacks, receptions): empirical-Bayes shrink of player per-opportunity rates toward position/role prior, weight from var(skill)=var(obs)-var(luck). Source #127 p9.
- R15-03 (process check, receptions + team sacks): CSCV PBO on the R13-02 and R14-01 tau grids using week blocks 2022-26; report PBO. No model change. Source #135 p11-13.
- R15-04 (winners): override audit, model-vs-Elo disagreement games 2022-26, override hit rate; layers that lose overrides get re-tested. Source #57 p12-13.
- R15-05 (team sacks): split sacks into pressure created (defense hit+sack rate) and the starting QB's own sack-per-pressure conversion (a QB trait), each shrunk; use the confirmed starter's conversion. Source #63 p16 (pressure rate over expectation); #127 p4. (Turnover-margin regression was already rejected for winners in R9-15, so it is not re-queued.)
- R15-06 (rec yds, receptions): matchup multiplier = opponent air-yards and pass-location profile allowed (pbp air_yards, pass_location, last 8 games, shrunk) x the receiver's own depth/location share. Source #177 p26, p42, p57; #133 p4.
- R15-07 (rush yds): opponent yards per carry allowed by run_location/run_gap x the RB's own run-direction share. Source #165 p40; #170 p32 (zone run game).
- R15-08 (RB and TE receptions): uplift when the opponent allows a high share of short completions (low air yards allowed, two-high proxy). Source #177 p26, p57.
- R15-09 (rush yds, backup RB): when a backup has under ~50 career carries, use a team RB-room prior plus a small 40-time tilt instead of his tiny sample. Source #101 p4; #127 p3. Low priority.
- R15-10 (receptions, team sacks, team FGs): negative binomial floor with walk-forward dispersion per metric and role tier vs live Poisson tau floors (same 90% target, compare floor/median ratio at matched hit). Source #102 p169.
- R15-11 (scenarios): scenario probabilities from simulations that draw team strength from its uncertainty (Elo sd) instead of fixed inputs; grade Brier and calibration vs live. Source #102 p163-164.
- R15-12 (pass yds, rec yds, rush yds allowed): defensive starter-out adjustment weighted by position (boundary CB, MIKE, edge first) using snap share >= .5 in prior weeks; the R9-22 version only tested winners, this tests player stat lines. Source #102 p183-184.
- R15-13 (anytime TD): walk-forward isotonic calibration of the live TD probabilities (by position), Brier and reliability vs live; display p>=.50 label only from calibrated p. Source #4 p43-44.
- R15-14 (all player floors, display only): isotonic-calibrated P(hit) per line from pre-game features, used to print the ▽ measured hit rate per bucket instead of one metric-wide rate. Source #4 p43-44; ties to R7-23.
- R15-15 (team total yds, winners/margin): add first-down efficiency (offense 4+ yd rate on 1st-and-10 vs defense allowed, rolling, shrunk) as a walk-forward input; keep only if it beats live on every set. Source #67 p207. gen.py shows it as context only (F14.35).
- R15-16 (winners/margin, rec yds prediction and ceiling): projected explosive-play margin (offense 20+ pass / 10+ run rate vs defense allowed) as an input to margin and to WR1 ceilings. Source #67 p207. Today context only (F14.36).
- R15-17 (rush yds, RB floor): backed-up and short-yardage share (drives starting inside own 10, 3rd/4th-and-1 carries) as a role feature for power backs. Source #67 p208. Low priority.
- R15-18 (parlays, display only): table of empirical joint hit rates for same-game floor pairs (QB pass yds + his WR1 rec yds, RB rush yds + team winner, QB pass TD + WR anytime TD) vs the product of marginals, from 2022-26 graded floors; use it to rank parlay legs and print a correlated parlay probability. Source #70 p166-167.
- R15-19 (all keep decisions, process): add a one-sided binomial or bootstrap p-value to each keep-rule comparison and require p < .10 on the pooled sets in addition to "beats live on every set". Source #71 Ch 8 p35-38, #91 p52.
- R15-20 (all floors, grading): survivorship check, grading every projected player under one fixed VOID/miss policy. Source #1988 p37, p117 (R-30).
- R15-21 (floors, display/grading): breakdown of miss causes. Source #1988 p32, p108 (R-31).
- R15-22 (winners): bucketed empirical calibration of rating to win%, no extrapolation. Source #124 p61-67 (R-36); #4 p43-44.

## 3. THINGS TO AVOID
- Tuning thousands of variants on one season, then trusting the winner (#57 p12-13: 2,886 bin sets tuned on 2016, override success collapsed in 2017).
- Same-game stats as features (#61 p9: leakage inflates accuracy).
- One hold-out slate as proof (#135 p7).
- Reporting a best variant without its trial count (#135 p4-5).
- Reading team quality from win-loss record alone: NFL records are more than half luck (#127 p9, Burke).
- Using Combine drills to project QBs or WRs (#101 p4).
- Projecting a big week from constraint plays (screens, gadgets) against a strong, disciplined defense; those plays feed on defenders who cheat, and better defenses stuff the core offense on merit (#170 p62-63).
- Grading by results alone without the why (#133 p1).
- Simulated probabilities of 0% or 100% (#102 p163-164).
- Treating one model output as exact inside a simulation (#102 p163-164).
- Soccer-specific event analytics (#54) and skills-teaching and practice-plan material (#88, Coaching Football, ASEP): low transfer to NFL stat lines; not worth Grok reading.
- Automatic feature-subset search on one dataset (#4 p20).
- Fitting means or priors on data that includes the graded week (#4 p23).
- Reading raw model scores as probabilities without calibration (#4 p43).
- Ranking offenses by third-down conversion rate alone (#67 p207).
- 1940s-era single-wing strategy (#73), team-business books (#93) and play-diagram playbooks (#1893): no transferable modeling content.
- Multiplying single-leg hit rates for same-game parlays (#70 p166).
- Declaring a winner from a small record without a significance check (#71 Ch 8; #91 p52).
- Bankroll, staking, arbitrage, bookmaker and limit tactics (#56, #69, #72, #79, #82, #96, #119): outside the model's job and his rules; not used.
- Betting-system "angles" and trends with no football mechanism (#79, #119).

## 4. CONFLICTS (his rule / book advice / recommendation)
- C-01 Hypothesis budget. His rule: keep testing up to ~100 hypotheses per metric under 90%, then adopt the best and label ▽. Book (#135 p4-7): the more trials, the higher the chance the "best" is a false positive. Recommendation: KEEP his rule, ADJUST the gate by adding trial counts and a PBO check (R-01, R-03) before any best-of-100 goes live. His call.
- C-02 Betting/line data. His hard rule (Oct 27 2026): never look at, test, cite or use spreads, totals, odds, market lines or DraftKings in projections, backtests, picks or messages. Book advice: compare your number to the market and track closing line value (#70 p117-118; #91 p121), and markets are efficient and well calibrated (#106 p1-3; #150 p1, p15; #68 Ch 12). Recommendation: KEEP his rule. The model stays a pure football-metrics model; R-29 swaps CLV for the bot's own calibration grading, which gives a quality check with zero line data.
- C-03 Unders and passing. His rule: lines offer only "yes, at or above" floors graded at about 90%, never unders. Book advice: bet the under when the number is too high, or skip games without an edge (#70 p47, p54). Recommendation: KEEP his rule. Where a floor cannot reach 90%, the ▽ lower-probability label with the measured hit rate already does the job of "pass" without adding unders.
- C-04 Prediction-market pricing. His rule: probabilities come from football metrics only. Book advice: Kalshi shows a favorite-longshot bias (cheap contracts win far less than their price) and edge comes from price vs probability (#150 p1). Recommendation: KEEP his rule; do not read Kalshi or Coinbase prices. The football-only takeaway is already his practice: build parlays from high-probability legs and avoid long-shot legs.

- C-05 Value betting. His rule (NB-1): no odds or market lines anywhere. Book advice: turn ratings into "fair odds" and bet when the bookmaker's odds are better (#124 p53, p69-72). Recommendation: KEEP his rule. Use only the rating-to-probability method (R-36), never the comparison to bookmaker odds.

## 5. COVERAGE AND TOP PLANNED CHANGES
- Counts (updated Oct 28 2026 ET): 37 rules (R-01 to R-37), 22 concepts queued as R15-01 to R15-22 in HYPOTHESES.md (status QUEUED), and 5 conflicts (C-01 to C-05), all recommending KEEP of his rules.
- Deep reads (football and modeling): #135, #127, #57, #61, #63, #101, #133, #170, #177, #165, #102, #68, #89, #4, #67. Targeted or skim: #64, #54, #88, #16, #34, #49, #43, #42, #73, #93, #1893. Betting books for transferable ideas only: #70, #71, #56, #91, #150, #106, #82, #69, #79, #96, #119, #72, #189. #124 now has text (OCR done): rating chapter p53-73 read (R-35 to R-37, C-05). #1988 (summary edition) read Oct 28.
- Top planned change 1: R15-01/R15-05 pressure-based team sack model (pbp qb_hit plus starting QB sack-per-pressure) to replace sack-count lambdas.
- Top planned change 2: R15-06/R15-07 opponent tendency cards (air yards, pass location, run gap allowed) as matchup multipliers on rec and rush yards.
- Top planned change 3: R15-13/R15-14/R15-18 isotonic calibration of TD and hit probabilities plus same-game joint hit rates for honest parlay probabilities.

## 6. COVERAGE UPDATE, Oct 28 2026 (ET)
- library-by-bot/football-iq.md lists 40 books + 1 research collection (glassbench, 80 files). All 40 were already cited here. The "53" in the order is the file's line count, not a book count.
- Newly routed: #1988 Naked Statistics (Bookey summary, not the full book), now covered as Batch 7. #124 was upgraded from "skipped, needs OCR" to read (rating chapter only), Batch 8.
- Coverage: 41 of 41 routed books (40 listed + #1988).
- Not read on purpose: about 80 one-page "news get prediction markets" docs routed to football-iq. They are betting-market news, barred by NB-1; reported to Technology for un-routing (library-problems-football.md).
- New concepts queued in HYPOTHESES.md: R15-20 (R-30), R15-21 (R-31), R15-22 (R-36).
