# Agent J Football Metrics & Game Analysis Rulebook
Derived Oct 16 2026 from /workspace/betting/rulebook-v7.md (rules 2.10–2.62) and /workspace/betting/source-docs/ (football-game-metrics.md, data-sources.md, INDEX.md, CROSSCHECK.md, plus the coaching and scouting texts they summarize).
Scope: pure football analysis of NFL and CFB games. It covers no wagering of any kind. Original rule numbers are kept in [brackets].

## 0.0 HARD RULE: no betting data (James, Oct 27 2026, 5:41 AM ET) [NB-1]
- **Never look at or use betting/line data anywhere:** point spreads, game totals, team/implied totals, moneylines, odds, DraftKings or any sportsbook, closing/opening market lines, market win probabilities (nflverse `vegas_wp`), ESPN `pickcenter`/`odds`. This covers models, backtests, baselines, survivor picks, comparisons, grading and messages.
- **Predictions come only from football metrics** (play-by-play, usage, injuries, Elo/ratings built from game results, weather, venue, scheme). "Favorite", "underdog" and "script" always mean OUR projected margin, never a betting spread.
- Enforcement: `market_guard.py` strips the market columns on download (data_refresh.py), on pickle build (stats.py) and on load (gen.py). gen.py stops with `NO-MARKET CHECK FAIL` if any market field reaches the build. Results from any test that used market inputs (Round 12 batches C-script/D/D2/E/F market rows) are INVALID.
- If a source page shows lines or odds, ignore them. Never copy them into notes, files or messages.
- **Bets and slips are betting data too (James, Nov 17 2026) [NB-1b].** Prediction work (reviews, grading, calibration, backtests, improvement rounds) never reviews bet slips, bet legs, which side was bet, slip wins/losses or P&L, not even as a "list of legs" or a case study. Stats are judged only on football data: our frozen projections graded against box scores, across all published lines (review.py, grade.py, prediction_grades). What the trade bot bets is Parlay Bot's business.

## 0. How to use this book
- Read every game layer by layer, for BOTH teams, on offense, defense and special teams.
- Core drivers (the rest adjust them): (1) QB quality and health; (2) pass rush vs pass protection; (3) turnovers; (4) wind and severe weather; (5) key injuries at QB, LT and CB1; (6) rest and travel; (7) coaching and scheme mismatches. [metrics doc]
- Think in chains, not isolated facts. Injury → who replaces him → which matchup changes → which players' projections move. Script → who gains volume, who loses it.
- Modifiers adjust projections. They never create a read on their own. Unless a rule says otherwise, each modifier is capped at **one notch**. A notch is one step on a player's projection band (roughly 10–15% of the median, or one count for sacks, INTs and TDs) or ±2 points on a team score.
- When no rule covers a scenario, decide from the football metrics plus common sense, and write down the reason. [2.31]

---
## 1. Data rules and sources
### 1.1 Sample
- **Current season only** for every matchup, player and team metric. No blending with prior seasons or preseason. Use current-role games only. Strip garbage time, kneels, spikes and four-minute-offense plays from base rates, and opponent-adjust where possible. [metrics doc §1, §14; CROSSCHECK G11]
- **Exception 1, weather:** career weather splits for QBs and kickers (wind, rain, snow, cold, altitude). These need a multi-season sample. [2.11, 2.45]
- **Exception 2, head-to-head:** past meetings within the **last 3 seasons**, and only when the same key players or coordinators are on both sides (a WR vs the same CB, an RB vs the same front or DC, a QB vs the same DC). Use it only with a consistent edge (2+ meetings pointing the same way). It counts as a lean of **at most one notch**, and current-season metrics come first. [2.57]
- Play-caller change: weight only the games the current caller called. [2.49]
- Thin samples: shrink toward the league mean (e.g. kicker make rates, Holman/Osborne-Levine), and state the sample size on every split. [CROSSCHECK G25]
- Stat stability: pressure and pass blocking settle quickly. INT rate, 3rd-down rate and fumble recoveries stay noisy, so regress them (see §9.2). Early-down EPA predicts better than late-down EPA. [metrics doc §14]
- Success rate: label which definition you use. Use nflverse EPA > 0, or the Stoeber rule (4+ yards on 1st & 10, half the distance on other 1st downs and on 2nd down, conversion on 3rd/4th). [CROSSCHECK G10]

### 1.2 Evidence standards
- **Every number carries a source and a time** (e.g. "OL sack% 7.1%, nflverse pbp, pulled Oct 16 14:05 ET").
- Gaps are written **NOT FOUND**. Unconfirmed values, or values from a proxy, are written **[UNVERIFIED]**. Never fill a gap with a guess presented as data.
- **Decisive facts need two sources:** starter status, inactives, QB identity, play-caller identity, weather at kickoff, roof status, and any fact that flips a factor score. With only one source, mark it [UNVERIFIED] and treat it as provisional.
- A judgment call (film or scheme read with no number) is labeled **JUDGMENT** with a one-line reason. JUDGMENT edges count at most ±1 in total in the IQ audit. [2.39]

### 1.3 Sources [data-sources.md]
- Free core: nflverse (pbp, EPA, CPOE, air yards, participation, FTN charting); CollegeFootballData API (college pbp, PPA, havoc, garbage-time filters).
- Other free: Next Gen Stats (separation, time to throw, RYOE, 8+ box rate); rbsdm.com; Pro Football Reference (splits, pressures, blitz, on-target rate); ESPN (QBR, pass-rush and run-stop win rates); OverTheCap/Spotrac.
- Paid if available: FTN/DVOA, PFF, SIS, SumerSports, Sharp Football.
- College: SP+, 247/On3, cfbfastR.
- Injuries, weather, officials: NFL.com Wed–Fri reports, beat reporters on X, weather.gov hourly (gusts and direction), nflpenalties.com, Football Zebras.
- Self-tracked: player-vs-player history, coaching-tree links, revenge spots, stadium quirks, crowd composition.

### 1.4 Timing
- Rebuild the analysis on each injury report (Wed, Thu, Fri, the Friday final statuses, and Sunday-morning updates), then re-check at the **90-minute inactives**. [2.10, 2.22]
- Re-check the weather and roof inside the final 24 hours.

### 1.5 Pre-output roster and injury gate (MANDATORY, added Oct 16 2026 by Agent J)
- Nothing is output until every listed player passes this gate. No exceptions.
- Roster: confirm each player is on the team's CURRENT active roster from two current sources (e.g. ESPN team roster plus the NFL.com/team transactions or depth chart pulled the same day). Check transactions since the last game: releases, trades, IR, practice squad, suspensions. A player who fails or can't be confirmed is removed and his share redistributed.
- Injuries: apply the latest official injury report (and the 90-minute inactives when available). Out/Doubtful/IR players are excluded. Questionable players are flagged.
- Historical stats may only be used for players who pass the gate. Stats from a player's former team count only as context, never as his current team share.
- Print a gate log in every report: players checked, sources plus times, removals, and why.
- DNP-all-week pending rule (added Oct 20 2026): a player who logged DNP on every practice report day of the week (from the practice log, inactives/practice_log.csv) and has NO game designation at any point that week (Out/Doubtful/Questionable) is PENDING. His lines are blank with one reason line ("did not practice all week ... pending official inactives"), he is excluded from first-TD and most-yards picks, and his projected share is still counted for his team. Once his team's official inactives are released: inactive means removed and redistributed; not on the list means he is cleared and gets normal lines. verify.py re-checks this rule independently.
- Per-window inactives rebuild (added Oct 20 2026): about 90 minutes before each kickoff window, run `./run.sh --window <early|1pm|late|snf|mnf|tnf|sat>`. This pulls the official inactives for that window's games only (it fails and publishes nothing if they aren't out yet), re-runs the full game projection for those games (whole game script), keeps every other game's published block byte-for-byte, and must pass gate and verify before anything is published.

---
## 2. Team unit cards (both teams, every game)
Fill one card per unit. Every line carries a value, a source and a time, or NOT FOUND.

### 2.1 Offense card
- Identity: play-caller, years calling, PROE, early-down run rate, neutral-script pass rate, pace (seconds per play), plays per game. [2.49]
- Efficiency: EPA/play (pass and rush), success rate, explosive rate (runs 10+, passes 20+), red-zone TD%, 3rd-down conversion by distance, points per drive. [2.46, 2.42]
- Personnel: grouping usage (11/12/13/21/empty), motion rate, play-action, screen and RPO rates. [2.56]
- Run scheme tag: zone vs gap/power, with a source. [2.62]
- Protection: OL sack% and hit% allowed, continuity, pass-pro back or TE. [2.32, 2.39 F4]
- Weak spot: one concrete sentence (Belichick style, e.g. "RT slow kick-slide vs speed").

### 2.2 Defense card
- Front: style (light/fast vs heavy interior; odd/even/tite), sack%, hit%, pressure rate, pressure without blitzing, blitz rate. [2.32, 2.61]
- Coverage: man/zone rate, base/nickel/dime frequency, primary CB assignments (shadow or fixed sides), slot/nickel defender. [2.40]
- Run D: YPC and EPA allowed by gap or direction, stuff rate, light-box rate. [2.62]
- Explosives allowed (20+ pass, 10+ run), red-zone TD% allowed, takeaways split into forced vs recovered. [2.46, 2.51]
- Funnel check: elite vs the run and weak vs the pass pushes opponent volume to the air, and vice versa. [metrics doc §5]
- Coverage-shell weaknesses [FootballAdvantage]: Cover 1, LBs must cover RB/TE; Cover 2, weak vs the run and underneath; Cover 3, flats, seams and play-action; Cover 4, play-action, short passes and speed; 3-3-5, more time for the QB; 46/5-3/Dime, crossers and short passes; Tampa 2, easy to read without wrinkles.

### 2.3 Special teams card [2.45]
- Kicker FG% at 40–49 and 50+, long made, and career weather/altitude splits (exception allowed). Stadium effects (Soldier Field, Highmark).
- Punter net average and inside-20 rate.
- Kick and punt return average, return TDs, and coverage averages allowed.
- ST penalties, and average starting field position for and against.
- Rules:
  - Short-field edge of 5+ yards: raise that team's scoring and TD projections one notch.
  - Reliable 50+ kicker in a dome or at altitude: project more FG points and a higher team score.
  - Shaky kicker: lower that team's projected points (drives stall into punts or misses).
  - Cap: one notch or ±2 points.

---
## 3. Trenches: OL vs DL and pressure
### 3.1 OL/DL unit grid [2.39 F1]
- For each spot (LT/LG/C/RG/RT): the starter, injury status, backup and his snaps, against the opposing DE/DT/OLB at that spot. Note edge style (speed/bend vs power) against the tackle's weakness, and stunt handling. Lefty QB: flip the blind side.
- Unit rates, current season pbp: OL sack% and hit% allowed vs D sack% and hit%.
- F1 = −1 when: 1+ starter is out or rotating (rookie rotation included); OR OL hit% ≥18% while D hit% ≥18%; OR there is a named mismatch (e.g. an edge rusher vs a tackle in the top 3 for pressures allowed).

### 3.2 Two or more OL starters out [2.29]
- No fixed rule. Judge which spots are out, backup quality, pressure and sack rates, the opposing rush and the QB's pressure splits.
- Usual result: lower the QB's yardage and TD projections, raise the opposing defense's projected sacks and hits, raise INT likelihood, and project more quick game and check-downs.

### 3.3 Pressure-mismatch check (both QBs, every game) [2.32]
- Compute: OL sack% and hit% allowed; the opposing D's sack% and hit%; the QB's last-3-start sack, hit and EPA trend; the QB's EPA on hit vs non-hit dropbacks.
- **Trigger if any 2 of these hold:** OL hit% allowed ≥18% or OL sack% ≥6.5%; opposing D hit% ≥18% or D sack% ≥6.5%; QB took 3+ sacks in 2 of his last 3 starts; QB EPA on hit dropbacks ≤ −0.60.
- When triggered:
  - Lower the QB's yardage projection to its floor band.
  - Remove passing-TD upside (project at or below his median TDs).
  - Raise the opposing defense's projected sacks (2+ in play) and his INT likelihood (1+ in play).
  - Write the expected hit count (hit rate × projected dropbacks).
- Use PFF/NGS pressure rate and turnover-worthy plays when available. Otherwise use the hit-rate proxy and mark it [UNVERIFIED].

### 3.4 Sack and INT count projection [2.34]
- D sack% ≥6.5% AND QB sack% ≥6.5%: project 2+ defensive sacks as a required call.
- QB INT rate ≥3.5% (about 2× league): project 1+ INT as a required call.
- Model counts with Poisson, λ = rate × projected attempts (dropbacks for sacks). Report the probability. [Wong]

### 3.5 QB mobility vs the rush [2.47]
- Both QBs: scramble rate, rush yards per game, designed runs, plus sack and INT rates when pressured or hit.
- Mobile QB (top-third scramble rate or 25+ rush yards a game) vs a strong rush (3.3 triggered): raise his rushing projection and lower the defense's projected sacks one notch.
- Pocket QB vs a strong rush: full fade (3.3 + §10), with sacks and INT as required calls.

### 3.6 Crowd noise vs the visiting OL [2.52]
- Road offense: false starts per game and sack rate on the road vs at home. Home defense: sack and pressure rate at home vs on the road.
- Loud venue (SEA, KC, DEN, MIN, NO, BUF, PHI) or a primetime home crowd, plus a visiting OL already at F1 −1 or a road false-start rate of 1.5+: raise the home defense's projected sacks one notch, lower the visiting QB's ceiling, and project more drive-killing penalties.

### 3.7 Check-down shift under pressure [2.55]
- Each QB: target share by position and air yards when hit vs clean.
- When 3.3 fires, or the IQ score is ≥2 against that offense: raise RB and TE receptions one notch, hold slot receptions, lower deep and outside WR yards one notch. His completions can hold even when his yards drop.

### 3.8 Blitz rate vs QB blitz performance [2.61]
- The defense's blitz rate (PFR advanced, or NOT FOUND) vs the QB's YPA, sack%, INT% and EPA blitzed vs not.
- High-blitz D (top third) vs a QB clearly worse when blitzed: F3 −1, and project more sacks and INT risk.
- High-blitz D vs a QB better when blitzed: keep his yardage ceiling, and add a big-play lean (§5.4).

### 3.9 Run scheme vs run-defense front [2.62]
- Tag the offense's run scheme (zone or gap/power) with a source. For the defense: YPC and EPA allowed by gap or direction, stuff rate, front style, and front injuries (§7.3).
- Scheme fits the weakness (outside zone vs a slow front, power inside vs a light interior): raise the RB's rushing projection one notch. Scheme runs into a strength: lower it one notch.

---
## 4. QB analysis
### 4.1 Core profile [metrics doc §1]
- Clean vs pressured EPA and completion %; vs blitz and 4-man rush; vs man and zone; vs single-high and two-high; time to throw vs the defense's time to pressure; deep accuracy (20+ air yards); CPOE; play-action EPA; turnover-worthy plays over raw INTs; red-zone and 3rd-down efficiency.
- Volume: attempts per game, PROE, neutral pass rate, pace. **Projected yards = projected attempts × YPA.**
- Volatility: game-to-game SD of yards and TDs (sets how wide his floor-to-median gap is).
- Health: throwing hand, arm or shoulder, ankle, ribs; practice trend.

### 4.2 Recent form [2.33]
- Efficiency projection = **50% season + 50% last 2 starts**.
- EPA/dropback fell ≥0.15 across his last 3 starts: flag **QB DECLINING** and apply 3.3 as triggered.

### 4.3 Young or new QB first-spot check [2.59]
- Applies to rookies, first-year starters and backups making a first: first road start, first primetime game, first game vs a top-5 pass D (EPA or sack rate), or first game with a new play-caller.
- Each first = −1 on F3, pushing toward the fade.
- Required calls: opposing D sacks and his INT.
- Project a smaller game plan: quick game, screens, lower aDOT. Completions and short passes hold up better than his yardage ceiling. Track whether the plan expands week to week.
- Don't project from draft pedigree or combine numbers. Use his actual usage. [Park]

### 4.4 Backup QB named starter [2.23]
- Lower that team's passing projections (yards, TDs, explosive passes). Project a run-heavier, shorter game plan and a lower team score.
- Raise the opposing defense's projected sacks and INTs where the pressure data supports it.
- Re-check target distribution: backups usually lean on the RB, the TE and the first read.
- Also stack 4.3 if it applies.

### 4.5 Blitz and scheme vs the QB [2.39 F3, 2.61]
- A blitz-heavy DC with a QB who triggers 3.3/4.2 (declining, or EPA when hit ≤ −0.60) means F3 −1.
- Note what the defense does on early downs vs 3rd down (e.g. Saban model: zone and run-stop early, man plus blitz on 3rd, force the ball short and outside). [Brown]

---
## 5. Skill-position matchups
### 5.1 WR vs CB / coverage [2.40]
- For every relevant WR and TE: the likely primary defender (shadow CB, outside CB, slot/nickel, LB/S for TEs), including secondary injuries and backups.
- Pull each defender's targets, catch rate and yards allowed; the defense's man/zone rate; the receiver's production vs man and vs zone.
- Backup or weak defender on him: raise his projection one notch, and flag him as a likely target hog.
- Top CB shadowing him: lower one notch, and project where the targets shift (TE, slot, RB).
- Player-vs-player history is a tiebreaker only (a small target sample). Weight traits more: speed, press vs off, route type vs coverage weakness. [metrics doc]

### 5.2 Red zone / goal line [2.42, 2.58]
- For TD projections: the player's share of team carries and targets inside the 20, 10 and 5; who took the last 2 games' goal-line snaps (vulture back, big TE, QB sneak); the team's red-zone TD% vs the opponent's red-zone TD% allowed. Use Stoeber tiers: high RZ +20 to +13, low RZ +12 to +4, goal line +3 to +1.
- Inside-5 share under 30%, or a vulture or sneak present: project a low TD likelihood for him.
- Top inside-10 share plus a red-zone mismatch: project him as the likely scorer.
- Short yardage (3rd/4th & 1–2, goal-to-go inside the 3): go rate, conversion rate, run/pass/sneak split, who gets the ball, and the defense's stop rate. Use this to pick the likely scorer. High conversion and go rate vs a weak short-yardage D: raise team points and TD projections one notch.

### 5.3 Personnel grouping matchup [2.56]
- Each offense's grouping usage vs each defense's YPP and EPA allowed against those groupings (nflverse participation, or NOT FOUND).
- Top grouping vs a bottom-third D for that grouping: +1 notch for its featured players (TEs in 12/13, the RB in heavy sets, the slot in 11). Against a top-third D: −1 notch.
- 12 personnel vs nickel favors the run. 11 vs base favors the pass.

### 5.4 Explosive plays [2.46]
- The offense's explosive rate, the defense's explosive rate allowed, and each player's share of yards from explosive plays.
- Player with 40%+ of his yards from explosives vs a defense in the bottom third for explosives allowed: lower his median one notch (boom-bust risk).
- High-volume, low-explosive player vs that same D: keep his projection. He is the stable projection there.
- Explosive offense vs a leaky D: raise one notch, and raise the projected game total.

### 5.5 Game-state role splits [2.44]
- Each key player: snaps, carries, targets and attempts when leading by 7+, within 7, and trailing by 7+.
- Volume drops 30%+ in the likely losing script: tag him **script-dependent** (feeds §9).
- Projected-trailing QB: expect more attempts and completions, even if efficiency drops.
- Check whether the trailing team abandons the run, and whether the leading team's RB gains four-minute carries.

### 5.6 Check-downs
- See 3.7. Pass-catching RB and TE floors rise under pressure. Deep WR medians fall.
- Late, trailing teams should throw 10+ yards or to the sideline, so dump-offs waste clock. Note which receivers are in the two-minute package. [Brown; CROSSCHECK G18]

---
## 6. Coaching
### 6.1 Coordinator audit [2.39 F2]
- The play-caller's years calling; meetings vs this DC (date, points, sacks; head-to-head limits from 1.1 apply); mid-season caller changes.
- F2 = −1 when: a first-year caller, or ≤8 games calling, faces a DC with 5+ years; OR a prior meeting saw the offense score ≤17 or take 4+ sacks.
- Year in system: Year 1 installs are slow, and Year 2 jumps are common. [metrics doc §2]

### 6.2 Play-caller tendencies [2.49]
- PROE, early-down run rate, 4th-down go rate, seconds per play, plays per game (only the current caller's games).
- Pass-heavy and fast (top third in both): +1 notch to QB attempts and yards and the projected total.
- Run-heavy and slow: +1 notch to RB carries; lower the QB's yardage ceiling one notch and the projected total.
- Aggressive on 4th down: more TDs relative to FGs.
- Caller change within the last 3 games: flag it.
- Scripted openers: the first 10–15 plays are pre-planned, at about 50/50 run/pass on 1st down. Don't read early-script tendencies as reactions. [Walsh]

### 6.3 Short-yardage decisions [2.58]
- See 5.2. Note QB-sneak and tush-push efficiency.

### 6.4 Halftime adjustment profile [2.60]
- Points and EPA/play in the 1st vs 2nd half, offense and defense, plus 3rd-quarter margin.
- Pregame: lean on second-half and comeback-dependent projections.
- Live: a trailing team with a strong 2nd-half profile is likely to close the gap. A team that fades after halftime likely loses ground. Flag both in live analysis.

### 6.5 Scheme notes [Brown, Belichick]
- Constraint plays (screens, play-action, draws) punish cheating defenders. Against a much more talented defense, the core is stopped by talent, and constraints play into its hands.
- No-huddle limits defensive substitution and disguise. It works best with an experienced, fast-processing QB.
- Name strengths and weaknesses concretely, not as vague grades.

---
## 7. Injuries
### 7.1 Player-specific injury rules [2.10]
Judge on three things: the injury type and severity (a minor sprain or strain vs a major injury), the body part vs the player's position, and how long he's been out.
- QB with a throwing hand, arm or shoulder injury: sharply lower his passing projections even if he plays (accuracy, velocity, deep rate). Project a smaller game plan and higher INT risk.
- RB with an ankle injury: lower carries, efficiency and explosive-run projections. Project more committee work.
- WR with a hand or ankle injury: lower targets, catch rate and separation projections.
- OL or DL with an ankle, knee, shoulder or elbow injury: treat that lineman as a weakness. Downgrade his unit in the trench grid (pass pro, run blocking or pass rush) and adjust the connected players (QB, RB, opposing rushers).
- Minor sprain or strain, not on the body part his position depends on, with full or limited practice: project normally from the football metrics.
- Returning from extended time out: the football metrics decide (snap counts, role in practice, team usage). There's no automatic discount. Note any snap-count plan.
- Always check the Wed–Fri practice trend and the 90-minute inactives.
- Lingering-injury flags: first season back from an ACL, Achilles returns, high ankle sprains, a center's thumb or hand, shoulder harnesses, sports hernia, walking-boot sightings. [metrics doc §9]

### 7.2 RB/TE pass protection [2.39 F4]
- Who plays passing downs (last 2 games' snap and route share), any injured or new pass-pro back or TE, and free pass-block data.
- F4 = −1 when the primary pass-pro RB is out, the replacement is on the injury report, or a blocking TE is out. Feed this into 3.3 (more hits and sacks).

### 7.3 Defensive injury cascade [2.48]
- For each defender who is out or limited (CB, S, LB, edge, DT): name the backup (depth chart or news) and the offensive players that spot covers or faces.
- Starting coverage defender out with a weaker backup: raise the matched WR, TE or RB one notch. Check whether the defense shifts to more zone.
- Starting pass rusher out: lower that defense's projected sacks one notch, and the opposing QB's ceiling may come back up.
- Safety out: expect more explosives, seams and deep-middle shots.

### 7.4 Offensive cascade
- WR1 out: recompute target distribution (concentration risk), and expect a coverage shift onto the next receiver.
- RB1 out: who gets carries, the goal line and passing downs (F4).
- Gameday inactives: an extra DL or DB active tips the plan.

---
## 8. Environment
### 8.1 Weather [2.11]
- Default: wind of about 15+ mph (gusts matter more than the sustained speed), heavy rain or snow hinders throwing and kicking.
- With bad weather forecast, pull each QB's and kicker's **career** splits in similar conditions (the 1.1 exception) and compare them with his normal splits:
  - They hold up: keep his passing projections.
  - They drop, or there's no meaningful sample: lower his passing and FG projections, raise rushing volume, and lower the projected total.
- Verify retractable-roof status from a primary source. Note stadium orientation and swirl, timing (early vs late rain), cold grip, snow turnover chaos, and dome teams outdoors.
- Maurer found temperature alone isn't significant for totals. Weight wind and precipitation over temperature.

### 8.2 Travel and body clock [2.50]
- Flags (source: the schedule): a West Coast team at a 1 PM ET kickoff, or an East Coast team at a late West Coast kickoff; 2+ time zones on a short week; a third straight road game; an opponent off a bye; a visitor at altitude (Denver).
- Each flag = −1 point to that team's projected margin and a small downward lean on its players. Cap: −3 points or one notch in total.

### 8.3 Crowd [2.52]
- See 3.6.

### 8.4 Surface [2.53]
- Turf or grass, plus any condition report (rain-soaked, re-sodded, torn up).
- Speed receivers and explosive backs: turf vs grass split if the sample allows (otherwise NOT FOUND).
- Fast turf: a small lean up for speed and explosive players.
- Poor or wet grass: favor power runs, lower the projected total, and lower speed and explosive players one notch.

### 8.5 Referee crew [2.41]
- Once the crew is assigned (usually midweek): the referee's penalties per game, offensive holding, DPI and roughing calls (or NOT FOUND).
- Top 20% for holding: more drive-killing penalties and sacks, a lower total, and shorter drives.
- Top 20% for DPI or defensive flags: more passing yards and a higher total.
- Bottom 20% overall: no adjustment except a small lean toward the pass rush.
- Cap: one notch or ±2 points.

### 8.6 Situational spots [2.43]
- Check both teams for: let-down (the game after a big emotional or upset win); look-ahead (the game before a rival or primetime game); revenge (a player or coach facing his former team); division familiarity (the defense sees this offense twice a year); coach-on-the-hot-seat urgency; contract-year starters.
- Each needs a source (news, the schedule or roster history).
- Cap: one notch or ±2 points per player in total. Narratives never clear a projection on their own.

### 8.7 Context and rest [2.39 F6]
- Short rest, travel, altitude, last week's physical toll (OT, or 80+ defensive snaps), and turnover differential over the last 3 games.
- F6 = −1 for a road team on a short week with ≥2 giveaways per game over its last 3 games.

---
## 9. Game script and score projection
### 9.1 Script projection v2 [2.35]
- Margin = the points model (opponent-adjusted EPA, points per drive, projected drives and pace), adjusted by:
  - offensive EPA rank (cap ±3 pts);
  - turnover differential over the last 3 games (regressed per 9.2);
  - QB form (4.2).
- Then add the IQ audit shift (§10), travel (8.2) and the capped modifiers.
- Team score = projected drives × points per drive (from both offense vs defense). Total = sum. Show both team scores.
- Tag each projection that depends on game flow (RB 70+ rush, TD scorers, team score, QB TDs, WR/TE above median) **LEAD / TRAIL / NEUTRAL**.
- Write a **"If the script flips"** line: what each script-tagged projection becomes if the other team leads.
- Low-confidence flag: when the margin is under 7 points, don't stack several projections that all need the same script. Present both scripts.
- Blowout check: starters pulled, backups playing late, star volume capped.

### 9.2 Turnover luck regression [2.51]
- Both teams: fumble recovery % (the norm is about 50%), and takeaways per game vs the defense's pressure and passes defended.
- QBs: INTs vs dropped INTs and turnover-worthy plays (or NOT FOUND; use INT rate plus passes defended against him).
- Recovery rate 15+ points from 50%, or INTs well below his risky-throw level: regress halfway toward the norm for INT projections, takeaway assumptions and the script margin.

### 9.3 Two-minute drill / end of half [2.54]
- Points and yards per game in the last 2:00 of each half; the QB's attempts and yards in those windows; the defense's yards and points allowed in them. Split before-half vs end-of-game. [Stoeber]
- Top-third 2-minute offense vs a bottom-third 2-minute D: +1 notch to QB yards and attempts and the total. Reverse matchup: a small lean down.
- Cap: one notch or ±2 points. Note the double-score threat (end of the 1st half plus the opening drive of the 2nd).

### 9.4 Possession count
- Pace × both teams' plays per game sets the drive count. College clock rules (the clock stops on first downs only in the final 2 minutes) change possessions. NFL OT: both teams possess, 10 minutes, ties possible.

---
## 10. Football IQ audit scorecard [2.39] (mandatory, both offenses)
Score each factor −1 (favors the defense), 0, or +1 (favors the offense), with data and a source. Gaps are NOT FOUND. JUDGMENT counts at most ±1 in total.

| # | Factor | Measure | −1 (favors D) when |
|---|---|---|---|
| F1 | OL vs DL unit grid | Per spot: starter, status, backup and snaps vs the opposing rusher; OL sack%/hit% allowed vs D sack%/hit% | 1+ starter out or rotating (incl. a rookie), OR OL hit% ≥18% while D hit% ≥18%, OR a named mismatch |
| F2 | Coordinator familiarity / experience | Caller's years, meetings vs this DC, mid-season changes | First-year or ≤8-game caller vs a 5+ year DC, OR a prior meeting with ≤17 pts / 4+ sacks |
| F3 | Defensive scheme vs QB weakness | DC blitz/pressure tendency vs the QB's last-3 sack%, INT%, EPA when hit; young-QB firsts (4.3); blitz splits (3.8) | Blitz-heavy DC AND the QB triggers 3.3/4.2; each 4.3 first adds −1 |
| F4 | RB/TE pass protection | Passing-down snap and route share, injuries, pass-block data | Primary pass-pro RB out, replacement injured, or a blocking TE out |
| F5 | Ex-player / coach system knowledge | Defenders or coaches who left the opponent's current system within 2 seasons, same caller or scheme | A link exists (JUDGMENT, cap ±1) |
| F6 | Script/rest context | Short rest, travel, altitude, giveaways over the last 3 games | Road short-week team with ≥2 giveaways/g over its last 3 |

**Defense advantage = number of −1s minus number of +1s.**

How the score moves projections:
- **≥2, FADE:**
  - Lower the QB's yards by 10% from the median and treat his floor as the realistic outcome.
  - Remove passing-TD upside.
  - Lower that team's ceiling projections (RB 70+ rush, TD scorers, team score). Cut them further if they need a LEAD script.
  - Required calls: opposing D 2+ sacks and QB 1+ INT (Poisson, 3.4).
  - Shift the margin 3 points toward the defense's team.
  - Apply the check-down shift (3.7).
- **≥3, STRONG FADE:** all of the above, plus lower script-dependent RB carries (the team will likely trail). Project higher QB attempts (trailing volume) even while yards per attempt fall. List both defenses' sack and takeaway projections.
- **≤ −2, favors the offense:** raise the QB's or WR1's yardage projection one notch. Do not project an elevated sack count for that defense.
- Output: a 6-row grid per offense, the score, the trigger fired, and the projections changed (raised, lowered, by how much).

Worked example (retro, TNF SEA @ DEN): SEA F1 −1 (RG rotation, both hit rates ≥18%); F2 −1 (Fleury in year 1 vs Joseph); F3 −1 (Darnold EPA when hit −0.90 vs a pressure-heavy DC); F4 −1 (Charbonnet out, Holani injured as the pass-pro back); F5 0; F6 −1 (8 giveaways in 3 games, road short week). Score −5 → strong fade. Actual: 5 sacks, 2 INT, 14 points.

---
## 11. Player projection method
### 11.1 Inputs
- Volume first: snaps, routes, target share, carries, attempts. Then efficiency (YPA, YPC, YPRR, catch rate), adjusted for opponent and matchup. Then the capped modifiers.
- Recent-form weighting: QBs use 50% season / 50% last 2 starts (4.2). Other players use the current season, with the last 3 games weighted more where the role has changed (snap or target trend), without overreacting. Use current-role games only.

### 11.2 Two methods, take the lower [2.14b]
For each player stat, run both:
- (a) **Hit-rate method:** his current-season game-by-game distribution at the threshold in question (how often he reached X), adjusted for this matchup.
- (b) **Matchup-mean method:** a projected matchup mean, with his current-season game-to-game variance applied (normal or Poisson for counts).
- Report the **lower** of the two as the confidence estimate.

### 11.3 Outputs per player
- **Floor** (about the 20th–25th percentile, the outcome that holds in a bad script), **median**, and **ceiling** (about the 80th percentile, only with a script tag).
- State which script tag applies, the modifiers applied (each with its rule number and size), and the "if the script flips" value.
- Floors are more reliable than ceilings. Lean conclusions on floors and medians, and treat ceilings and TDs as low-confidence (2026 backtest: floors 32/33, ceilings and TDs 5/17). [2.37]
- Count stats (sacks, INTs, FGs, TDs): Poisson with λ = rate × projected opportunities.
- No minimum sample is required, but state the sample and widen the band when it's thin. [2.14c]

### 11.4 Modifier budget
- Each modifier is capped as its rule says (usually one notch). Total modifier movement on one player beyond the core matchup is ideally no more than two notches. Document each step so it can be graded.

---
## 12. Post-game review
- Grade every read against the outcome, using box score and pbp, with a source and a time:
  - Each player projection: actual vs floor, median and ceiling (did it land in the band?).
  - Team scores and the margin vs projection. Did the script tag hold (LEAD/TRAIL)?
  - Each IQ factor that was flagged: did it show up (sacks, hits, INTs, pressure source, check-down share)?
  - The 3.3 trigger: projected vs actual hits and sacks.
  - Each modifier (weather, travel, refs, surface, crowd): did it move the result the way it was supposed to?
  - Injury chains: did the backup and target shifts happen as projected?
- Write one line per miss: "missed because ___". Separate bad reads from variance (a tipped INT, a fumble bounce).
- Track hit rates by read type and by factor in a review log (e.g. `category=football-iq`), plus calibration (stated confidence vs actual frequency). Change no rule from a handful of games. Flag a factor only after a meaningful sample, and say how big the sample is.

---
## 13. Output template: game analysis report
```
# [AWAY] @ [HOME], [date], [kickoff ET], [venue, surface, roof]
Data pulled: [time ET]. Status sources: [report + 90-min inactives, time]

## 1. Snapshot
Projected score: AWAY xx – HOME xx (margin x, total xx). Script: [LEAD/TRAIL for whom], confidence [low/med/high]
Core drivers this game (top 3): ...

## 2. Unit cards (both teams)
AWAY offense | AWAY defense | AWAY special teams
HOME offense | HOME defense | HOME special teams
(each line: metric = value [source, time] or NOT FOUND)

## 3. Trenches
OL/DL grid per spot (both sides) | pressure check 3.3: TRIGGERED/NO (conditions met) | expected hits
Mobility 3.6 | crowd 3.6 | blitz 3.8 | run scheme vs front 3.9 | check-down 3.7

## 4. QBs
Form 4.2 (season / last-2 / trend) | young-QB firsts 4.3 | backup 4.4 | sacks/INT Poisson 3.4

## 5. Skill matchups
One line per key WR/TE: defender, coverage, notch change
Red zone/goal line 5.2 | personnel 5.3 | explosives 5.4 | game-state splits 5.5

## 6. Coaching
Coordinator audit F2 | caller tendencies 6.2 | short yardage 6.3 | halftime 6.4

## 7. Injuries and cascades
One line per injured player: injury, position fit, practice trend, replacement, chain effect

## 8. Environment
Weather (+ career splits) | travel | crowd | surface | refs | situational spots

## 9. Script and score
Margin build: base, EPA, turnovers (regressed 9.2), QB form, IQ shift, travel, modifiers
Two-minute 9.3 | if the script flips: ...

## 10. Football IQ audit
6-row grid per offense, score, trigger, projections changed

## 11. Player projections
| Player | Stat | Floor | Median | Ceiling | Method a | Method b | Lower | Script tag | Modifiers [rules] |

## 12. Gaps and caveats
NOT FOUND / [UNVERIFIED] list; single-source decisive facts; JUDGMENT calls

## 13. Post-game (fill after the game)
Actual vs projection per line; factor grades; misses with reasons
```

---
## 14. Source-review additions (Oct 16 2026, see football-source-notes.md)
### 14.1 Charting conventions [new rules F14.1-F14.4]
- **F14.1** Down & distance groups are relative to the team: short = their strong-run zone, medium ≈ 50/50, long = their strong-pass zone. Calibrate per team; don't use fixed yardages. [Stoeber pp.27-28]
- **F14.2** Previous-play tendency: split 2nd-down calls by the 1st-down play type and its result (failed run vs failed pass). [Stoeber p.28]
- **F14.3** Field zones: coming out (-1 to -15), open (-16 to -49), plus (+50 to +36), fringe (+35 to +21), high RZ (+20 to +13), low RZ (+12 to +4), GL (+3 to +1). Report red-zone tendencies split into high and low RZ. [Stoeber p.31]
- **F14.4** SY = 3rd/4th & 1-2; GL = +3 and in. Tag whether the offense used heavy personnel. [Stoeber pp.32-33]
### 14.2 Offense structure [F14.5-F14.6] (add to §6.5)
- **F14.5** Constraint theory: separate the core plays from the constraints (screens, PA, bubble, draw, boot). A high constraint share means the opponent defense is cheating. If the opponent is simply more talented, expect constraints to fail too, so don't credit them. JUDGMENT label. [Brown, "Constraint Theory of Offense"]
- **F14.6** Openers: most offenses script 10-15 opening plays, so the first-quarter tendency differs from in-game adjustment. Chart scripted-opener tendencies separately from the rest of the game. [Walsh/Billick pp.228-230]
### 14.3 Trenches [F14.7-F14.8] (add to §3)
- **F14.7** Protection: identify the slide direction (Ralph/Lester) and Mike ID. Pressure aimed at the non-slide side tests the RB/TE; pair this with §7.2. [FootballPlaybooks.net line calls]
- **F14.8** Front type: in one-gap fronts (e.g. 4-3), each defender owns a gap. Misdirection and counters gain value against them, and 8-man boxes concede coverage. [FootballAdvantage ~lines 1790, 2100-2520]
### 14.4 Personnel evaluation [F14.9]
- **F14.9** Don't use Combine measurables to project QBs; they explained <5% of draft-order variance. [Park, line 443]
### 14.5 Scheme reads from Brown, Essential Smart Football (full read) [F14.10-F14.16]
- **F14.10** Shell-to-box arithmetic: against two-high safeties plus a run-threat QB (and constraints that force WRs to be covered), the offense has a box numbers edge, so expect run/option. Against one-high, no box edge: expect passes into 1-on-1s. Against zero safeties, expect a blitz and deep shots. Chart offense run/pass by defensive shell. [Brown 000:192-214, 000:266-272]
- **F14.11** Classify 5-man pressure by the coverage behind it. A fire zone (rush 5, drop 6, 3-deep/3-under) is "safe pressure" that rarely gives up an immediate TD. A man blitz is boom-or-bust. QBs who throw hot to where the blitz came from are exposed to zone-blitz INTs. Tag zone-blitz rate and QB results vs zone blitz separately from vs man blitz. [Brown 001:62-108, 003:215-285, 006:228-235]
- **F14.12** In Cover 4/quarters, the safeties are run defenders: the playside safety has force, the backside safety has cutback/boot. Many of the biggest runs are cutbacks after overpursuit, so test the backside-safety tackling vs cutback/boot-heavy run games. [Brown 004:63-93, 003:157-182]
- **F14.13** Predictability tax: an offense locked into one personnel group with static 6-man protection invites designed pressure (zone blitz killed the NFL run-and-shoot; Ryan vs NE 3WR spread). Multi-role TEs/backs restore leverage. Flag personnel-group concentration and pair with §7.2. [Brown 003:33-61, 004:175-184]
- **F14.14** Late-game clock audit (final 30 s ≈ 90% of clock issues): a spike costs a down and ~1 s, so grade unforced spikes negative. Dump-offs short of the sticks/away from the sideline waste time. A late sack is a QB error (throw it away). Saving timeouts for 1st & goal inside the 10 or for two-score deficits is correct. In the NFL a timeout after a 1st down saves ~10-20 s. [Brown 005:210-006:56]
- **F14.15** No-huddle/tempo: up-tempo limits defensive substitution and disguise, so expect simpler defensive looks and more QB checks. The offense also can't substitute, so tempo value depends on versatile personnel. [Brown 006:77-138, 008:147-150]
- **F14.16** Front technique: tag DL as one-gap (attack gaps) or two-gap (control blockers). Option/read plays beat two-gappers (unblocked defenders can't be controlled), and misdirection beats one-gap (F14.8). Hybrid fronts can be 3-4 on one side and 4-3 on the other in the same snap. [Brown 009:39-199, 001:137-143]
### 14.6 Charting and tendency rules from Stoeber, Football Game Analysis (full read) [F14.17-F14.23]
- **F14.17** Score-state filter: estimate a team's base tendency only from non-extreme score states, and tag 2-minute (2H/2G), 4-minute, and fast-tempo snaps separately. NFL 2008-11 baseline: 58.3% pass overall, 58.7% within ±3, 66.9% when down 4-7, 72.9% when down 8+, 50.6% when up 4-7, 43.8% when up 8+ (56.2% run). [Stoeber pp.36-38, Table 3-5]
- **F14.18** Personnel prior: more RBs+TEs = more run (0-RB groups count as 0). NFL 2011: 10 = 87.1% pass, 11 = 76.4%, 20 = 66.1%, 12 = 58.6% pass, 21 = 55.4% run, 22 = 65.0% run. Usage: 11 = 40.3%, 12 = 21.6%, 21 = 18.6%. These are 2011 numbers; use them only as a prior and recalibrate on current team data. [Stoeber pp.42-44, Charts 4-3, 4-5]
- **F14.19** Play success (win/loss) standard: 1st & 10 = 4+ yd; other 1st downs and all 2nd downs = half the distance; 3rd/4th = conversion. Allow documented manual overrides (e.g. a gain into FG range). [Stoeber pp.105-106]
- **F14.20** Hidden-tendency situations to split out: 2nd down by the 1st-down play type and result; first 1st & 10 after crossing the +50 and the +25; the play after a timeout; sudden change (series begins on FM/IN); the play after a sack or TFL; the first 3 series. [Stoeber pp.28, 36-39]
- **F14.21** Chart the designed hole and play, not where the runner bounced. The design is what repeats when the play is called again. Tag sideline "check-with-me" changes separately from QB audibles. [Stoeber pp.71, 80, 96]
- **F14.22** Opponents typically break down a team's last 4-6 games, so weight recent-window tendencies (self-scout breaks, new wrinkles) over season totals, and track in game how far the opponent drifts from its charted tendencies. [Stoeber pp.124-126]
- **F14.23** Tactical data (computer tendencies) misses technical tells. Add a film-only checklist per position, e.g. QB ball carriage (strip-sack risk), WR stance/foot by route, body-language run/pass tips, press-release type, routes on motion and on 3rd down. JUDGMENT label. [Stoeber pp.11-12, 138-139]
### 14.7 Personnel evaluation from Park (full read) [F14.24]
- **F14.24** Combine weighting by position: QB general drills are near-useless (<5% of draft-order variance, F14.9). For WRs, the 40 predicts whether a player gets drafted (~93% drafted if <4.41 vs ~25% if >4.62) but not career production among drafted WRs, so don't upgrade a WR on 40 time. For RBs, the 40 relates to both draft status (85% vs 30%) and career YPG, so speed is a legitimate RB input. Draft slot itself correlates with performance (r < -0.5 QB/WR, < -0.6 RB). Sample is 2000-2010 Combines; label the result as a prior. [Park pp.6, 9-12]
### 14.8 Protection-call audit from FootballPlaybooks.net (full read) [F14.25]
- **F14.25** On a pressure snap, ask which side the call declared "free man out" or "stay/no threat backside" (Rose/Lou-Stay). Pressure that arrives on the declared no-threat side, or a second-level rusher the RB was assigned to ("Solid"), points to a protection-ID bust rather than a 1-on-1 loss. Chart it under F14.7, not as an individual OL loss. Source is a lower-level playbook, so the terms are generic and NFL teams' names will differ. JUDGMENT label. [FootballPlaybooks.net 000:147-232]
### 14.9 Walsh/Billick, Finding the Winning Edge (full read, chunks 000-036) [F14.26-F14.48]
Cites are book pages from the "Page N" markers. Benchmarks are from the book's era (1990s NFL); use them as priors and recalibrate on current data.
- **F14.26** Weighting windows (from D1): weight the last 3-4 games for scheme and play-calling reads, and use the full season for pressure/blitz tendencies, which change more slowly. For key games, use a four-game study instead of three. Pairs with F14.22. [Walsh/Billick p.95, 366]
- **F14.27** Report filter (from D2): reports should flag only what changes a decision, not every tendency. [Walsh/Billick p.94]
- **F14.28** Defensive priorities (from D3): rate a defense first on pass coverage and pocket collapse, then on run stops. In doubt, assume pass. Defensive tendencies matter more to a game plan than offensive ones. [Walsh/Billick p.99, 134-136, 309-312]
- **F14.29** Personnel-change discount (from D4): discount prior-season form when a unit has turned over. In free agency, units often have 3-4 new starters. Also discount it for new QBs and rookies. A new QB brought in as a quick fix during a losing streak is a temporary distraction, not a fix. [Walsh/Billick p.153-155, 163-166, 346, 360]
- **F14.30** Combine numbers only at the extremes (from D5): measurables matter only at the extremes. Workout criteria favor functional speed, injury history, and how a player throws/blocks/runs routes when fatigued or in a live drill. Consistent with F14.9 and F14.24. [Walsh/Billick p.115-119, 123, 483-487]
- **F14.31** Injury and workload tells (from D6): watch the book's injury tells. Workhorse-back overuse wears backs down. Minor muscle pulls early in the season are a major distraction. A right-handed QB scrambling to his left risks a shoulder injury. Preseason carries QB injury risk. [Walsh/Billick p.76, 120, 123, 138, 288, 306, 375-378, 479]
- **F14.32** Parity and progress (from D7): the league is built for parity, so a W-L record near .500 says little. Progress shows in point differential and unit rankings before it shows in W-L (1979-80 49ers: offense went from 28th to 6th). During a losing streak, units rarely collapse all at once, so find the unit that actually broke. After a title season, expect staff losses, holdouts, reckless drafts, and lifestyle distractions. There is no correlation between salary and success; the top 10 players took 51% of the cap. JUDGMENT label for the post-title effect. [Walsh/Billick p.45-46, 50, 98-99, 340, 343, 349-353, 396, 402-403, 481-482]
- **F14.33** Late-season and eliminated teams (from D8): motivation shifts late in the season, and eliminated teams change their profile (young players, experiments), so down-weight their late tape as a guide to the next season. After a huge emotional win, players may need rest. JUDGMENT label. [Walsh/Billick p.160, 363, 368]
- **F14.34** Scheme follows personnel (from D9): read a scheme as a product of its personnel. When key personnel change, expect the scheme to change too. Extreme offenses (all-pass or all-run) leave their own defense underprepared in practice. [Walsh/Billick p.124-127, 131, 140-141, 306]
- **F14.35** Down efficiency: 65-75% of first downs come on 1st/2nd down, so judge offenses first on 1st-down efficiency (4+ yards on 1st down; matches F14.19) and treat 3rd-down conversion rate as secondary. Only 15-20% of drives reach 10+ plays, so offenses that rely on long drives are fragile. [Walsh/Billick p.217-218]
- **F14.36** Explosive plays: 20+ yards = explosive. A +2 explosive-play margin won 80-85% of the time. Track the explosive margin per game for both sides. [Walsh/Billick p.217]
- **F14.37** Third-down baselines: long (7+) 20-25%, medium (2-6) 45-50%, short (1 or less) 80-85%, with 12-14 third downs a game. Judge a 3rd-down rate against the team's distance mix, not the raw rate. Game-plan sheets group them as short 2-4, medium 5-7, long 8-11. [Walsh/Billick p.218, 277]
- **F14.38** Red zone: about 3 trips a game, scoring 80-85% of the time. Defenses favor four-across zone in the red zone, rarely blitz back-to-back between the 15 and the 25, and stay in base fronts between the 10 and the 15. Offenses plan in 10-yard bands (the sheet uses 5-yard bands). Chart red-zone calls by band (pairs with F14.3). [Walsh/Billick p.219-220, 277]
- **F14.39** Goal line and 2-point: about 3 goal-line snaps a game, about 50% passes; 1st-and-goal about 2 times a game. Two-point tries are rare (1-2 a year in the book's era), so treat any 2-point tendency as a tiny sample. [Walsh/Billick p.219-220]
- **F14.40** Reactive situations: split out the book's reactive-situation list (offense and defense side) as separate tendency buckets, alongside F14.20. Scripted openers: 10-15 plays, about 50-50 run/pass on first down (F14.6). The book plans defense around 5 situations, with 3rd-and-3 as the "awkward possession down". [Walsh/Billick p.228-229, 309]
- **F14.41** Blitz response: a plan carries 2-3 blitz-beaters meant to "hurt it big", so grade an offense on whether it makes blitzes pay, not just on whether it survives them. To force a hot throw against a 5/6-man protection with a dual read, a defense usually has to bring 7. Blitz plans get re-prepared mid-season. Pairs with F14.11. [Walsh/Billick p.221, 302, 327-328]
- **F14.42** Protection breadth: the protection package shows how full the passing game is. A thin set of protections limits the offense and invites pressure (F14.13, F14.25). [Walsh/Billick p.300-302]
- **F14.43** Play-pass and drop timing: play-pass works best against run-aggressive defenses and when built off the offense's most-used run. Drop times: 3/5/7 steps = 0.7/1.2/1.5 seconds. Judge 3-step passes by yards gained, not completion ease. Motion forces a defense to show its coverage. [Walsh/Billick p.285, 294-295, 298]
- **F14.44** Matchup targets: on 3rd down, study the opponent's 3rd and 4th corners against our WR2/WR3. A formation is valid only if the defense reacts to it as predicted, so check the reaction on film. [Walsh/Billick p.303-304]
- **F14.45** Scramble and passing-stat audit: about 1 in 5 dropbacks becomes a scramble, so chart scramble outcomes. Yards per attempt or completion % alone don't show a play's value. The book calls the passer rating not meaningful for rating QBs and suggests a sack-adjusted version for rating plays. Its Table 15-1 formula is garbled in our copy, so don't reproduce it. [Walsh/Billick p.305, 361-362]
- **F14.46** Weakness types: schematic weaknesses are inherent to a scheme and can't be fixed, unlike personnel or strategy weaknesses, so expect them to persist and to be attacked. Offenses keep a productive tendency until the opponent stops it, so don't predict a self-scout break before the defense has stopped it. Defenses aim to take away the opponent's best. Prevent defense is the most poorly coached category. Big fumbles tend to come at the end of big plays. [Walsh/Billick p.293, 307, 311-315]
- **F14.47** Late-game decisions and clock: late losses usually come from coaching decisions (examples: CHI blitz, NYJ incompletions, OAK coverage), while media blame the players. Grade the final possessions as coaching calls. Clock math: a play that stays in bounds takes 35+ seconds; each first down takes 90+ seconds; the FG unit needs about 15 seconds; a spike takes 10-20 seconds. Pairs with F14.14. [Walsh/Billick p.222-226, 317-320]
- **F14.48** Coaching-behavior tells: initial-impression bias. Fear makes coaches turn conservative or desperate. Over-preparation leads to staleness (1987 MIN playoff loss). A new play installed in one week rarely works. Opponents carry about 63 offensive plays a game (about 1,000 a season). Outside labels of who "should" win come from others with a separate agenda; ignore them in analysis. Preseason results aren't predictive (first units play about 20 plays). Road conditions (altitude, heat, noise) and the halftime contingency list (wind, rain, mismatches, injuries) are context, not ratings. JUDGMENT label. [Walsh/Billick p.232, 235, 237, 256, 272, 275-276, 320, 333, 368, 371-378]
### 14.10 FootballAdvantage, Ultimate Guide to Football Defense (full read, chunks 000-012) [F14.49-F14.50]
Low-authority source: a promotional 250-page booklet aimed mostly at youth/HS coaches, with no data. Use it for vocabulary and textbook stress points only. Notes: football-knowledge/footballadvantage-reading-progress.md.
- **F14.49** Coverage/front stress map (textbook priors, JUDGMENT label): when you tag a defense's base call, check the offense's plan against the booklet's stated weak points. Cover 1: spread/extra-WR personnel; LBs who must cover (p.5). Cover 2: runs (LBs' first step is back) and underneath crossers; mainly a long-yardage call (p.20-22). Cover 3: play-action, and short completions under bailing CBs that add up to long drives; 3-4 verticals take away FS help (p.38, 47). Cover 4: PA (safeties read first), stop/curl/cross under off CBs (p.53). Nickel: with no blitz, six blockers (incl. TE) vs six box defenders, so the run gets more room (p.220). Dime: early-down runs vs spread and middle crossers (p.205). 46, 3-3-5, 4-2-5: they live on pressure; without it, 3-DB or 1-on-1 coverage gets exposed, and quick passes are the usual answer (p.70, 156, 166, 189). Confirm on film; these are priors, not findings. [FootballAdvantage pp.5, 20-22, 38, 47, 53, 70, 156, 166, 189, 205, 220]
- **F14.50** Source conflict, prefer Brown: the booklet calls the 3-4 a one-gap defense (p.103) and has the Tampa 2 Mike dropping about 7 yards (p.245). Brown describes the 3-4 as two-gap and the Tampa 2 MLB drop as 15-18 yards. Use Brown's versions (F14.10-F14.16) and don't cite the booklet for gap-scheme or depth claims. [FootballAdvantage p.103, 245; Brown 001:137-155, 008:4-17, 009:39-54]
### 14.11 ASEP/Ash, Coaching Football Technical & Tactical Skills (READ IN FULL, chunks 000-053 of 54) [F14.51-F14.52; continued in 14.15: F14.67-F14.82]
Coaching-instruction text. Notes and position: football-knowledge/asep-ash-reading-progress.md.
- **F14.51** Grade process, not just result: when grading a player or unit from film, score the components (assignment, technique, decision) for every opportunity, whether or not the ball came his way. Example: a WR on crossing routes is graded on man/zone recognition even when not targeted. Add hidden stats: knockdowns, yards after the first tackler, pass breakups, QB hurries. A good result with bad technique is still a minus, and a good process with a bad result is not. Use this to keep small-sample box-score outcomes from overriding film grades. [Asep/Ash pp.15-16]
- **F14.52** Unblocked-defender arithmetic and stance tells: the ball carrier can't block, so a run is 10 blockers vs 11 and the runner must beat at least one unblocked defender. A handoff with no QB fake or read leaves two unblocked defenders. So credit offenses whose QB run threat or fakes hold a defender (consistent with Brown 000:266-272). For defensive charting, lineman stance tells (forward lean or a heavy down hand = run, a light hand = pass set, leaning = direction) are a legitimate film checklist item (add to F14.23). [Asep/Ash pp.3, 25]
### 14.12 Belichick, Football Scouting Methods (Bookey SUMMARY, full read, chunks 000-006) [F14.53-F14.55]
A third-party summary of a 1962 college scouting manual. Use the attributed quotes for exact claims. The Q&A sections are Bookey's paraphrase and carry low authority. Notes: football-knowledge/belichick-reading-progress.md.
- **F14.53** Read the defense in a fixed order: get the "defensive count" first. Look at the secondary shell (two-deep vs three-deep), then at the front relative to the guards and tackles (whether the guards are covered), and only then name the whole defense. Against an unbalanced line, use the middle lineman as the apex, not the center. For an unrecognizable front, work from the outside men in. Treat short-yardage fronts as separate looks and chart them in detail the first time they appear. For stunts and blitzes, chart them by situation (down-and-distance, field position): you usually can't predict the exact snap, but "you can recognize certain situations when that team will stunt". This adds to the F14.17-F14.23 charting rules. [Belichick summary ch5, ch7; quotes pp.83-106, 126-142; chunks 001-002, 004]
- **F14.54** Tendency report layout and self-scout: build opponent offense reports in this order: (1) play distribution by formation, (2) down-and-yardage tendencies, (3) runs, (4) passes. Identify the core plays from what is called in tough situations. Rebuild a composite of all games to date after each new game, and finish the report while it's fresh. Drop any stat you can't act on ("If we can't do anything about it, don't bother me with needless statistics", consistent with the Walsh report filter F14.27). Self-scout the same way: backs' first steps and alignment, which back is the key in each formation, hash-mark tendencies, and formation distribution with gains. [Belichick summary ch9-11; quotes pp.166-200, 201-234; chunks 001-003]
- **F14.55** Matchup priors from the scouting manual: "Be strong against a team's strength... If they do beat you, make them do it with something that they haven't shown before". Weaknesses in the deep backs "can be exploited for long gains or touchdowns more easily than a weakness in play at any other position", so rank secondary weaknesses first in matchup notes (consistent with Walsh's coverage priority, F14.28). State player weaknesses in specific, play-type terms (e.g. "strong but not agile, so vulnerable to draws"), not vague grades. Pregame warm-ups are a legitimate source for kicker range, snapper quality and injury signs. [Belichick summary ch6-7; quotes pp.9-23, 107-125; chunks 000-002]
### 14.13 Banking on Football (Newman) - NFL non-betting parts (full read of assigned scope, chunks 000-011; betting chapters skipped) [F14.56]
Notes: football-knowledge/banking-on-football-reading-progress.md.
- **F14.56** Source reliability: Banking on Football is a popular business/history book (ownership, branding, media rights, stadiums, free-agency history). It contains no game-analysis method, so don't derive rulebook rules from it. It also has factual slips: it puts Montana's 92-yard drive vs Cincinnati in "Super Bowl XXII", but that game was XXIII (Walsh/Billick p.282). Cite it only for business context (e.g. tag/free-agency history, media-rights figures) and verify numbers elsewhere before using them. [Banking on Football p.56-57, p.69-85, p.133-138; chunks 003-005, 009]
### 14.14 Holman, Sports Analytics Methods (full read, chunks 000-025; betting entries p.29-30, 35-36, 121-122, 218-219 skipped) [F14.57-F14.66]
Notes: football-knowledge/holman-reading-progress.md. Source character: a non-technical compendium reviewing published papers, mostly NBA/MLB/soccer; NFL items are few. Use it for method and caution rules, not football tactics.
- **F14.57** Kicker evaluation: don't judge a kicker on a few attempts. Individual make rates have large variance unless the sample is large, so shrink (regress) each kicker's rate toward the pooled/league estimate by distance (empirical-Bayes shrinkage). Rate short, intermediate and long attempts separately, and adjust for stadium (some stadiums are "stingier"). Count blocks and fumbled holds as misses but note that the kicker is not always at fault. Accuracy, especially long-range, has risen over time, so compare within era. Prefer the ranking to a hasty release after one costly miss. [Holman pp.11-12, Osborne/Levine: 17,104 NFL FG attempts 1998-2014, >111 kickers; chunks 001-002]
- **F14.58** Uncertainty and sample-size discipline: every conclusion carries uncertainty, so state it (p.3). Treat about 50 observations as the floor before trusting a charted stat; Holman's n = 50 is the Bland-Altman minimum for parametric limits-of-agreement reliability studies (p.25). When you test many splits or tendencies on one data set, apply a multiple-comparisons caution (Bonferroni: alpha / number of tests), because chance "findings" multiply with the number of tests (pp.27-28). A player's value depends on his teammates and doesn't transfer automatically to a new team (pp.23-24). The contract-year effect (final-year efficiency higher, effort lowest right after signing) is NBA evidence (657 players), so it is only a weak NFL hint (pp.17-18). [Holman pp.3, 17-18, 23-28; chunks 001-003]
- **F14.59** Grade stats before using them: judge a metric by discrimination (does it separate players?), stability (does it hold season to season after removing chance?) and independence (does it add information beyond other metrics?). Treat variation as skill + context + chance. Use rate stats (per play/per snap) to estimate skill and totals for season contribution. Validate any player-rating model out of sample, and regularize adjusted plus-minus-style ratings, because single-season fits overfit fluke games and collinear teammates. [Holman pp.56-57, 98-99, 233-234; chunks 005, 009, 020]
- **F14.60** Correlation is not causation; test intuitions: control confounders before claiming an effect (e.g. MLS turf looked neutral, but turf sat mostly with weak expansion teams and home fields, so regression controls were needed). Stratify, or compare within the same player or team, to test causation. Use within-player (fixed-effects) designs for age curves, because simple modal-age or minutes methods carry selection bias. Commonly held beliefs often fail testing: hockey pace, March Madness experience, NBA back-to-backs. [Holman pp.104-105, 177-178, 185-186, 208, 214-215, 239-240; chunks 009, 015, 016, 018, 020]
- **F14.61** Summary statistics: with skewed data or outliers (e.g. one blowout), report the median and interquartile range rather than the mean and range. Compare spread across stats with the coefficient of variation. For NFL scoring, split overall variation into between-team variation (talent gap) and within-team, game-to-game variation (consistency) before diagnosing a team. Compare teams with different game counts by relative frequency or per-game rates. [Holman pp.95, 143, 179-180, 283-284; chunks 008, 013, 015, 024]
- **F14.62** Expected points and win probability: EP is a one-number summary that hides the scoring distribution. Show the distribution too (e.g. 2nd down at the opponent 10: P(TD), P(FG), P(no score)), especially when comparing situations with similar EP. EP models come from pooled historical similar situations or a probability model, and neither knows the day's intangibles. Value plays and decisions by the change in EP/WP, so a go-ahead score counts more than garbage-time yards. Compare players only within similar leverage contexts, and include lineups and a score-difference distribution, not just a point estimate. [Holman pp.86-87, 202, 210-211, 275-276, 292-295; chunks 008, 017, 018, 023, 025]
- **F14.63** Simulation and season projections: Monte Carlo precision isn't accuracy. Propagate the uncertainty in inputs (player quality, playing time) through every simulated season, or you will get impossible 100%/0% playoff odds. Early-season results need heavier shrinkage (Pythagorean exponent shrinkage falls as the season goes on). Teams that beat their points-based expectation tend to revert. Pythagorean fits are weaker for football than for baseball, basketball and hockey, so use them cautiously. [Holman pp.151-152, 220-224; chunks 013, 019]
- **F14.64** Scheduling and rest context: NFL teams are less likely to win against a rested opponent (coming off a bye or a Thursday game), so tag rest differential in game previews and opponent splits. Separate the home edge from it: NFL teams spend the most time ahead at home among the leagues studied. [Holman pp.44, 146-147; chunks 004, 013]
- **F14.65** Injury and load context: in one NFL team's season (76 sessions, 28 non-contact soft-tissue injuries), high total and very-high training load, and above all high change-of-direction (IMA) load per minute, raised same-day injury risk. Large volumes of low-intensity work were linked to lower risk. Other studies flag underloading (pro basketball: few decelerations or little distance) and found back-to-backs not significant (NBA). So treat load spikes and underload as risk flags, express them as risk rather than predicted injuries, and note that preseason forecasts are weaker. [Holman pp.116-118, 189-190, 208-209, 257-258; chunks 010, 016, 018, 022]
- **F14.66** Scouting and drafting with data: blend analytics (objective, large-sample, no context) with scouting (context, but subjective and small-sample) through an explicit weighting. Audit draft criteria against later outcomes. NBA teams over-weighted college scoring, size and big-conference status, which didn't predict NBA success, and an NHL statistical model out-ranked GMs (r ~0.67 vs ~0.55 with games and time on ice). Measure outcomes on scales comparable across positions. For college position value, one BYU study (assignment grades regressed on EP) ranked QB highest but most variable, then WR and RB; on defense, boundary corner, Mike and right end. Treat that as one-team evidence. [Holman pp.119-120, 132-133, 171-172, 259-260; chunks 010-012, 015, 022]
### 14.15 ASEP/Ash cont. (READ IN FULL, chunks 004-053; Part IV practice/drill plans excluded) [F14.67-F14.82]
- **F14.67** Gap vs zone runs and who wins the box: gap plays (trap, iso, power, counter) send the runner to one hole. They fit short yardage, goal line, wet fields and a big offense against a small, quick front. They lose to teams that spill well and beat teams that squeeze. On a well-blocked gap play the tackle is usually made by a safety. Zone plays (aim point, then cram, bounce or cutback) beat fronts that leave one defender with two gaps or stunt without staying gap sound. They lose to quick, disciplined reach defenders and are weaker in short yardage. Before judging a run game, count blockers against defenders in the box. If the defense outnumbers the offense, expect play-action, spread sets or bootlegs before the runs work. [Asep/Ash pp.3, 64, 73, 100-109, 187-193; chunks 000, 008, 009, 012, 013, 024, 025]
- **F14.68** Running-back value beyond yards per carry: chart "plus yards", the yards gained after the back meets the first possible tackler. A 30-yd untouched TD is 0 plus yards. Hitting a safety at 3 and dragging him to 7 is 4 plus yards. Plus yards can be computed from tape and separate backs better than raw yards. Grade the zone read (did he press the aim point, cut back or bounce correctly) from end-zone tape. On gap plays, penalize bounces and cutbacks because zero and negative plays kill a conservative offense. [Asep/Ash pp.189-196; chunks 025, 026]
- **F14.69** Pass rush is more than sacks: one or two sacks on 30-40 attempts is an excellent game. Credit hurries, knockdowns, batted balls, squeezed pockets and forced scrambles. Four-man pressure depends on the DEs winning one-on-one against the OTs (DTs face 3-on-2 inside), and it leaves seven to cover five. Disciplined lane-rush teams record fewer sacks but give up few scramble plays. Overaggressive QB-hunters open escape lanes. A DE who rushes inside too often, or whose inside move misses, lets the QB escape. On 3rd-and-long, defenses may "pin their ears back" at the cost of run defense. [Asep/Ash pp.110-113, 184-186, 229-231; chunks 014, 024, 032]
- **F14.70** Protection accounting: count how many players the offense commits to protect against how many the defense rushes. Zone (area) protection handles twists, but 5 OL cover 6 gaps, so the RB must stay in. Against a 4-man rush that means 6 blocking 4, and a receiver is lost. Keeping all five eligibles in the pattern needs at least one OT who can block the DE alone and a QB who throws on time (under ~4 s). Against quick twisting fronts or a dominant edge rusher, expect sprintouts, play-action or chips. Each of those costs a route. Blitz-heavy opponents keep the back in, so check-release production falls. [Asep/Ash pp.85-88, 176, 197-199, 219-224; chunks 011, 022, 026, 030, 031]
- **F14.71** Reading coverage from route adjustments: press man left unadjusted takes a receiver out with one defender. Press usually comes with a blitz and kills hitches and slants. The answer is the deep fade, or converting routes to fades until the defense abandons press. Cover 2 (hard corners, five under) shuts down curls and comebacks but is open in the sideline void at 15-20 yd and between the safeties. Run crossers against man and sit them against zone. Against combination coverage (zone blitz, man-free), receivers should sit. Pre-snap tells (press look = man, soft = zone, safeties on the hash) make these reads easy. When charting opponents, note how often they disguise. [Asep/Ash pp.120-127, 200-212; chunks 015, 016, 027-029]
- **F14.72** QB decision quality: grade the progression (primary, then secondary, then check-down, decided within the first three steps). A wet ball or a strong headwind justifies the check-down, and a tailwind invites deep shots. Against frequent blitzes, expect quick "blitz beaters" instead of full progressions. Every pass concept should stretch the defense horizontally or vertically and include a check-down. Repeated check-downs pull the curl defender and open the curl. On scrambles, the goal is to get back to the LOS. Don't throw back across the body, don't reverse field, and take the run over a deep gamble on 3rd-and-short/medium. Judge QBs 11-on-11, never on drills alone. [Asep/Ash pp.35-40, 174-186, 204-206; chunks 005, 022-024, 027, 028]
- **F14.73** Option and perimeter-play context: the speed option makes the QB a legitimate runner, which outnumbers the defense. It works best against blitz and man teams (DBs' backs are turned) and worst against disciplined zone teams and feathering ends, and it carries built-in turnover risk. Pass-run options and bootlegs attack only 1/2 to 1/3 of the field. They suit short yardage against packed fronts, strong interior rushes and undersized OL, and they are dangerous against edge blitzes. Use scouting and charts to call them when an edge blitz is least likely. [Asep/Ash pp.33-34, 114-116, 177-183, 235-237; chunks 004, 014, 023, 024, 033]
- **F14.74** Special-teams field position and operation: the kickoff sets the start of every post-score drive, and offenses score far less often from deep in their own territory. Judge sky and corner punts by the yard line where the ball is downed. Aim at the 10, because aiming at the goal line produces touchbacks to the 20. A blocked punt is worth 40+ yd of field position. FG/PAT protection holds for only ~2 s, so time snap-hold-kick under 2.0 s. Assign the surest-handed punt returner, not the fastest ("the catch is always more important than the return"). Onside kicks are either "known" (trailing) or surprise (exploiting a receiving-team weakness). The kick must bounce in the neutral zone and take a high hop near 10 yd. [Asep/Ash pp.132-169; chunks 016-021]
- **F14.75** Spill vs squeeze follows the coverage call. When the safety plays down as the primary force player, LBs spill lead blocks outside to him. When the safety plays deep, LBs squeeze them back inside. Expect squeeze calls when the opponent has a strong passing game (safeties deep or in man behind blitzes) or when its WRs crack-block the safeties. Expect spill when the RB is outstanding or the FB/lead blocker overpowers LBs, because spilling turns the runner lateral and lets pursuit arrive. Spill works only if the safeties tackle reliably and the corners can hold up one-on-one. Fast-flow plays (toss, option) are played outside all blocks. When analyzing a run defense, ask whether its fit choice matches its safety alignment and personnel. [Asep/Ash pp.240-243; chunk 034]
- **F14.76** Zone vs man coverage depends on four-man pressure. The book calls "Can we get four-man pressure?" the key zone question (QB forced to throw on time, in ~4 s or less). Most zones drop 7 and rush 4. If protection neutralizes the four, an accurate, patient QB will find holes with shallow, chain-moving throws. Impatient deep-throwing QBs throw INTs against zone. Big possession WRs do well against zone, and zone allows fewer big plays against faster or more talented WRs. Man coverage lets six rush with five eligibles, but it is risky when the receivers win the matchups, and a missed tackle in man means a big play. Pressure plus man is strongest against offenses that pick up blitzes poorly. Against accurate, on-time QBs, expect defenders to hit at the catch rather than play the ball. Wind: with the wind, deep balls carry, so DBs play deeper. Into the wind, throws hang. A wet ball means slower throws. [Asep/Ash pp.245-250; chunks 034-035]
- **F14.77** Force and contain integrity: every defense and coverage unit needs a force player on each side to turn the ball inside to the 10 pursuers. A force player who gets outflanked wastes the efforts of the other 10. Fast perimeter offenses push force alignment wider. Cutback runners, bootlegs, counters and reverses punish an overeager backside force. On the option the force takes the pitch. A blitzing force player still contains (to the QB on bootleg/keep, outside the OT on drop-backs). Cover 2 corners as force are a sound answer to fast option teams. When a defense gives up repeated outside runs or reverses, look at force discipline before talent. Use the sideline as an extra defender, and expect deeper pursuit angles against fast breakaway players and on wet fields. [Asep/Ash pp.251-253, 264-266, 272-274; chunks 035-036, 038-039]
- **F14.78** Play-action and draw tells and situations: play-action is "effective in true running situations" (3rd/4th-and-short). Run action on 2nd/3rd-and-long should be treated as a likely pass. Into a strong wind, expect play-action only with the wind behind the offense. Draws are likelier on a wet field or ball or into a strong headwind. Run-poor-passing teams use draws for cheap yards. A 6-yd draw is a clear offensive win on 2nd down or 3rd-and-6-or-less, but against 3rd and >10 the defense can rush aggressively. Tells to chart: OL "high hats" (pass sets), uncovered OL not attacking LBs or giving "too good to be true" rush lanes, TEs releasing, RBs who quit after the fake or set deeper or stationary, and QB drop differences. When safeties start making tackles near the LOS, expect a deep play-action shot over them against the corners. Overaggressive defenses are the most vulnerable. [Asep/Ash pp.254-259; chunks 036-037]
- **F14.79** Third-and-long defense: third down is "the most crucial down of virtually every series". On 3rd and long, defenders play deeper (LBs 2-4 yd deeper, DBs sitting at first-down depth) and make the QB check down. Most offenses don't go deep on 3rd and long. PI, defensive holding and roughing give automatic first downs, so conceding short and tackling is preferred. A base 4-rush zone is often enough, but against a skilled QB and receivers, defenses must blitz and vary coverage. Defenses equal or inferior in talent should mix coverages with occasional blitzes. Run-first offenses are most vulnerable here (screens, draws, misdirection). The defense's edge disappears against strong protection or an outlet receiver who breaks tackles. Expect sub packages on 3rd and long (an extra DB or two plus a smaller, quicker rusher). [Asep/Ash pp.258-263, 352; chunks 037-038, 051]
- **F14.80** Kickoff and onside decisions: "kicking the ball into the end zone is really the best kickoff coverage" (touchback, 80-yd field). A kickoff out of bounds or an offside re-kick costs field position. Strong-legged kickers should kick deep every time, and weak or inconsistent ones should kick to a corner. Coverage success comes down to the percentage of tackles made versus missed. Onside: most recoveries come from receiving-team deflections or fumbles. A surprise onside is justified only by a scouted, in-game-confirmed alignment flaw with a >50% recovery estimate, because failure hands over great field position. Even late, kicking deep and forcing a punt can beat an expected onside. Onside-likely spots: trailing by 8 or less with no time to get a stop, trailing by 9-16 with 6 minutes or less left, or after a 15-yd penalty on the receiving team moves the kickoff to the 50. An early "expected" onside (5-6 min left) may catch the regular return team on the field. [Asep/Ash pp.268-280; chunks 038-041]
- **F14.81** Punt and PAT/FG operation benchmarks: long snap of 14 yd in 0.8-1.0 s, punter catch-to-kick 1.4-1.5 s in two steps (a third step is the main cause of slow operation), ball away in 2.0 s or less, hang time over 4.0 s. PAT/FG snap-hold-kick under 2 s, tee no deeper than 7 yd, kicker elevation of 10 ft by 10 yd. A wet ball slows snap and hold. Tight punt (10 blockers) protects better, and spread punt (8 blockers plus 2 gunners released at the snap) covers better. All-out punt-rush teams are open to fakes, which also deter later rushes. Against an elite returner, punt out of bounds or away from him. Inside the opponent's 40, sky or corner punts aim at the 10, but a punter who can't execute them should just kick for the touchback. A tailwind extends pooch range and a headwind shortens it (the sky punt beats the corner punt into the wind). A reliable long FG kicker means fewer pooch punts. Wall returns need high, long punts and slow coverage, and they fail into the wind. Wedge returns suit wet fields. Chart opponent operation times and hang times and compare them to your own. [Asep/Ash pp.281-299, 340-341; chunks 041-044, 049]
- **F14.82** Game-coaching process: scouting is only as good as the per-play tape breakdown (down and distance, yard line and hash, formation/motion/play, front/coverage/stunt, result) recorded in consistent terminology. Build reports by down and distance, formation, red zone, goal line and two-point, include the kicking game ("many games are won or lost on kicking-game plays"), and do a self-scout so your own tendencies get broken. Call sheets split situations into 1st-and-10, 2nd-and-8+/4-7/1-3, 3rd-and-8+/4-7/1-3, 4th-and-1-3, red zone 20-11 and 10-3, goal line, and 2-pt, with base and pressure calls for each, plus the first 10 scripted plays and hunch plays. Third-down calls come from the opponent's third-down tendencies and your own self-scout. In-game: run adjustment meetings after every series and a structured ~15-min halftime. Tired starters can be worse than fresh backups, so check snap-load effects on tape. Coin toss: never choose "kick". Time-outs: don't spend one to fix 10 men on a PAT (the penalty costs less), and don't waste them early through poor play-call communication. Clock management matters, but "few games are truly decided by the clock running down"; scores, stops and turnovers decide most. [Asep/Ash pp.337-353; chunks 049-051]
