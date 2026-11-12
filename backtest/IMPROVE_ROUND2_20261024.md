# Improvement round 2 — Oct 24 2026 (started 10:08 PM ET, written ~10:50 PM ET Oct 24)

Keep rule: nMAE must improve on TUNE (wks 2–4), HOLD (wk 5 + SEA@DEN), W6 and W7 (NE@CHI TNF), and ALL7 winners must not drop. No look-ahead and no market lines. James grading: actual at or above our number counts as a hit.
Harness: /workspace/fb_improve/backtest (bt.py with new parameters that are off by default; at defaults LIVE2 = LIVE exactly). Production calibration (publish_calibration, round 1) is re-applied with cal.py ALLROWS, n0=50, and reproduces LIVE exactly (maxdiff 0). Keep decisions are made on calibrated vs calibrated, and the uncalibrated result must also pass.

## Baseline (LIVE)
| | TUNE | HOLD | W6 | W7 | ALL7 | winners (TUNE/HOLD/W6/W7=ALL7) | James hit ALL7 |
|---|---|---|---|---|---|---|---|
| uncal | 1.6830 | 1.6715 | 1.4144 | 1.4718 | 1.5943 | 27/10/9/1 = 47 | .544 |
| cal (LIVE_cal_A_plo50) | 1.6707 | 1.6592 | 1.4024 | 1.4661 | 1.5822 | 47 | .573 |

## What was read
I did NOT read every book cover to cover. The big files run 0.2–1.5 MB, so for each one I pulled the table of contents or structure and then read the relevant chapters in full.
- 725522661 MacLean/Ziemba *Sports Analytics*: read the "NFL Analytics I/II" chapters (incl. 4th down) and the team-composition chapter. Ideas: jet lag (west→east travel, early kickoff, non-division game), combining offense and defense with log5/odds ratios, attempt-weighted aggregation, Elo mean reversion.
- 457803256 Holman *Sports Analytics A to Z*: read the sections on Pythagorean expectation, shrinkage of the Pythagorean exponent, PageRank/Elo and negative binomial regression. Idea: shrink team scoring rates by sample size (games played) instead of a fixed 0.3. **This became ppd_nk, which is shipped.**
- 838507996 *Football Analytics* (hot hand / HMM momentum): read the procedure and results. Idea: a W/L streak term (streak_k). The book's own evidence for momentum is weak.
- 853639079 *Data Science for Sports Analytics*: TOC plus the injury/return section (NBA data). Idea: a share haircut for a player's first game back (ret_cut).
- 807228085 pass-rush framework (2024): read the abstract and conclusion. It needs tracking data, which isn't available pre-game, so nothing to test.
- 212816221 Walsh *Finding the Winning Edge*: read the "Designing a Winning Game Plan" chapter. It is qualitative, with nothing numeric to test.
- 727245425 soccer event analytics: TOC only, not applicable. 976545651 *Banking on Football*: preview only (business/history), skipped. 385737646 *Coaching Football Technical & Tactical Skills* and 294767296 *Football training*: TOC only (drills, no models). 430178978 *NFL* and 301194694 *Football Game Analysis 2012*: previewed, no new testable item.
- The betting books in batch 3 were skipped on purpose (market-line content).

## Web sources (all free, pre-kickoff data)
- Turnover regression / TO not sticky: https://www.footballguys.com/article/2021-regression-alert-week-03 ; https://ftnfantasy.com/nfl/guide-to-football-analytics-part-2
- EPA as a team-strength measure: https://github.com/mrcaseb/open-source-football/blob/master/_posts/2021-06-27-estimating-team-ability-from-epa/estimating-team-ability-from-epa.Rmd ; https://github.com/mrcaseb/open-source-football/blob/master/_posts/2020-12-29-exploring-rolling-averages-of-epa/exploring-rolling-averages-of-epa.Rmd ; https://www.opensourcefootball.com/posts/2020-08-23-exploring-wins-with-nflfastr/
- Rest/travel/situational: https://github.com/ThompsonJamesBliss/rest-advantage-in-amer-football ; https://model284.com/the-impact-of-situational-factors-on-nfl-games/ ; https://huggingface.co/datasets/Karmane/nfl-rest-advantage-travel-spot-research ; https://ideas.repec.org/a/sae/jospec/v19y2018i5p696-724.html
- Home field: https://operations.nfl.com/gameday/analytics/stats-articles/what-does-the-nfl-s-home-field-advantage-look-like-in-2020 ; https://www.khoury.northeastern.edu/home/rachlin/somai/stories/home-field-advantage/index.html ; https://www.khoury.northeastern.edu/home/rachlin/somai/stories/shrinking-home-field/index.html ; https://g-tierney.github.io/post/home_field/ ; https://vigged.com/learn/nfl-home-field-advantage
- YPC instability / rushing persistence: https://www.footballperspective.com/thoughts-on-running-back-yards-per-carry/ ; https://www.calibratedsports.com/nfl/analytics/opportunity-residual/persistence-rushing-yards ; https://www.4for4.com/2023/preseason/most-predictable-running-back-stats ; https://www.4for4.com/2021/preseason/nfl-dfs-playbook-running-back-strategy-guide
- Targets/air yards: https://www.footballperspective.com/the-predictive-value-of-target-data-part-ii/ ; https://www.nbcsports.com/fantasy/football/news/article-numbers-why-receiver-air-yards-matter ; https://www.cbssports.com/fantasy/football/news/2019-fantasy-football-draft-prep-how-should-i-use-air-yards-in-my-research-process/ ; https://www.4for4.com/2023/preseason/most-predictable-wide-receiver-stats
- Pace (already in the model): https://establishtherun.com/thorman-why-snaps-and-pace-matter/ ; https://www.calibratedsports.com/nfl/analytics/pace ; https://sticktothemodel.com/encyclopedia/pace-seconds-per-play ; https://www.nbcsports.com/fantasy/football/news/article-going-deep-projecting-plays-game-and-offensive-pace ; https://www.thefantasyfootballers.com/analysis/pace-of-play-why-it-matters-for-start-sit-decisions/
- First TD: https://www.first-touchdown.com/methodology ; https://www.first-touchdown.com/stats/which-position-scores-first-touchdown ; https://www.first-touchdown.com/stats/where-are-first-touchdowns-scored-from ; https://www.pff.com/news/introducing-pff-first-touchdown-finder-a-smarter-way-to-attack-first-td-scorer-markets (methodology only; market content ignored)
- Prediction-model papers/theses: https://scholarship.claremont.edu/cmc_theses/830 ; https://web.stanford.edu/class/stats50/projects16/Houghton-BerryParkPierce-paper.pdf ; http://purl.flvc.org/fsu/fd/FSU_migr_etd-7380 ; https://www.frontiersin.org/journals/behavioral-economics/articles/10.3389/frbhe.2024.1479832/full

## Candidates — uncalibrated nMAE delta vs LIVE (TUNE / HOLD / W6 / W7), ALL7 winners (LIVE 47)
| id | idea (source) | TUNE | HOLD | W6 | W7 | win | result |
|---|---|---|---|---|---|---|---|
| ypctm100 | YPC prior = team non-QB YPC (YPC instability) | +.0035 | +.0021 | +.0127 | −.0056 | 47 | reject |
| ypc300 | stronger YPC prior (300) | +.0039 | +.0052 | −.0001 | +.0034 | 47 | reject |
| to0 / to05 | TO term ×0 / ×0.5 (TO regression) | −.0073/−.0056 | +.0089/+.0021 | −.0133/−.0045 | −.0335/−.0167 | 44/46 | reject |
| to09 | TO term ×0.9 alone | −.0027 | +.0009 | −.0009 | −.0033 | 48 | reject |
| epa05 / epa025 | EPA blend into team points (opensourcefootball) | +.0152/+.0043 | −.0195/−.0107 | +.0147/+.0022 | −.0251/−.0147 | 49/49 | reject |
| air05 | YPT prior from aDOT (air yards) | −.0002 | +.0010 | +.0001 | +.0049 | 47 | reject |
| ays03 | air-yards share in target share 0.3 | −.0020 | +.0005 | +.0027 | −.0026 | 47 | reject |
| rest01 | rest 0.1/day cap .75 (vs live .25/1.5) | +.0025 | +.0014 | −.0004 | 0 | 47 | reject |
| home2 | home field 2.0 (vs 1.5) | +.0041 | +.0015 | +.0038 | −.0241 | 50 | reject |
| jl1 | jet lag W→E early non-div (MacLean/Ziemba) | +.0053 | +.0004 | 0 | 0 | 49 | reject |
| ret15 | first game back share ×0.85 (853639079) | +.0020 | +.0017 | +.0021 | 0 | 47 | reject |
| streak05 | W/L streak term (838507996) | +.0086 | +.0138 | +.0043 | −.0187 | 48 | reject |
| nk5 | ppd shrink games/(games+5) (Holman shrinkage) | −.0037 | +.0002 | +.0076 | −.0218 | 45 | reject |
| nk7 | k=7 | −.0030 | −.0027 | −.0014 | −.0144 | 48 | pass |
| nk8 | k=8 | −.0031 | −.0003 | −.0019 | −.0114 | 49 | pass (fails calibrated HOLD +.0009) |
| nk9 | k=9 | −.0016 | −.0001 | −.0011 | −.0089 | 49 | pass |
| nk12 | k=12 | −.0020 | +.0023 | −.0004 | −.0030 | 49 | reject |
| nk8epa025 | stack | — | — | — | — | — | reject |
| nk8to075 | k8 + TO×0.75 | −.0052 | −.0009 | −.0047 | −.0198 | 50 | pass uncal; calibrated HOLD +.0004 → reject |
| nk8to06 | k8 + TO×0.6 | | fails HOLD vs nk8 | | | | reject |
| **nk8to09** | **k8 + TO×0.9** | **−.0041** | **−.0021** | **−.0031** | **−.0148** | **50 (31/10/8/1)** | **KEEP** |
| nk7to09 | k7 + TO×0.9 | pass | pass | pass | pass | 49 | pass (robustness check) |
| nk8to09ays015 | + air-yards share .15 | pass vs LIVE | | W6 +.0001 vs nk8to09 | | | not shipped (knife-edge) |
| S_ays015 / S_ypctm50 / S_air025 / S_rest015 | on top of nk8to075 | | | | | | reject (S_ypctm50 calibrated: W6 −.0089, W7 −.0256, but TUNE +.0004) |

Calibrated vs LIVE_cal_A_plo50: only nk7, nk8to09, S_ays015, nk8to09ays015 and nk7to09 passed.

## Shipped: nk8to09 (team points-per-drive shrink k=8 by games played + TO-differential term ×0.9)
- Uncalibrated: 1.6789 / 1.6694 / 1.4113 / 1.4571, ALL7 1.5905 (−.0038). Winners 47→50. James hit .544→.545.
- Calibrated (production): 1.6662 / 1.6582 / 1.3998 / 1.4527 (−.0045/−.0010/−.0026/−.0134), ALL7 1.5790. Winners 47→50. James hit .573→.573.
- It sits in a robust band: k 7–9 and TO weight .75–.9 also pass. TO×0.9 fails on its own, so this is a stacked pass.

James hit ALL7 by category (calibrated base → new): margin .513→.551, team sacks .667→.673, team total yards .603→.590, rush yds .415→.423, rec yds .529→.523, rush att .463→.463, team points .545→.545, total .500→.500, receptions .650, pass att .595, pass yds .622, completions .595 (unchanged). ALLCATS .573→.573.
Uncalibrated: margin .513→.551, rec yds .484→.485, sacks .667→.673, team total yards .603→.590, everything else unchanged.

## Weak categories: what the round did
- Rush att/yds: the YPC-prior, team-YPC and return-from-injury ideas all failed. The only gain is rush yds +.008 hit (calibrated) from the score change.
- Rec yds: the air-yards ideas were knife-edge or failed. Hit dipped .006 (calibrated).
- Team pts/total: nMAE improved, but hit rates are unchanged (.545/.500).
- Winners: 47→50.
- Quarter/half leaders: not testable (the harness doesn't score them).
- First TD: not retested this round (M5 retest after W7 is final).
- Wind: untestable (no game in the sample had wind above 13 mph).

## Live change (real repo /workspace/football)
- gen.py: `_R2F` reads model_flags.json `score_model`. ppd shrink = games/(games+ppd_shrink_games_k) when set, else the old fixed 0.3. TO adj = round(to_diff_weight × capped TO term, 1), and the label carries " x0.9 (IMPROVE R2)".
- model_flags.json: `"score_model": {"ppd_shrink_games_k": 8, "to_diff_weight": 0.9}`. To revert, delete the block or restore the backup.
- Backups: audit_bak/pre_improve_round2_20261024/ (gen.py, model_flags.json). Harness record: backtest/improve_round2_20261024/ (bt.py, r3run.sh, sc3.py).
- Scratch build in /workspace/fb_improve (OUT=bld_r2, Oct 24 ~10:47 PM ET): injury freshness OK, STALE-QB CHECK OK, GATE built (531 checked, 118 removed, 413 passed), SYNC OK, **GATE VERIFY OK, 2542 rows**. Flag-off control (bld_r2off): verify OK, 2541 rows. None of the 14 Week 7 Sunday/Monday winners flips between off and on. Biggest moves: GB@DET margin 9.4→10.6, DAL@PHI 1.9→3.4, PIT@NO 1.1→0.2.
- I did not run ./run.sh and did not republish week7/ (files still dated Oct 23 17:46). The Sunday ~8:05 AM ET routine picks up the change on its next build.

## Cautions
- F14.58 multiple comparisons: about 25 variants were tried this round, so expect some regression. The ays .15 stacks passed by about .0001 and were not shipped.
- W7 is one game (NE@CHI), so the W7 deltas are noisy.

## Retest after W7 is final
first-TD M5; air-yards share .15; team-YPC prior (helped W6/W7 calibrated); EPA blend .25 (HOLD/W7 better, winners up); home 2.0 (W7 better, winners 50); wind once a windy game exists.
