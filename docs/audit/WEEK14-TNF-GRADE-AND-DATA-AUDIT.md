# Week 14 TNF Grade (MIN 10, NE 9) & Data Pipeline Audit

**Date:** 2026-12-11 (ET)  
**Owner:** Football IQ Bot (Task FIB-36)  
**Sources:** Frozen pre-kickoff artifact (GHA run `48675341551`), live `https://football-iq-dash.netlify.app/slate.json`, ESPN box score event `401873109`.  
**Supporting local artifacts:** `/workspace/fib36/` (`grade.py`, `rows.json`, `actuals.json`, `box.json`, `slate.json`, `tnf_frozen_artifact/`).

## 1. TNF Game Summary
- **Matchup:** MIN @ NE, Thu Dec 10, 2026, 8:15 PM ET, Gillette Stadium. **Final: MIN 10, NE 9** (Q scores: MIN 0-0-7-3, NE 0-3-0-6).
- **Freeze/Lock:** Frozen at 6:48:53 PM ET (86 min pre-kickoff), `late=false`, 62 lines, model `live-1a22c1bc3b02_post_inactives`, dashboard `frozen:true`. Four post-kickoff re-freeze attempts (8:17, 8:24, 8:28, 8:33 PM ET) were refused ("never retro-freeze").
- **Post-Game Grader:** Fri 3 AM ET `football-grade` cron did NOT fire (`football-results` branch only has week12 and week13). Needs manual dispatch: `football-grade` with `week=14`, `games=MIN@NE`, `ncb_sync=apply`.

## 2. Game & Team Lines (Published vs Actual)
| Line | Published | Actual | Result |
|---|---|---|---|
| Winner | NE 56.8% | MIN won | MISS |
| Margin | NE by 2.3 | MIN by 1 (NE −1) | error 3.3 pts |
| Total | 46 (45.9) | 19 | error −27.0 |
| Projected score | MIN 21.8, NE 24.1 | 10, 9 | −11.8, −15.1 |
| MIN points (9/20/31) | 9 / 20 / 31 | 10 | floor HIT, pred MISS |
| NE points (9/22/34) | 9 / 22 / 34 | 9 | floor HIT, pred MISS |
| MIN FGs (0/2/4) | 0 / 2 / 4 | 1 | floor HIT, pred MISS |
| NE FGs (0/1/3) | 0 / 1 / 3 | 3 | all HIT |
| MIN sacks (2/5/8) | 2 / 5 / 8 | 3 | floor HIT, pred MISS |
| NE sacks (0/2/4) | 0 / 2 / 4 | 2 | floor HIT, pred HIT |
| MIN yards (190/285/380) | 190 / 285 / 380 | 323 | floor HIT, pred HIT |
| NE yards (185/285/385) | 185 / 285 / 385 | 193 | floor HIT, pred MISS |

- **Halves/Quarters/Props:** 1H NE HIT, 2H NE MISS; Q1 MISS (0-0), Q2 HIT, Q3 MISS, Q4 HIT; HT/FT NE/NE MISS; both score / OT / DST TD / both score every quarter all HIT; first TD team (NE) & scorer (Stevenson) MISS (Mason); most rush yds (Stevenson) MISS (Mason 38 vs 34); most rec yds (Jefferson 71%) HIT (83).
- **Dashboard Game Bets (122):** Totals Brier 0.3513 (only Over 18.5 hit out of 58 total bets); Winner Brier 0.3226; Spread Brier 0.1031.

## 3. Player Lines Summary (61 lines: 53 frozen + 8 added post-freeze)
- **Totals:** 57/61 floors HIT (93.4%), 34/61 preds HIT (55.7%), 13/61 ceilings HIT (21.3%).
- **Floor Misses (4):** Felton rec yds (5 → 0), Felton rush+rec (5 → 0), Hollins rush+rec (15 → 14), DeVito rush yds (10 → 3).
- **QBs:** Cousins 38/24/266/0 TD/2 INT (vs pred 32/19/200/1/1); DeVito 33/16/163/0 TD/2 INT, 3/3 rush (vs pred 24/15/160/2/0, 4/20 rush).
- **TDs:** Only 1 TD (Mason 3-yd rush, priced 29.4% HIT). Stevenson (53%) and 15 other anytime TDs MISSED (expected 3.97 scorers; Brier 0.0909). All 2+ and 3+ TD No options HIT.

## 4. Root Causes of Wide Misses
1. **Total (−27) & team points:** Efficiency, script, randomness — 13 drives each at 0.77/0.69 pts/drive (modeled 11 drives at 1.81/2.05), 5 turnovers, 13 punts, 1/3 RZ TDs, NE 3.3 yds/play.
2. **DeVito & Stevenson:** Efficiency & script — DeVito 4.9 YPA trailing late (0 TD, 2 INT; "last-2 form" boost failed); Stevenson 13 carries at 2.6 YPC.
3. **Stale role (Jordan Addison):** Started and went 4/60 on 5 targets, but was dropped from MIN Week 14 projections by the window gate (14/38 players dropped with no logging of who/why). Doubtful TE Bartholomew (DNP) stayed projected and TD-priced.
4. **Inactives & Weather:** Official inactives (MIN 9, NE 11) and QB starters matched ESPN. Forecast 37°F, 2 mph wind, 1% rain (no observed post-game weather in feeds).

## 5. Data Audit — Broken, Missing & Stale Items
### P0 — Urgent before Sunday Week 14 kickoff
1. **KC@CIN kickoff time wrong:** Slate has Sun 4:25 PM ET; ESPN has Sun 1:00 PM ET (`kickoff_overrides.json` only has Week 11 entries). Risk: game kicks off before pre-kickoff inactives rebuild and freeze.
2. **Pre-kickoff change filter crashed 3x:** GHA runs `48676989203`, `48681461837`, `48683675019` failed with `FileNotFoundError: /workspace/football/freeze_watch.json`. No late inactive/weather checks ran between freeze and kickoff.
3. **Post-game grader didn't fire:** Fri 3 AM ET `football-grade` cron did not run for Week 14 TNF.
4. **NoCodeBackend `inactives` sync failing silently:** GHA publish run `48675341551` logged 1,334 `Unknown column 'row_key'` errors while exiting green.

### P1 — Freeze integrity & write-up bugs
5. **Window gate / injury filtering:** Active starter Addison dropped without logging; Doubtful Bartholomew kept.
6. **Frozen snapshot & write-ups:** 8 player lines + 16 anytime-TD lines added post-freeze; Stevenson frozen TD lacked step-by-step math; TNF write-ups falsely say QBs aren't ESPN-confirmed; 53 write-ups label UTC time as ET ("Dec 11 12:01 AM ET" for 00:01 UTC).

### P2 — Dashboard lines, 2026 feeds & unwired metrics
7. **Team lines missing from `slate.json`:** Team points, FGs, sacks, yards, half/Q leaders, and yes/no props exist in frozen `THRESHOLDS.md` only.
8. **Missing 2026 feeds & misleading registry:** 2026 NGS, PFR, FTN charting, and participation feeds return 404 / NOT FOUND, yet metric registry still flags `ftn_charting`, `ngs_rush_rec`, `personnel`, and `participation_priors` as applied on partial data.
9. **Unwired metrics & missing inputs:** 7/31 metrics `applied=false` on 100% of lines (`depth_chart_ol_out`, `line_health`, `career_weather_split`, `game_state_split`, `seconds_per_play`, `proe`, `weather_precip`); 3 metrics unapplied on 30/648 lines (`explosive`, `unit_matchup`, `opp_points_allowed`); missing TNF inputs (clean/pressured, blitz, man/zone, TTT, deep accuracy, play-caller/DC tenure, turf splits, roof-retract, observed weather, let-down/look-ahead).
