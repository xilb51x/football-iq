# KPI file: Football IQ Bot
Rules: every KPI has a target, an actual, and a proof path. Actuals are read from files, not memory. Football metrics only: no betting or line data (NB-1).
Updated: 2026-10-28 ET (after Round 14. No new games since Week 7 MNF; Week 8 starts Thu Oct 29)

## Floor hit rate per category (published floor, hit = actual >= published), target 90%
Basis: 2026 walk-forward W5 to W7 MNF.
Proof: /workspace/football/backtest/IMPROVE_ROUND14_20261027.md ("Live per-category floor hit rates before this round"; receptions .881 after R14-01); /workspace/football/model_flags.json publish_conservative.lower_probability.

| KPI | Target | Actual | Proof | Status |
|---|---|---|---|---|
| Team total yards floor | 90% | 97.7% | IMPROVE_ROUND14_20261027.md | ON |
| INT floor | 90% | 95.2% | same | ON |
| Pass TD floor | 90% | 93.6% | same | ON |
| Rush attempts floor | 90% | 92.3% | same | ON |
| Completions floor | 90% | 91.7% | same | ON |
| Pass attempts floor | 90% | 91.7% | same | ON |
| Team points floor | 90% | 90.7% | same | ON |
| Pass yards floor | 90% | 90.3% | same | ON |
| Receptions floor (R14-01 Poisson tau .91) | 90% | 88.1% ▽ | IMPROVE_ROUND14_20261027.md R14-01 | BEHIND |
| Team FGs floor | 90% | 87.0% | IMPROVE_ROUND14_20261027.md | BEHIND |
| Team sacks floor (R13-02 Poisson) | 90% | 82.6% ▽ | same | BEHIND |
| Rec yds floor | 90% | 80.9% ▽ | same | BEHIND |
| Rush yds floor | 90% | 77.4% ▽ | same | BEHIND |
| Rush+rec yds floor | 90% | 75.0% ▽ | same | BEHIND |
| **Categories at or above 90%** | 14 of 14 | 8 of 14 | same | BEHIND |

## Winners and process
| KPI | Target | Actual | Proof | Status |
|---|---|---|---|---|
| Winner picks, 2026 backtest (with round-8 Elo blend) | beat home-team baseline .487; ★ picks >= .75 | 60/89 = 67.4% (model-only 56/89 = 62.9%) | model_flags.json lower_probability.winner; backtest/LOG.md line ~412 (.641 vs home .487) | ON vs baseline |
| Winner picks, Week 7 live | > 50% | 9/14 = 64% | backtest/WEEK7_MNF_REVIEW.md line 47 | ON |
| Builds passing gate, verify and no-market checks | 100% | last build GATE 536/150/386, VERIFY OK 1,709 rows, NO-MARKET CHECK OK | backtest/LOG.md (Oct 27 R13-01 entry); football/GATE_LOG.md | ON |
| Hypotheses tested under the KEEP rule | every live change passes, or James decides | 119+ tested before the ▽ rule; Round 14: 4 tests, 1 live (R14-01); R13-01 live by James's decision | backtest/HYPOTHESES.md; IMPROVE_ROUND14_20261027.md | ON |
| Betting or line data used | 0 | 0 (market_guard strips on download and load; 222 R12 rows INVALID) | football/market_guard.py; LOG.md line ~535-536 | ON |

## Grok turns avoided via scripts (estimate; no turn counter exists yet)
| KPI | Target | Actual | Proof | Status |
|---|---|---|---|---|
| Build checks scripted (gate, verify, no-market, stale QB, injury freshness) | 0 model turns per check | all 5 run inside ./run.sh, no model turn | football/run.sh | ON |
| Injury and inactives polling | quiet polls cost 0 turns | nfl_injury_watch.py / nfl_inactives_poll.py print NO NEW ... when quiet. Estimate about 3-6 turns saved per game week (Thu to Mon windows) | knowledge/technology/snippets/nfl_injury_watch.py, nfl_inactives_poll.py | ON (estimate) |
| Daily self-improvement on no-game days | 0 model turns | Not gated yet: Round 14 ran on Oct 27 with "No new games" (it still found R14-01). Gate proposed (routine review); it would save about 4 of 7 daily runs per week | backtest/IMPROVE_ROUND14_20261027.md ("No new games"); routine-review/Football IQ Bot.md | BEHIND |
| Decisions James had to make | 0 or 1 a day | 1 open: CIRC_PTS -1.5 re-size (points-only evidence) | handoff/2026-10-28/Football IQ Bot.md | ON |

If missed: six categories are under 90% after 119+ hypotheses. They are shown with ▽ and the measured rate, per James's rule. The next steps don't need James: player-level usage volatility for yardage floors, the R15-06/R15-07 matchup multipliers, and Week 8 grading as a new holdout. The routine gate needs only a prompt change from this bot.
