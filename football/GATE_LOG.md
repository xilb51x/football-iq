# GATE LOG - roster & injury gate (rulebook §1.5), built Oct 29 18:58 ET
Injury freshness: injury files pulled Thu Oct 29 18:58 ET (0.0 h ago; limit 24 h); NFL.com week 8 verified=True, report day 2026-10-29, 278 rows / 27 teams; ESPN 800 rows
Rule: a player is output only if ACTIVE on this team in BOTH Source A and Source B, has no unresolved negative transaction since Oct 1, and is not Out/Doubtful/IR. Unconfirmed = removed and his share redistributed. Former-team stats = context only.

Sources:
- A: ESPN team roster API (site.api.espn.com .../teams/{id}/roster), pulled Oct 29 18:58 ET
- B: nflverse weekly_rosters 2026 week 8 (NFL GSIS feed; downloaded Oct 29 18:58 ET)
- C: Sleeper players API (context only), pulled Oct 29 18:58 ET
- T: ESPN transactions API since Oct 1 (335 transactions; latest dated 2026-10-29T07:00Z; Oct 17 moves/elevations posted: 153), pulled Oct 29 18:58 ET
- I: NFL.com official injury report (reg6, pulled Oct 29 18:58 ET) + ESPN roster injury status (live, Oct 29 18:58 ET)
- X: Official 90-min inactives, week 8: 19 players for released teams CAR (2026-10-29 18:58, ESPN game roster (10)), GB (2026-10-29 18:58, ESPN game roster (9)); file inactives/official_inactives.csv. Teams not listed: inactives not yet released, latest injury news used
- P: Practice-status rule (DNP every logged practice day + no game designation -> pending): 0 players qualify (inactives/practice_log.csv)

Totals: 532 players checked (every player with a 2026 pass/rush/target for the team, plus current offensive skill players on the ESPN roster), 94 removed, 438 passed.

## CAR: checked 21, passed 13 with 2026 CAR stats + 1 without, removed 7
- REMOVED AJ Dillon (00-0036265): OFFICIAL INACTIVE (90-min list; sources: ESPN game roster didNotPlay (core API, pulled 2026-10-29 18:58 ET))
- REMOVED Haynes King (00-0041149): OFFICIAL INACTIVE (90-min list; sources: ESPN game roster didNotPlay (core API, pulled 2026-10-29 18:58 ET)) [no current-team stats]
- REMOVED Ja'Tavion Sanders (00-0039356): OFFICIAL INACTIVE (90-min list; sources: ESPN game roster didNotPlay (core API, pulled 2026-10-29 18:58 ET)) [no current-team stats]
- REMOVED Ja'seem Reed (00-0040265): Source B: CAR status DEV (not ACT on CAR)
- REMOVED Jimmy Horn Jr. (00-0040218): Source A: on CLE roster, not CAR (traded/claimed); former-team stats context only
- REMOVED Jonathon Brooks (00-0039344): Source A: ESPN group injuredReserveOrOut
- REMOVED Xavier Legette (00-0039342): Source A: ESPN group injuredReserveOrOut
## GB: checked 19, passed 12 with 2026 GB stats + 2 without, removed 5
- REMOVED Chris Brooks (00-0038685): Source A: ESPN group injuredReserveOrOut
- REMOVED Jayden Reed (00-0039146): Source A: ESPN group injuredReserveOrOut
- REMOVED Jonnu Smith (00-0033858): OFFICIAL INACTIVE (90-min list; sources: ESPN game roster didNotPlay (core API, pulled 2026-10-29 18:58 ET))
- REMOVED Kaleb Johnson (00-0040142): OFFICIAL INACTIVE (90-min list; sources: ESPN game roster didNotPlay (core API, pulled 2026-10-29 18:58 ET))
- REMOVED Skyy Moore (00-0038090): Source A: ESPN group injuredReserveOrOut
- FLAG Matthew Golden: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## BAL: checked 18, passed 14 with 2026 BAL stats + 2 without, removed 2
- REMOVED Chris Moore (00-0032398): Source A: ESPN group practiceSquad
- REMOVED Durham Smythe (00-0034798): Source A: ESPN group injuredReserveOrOut
- FLAG Lamar Jackson: QUESTIONABLE (inactives not yet released)
## BUF: checked 16, passed 12 with 2026 BUF stats + 3 without, removed 1
- REMOVED Frank Gore Jr. (00-0039471): Source A: ESPN group practiceSquad
- FLAG Ray Davis: QUESTIONABLE (inactives not yet released)
- FLAG DJ Moore: QUESTIONABLE (inactives not yet released)
- FLAG Dalton Kincaid: QUESTIONABLE (inactives not yet released)
## TEN: checked 18, passed 13 with 2026 TEN stats + 3 without, removed 2
- REMOVED K.J. Osborn (00-0036345): Source B: TEN status DEV (not ACT on TEN) [no current-team stats]
- REMOVED Kalel Mullings (00-0040205): Source B: TEN status DEV (not ACT on TEN)
- FLAG Tyjae Spears: QUESTIONABLE (inactives not yet released)
- FLAG Carnell Tate: QUESTIONABLE (inactives not yet released)
- FLAG Calvin Ridley: QUESTIONABLE (inactives not yet released)
## CIN: checked 18, passed 11 with 2026 CIN stats + 3 without, removed 4
- REMOVED Andrei Iosivas (00-0038619): Source A: ESPN group injuredReserveOrOut
- REMOVED Erick All Jr. (00-0039814): Source A: ESPN group injuredReserveOrOut
- REMOVED Josh Johnson (00-0026300): Source B: CIN status DEV (not ACT on CIN) [no current-team stats]
- REMOVED Tanner Hudson (00-0034613): Source A: ESPN group injuredReserveOrOut
## ARI: checked 18, passed 10 with 2026 ARI stats + 5 without, removed 3
- REMOVED Hunter Long (00-0037004): Source A: ESPN group injuredReserveOrOut
- REMOVED Jalen Brooks (00-0038640): Source B: ARI status RES (not ACT on ARI)
- REMOVED M.Harrison (00-0039849): Source A (ESPN roster): not on ARI roster (not found on any pulled roster); Source B: not found
- FLAG Michael Wilson: QUESTIONABLE (inactives not yet released)
- FLAG Tyler Allgeier: QUESTIONABLE (inactives not yet released)
- FLAG Jeremiyah Love: QUESTIONABLE (inactives not yet released)
- FLAG Carson Beck: QUESTIONABLE (inactives not yet released)
## DAL: checked 15, passed 12 with 2026 DAL stats + 2 without, removed 1
- REMOVED Emari Demercado (00-0038705): Source A (ESPN roster): not on DAL roster (not found on any pulled roster); Source B: DAL CUT
- FLAG KaVontae Turpin: QUESTIONABLE (inactives not yet released)
- FLAG George Pickens: QUESTIONABLE (inactives not yet released)
- FLAG Luke Schoonmaker: QUESTIONABLE (inactives not yet released)
## MIN: checked 20, passed 13 with 2026 MIN stats + 1 without, removed 6
- REMOVED DeeJay Dallas (00-0036425): Source A: ESPN group practiceSquad
- REMOVED Dillon Bell (00-0041342): Source B: MIN status DEV (not ACT on MIN) [no current-team stats]
- REMOVED Jeshaun Jones (00-0039710): Source B: MIN status DEV (not ACT on MIN)
- REMOVED Jordan Mason (00-0037525): Source A: ESPN group injuredReserveOrOut
- REMOVED Josh Oliver (00-0035249): Source A: ESPN group injuredReserveOrOut
- REMOVED Odell Beckham Jr. (00-0031235): Source B: MIN status DEV (not ACT on MIN) [no current-team stats]
- FLAG Aaron Jones Sr.: QUESTIONABLE (inactives not yet released)
- FLAG Gavin Bartholomew: QUESTIONABLE (inactives not yet released)
## DET: checked 15, passed 10 with 2026 DET stats + 4 without, removed 1
- REMOVED Justin Jackson (00-0034440): Source B (nflverse weekly roster wk8): not found -> cannot confirm [no current-team stats]
- FLAG Tyler Conklin: Sleeper lists None (context; A+B agree on DET)
## LV: checked 21, passed 15 with 2026 LV stats + 2 without, removed 4
- REMOVED Chris Myarick (00-0035345): Source B (nflverse weekly roster wk8): not found -> cannot confirm [no current-team stats]
- REMOVED Deven Thompkins (00-0037487): Source B: LV status DEV (not ACT on LV)
- REMOVED Jack Bech (00-0040729): Source A: ESPN group injuredReserveOrOut
- REMOVED Roman Hemby (00-0040998): Source B: LV status DEV (not ACT on LV) [no current-team stats]
- FLAG Ian Thomas: QUESTIONABLE (inactives not yet released)
## NYJ: checked 20, passed 13 with 2026 NYJ stats + 3 without, removed 4
- REMOVED Arian Smith (00-0040582): Source A: ESPN group injuredReserveOrOut
- REMOVED Sterling Shepard (00-0032385): Source B: NYJ status DEV (not ACT on NYJ)
- REMOVED Tim Patrick (00-0033375): Source A: ESPN group injuredReserveOrOut
- REMOVED Will Levis (00-0039152): Source B: NYJ status DEV (not ACT on NYJ) [no current-team stats]
- FLAG Breece Hall: QUESTIONABLE (inactives not yet released)
## CLE: checked 19, passed 15 with 2026 CLE stats + 3 without, removed 1
- REMOVED Raheim Sanders (00-0040466): Source A: ESPN group injuredReserveOrOut
## PIT: checked 22, passed 13 with 2026 PIT stats + 5 without, removed 4
- REMOVED Brandon Johnson (00-0037382): Source B: PIT status DEV (not ACT on PIT) [no current-team stats]
- REMOVED Brandon Smith (00-0036775): Source B: PIT status DEV (not ACT on PIT)
- REMOVED Michael Pittman Jr. (00-0036252): Source A: ESPN group injuredReserveOrOut
- REMOVED Roman Wilson (00-0039739): Source A: ESPN group injuredReserveOrOut
- FLAG Ben Skowronek: QUESTIONABLE (inactives not yet released)
## ATL: checked 18, passed 15 with 2026 ATL stats + 1 without, removed 2
- REMOVED C.Rush (00-0033662): Source A (ESPN roster): not on ATL roster (not found on any pulled roster); Source B: not found
- REMOVED Khalil Herbert (00-0036906): Source B: ATL status DEV (not ACT on ATL)
- FLAG Brian Robinson Jr.: QUESTIONABLE (inactives not yet released)
- FLAG Olamide Zaccheaus: QUESTIONABLE (inactives not yet released)
## TB: checked 17, passed 13 with 2026 TB stats + 1 without, removed 3
- REMOVED Easton Stick (00-0035282): Source B: TB status DEV (not ACT on TB) [no current-team stats]
- REMOVED Jalen McMillan (00-0039855): Source A: ESPN group injuredReserveOrOut
- REMOVED Josh Williams (00-0040429): Source B: TB status DEV (not ACT on TB) [no current-team stats]
- FLAG Kenny Gainwell: QUESTIONABLE (inactives not yet released)
- FLAG Emeka Egbuka: QUESTIONABLE (inactives not yet released)
## IND: checked 19, passed 13 with 2026 IND stats + 4 without, removed 2
- REMOVED Alec Pierce (00-0037664): Source A: ESPN group injuredReserveOrOut
- REMOVED Nick Westbrook-Ikhine (00-0036182): Source B: IND status DEV (not ACT on IND)
- FLAG Tyler Warren: QUESTIONABLE (inactives not yet released)
- FLAG Drew Ogletree: QUESTIONABLE (inactives not yet released)
- FLAG Anthony Gould: QUESTIONABLE (inactives not yet released)
## JAX: checked 17, passed 13 with 2026 JAX stats + 3 without, removed 1
- REMOVED Nick Mullens (00-0033319): Source B: JAX status DEV (not ACT on JAX)
- FLAG Jakobi Meyers: QUESTIONABLE (inactives not yet released)
- FLAG LeQuint Allen Jr.: QUESTIONABLE (inactives not yet released)
## LAC: checked 20, passed 14 with 2026 LAC stats + 2 without, removed 4
- REMOVED Alec Ingold (00-0035125): Source A: ESPN group injuredReserveOrOut
- REMOVED David Njoku (00-0033885): Source A: ESPN group injuredReserveOrOut
- REMOVED Marquez Valdes-Scantling (00-0034272): Source A: on PIT roster, not LAC (traded/claimed); former-team stats context only
- REMOVED Patrick Herbert (00-0040331): Source B: LAC status DEV (not ACT on LAC) [no current-team stats]
- FLAG Tre' Harris: QUESTIONABLE (inactives not yet released)
- FLAG Ladd McConkey: QUESTIONABLE (inactives not yet released)
- FLAG Brenen Thompson: QUESTIONABLE (inactives not yet released)
## LA: checked 20, passed 11 with 2026 LA stats + 5 without, removed 4
- REMOVED Davante Adams (00-0031381): Source A: ESPN group injuredReserveOrOut
- REMOVED Ronnie Rivers (00-0037557): Source A: ESPN group injuredReserveOrOut
- REMOVED Terrance Ferguson (00-0040737): Source A: ESPN group injuredReserveOrOut
- REMOVED X.Smith (00-0038359): Source A (ESPN roster): not on LA roster (not found on any pulled roster); Source B: not found
- FLAG Colby Parkinson: QUESTIONABLE (inactives not yet released)
## KC: checked 22, passed 13 with 2026 KC stats + 6 without, removed 3
- REMOVED Brashard Smith (00-0040078): Source A: ESPN group injuredReserveOrOut
- REMOVED Justin Watson (00-0034386): Source B: KC status DEV (not ACT on KC)
- REMOVED Tyquan Thornton (00-0038104): Source A: ESPN group injuredReserveOrOut
- FLAG Travis Kelce: QUESTIONABLE (inactives not yet released)
- FLAG Rashee Rice: QUESTIONABLE (inactives not yet released)
## DEN: checked 19, passed 13 with 2026 DEN stats + 3 without, removed 3
- REMOVED Kolbe Katsis (00-0041292): Source B: DEN status DEV (not ACT on DEN) [no current-team stats]
- REMOVED Pat Bryant (00-0040134): Source A: ESPN group injuredReserveOrOut
- REMOVED Tyler Badie (00-0037085): Source A: ESPN group injuredReserveOrOut
- FLAG RJ Harvey: QUESTIONABLE (inactives not yet released)
- FLAG Jaylen Waddle: QUESTIONABLE (inactives not yet released)
## NE: checked 19, passed 11 with 2026 NE stats + 3 without, removed 5
- REMOVED Jalen Hurd (00-0034971): Source B (nflverse weekly roster wk8): not found -> cannot confirm [no current-team stats]
- REMOVED Lan Larison (00-0040568): Source A (ESPN roster): not on NE roster (not found on any pulled roster); Source B: NE DEV
- REMOVED Mack Hollins (00-0033555): Source A: ESPN group injuredReserveOrOut
- REMOVED Reggie Gilliam (00-0036187): Source A: ESPN group injuredReserveOrOut
- REMOVED Romeo Doubs (00-0037816): Source A: ESPN group injuredReserveOrOut
- FLAG TreVeyon Henderson: QUESTIONABLE (inactives not yet released)
- FLAG A.J. Brown: QUESTIONABLE (inactives not yet released)
## MIA: checked 20, passed 13 with 2026 MIA stats + 4 without, removed 3
- REMOVED Carlos Washington Jr. (00-0038930): Source B: MIA status DEV (not ACT on MIA) [no current-team stats]
- REMOVED De'Von Achane (00-0039040): Source A: ESPN group injuredReserveOrOut
- REMOVED Ryan Miller (00-0038824): Source A: on NE roster, not MIA (traded/claimed); former-team stats context only
- FLAG Malik Washington: QUESTIONABLE (inactives not yet released)
- FLAG Greg Dulcich: QUESTIONABLE (inactives not yet released)
- FLAG Will Kacmarek: QUESTIONABLE (inactives not yet released)
- FLAG Jared Wayne: QUESTIONABLE (inactives not yet released)
## PHI: checked 23, passed 11 with 2026 PHI stats + 4 without, removed 8
- REMOVED Andy Dalton (00-0027973): Source A: on ATL roster, not PHI (traded/claimed); former-team stats context only
- REMOVED Carson Steele (00-0039325): Source A (ESPN roster): not on PHI roster (not found on any pulled roster); Source B: PHI CUT
- REMOVED Dameon Pierce (00-0037258): Source B: PHI status RES (not ACT on PHI)
- REMOVED Elijah Mitchell (00-0036567): Source B: PHI status DEV (not ACT on PHI)
- REMOVED Jalen Hurts (00-0036389): Source A: ESPN group injuredReserveOrOut
- REMOVED Tank Bigsby (00-0038555): Source B: PHI status RES (not ACT on PHI)
- REMOVED Will Shipley (00-0039746): Source A: ESPN group injuredReserveOrOut
- REMOVED Zach Ertz (00-0030061): Source B: PHI status DEV (not ACT on PHI)
- FLAG Saquon Barkley: QUESTIONABLE (inactives not yet released)
- FLAG Dontayvion Wicks: QUESTIONABLE (inactives not yet released)
- FLAG DeVonta Smith: QUESTIONABLE (inactives not yet released)
- FLAG Britain Covey: QUESTIONABLE (inactives not yet released)
## WAS: checked 22, passed 15 with 2026 WAS stats + 1 without, removed 6
- REMOVED Craig Reynolds (00-0035567): Source B: WAS status DEV (not ACT on WAS)
- REMOVED Jacory Croskey-Merritt (00-0040242): Source B: WAS status RES (not ACT on WAS)
- REMOVED Jaylin Lane (00-0040164): Source B: WAS status RES (not ACT on WAS)
- REMOVED Jeremy McNichols (00-0033955): Source A: ESPN group injuredReserveOrOut
- REMOVED Kaytron Allen (00-0041096): Source A: on MIA roster, not WAS (traded/claimed); former-team stats context only
- REMOVED Terry McLaurin (00-0035659): Source A: ESPN group injuredReserveOrOut
- FLAG John Bates: QUESTIONABLE (inactives not yet released)
- FLAG Treylon Burks: QUESTIONABLE (inactives not yet released)
## CHI: checked 17, passed 13 with 2026 CHI stats + 1 without, removed 3
- REMOVED Cole Kmet (00-0036290): Source A: ESPN group injuredReserveOrOut
- REMOVED Kaden Davis (00-0037380): Source B: CHI status DEV (not ACT on CHI) [no current-team stats]
- REMOVED Miller Moss (00-0041172): Source B: CHI status DEV (not ACT on CHI) [no current-team stats]
- FLAG Kyle Monangai: QUESTIONABLE (inactives not yet released)
## SEA: checked 19, passed 12 with 2026 SEA stats + 5 without, removed 2
- REMOVED Elijah Arroyo (00-0040739): Source A: ESPN group injuredReserveOrOut
- REMOVED Jadarian Price (00-0041512): Source B: SEA status RES (not ACT on SEA)
- FLAG Drew Lock: QUESTIONABLE (inactives not yet released)
- FLAG Rashid Shaheed: QUESTIONABLE (inactives not yet released)
- FLAG Velus Jones Jr.: QUESTIONABLE (inactives not yet released)
- FLAG Zach Charbonnet: QUESTIONABLE (inactives not yet released)

## Stale-QB check (Oct 29 18:58 ET): OK
- BAL: stale-QB check Oct 29 18:58 ET: FLAG (STALE, DRIFT) - projected L.Jackson; depth-chart QB1 Lamar Jackson (threw 0 passes in wks [6, 7]); last-2-games passers {'T.Huntley': 65}; nflverse schedule QB Tyler Huntley; QB note notes/week8.json
- PHI: stale-QB check Oct 29 18:58 ET: FLAG (SCHED) - projected T.McKee; depth-chart QB1 Tanner McKee (threw 80 passes in wks [6, 7]); last-2-games passers {'T.McKee': 80}; nflverse schedule QB Jalen Hurts; QB note notes/week8.json
- TB: stale-QB check Oct 29 18:58 ET: FLAG (DRIFT, SCHED) - projected B.Mayfield; depth-chart QB1 Baker Mayfield (threw 11 passes in wks [6, 7]); last-2-games passers {'J.Daniels': 43, 'B.Mayfield': 11}; nflverse schedule QB Baker Mayfield; QB note notes/week8.json
- 25 other teams ok (projected QB = depth QB1 = last-2-games passer)