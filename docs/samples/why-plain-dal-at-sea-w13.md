# Plain-football write-up sample: DAL at SEA (week 13, Mon Dec 7 2026)

Rendered by `football/explain.py` from the fixture in `tests/fixtures/why_w13_dal_sea/` (a rebuild of the Dec 3 2026 7:21 PM ET
slate text, with the same numbers). This is the user-facing text the dashboard's "Why these numbers" window shows. The old
engineering text (rule codes, fitted weights, source notes) is still produced by `render_game_tech()` / `render_player_tech()`
and lives only behind the game tab's "Technical details" control.

This Dec 4 follow-up pass adds the "What's not final yet" section, explains the published-margin vs. score-difference
display, and fixes the "charting services" typo. Numbers are unchanged.

## Game overview

Dallas Cowboys at Seattle Seahawks: how we see this game
Mon Dec 7 2026 · 8:15 PM ET · Lumen Field (FieldTurf, outdoors)

Projected score: Dallas 32.0, Seattle 19.7 (51.7 total).
The published margin on the board is Dallas by 9.2. That's tighter than the 12.3-point score difference because we blend a little of our long-run team ratings into the margin only — those ratings like Seattle more than this score does. The published total is 52, which is 51.7 rounded. The team scores and player numbers are not changed by that blend.
How it should play out: Dallas should control this one. Their offense scores more per drive, and Dak Prescott has been playing better lately. We expect a high-scoring game.
We are confident in this read.
> Built only from football data (play-by-play, usage, injuries, weather, travel). The margin is our own projection, not a betting spread.

## What's not final yet
This write-up is preliminary. A few things can still change before kickoff.

- Weather: preliminary forecast (not the game-time hourly forecast yet). Last checked Dec 3, 7:19 PM ET. We'll pull a fresh game-time forecast when the official inactives come out.
- Official inactive list: not out yet. Teams usually post this about 90 minutes before kickoff. Last checked Dec 3, 7:21 PM ET.
- Injury report: final designations are not in yet — Saturday's final injury report (usual for Monday games) is still ahead. Last checked Dec 3, 7:19 PM ET.
- Starting quarterbacks: Dak Prescott (Dallas) and Sam Darnold (Seattle) are the projected starters, from our notes. Not yet confirmed from the ESPN game-roster starter flag (that comes with the official inactives). Last checked Dec 3, 7:21 PM ET.
- Late news (a suspension, arrest, illness, or late scratch): last checked Dec 3, 7:21 PM ET. This game rebuilds automatically before kickoff if the official inactive list or the weather changes in a material way.

## How each team's points were built
Each team gets about 11 possessions. Dallas averages about 2.6 points per drive and Seattle about 1.9, which works out to 28.2 vs 20.7 points before adjustments.

What moved Dallas's total (28.2 before adjustments, 32.0 after):
- Dak Prescott's last two games have been better than his season average (+1.5)
- Dallas tends to start drives about 7 yards closer to the end zone than Seattle does (better field position) (+1.5)
- Dallas has 3 extra days of rest (11 days since the last game vs 8 for Seattle) (+0.8)
- Dallas has been giving the ball away more than it takes it; we count only half of that, because turnover luck tends to even out (-0.1)
- Minor tweaks: small blend with our long-run team ratings (+0.2)

What moved Seattle's total (20.7 before adjustments, 19.7 after):
- Home-field edge for Seattle (+1.5)
- Sam Darnold has cooled off: his last two games are below his season average (-1.3)
- Seattle has 3 fewer days of rest (8 days since the last game vs 11 for Dallas) (-0.8)
- Seattle has been giving the ball away more than it takes it; we count only half of that, because turnover luck tends to even out (-0.5)
- Minor tweaks: small blend with our long-run team ratings (+0.1)

## Weather
47°F, light wind, 15-20% chance of light rain. Not bad enough to change our numbers.
> Forecast from weather.gov and ESPN, pulled Dec 3, 7:19 PM ET.

## Referee crew
The crew is set (A. Referee). How many penalties they call and how many plays they let run are built into the player projections.

## Which football factors we use
We check every factor below on every player line (5 player lines in this game). 'Moved' means it changed that player's projection, and the percent is the average change on the lines it moved.

Matchup: how the opposing defense plays
- Opposing pass and run defense: how tough that defense has been against the pass and the run over its last 10 games, compared with the league. Moved 5 of 5 lines, by about 3.2% on average.
- Disruption, base front and third-down / red-zone defense: how often that defense wrecks plays, what base front it uses, and how it defends third downs and the red zone. Moved 5 of 5 lines, by about 1.8% on average.
- Rushing matchup: how well this team runs the ball against how much that defense lets runners gain. Moved 5 of 5 lines, by about 0.5% on average.
- Barely moved anything (under 0.5% on average): Big-play matchup (0.4%); Points allowed by the opposing defense (0.3%); Offense vs. defense efficiency (0.2%); Blitz rate (0.2%).

Offensive line and pass rush
- Barely moved anything (under 0.5% on average): Offensive line continuity (0.1%).
- Counted somewhere else, so not added twice: Offensive linemen who are out (already counted by our injury and inactive-list adjustments); Pass protection (already counted in our pass-rush check).
- Not enough weeks of data yet to move a number: Line-of-scrimmage win rates.

Quarterback and passing game
- QB and receiver chemistry: how long the QB and his receivers have played together. Moved 1 of 5 lines, by about 4.4% on average.
- QB pressure, coverage and decision speed: how fast the QB gets rid of the ball, how aggressive and accurate he is, and how much pressure and coverage he sees. Moved 5 of 5 lines, by about 3.0% on average.
- Barely moved anything (under 0.5% on average): Play-action, RPOs, screens and risky throws (0.3%).

Coaching and play-calling
- Barely moved anything (under 0.5% on average): Play-caller and coordinator experience (0.3%); Personnel groupings (0.3%); Formation and coverage tendencies (0.2%).

Pace and game flow
- Counted somewhere else, so not added twice: Pass-happy or run-heavy (already built into the pass-attempt projection); Tempo (already built into the play-count projection); Leading vs. trailing roles (already built into the game-flow projection).

Referee crew
- Referee crew: how many penalties this crew calls and how many plays a game runs under them. Moved 2 of 5 lines, by about 0.5% on average.

Situational spots and history
- Barely moved anything (under 0.5% on average): Head-to-head history (0.3%); Letdown, look-ahead, revenge and hot-seat spots (0.2%).

Weather and stadium
- Barely moved anything (under 0.5% on average): Stadium kicking conditions (0.4%).
- Counted somewhere else, so not added twice: Rain or snow (already counted in the weather check); QB in the wind (already counted in the weather check).

Scoring chances and player roles
- Barely moved anything (under 0.5% on average): Red-zone role (0.1%).
- Checked, no effect in this game: Player tracking (rushing and receiving).

Special teams
- Special-teams penalties: how many penalty yards a team gives up on kicks and returns. Moved 1 of 5 lines, by about 0.5% on average.

Context only (never moves a number)
- Shown for context only: Injury details.

## What we can't see yet
Exact personnel groupings and coverage calls for this season are not published until after it ends, so we use each team's tendencies and snap counts instead. Paid player-level line grades are not used; team-level blocking and pass-rush win rates stand in.


## Dak Prescott — passing yards

Dak Prescott: passing yards
Floor 170 · Prediction 250 · Ceiling 325
> This is a preliminary write-up: the official inactive list and the game-time forecast are not in yet. The game tab has the full status.

## What these numbers mean
In a bad game, Dak Prescott should land around 170 passing yards. We expect about 250. In a big game, around 325 is realistic.
About 1 game in 10 should come in below the floor, and about 1 in 10 above the ceiling.
The range comes from how much his passing yards swing from game to game (12 games this season).

## How we got to 250
Starting point: his projected pass attempts times his yards per attempt (8.4, a blend of his season and last two games, pulled toward the league average), which comes to about 275.

Weather: 47°F, light wind, 15-20% chance of light rain. Not bad enough to change our numbers.

## What else moved it: football factors
These factors take the starting number from 275 to 250. Biggest effects first:
- Seattle's pass and run defense: -16.6 yards. How tough that defense has been against the pass and the run over its last 10 games, compared with the league.
- QB pressure, coverage and decision speed: -6.9 yards (reduced strength). How fast the QB gets rid of the ball, how aggressive and accurate he is, and how much pressure and coverage he sees.
- Disruption, base front and third-down / red-zone defense: -4.7 yards (reduced strength). How often that defense wrecks plays, what base front it uses, and how it defends third downs and the red zone.
- Stadium kicking conditions: -1.3 yards. How kickers have done in this stadium.
- Referee crew: +1.1 yards (reduced strength). How many penalties this crew calls and how many plays a game runs under them.
- Big-play matchup: +0.6 yards (reduced strength). How often each side creates or gives up long gains.
- Points allowed by Seattle: +0.5 yards. How many points that defense has been giving up.
- Play-action, RPOs, screens and risky throws: +0.5 yards (reduced strength). How often a team uses play-action, run-pass options and screens, and how often its QB makes throws charting services call interception-worthy.
- Smaller effects: Letdown, look-ahead, revenge and hot-seat spots (+0.3); Offense vs. defense efficiency (-0.2); Blitz rate (-0.2); Formation and coverage tendencies (-0.2); Offensive line continuity (-0.1); Play-caller and coordinator experience (-0.1); Personnel groupings (-0.1); Rushing matchup (-0.1).
Factors marked 'reduced strength' have not been reliable in earlier weeks, so they only count for a fraction of their size.
Added up, these would change the number by -27.5, but the factors together are limited to a 10% change, so the net change is -25.0.

## Checked, but no effect on this line
- Situational spots and history: Head-to-head history.
- Scoring chances and player roles: Red-zone role.
- Special teams: Special-teams penalties.
- Counted somewhere else, so not added twice: Offensive linemen who are out (already counted by our injury and inactive-list adjustments); Pass protection (already counted in our pass-rush check); QB in the wind (already counted in the weather check); Leading vs. trailing roles (already built into the game-flow projection); Tempo (already built into the play-count projection); Pass-happy or run-heavy (already built into the pass-attempt projection); Rain or snow (already counted in the weather check).
- Not enough weeks of data yet to move a number: QB and receiver chemistry; Player tracking (rushing and receiving); Line-of-scrimmage win rates.

> Football data only: play-by-play, usage, injuries, weather and travel, never betting lines. Built Dec 03, 2026 7:21 PM ET.

