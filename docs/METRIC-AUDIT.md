# Football IQ metric audit

> **Current state (Dec 4, 2026).** Round 21 is on main. `football/metric_layer.py` is the list of wired inputs. The weekly refit is
> `.github/workflows/football-metrics-r21.yml` (schedule and manual dispatch only; the refit job has no write token; publish copies
> artifacts and runs no repo script). A feature that hurts on earlier weeks is shrunk to x0.25 by that refit. It is not dropped, and
> there is no hit-rate gate. The per-metric table in the committed `backtest/r21/R21_RESULTS.md` is the Nov 30 refit, from before the
> data-gap backfill below. It does not list `ol_pbwr`, `ol_rbwr`, `opp_dl_prwr`, `opp_dl_rswr`, `pers13`, `pers22`, `pers_2te`,
> `pers_2rb`, `pers_3wr`, `opp_zone`, `opp_mid_closed`, or `opp_mid_open`, because the coverage gate had zeroed them. This file does
> not invent weights or out-of-sample error changes for them. The next refit writes those numbers.

## Data gaps James approved (Dec 4, 2026)

Football data only. No betting, lines, odds, or Kalshi. The one-time Wayback fetch runs in the refit (`football/wayback_backfill.py`, `curl --compressed`). It is not a production deploy.

1. **ESPN trench and Sharp snapshots.** `coverage_gate` (`TEAM_MIN_ROWS=160` in `football/free_sources.py`) had one 2026 snapshot, Through Week 12, so completed rows with data were 0 and the features stayed 0. Archives are stored as `{"<season>": {"<asof_week>": {...}}}`. ESPN `asof_week` is the page's "Through Week N". Sharp `asof_week` is the last completed week strictly before the page's `updated` date (2026 week 1 Thursday is Sep 10; a week counts when its Monday is before that date), never the archive capture date. A snapshot is used only for weeks strictly after it. With completed games through week 12, rows = 32 × (12 − earliest asof week). Week 12 alone is 0 rows and stays off. A Dec 4, 2026 run of `football/wayback_backfill.py` (the same command the refit runs) kept these distinct `asof_weeks`: ESPN **6 and 12** (192 completed rows, gate clears); Sharp personnel **1, 2, 5, 6, 10, 12** (352 rows, gate clears); Sharp coverage **2, 3, 7, 8, 9, 12** (320 rows, gate clears). All twelve features clear the row gate: `ol_pbwr`, `ol_rbwr`, `opp_dl_prwr`, `opp_dl_rswr`, `pers13`, `pers22`, `pers_2te`, `pers_2rb`, `pers_3wr`, `opp_zone`, `opp_mid_closed`, `opp_mid_open`. ESPN pages before Through Week 6 (including the Sep 21 and Oct 8 captures) failed `parse_espn_trench` because the PBWR or PRWR ranks were not 1..32 (260 skipped captures, 16 parsed). Those weeks were not stored. The committed `R21_RESULTS.md` (Nov 30) has no out-of-sample absolute-error change, weight, or shrink flag for any of the twelve, because the gate had zeroed them. The existing shrink rule (x0.25 when an earlier-weeks ablation hurt) is unchanged and runs on the next refit.

2. **`opp_rush5`.** Built from `ftn_charting` `n_pass_rushers` for that season, earlier games only, shrunk toward the earlier-weeks league with 150 plays, then blended with the previous season's participation prior `(n * shrunk + 6 * prior) / (n + 6)`. Seasons with no earlier charted game stay on the prior. **Cover 3 and Cover 4 stay on the prior.** Sharp middle-closed is 1-high and middle-open is 2-high. That proxy is labeled in `cover34_proxy` and is not applied (`COVER34_PROXY_ENABLED` is false), because `R21_RESULTS.md` has no out-of-sample gain for it.

3. **`ol_out`.** Completed weeks still use the nflverse injury report (Out/Doubtful), not the game's own snaps. The upcoming week, which had 0 for every week-13 row, uses the current injury report (Out/Doubtful) and a suspension on the ESPN football transaction list until that week is in the nflverse file. A change to the official inactive list, or a suspension / injured-reserve / PUP / release, rebuilds the game only before kickoff, on the existing `_rN_post_inactives` revision path (`football/freeze_watch.py`).

The table under "Honest summary" is the Nov 30, 2026 audit of the publish path at `f6d9e77`, kept so the line-number review stays checkable. Where it says a metric is **no** or **partial**, read `football/metric_layer.py` for the Round 21 input. The three items above are the Dec 4 corrections to that layer.

James asked for a way to verify the model and said he does not trust the scripts. This is a code-and-docs audit of every football metric we have created or scored, and whether it actually moves a published floor (F), prediction (P), or ceiling (C). Betting and Kalshi data are out of scope (hard rule).

Line numbers are for `football-iq` `main` at `f6d9e77` (post-game grader), plus this PR's explanation layer. "Backtested" means a keep/fail result is recorded in `backtest/` or `model_flags.json`.

**Honest summary:** the prediction is mostly the player's own 2026 usage (plays, pass rate, shares, rates), then a short list of modifiers (script, pace, injuries, weather, travel, IQ/3.3, a few score terms). Most published floors and ceilings are a fixed formula of that one prediction, not the player's own distribution. A large set of rulebook items are display-only, not sourced, or were removed after a backtest failed the keep rule. That gap is real, and it is why the dashboard write-ups list "checked but not applied."

Counts below (unique metrics, not every flag; one table row each): **36 used**, **7 partial**, **14 documented but not wired into F/P/C** (57 rows). Of the 36 "used" rows, 5 are gates that decide who or what is listed (snap-count rule, roster gate, Questionable blanking, stale-QB check, venue/roof) rather than numbers that move a line, so about 31 metrics actually move a number.

| metric | stat types affected | used in code | backtested status |
|---|---|---|---|
| Usage / play-by-play rates (plays, pass rate, attempts, YPA, target and carry shares, catch%, yards/target, YPC, points/drive) | all player volume stats; team points | **yes** `football/volume.py` (core path, e.g. 21–23, 58–126, 224–256); `football/gen.py` score base 381–384 | core, kept; share and shrink rules refined in R2/R5/R9/R13 |
| Snap counts (active game = 8+ offensive snaps) | which games enter each player's log (so floors are not padded with zeros) | **yes** `volume.py:32–34`, `active_weeks` | operational rule; not a separate keep test |
| Roster gate (two sources, not Out/Doubtful/IR) | who is listed at all | **yes** `gate.py` / `volume.py:15,100` | operational |
| Injuries and vacated-share redistribution (80% of an out RB's carries; target shares renormalized) | rush att/yds, receptions, rec yds, rush+rec | **yes** `volume.py:175–215` | judgment on the 80% carry split, documented |
| Official inactives cascade (7.3 / 7.4), once both inactive lists are out | team points; pass/rec/rush efficiency (`ieff`, `CIRC_EFF`-style cap) | **yes** `gen.py:225–276,415`; `volume.py:85,118` | rulebook cap one notch (±2 pts, ±12.5% efficiency) |
| Starting-QB notes / 4.4 backup or new starter | pass rate −0.02; QB-specific EPA on team points; own-games-only base | **yes** `volume.py:71`; `gen.py:37,385–391,642` | in live path; returning starters excluded Oct 22 |
| Weather 8.1 (sustained 15+ mph, window gust 25+, or heavy precip) | pass rate −0.02; pass/rec yds −5%; each team score −1 | **yes** `football/wx_rule.py`; `gen.py:309–322,411,593`; `volume.py:73,117,246` | trigger path fixed Nov 26 (QA). **Precipitation effect size is untested** (James OK Nov 26). A missing forecast means the flag does not fire |
| Opponent pace (plays allowed, pass rate faced), shrunk n/(n+3) | team plays, pass rate, hence all volume stats | **yes** `volume.py:59–72` | **kept**, backtest R17 ("pace" improved MAE on tune and holdout) |
| Game script from our projected margin | pass rate (lead half-strength; trail boost W6 K1); RB yards ×1.03 / 0.97 | **yes** `volume.py:69–70,231` | variance fix + W6 review K1 kept |
| Travel 8.2 / circadian (East→West, 8 PM+ ET, 3 zones) | team points (CIRC −1.5, 2nd-half weighted); player efficiency ×0.93 on YPA/YPC/yds per target | **yes** `gen.py:197–214,407–409`; `volume.py:84` | **untested in a 2026 backtest sample** (sources cited in gen.py) |
| Rest differential F14.64 (0.25 pts/day, cap ±1.5) | team points | **yes** `gen.py:401,602` | R17 kept (bye flag no longer double-counted) |
| Home field +1.5 (judgment); division game −0.5 | team points (home team only, not at a neutral site) | **yes** `gen.py:402` | W6 review K1 (was +2.0 in R14); division familiarity REFINE R1 |
| Football IQ audit fade (score ≥ 2) | QB pass yds −10% (and 3.3-style floor-band pull); RB lead-cut −8%; team score −2 / +1 to the other team; check-down 3.7 | **yes** `gen.py:335–358,403–406`; `volume.py:117,223,231` | live; stacked IQ+3.3 cut capped (TNF fix 1, `qb_overlay_cap` 0.15) |
| 3.3 pressure trigger / 4.2 QB decline | completions ×0.98; pass yds pulled toward the floor band (or a 3% cut on decline-only); sack/INT notches; 3.7 check-down | **yes** `gen.py:327–334,542–551`; `volume.py:111–126,223,239–246` | 4.2 path was a bug-fix (Oct 19, "was only printed, never applied"). INT count notch removed in R3 (`no_int_count_notch`) |
| 3.7 check-down under pressure or IQ fade | RB/TE receptions ×1.10; outside WR rec yds ×0.90 | **yes** `volume.py:239–246,258` | rulebook, live |
| 3.5 mobile QB vs a strong rush | QB rush att/yds notch; opponent sacks −1 | **yes** `volume.py:136–138`; `gen.py:543` | only on a true 3.3 trigger, not the 4.2-decline route |
| 7.3 coverage-defender cascade (`mods73.json`) | receptions and rec yds when a named modifier exists | **yes** `volume.py:240–246` | only if `mods73.json` has a sourced entry |
| Points/drive shrink (games/(games+8)) and 9.2 turnover-diff (×0.9, cap ±2) | team points | **yes** `gen.py:381–399` | **kept**, Improve Round 2 |
| INT λ blend (50% rate model, 50% season INTs shrunk to league) | INT line | **yes** `gen.py:551`, `int_model` in `model_flags.json` | **kept**, Improve Round 3 |
| YPA blend 50% season / 50% last 2, then shrunk to league with a 100-attempt prior | pass yds | **yes** `volume.py:115–116` | R13 moved it to 75/25; **Refine R2 put it back to 50/50** (matches rulebook 4.2). The `VOLUME_ALL.md` driver label still reads "75/25 season/L2 per backtest R13" (`volume.py:126`); that label is stale, the code is 50/50 |
| Team plays and pass-rate shrink toward league (2 pseudo-games) | all volume stats | **yes** `volume.py:64–65` | R9 / Refine R2 kept |
| 11.4 two-notch cap (±25% vs the unmodified core median) | any player median the modifiers moved too far | **yes** `volume.py:268–284` | rulebook 11.4 |
| Team receptions / rec yds reconciled to the QB completions / pass-yds prediction | receptions, rec yds, rush+rec | **yes** `volume.py:289–311` | operational (prevents receivers summing past the QB) |
| Published-number calibration (rec yds 0.94, receptions 0.94, rush att 0.95, rush yds 0.91) | those four stats, after reconciliation | **yes** `volume.py:312–323`; `model_flags.json` `publish_calibration` | **kept**, Improve Oct 24 cand 3; fit through week 6, never raises a number |
| Conservative published floor = k × prediction (pass att 0.72, pass yds 0.59, …) | almost every counting stat except Poisson / A2 cases | **yes** `football/thresholds.py:81–142`; k in `model_flags.json` `publish_conservative` (fit through **week 7**) | **kept**, Rounds 3–4, 8. **Not refit after week 7** |
| Poisson floors (receptions tau 0.91, team sacks 0.85, pass TD / INT / FG 0.75) | those count stats | **yes** `thresholds.py:125–152` | R13 / R14 kept |
| A2 per-player receiving-yards floor (14th percentile of his own game log / mean, scaled to the prediction) | rec yds only, if he has ≥3 active games | **yes** `thresholds.py:85–110`; `triplet_lib.py:140–146` | **kept**, R20 (Nov 26). Other stats still use k × prediction |
| Ceiling = prediction + z × √(prediction × s) (s = 10 yards / 1 count) | published ceilings | **yes** `triplet_lib.py:33–43`; z in `publish_triplet` | walk-forward to 85% coverage, fit through the same conservative era |
| Drop a published floor that rounds to 0 | those lines become blanks (except typical INT floors) | **yes** `triplet_lib.py:118–128` | QA Nov 26; stops automatic hits from inflating hit rates |
| Elo total blend (75% model + 25% Elo total, football results only) | team points and game total | **yes** `gen.py:418–430` | **kept**, R13-01 |
| Elo winner / margin blend | published winner and margin only; **player stats and script still use the model margin** | **yes** `thresholds.py:153–155`; `elo_pick.py` | **kept**, Round 8 (winner accuracy 56/89 → 60/89) |
| Venue / roof / dome (indoor games skip 8.1) | weather flag | **yes** `venue_lib.py`; `gen.py:311–322` | operational |
| Short-field edge §2.3 (≥5 yards) | team points +1.5 when it triggers | **yes** `gen.py:414` | rulebook |
| Questionable / pending-inactives blanking | line omitted or blank until inactives | **yes** `thresholds.py` / gate flags | operational |
| Stale-QB check / `qb_reconfirm.py` (PR #50; auto starter swap Dec 5 2026) | which QB is used (hand notes + `notes/week<N>_auto.json`); not a numeric modifier | **yes** (identity / gate) `football/qb_reconfirm.py`, `stale_qb_check.py` | operational, merged |
| F14.17 / F14.26 neutral-state pass rate, 60% last 4 / 40% season | pass rate baseline | **yes** `volume.py:18–23,75` | documented, live |
| Depth charts | **partial** — roster gate and F1 (OL starter out); not full OL/DL/CB matchup adjustments | `gen.py:336–341,511–512` | F1 is in the IQ score; named-mismatch pressure is NOT FOUND |
| Line health (OL hit%/sack%, F1, 3.3 conditions) | **partial** — feeds 3.3 and IQ F1, not a stand-alone yards multiplier | `gen.py:327–341` | live as a trigger, not as a continuous grade |
| Career weather splits (QB EPA in wind; kicker FG% in wind) | **partial** — can stop an 8.1 pass-yds haircut if the QB's windy EPA is not worse; kickers are reported, stadium factor is not applied | `gen.py:641,594–599,495` | multi-season sample, as the rulebook allows |
| Explosive-play rates (F14.36 / 5.4) | **partial** — longest-play line uses opponent explosive rate (`thresholds.py:35,44,76`); **not added to the score** (double-count note in the game file) | display / longest only | not in team points |
| Game-state role splits (rule 5.5) | **partial** — script LEAD/TRAIL on pass rate and RB yards only, not each player's lead/trail target and carry splits | `volume.py:69–70,231` | script terms kept; full 5.5 splits not built |
| People / place / matchup write-ups in the rulebook | **partial** — the game markdown has unit cards and matchup text; only the modifiers in this table move F/P/C | `gen.py` sections 2–8 | narrative, not a second model |
| Officials / referee crews | **no** (display only) | `football/input_metrics.py:98–129`; `gen.py:721` | "no adjustment (crew tendencies not sourced)" |
| Seconds per play, OL continuity, ST penalties, PROE | **no** (display / audit lines unless a caller applies a rule) | `input_metrics.py`; `gen.py:467` | filled when data exists; explicitly not a projection adjustment |
| Opponent pass/run defense quality (YPA, YPC, defensive pts/drive, 3.9 rush-EPA notch, defense sack-rate averaging) | would have been pass/rush/rec/team points | **no** as a continuous term. One exception: the opponent's pass-rush hit%/sack% is one of the four 3.3 trigger conditions (2 needed) and part of IQ F1 (`gen.py:330,340`), so a strong pass rush can switch on 3.3 | **removed in R17** (hurt MAE). **R19-03 failed the keep rule**. Still listed as a gap |
| Opponent points allowed in the team-points model | team points | **no** (only the 25% Elo total blend is opponent-informed) | dropped in R17 |
| Play-caller identity, years calling, DC tenure (F2) | IQ F2 is scored **0** | `gen.py:342,722` | NOT FOUND |
| Personnel grouping matchups (rule 5.3) | featured-player notches | **no** | NOT FOUND (2026 participation / FTN 404) |
| NGS / FTN / PFF: pressure, blitz, coverage, time to throw, TWP | many rulebook notches (3.8 blitz included) | **no** | NOT FOUND (2026 files still 404, re-checked Nov 23) |
| Head-to-head, same personnel | lean on a rematch | **no** | "not evaluated → no H2H lean" `gen.py:722` |
| Situational 8.6 (let-down, look-ahead, revenge, hot-seat) | team points / script | **no**, except division familiarity on home field | "not sourced" `gen.py:722` |
| Stadium kicker adjustment | FG / team points | **no** | "stadium adjustment NOT FOUND" `gen.py:495` |
| QB chemistry / years-together | pass game | **no** | no sourced chemistry metric is wired |
| 3.8 blitz rate | sacks / attempts | **no** | "blitz rate NOT FOUND → no adjustment" `gen.py:523` |
| 3.9 rush-EPA matchup notch | rush yds | **no** | dropped in R17 (`volume.py:230`) |
| Per-player distribution floors (volume `two()`, 20th percentile / mean±0.84 SD) | would have been every floor | **no** for publishing (computed, then replaced by k × prediction, except rec yds A2) | QA Nov 26; R15-02 / R15-10 still queued |
| Anytime-TD model (Round 11) | display label and anytime-TD chance, not F/P/C of counting stats | **partial / display** `td_live.py`; `triplet_lib.py:103–110` | display only unless the slate anytime-TD line is used |

## How floors and ceilings are really made

This is the finding that most often surprises a reader, and it is unchanged on main:

- The **prediction** is player-specific (usage + the modifiers above).
- The **published floor**, for most lines, is `round(k × prediction)` with one k per stat, fitted through week 7 (`thresholds.py`, `publish_conservative`). Pass attempts use k = 0.72 (target hit rate 92%).
- Receiving yards can instead use the A2 game-log floor when the player has enough 2026 games (R20, Nov 26).
- Receptions, sacks, pass TDs, INTs, and FGs use a Poisson rule rather than k.
- The **published ceiling** is `prediction + z × sqrt(prediction × s)` (s = 10 for yards, 1 for counts), fitted to about 85% coverage. Exceptions: a rush + receiving ceiling is raised to at least the player's rush-yards or rec-yards ceiling; a yards line whose prediction rounds to 0 uses the unrounded model number (minimum 5); pass TD / INT / FG ceilings are a Poisson quantile.
- Measured on real publishes (CTO review, Nov 30): the Nov 26 full Week 12 build had 694 lines: 427 floors (62%) from k × prediction, 267 (38%) Poisson, 0 A2. The Nov 29 SNF window had 45 lines: 23 (51%) k × prediction, 15 (33%) Poisson, 7 (16%) A2 (7 of its 8 rec-yds lines). Ceilings: 557 of 694 pure z formula, 65 raised rush + rec, 66 Poisson, 6 zero-prediction.
- The volume model does compute a per-player band (`volume.py:36 two()`), but `VP.pkl` keeps only a floor and median and `thresholds.py` does not publish that floor (QA, Nov 26).

The "▽ floor reached NN%" tag is also one constant per stat (receptions 88%, rec yds 81%, rush yds 77%, rush+rec 74%), not a per-player rate.

## Week 12 note (relevant to MNF CAR @ TB)

The last **full** Week 12 publish in the Nov 29 SNF artifact is still the Nov 26, 2026 1:05 PM ET (America/New_York) build. In that build, weather.gov hourly forecasts were not found, so 8.1 did not move any line. A later 6:45 PM ET MNF window can replace those numbers. Sample write-ups in `docs/samples/` are stamped with that source build.

## What this PR adds (not a model change)

`football/explain.py` writes a deterministic explanation record for every player-stat and for the game total/margin, then templates turn it into the "Why these numbers" text on the dashboard. It does not change floor, prediction, or ceiling. It does not read betting or Kalshi data. The hook is fail-soft: a why-record error cannot fail `thresholds.py` or `export_slate.py`, and this PR does not change `football-publish.yml` or the 6:45 PM ET window.

## CTO review corrections (Nov 30, 2026)

Checked against the code on `main` at `a7a627b`; these were fixed in this PR before merge:

1. **Partial count was 8; the table has 7** (rows: depth charts, line health, career weather splits, explosive plays, game-state splits, people/place write-ups, anytime-TD model). Counts are now 36 / 7 / 14.
2. **YPA blend:** the audit said 75% season / 25% last 2. The code (`volume.py:115`) is 50/50. The model's own driver label is stale and still says 75/25; the write-ups now describe what the code does.
3. **Opponent defense:** "not wired" was too broad. Continuous opponent YPA/YPC/points-allowed terms are not used, but the opponent's pass-rush hit/sack rate can switch on the 3.3 pressure trigger.
4. **Write-up floors and ceilings:** the first draft labelled every receiving-yards floor "k × prediction" even when the A2 game-log floor was used (7 of 8 rec-yds lines in the SNF window showed a k sum that did not equal the floor), and described raised rush + rec ceilings with a formula that did not produce them. `explain.py` now recomputes the formula, and when it does not reproduce the published number it names the rule that did (A2, the rush + rec raise, the zero-prediction rule) or says plainly that it does not know.
5. **Stale text guard:** the dashboard only shows a write-up when its floor / prediction / ceiling equal the numbers on the page; the export prefers the WHY.json next to the PUBLISHED.json it read.

Claims confirmed: most floors are k × prediction and A2 is used only for receiving yards; referee tendencies, personnel matchups, NGS/FTN/PFF, play-caller/DC tenure and QB chemistry are not wired into any number (grep finds only "NOT FOUND" display strings or nothing at all).

