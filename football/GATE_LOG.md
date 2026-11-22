# GATE LOG - roster & injury gate (rulebook §1.5), built Nov 20 18:19 ET
Injury freshness: injury files pulled Fri Nov 20 18:17 ET (0.0 h ago; limit 24 h); NFL.com week 11 verified=True, report day 2026-11-20, 293 rows / 26 teams; ESPN 800 rows
Rule: a player is output only if ACTIVE on this team in BOTH Source A and Source B, has no unresolved negative transaction since Oct 1, and is not Out/Doubtful/IR. Unconfirmed = removed and his share redistributed. Former-team stats = context only.

Sources:
- A: ESPN team roster API (site.api.espn.com .../teams/{id}/roster), pulled Nov 20 18:19 ET
- B: nflverse weekly_rosters 2026 week 11 (NFL GSIS feed; downloaded Nov 20 18:17 ET)
- C: Sleeper players API (context only), pulled Nov 20 18:17 ET
- T: ESPN transactions API since Oct 1 (598 transactions; latest dated 2026-11-20T08:00Z; Oct 17 moves/elevations posted: 416), pulled Nov 20 18:19 ET
- I: NFL.com official injury report (reg6, pulled Nov 20 18:17 ET) + ESPN roster injury status (live, Nov 20 18:19 ET)
- X: Official 90-min inactives, week 11: 12 players for released teams HOU (2026-11-19 18:45, ESPN game roster (7)), IND (2026-11-19 18:45, ESPN game roster (5)); file inactives/official_inactives.csv. Teams not listed: inactives not yet released, latest injury news used
- P: Practice-status rule (DNP every logged practice day + no game designation -> pending): 54 players qualify (inactives/practice_log.csv)

Totals: 535 players checked (every player with a 2026 pass/rush/target for the team, plus current offensive skill players on the ESPN roster), 144 removed, 391 passed.

## IND: checked 20, passed 12 with 2026 IND stats + 1 without, removed 7
- REMOVED Alec Pierce (00-0037664): Source A: ESPN group injuredReserveOrOut
- REMOVED Daniel Jones (00-0035710): Source A (ESPN roster): not on IND roster (not found on any pulled roster); Source B: IND ACT
- REMOVED Josh Downs (00-0038997): Source A: on KC roster, not IND (traded/claimed); former-team stats context only
- REMOVED Keenan Allen (00-0030279): Source A: on SF roster, not IND (traded/claimed); former-team stats context only
- REMOVED Mo Alie-Cox (00-0033217): Source A: ESPN group injuredReserveOrOut
- REMOVED Riley Leonard (00-0040206): Source B: IND status INA (not ACT on IND) [no current-team stats]
- REMOVED Will Mallory (00-0038394): Source B: IND status INA (not ACT on IND)
- FLAG Seth McGowan: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
- FLAG Anthony Gould: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## HOU: checked 22, passed 12 with 2026 HOU stats + 1 without, removed 9
- REMOVED Brevin Jordan (00-0036556): Source B: HOU status INA (not ACT on HOU)
- REMOVED Dare Ogunbowale (00-0033854): Source B: HOU status DEV (not ACT on HOU)
- REMOVED Jared Wayne (00-0038728): Source A: on MIA roster, not HOU (traded/claimed); former-team stats context only
- REMOVED Jawhar Jordan (00-0039405): Source B: HOU status DEV (not ACT on HOU)
- REMOVED Jaylin Noel (00-0040138): Source B: HOU status RES (not ACT on HOU)
- REMOVED Lewis Bond (00-0041467): Source B: HOU status DEV (not ACT on HOU)
- REMOVED Marvin Harrison Jr. (00-0039849): Source B: HOU status INA (not ACT on HOU)
- REMOVED Tank Dell (00-0038977): Source A: ESPN group injuredReserveOrOut
- REMOVED Woody Marks (00-0040583): Source B: HOU status INA (not ACT on HOU)
- FLAG Kayshon Boutte: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## MIA: checked 22, passed 13 with 2026 MIA stats + 2 without, removed 7
- REMOVED Bradley Pinion (00-0032065): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Did Not Participate In Practice'); held with his position group until official inactives
- REMOVED Carlos Washington Jr. (00-0038930): Source B: MIA status DEV (not ACT on MIA)
- REMOVED De'Von Achane (00-0039040): Source A: ESPN group injuredReserveOrOut
- REMOVED Jalen Reagor (00-0036387): Source B: MIA status DEV (not ACT on MIA)
- REMOVED Jared Wayne (00-0038728): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Did Not Participate In Practice'); held with his position group until official inactives [no current-team stats]
- REMOVED Malik Willis (00-0038128): Source A: ESPN group injuredReserveOrOut
- REMOVED R.Miller (00-0038824): Source A (ESPN roster): not on MIA roster (not found on any pulled roster); Source B: not found
## BUF: checked 18, passed 13 with 2026 BUF stats + 1 without, removed 4
- REMOVED Dalton Kincaid (00-0038933): Injury: NFL.com not listed, ESPN ['Doubtful']
- REMOVED Frank Gore Jr. (00-0039471): Source A: ESPN group practiceSquad
- REMOVED Joshua Palmer (00-0036988): Source A: ESPN group injuredReserveOrOut
- REMOVED Shane Buechele (00-0036679): Source B: BUF status DEV (not ACT on BUF) [no current-team stats]
- FLAG Jackson Hawes: QUESTIONABLE (inactives not yet released)
## NO: checked 21, passed 13 with 2026 NO stats + 2 without, removed 6
- REMOVED Cedric Tillman (00-0038979): Source B: NO status DEV (not ACT on NO) [no current-team stats]
- REMOVED Jalen Moreno-Cropper (00-0038740): Source B: NO status DEV (not ACT on NO) [no current-team stats]
- REMOVED Kendre Miller (00-0038551): Source A: on DAL roster, not NO (traded/claimed); former-team stats context only
- REMOVED Kevin Austin Jr. (00-0037231): Source A: ESPN group practiceSquad
- REMOVED Treyton Welch (00-0039518): Source A: ESPN group practiceSquad
- REMOVED Zamir White (00-0038040): Source B: NO status DEV (not ACT on NO)
## CHI: checked 18, passed 13 with 2026 CHI stats + 1 without, removed 4
- REMOVED Cole Kmet (00-0036290): Source A: ESPN group injuredReserveOrOut
- REMOVED Kaden Davis (00-0037380): Source B: CHI status DEV (not ACT on CHI) [no current-team stats]
- REMOVED Miller Moss (00-0041172): Source B: CHI status DEV (not ACT on CHI) [no current-team stats]
- REMOVED Salvon Ahmed (00-0036020): Source B: CHI status DEV (not ACT on CHI)
- FLAG Zavion Thomas: QUESTIONABLE (inactives not yet released)
## TEN: checked 19, passed 12 with 2026 TEN stats + 3 without, removed 4
- REMOVED K.J. Osborn (00-0036345): Source B: TEN status DEV (not ACT on TEN) [no current-team stats]
- REMOVED Kalel Mullings (00-0040205): Source B: TEN status DEV (not ACT on TEN)
- REMOVED Michael Carter (00-0036924): Source A: ESPN group practiceSquad
- REMOVED Wan'Dale Robinson (00-0038117): Source A: ESPN group injuredReserveOrOut
- FLAG Tony Pollard: PENDING DNP-ALL-WEEK: did not practice all week (Thu, Fri reports: DNP) and has no game designation, pending official inactives
- FLAG Tyjae Spears: QUESTIONABLE (inactives not yet released)
- FLAG Carnell Tate: QUESTIONABLE (inactives not yet released)
## DAL: checked 18, passed 9 with 2026 DAL stats + 3 without, removed 6
- REMOVED Emari Demercado (00-0038705): Source A: on HOU roster, not DAL (traded/claimed); former-team stats context only
- REMOVED Israel Abanikanda (00-0038389): Source B: DAL status DEV (not ACT on DAL)
- REMOVED Jake Ferguson (00-0038041): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Did Not Participate In Practice'); held with his position group until official inactives
- REMOVED Jonathan Mingo (00-0039062): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Did Not Participate In Practice'); held with his position group until official inactives
- REMOVED Jordan Hudson (00-0040934): Source B: DAL status DEV (not ACT on DAL)
- REMOVED Tyler Goodson (00-0037120): Source A: ESPN group injuredReserveOrOut
- FLAG Luke Schoonmaker: QUESTIONABLE (inactives not yet released)
## TB: checked 17, passed 13 with 2026 TB stats + 2 without, removed 2
- REMOVED Jalen McMillan (00-0039855): Source A: ESPN group injuredReserveOrOut
- REMOVED Josh Williams (00-0040429): Source B: TB status DEV (not ACT on TB) [no current-team stats]
- FLAG Baker Mayfield: QUESTIONABLE (inactives not yet released)
- FLAG Bucky Irving: PENDING DNP-ALL-WEEK: did not practice all week (Thu, Fri reports: DNP) and has no game designation, pending official inactives
- FLAG Chris Godwin Jr.: PENDING DNP-ALL-WEEK: did not practice all week (Thu, Fri reports: DNP) and has no game designation, pending official inactives
## DET: checked 17, passed 14 with 2026 DET stats + 0 without, removed 3
- REMOVED Jabari Small (00-0039652): Source B: DET status DEV (not ACT on DET) [no current-team stats]
- REMOVED Jackson Meeks (00-0040390): Source A: ESPN group practiceSquad
- REMOVED Justin Jackson (00-0034440): Source B (nflverse weekly roster wk11): not found -> cannot confirm [no current-team stats]
- FLAG Sione Vaki: QUESTIONABLE (inactives not yet released)
- FLAG Tyler Conklin: Sleeper lists None (context; A+B agree on DET)
## ARI: checked 25, passed 13 with 2026 ARI stats + 2 without, removed 10
- REMOVED Gardner Minshew II (00-0035289): Source A: ESPN group injuredReserveOrOut
- REMOVED Jacoby Brissett (00-0033119): Source A: on BAL roster, not ARI (traded/claimed); former-team stats context only
- REMOVED Jalen Brooks (00-0038640): Source B: ARI status RES (not ACT on ARI)
- REMOVED Jeremiyah Love (00-0041027): Source A: ESPN group injuredReserveOrOut
- REMOVED Jerome Ford (00-0037267): Source B: ARI status DEV (not ACT on ARI) [no current-team stats]
- REMOVED Kendrick Bourne (00-0033307): Source A: ESPN group injuredReserveOrOut
- REMOVED Marvin Harrison Jr. (00-0039849): Source A: on HOU roster, not ARI (traded/claimed); former-team stats context only
- REMOVED Michael Wilson (00-0038559): Source A: ESPN group injuredReserveOrOut
- REMOVED Shawn Bowman (00-0039550): Source B: ARI status DEV (not ACT on ARI) [no current-team stats]
- REMOVED Zay Jones (00-0033891): Source B: ARI status DEV (not ACT on ARI)
- FLAG Carson Beck: QUESTIONABLE (inactives not yet released)
## KC: checked 23, passed 15 with 2026 KC stats + 2 without, removed 6
- REMOVED Brashard Smith (00-0040078): Source A: ESPN group injuredReserveOrOut
- REMOVED Jacob De Jesus (00-0040967): Source B: KC status CUT (not ACT on KC) [no current-team stats]
- REMOVED Justin Watson (00-0034386): Source B: KC status DEV (not ACT on KC)
- REMOVED Kenneth Walker III (00-0038134): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Did Not Participate In Practice'); held with his position group until official inactives
- REMOVED Nate Carter (00-0040547): Source B: KC status DEV (not ACT on KC)
- REMOVED Tyquan Thornton (00-0038104): Source A: ESPN group injuredReserveOrOut
## PIT: checked 22, passed 14 with 2026 PIT stats + 4 without, removed 4
- REMOVED Brandon Johnson (00-0037382): Source A: ESPN group practiceSquad
- REMOVED Brandon Smith (00-0036775): Source A (ESPN roster): not on PIT roster (not found on any pulled roster); Source B: PIT CUT
- REMOVED Michael Pittman Jr. (00-0036252): Source A: ESPN group injuredReserveOrOut
- REMOVED Roman Wilson (00-0039739): Source A: ESPN group injuredReserveOrOut
## PHI: checked 24, passed 13 with 2026 PHI stats + 2 without, removed 9
- REMOVED A.Dalton (00-0027973): Source A (ESPN roster): not on PHI roster (not found on any pulled roster); Source B: not found
- REMOVED C.Steele (00-0039325): Source A (ESPN roster): not on PHI roster (not found on any pulled roster); Source B: not found
- REMOVED Dameon Pierce (00-0037258): Source B (nflverse weekly roster wk11): not found -> cannot confirm
- REMOVED Dontayvion Wicks (00-0038393): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Limited Participation in Practice'); held with his position group until official inactives
- REMOVED Elijah Mitchell (00-0036567): Source B: PHI status DEV (not ACT on PHI)
- REMOVED Jalen Hurts (00-0036389): Source A: ESPN group injuredReserveOrOut
- REMOVED M.Brown (00-0035662): Source A (ESPN roster): not on PHI roster (not found on any pulled roster); Source B: not found
- REMOVED Tank Bigsby (00-0038555): Source B: PHI status RES (not ACT on PHI)
- REMOVED Will Shipley (00-0039746): Source A: ESPN group injuredReserveOrOut
## BAL: checked 21, passed 14 with 2026 BAL stats + 2 without, removed 5
- REMOVED Chris Moore (00-0032398): Source B: BAL status DEV (not ACT on BAL)
- REMOVED Durham Smythe (00-0034798): Source A: ESPN group injuredReserveOrOut
- REMOVED Lamar Jackson (00-0034796): Source A: ESPN group injuredReserveOrOut
- REMOVED Nick Vannett (00-0032394): Source B: BAL status DEV (not ACT on BAL) [no current-team stats]
- REMOVED Tyler Huntley (00-0035993): Source A: ESPN group injuredReserveOrOut
## CAR: checked 21, passed 14 with 2026 CAR stats + 3 without, removed 4
- REMOVED David Moore (00-0033589): Source A: ESPN group practiceSquad
- REMOVED Ja'seem Reed (00-0040265): Source B: CAR status DEV (not ACT on CAR)
- REMOVED Ji.Horn (00-0040218): Source A (ESPN roster): not on CAR roster (not found on any pulled roster); Source B: not found
- REMOVED Jonathon Brooks (00-0039344): Source A: ESPN group injuredReserveOrOut
- FLAG Tommy Tremble: QUESTIONABLE (inactives not yet released)
- FLAG Darren Waller: QUESTIONABLE (inactives not yet released)
## NYJ: checked 20, passed 12 with 2026 NYJ stats + 2 without, removed 6
- REMOVED Arian Smith (00-0040582): Source A: ESPN group injuredReserveOrOut
- REMOVED Isaiah Williams (00-0039451): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Did Not Participate In Practice'); held with his position group until official inactives
- REMOVED Omar Cooper Jr. (00-0041511): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Did Not Participate In Practice'); held with his position group until official inactives
- REMOVED Sterling Shepard (00-0032385): Source B: NYJ status DEV (not ACT on NYJ)
- REMOVED Tim Patrick (00-0033375): Source A: ESPN group injuredReserveOrOut
- REMOVED Will Levis (00-0039152): Source B: NYJ status DEV (not ACT on NYJ) [no current-team stats]
## LAC: checked 21, passed 14 with 2026 LAC stats + 1 without, removed 6
- REMOVED Alec Ingold (00-0035125): Source A: ESPN group injuredReserveOrOut
- REMOVED Brenen Thompson (00-0041550): Injury: NFL.com not listed, ESPN ['Doubtful']
- REMOVED Hayden Rucci (00-0039489): Source A: on PHI roster, not LAC (traded/claimed); former-team stats context only
- REMOVED Josiah Deguara (00-0036332): Source B: LAC status DEV (not ACT on LAC) [no current-team stats]
- REMOVED Marquez Valdes-Scantling (00-0034272): Source A: on PIT roster, not LAC (traded/claimed); former-team stats context only
- REMOVED Patrick Herbert (00-0040331): Source B: LAC status DEV (not ACT on LAC) [no current-team stats]
- FLAG Charlie Kolar: QUESTIONABLE (inactives not yet released)
- FLAG Ladd McConkey: QUESTIONABLE (inactives not yet released)
## LV: checked 22, passed 14 with 2026 LV stats + 2 without, removed 6
- REMOVED Carter Runyon (00-0040488): Source B: LV status DEV (not ACT on LV) [no current-team stats]
- REMOVED Chris Myarick (00-0035345): Source B (nflverse weekly roster wk11): not found -> cannot confirm [no current-team stats]
- REMOVED Deven Thompkins (00-0037487): Source B: LV status DEV (not ACT on LV)
- REMOVED Jack Bech (00-0040729): Transaction 2026-10-26: "Designated WR Jack Bech to return from injured reserve." (both rosters active but transaction unresolved -> cannot confirm)
- REMOVED Kirk Cousins (00-0029604): Source A: on MIN roster, not LV (traded/claimed); former-team stats context only
- REMOVED Roman Hemby (00-0040998): Source B: LV status DEV (not ACT on LV) [no current-team stats]
- FLAG Brock Bowers: QUESTIONABLE (inactives not yet released)
## DEN: checked 20, passed 12 with 2026 DEN stats + 3 without, removed 5
- REMOVED Cody Schrader (00-0039703): Source B: DEN status DEV (not ACT on DEN) [no current-team stats]
- REMOVED Kolbe Katsis (00-0041292): Source B: DEN status DEV (not ACT on DEN) [no current-team stats]
- REMOVED Pat Bryant (00-0040134): Source A: ESPN group injuredReserveOrOut
- REMOVED RJ Harvey (00-0040730): Source A: ESPN group injuredReserveOrOut
- REMOVED Tyler Badie (00-0037085): Source A: ESPN group injuredReserveOrOut
## JAX: checked 17, passed 15 with 2026 JAX stats + 1 without, removed 1
- REMOVED Nick Mullens (00-0033319): Source B: JAX status DEV (not ACT on JAX)
- FLAG Bhayshul Tuten: PENDING DNP-ALL-WEEK: did not practice all week (Thu, Fri reports: DNP) and has no game designation, pending official inactives
## NYG: checked 23, passed 13 with 2026 NYG stats + 1 without, removed 9
- REMOVED Braxton Berrios (00-0034419): Source A: ESPN group injuredReserveOrOut
- REMOVED Charlie Jones (00-0038576): Source A: ESPN group practiceSquad
- REMOVED Dalen Cambre (00-0040431): Source B: NYG status DEV (not ACT on NYG) [no current-team stats]
- REMOVED Gregory Desrosiers (00-0041376): Source A (ESPN roster): not on NYG roster (not found on any pulled roster); Source B: NYG ACT
- REMOVED Jaxson Dart (00-0040691): Source A: ESPN group injuredReserveOrOut
- REMOVED N.Harris (00-0036893): Source A (ESPN roster): not on NYG roster (not found on any pulled roster); Source B: not found
- REMOVED Odell Beckham Jr. (00-0031235): Source A: on MIN roster, not NYG (traded/claimed); former-team stats context only
- REMOVED Phil Mafah (00-0040021): Source B: NYG status DEV (not ACT on NYG) [no current-team stats]
- REMOVED Tyrone Tracy Jr. (00-0039384): Source B: NYG status RES (not ACT on NYG)
## MIN: checked 21, passed 15 with 2026 MIN stats + 0 without, removed 6
- REMOVED Demond Claiborne (00-0041104): Source A: ESPN group injuredReserveOrOut
- REMOVED Devin Culp (00-0039754): Source B: MIN status DEV (not ACT on MIN) [no current-team stats]
- REMOVED Dillon Bell (00-0041342): Source B: MIN status DEV (not ACT on MIN) [no current-team stats]
- REMOVED Jordan Addison (00-0038994): Source A: ESPN group injuredReserveOrOut
- REMOVED Josh Oliver (00-0035249): Source A: ESPN group injuredReserveOrOut
- REMOVED Kyler Murray (00-0035228): UNCONFIRMED STALE-OUT (ESPN Out but NFL.com game status none, practice 'Did Not Participate In Practice'); held with his position group until official inactives
## SF: checked 21, passed 16 with 2026 SF stats + 2 without, removed 3
- REMOVED Brandon Aiyuk (00-0036261): Source B: SF status EXE (not ACT on SF) [no current-team stats]
- REMOVED Jack Stoll (00-0036741): Source B: SF status DEV (not ACT on SF) [no current-team stats]
- REMOVED KhaDarel Hodge (00-0034854): Source B: SF status DEV (not ACT on SF)
- FLAG Jordan James: QUESTIONABLE (inactives not yet released)
- FLAG Mac Jones: QUESTIONABLE (inactives not yet released)
- FLAG Mike Evans: QUESTIONABLE (inactives not yet released)
## CIN: checked 17, passed 12 with 2026 CIN stats + 2 without, removed 3
- REMOVED Andrei Iosivas (00-0038619): Source A: ESPN group injuredReserveOrOut
- REMOVED Erick All Jr. (00-0039814): Source A: ESPN group injuredReserveOrOut
- REMOVED Tanner Hudson (00-0034613): Source A: ESPN group injuredReserveOrOut
## WAS: checked 25, passed 16 with 2026 WAS stats + 0 without, removed 9
- REMOVED Craig Reynolds (00-0035567): Source B: WAS status DEV (not ACT on WAS)
- REMOVED Dyami Brown (00-0036626): Source A: ESPN group injuredReserveOrOut
- REMOVED Jacory Croskey-Merritt (00-0040242): Source A: ESPN group injuredReserveOrOut
- REMOVED Jaden Bradley (00-0041176): Source B: WAS status DEV (not ACT on WAS)
- REMOVED Jaylin Lane (00-0040164): Source B: WAS status RES (not ACT on WAS)
- REMOVED Jeremy McNichols (00-0033955): Source A: ESPN group injuredReserveOrOut
- REMOVED Kaytron Allen (00-0041096): Source A: on MIA roster, not WAS (traded/claimed); former-team stats context only
- REMOVED Malik Heath (00-0038465): Source B: WAS status DEV (not ACT on WAS) [no current-team stats]
- REMOVED Terry McLaurin (00-0035659): Source A: ESPN group injuredReserveOrOut
- FLAG Rachaad White: QUESTIONABLE (inactives not yet released)
- FLAG Treylon Burks: QUESTIONABLE (inactives not yet released)

## Stale-QB check (Nov 20 18:19 ET): OK
- ARI: stale-QB check Nov 20 18:19 ET: FLAG (DRIFT) - projected J.Johnson; depth-chart QB1 Carson Beck (threw 18 passes in wks [9, 10]); last-2-games passers {'G.Minshew': 30, 'C.Beck': 18}; nflverse schedule QB Gardner Minshew; QB note notes/week11.json
- BAL: stale-QB check Nov 20 18:19 ET: FLAG (SCHED) - projected J.Brissett; depth-chart QB1 Jacoby Brissett (threw 49 passes in wks [9, 10]); last-2-games passers {'J.Brissett': 49, 'J.Fagnano': 18, 'D.Henry': 1}; nflverse schedule QB Tyler Huntley; QB note notes/week11.json
- LV: stale-QB check Nov 20 18:19 ET: FLAG (DRIFT, SCHED) - projected F.Mendoza; depth-chart QB1 Fernando Mendoza (threw 29 passes in wks [9, 10]); last-2-games passers {'K.Cousins': 32, 'F.Mendoza': 29}; nflverse schedule QB Fernando Mendoza; QB note notes/week11.json
- 21 other teams ok (projected QB = depth QB1 = last-2-games passer)