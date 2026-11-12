# GATE LOG - roster & injury gate (rulebook §1.5), built Oct 20 07:28 ET
Rule: a player is output only if ACTIVE on this team in BOTH Source A and Source B, has no unresolved negative transaction since Oct 1, and is not Out/Doubtful/IR. Unconfirmed = removed and his share redistributed. Former-team stats = context only.

Sources:
- A: ESPN team roster API (site.api.espn.com .../teams/{id}/roster), pulled Oct 20 07:28 ET
- B: nflverse weekly_rosters 2026 week 6 (NFL GSIS feed; downloaded Oct 19 19:13 ET)
- C: Sleeper players API (context only), pulled Oct 19 19:13 ET
- T: ESPN transactions API since Oct 1 (208 transactions; latest dated 2026-10-19T07:00Z; Oct 17 moves/elevations posted: 26), pulled Oct 20 07:28 ET
- I: NFL.com official injury report (reg6, pulled Oct 19 19:13 ET) + ESPN roster injury status (live, Oct 20 07:28 ET)
- X: Official 90-min inactives for the 1 PM ET games (98 players, teams ['ATL', 'BAL', 'CAR', 'CHI', 'CLE', 'IND', 'NE', 'NO', 'NYG', 'NYJ', 'PHI', 'PIT', 'SF', 'TB', 'TEN', 'WAS']), compiled Oct 18 ~11:45 ET from team-site/beat-writer posts on X, CBS Sports live tracker, ESPN injuries API; file inactives/official_inactives.csv. Late games (4:05/4:25 PM, SNF, MNF): inactives not yet released, latest injury news used

Totals: 493 players checked (every player with a 2026 pass/rush/target for the team, plus current offensive skill players on the ESPN roster), 126 removed, 367 passed.

## HOU: checked 19, passed 11 with 2026 HOU stats + 4 without, removed 4
- REMOVED David Montgomery (00-0035685): Source B: HOU status INA (not ACT on HOU)
- REMOVED Jared Wayne (00-0038728): Source A (ESPN roster): not on HOU roster (not found on any pulled roster); Source B: HOU CUT
- REMOVED Lewis Bond (00-0041467): Source B: HOU status DEV (not ACT on HOU)
- REMOVED Marlin Klein (00-0041472): Source B: HOU status INA (not ACT on HOU)
## JAX: checked 17, passed 13 with 2026 JAX stats + 2 without, removed 2
- REMOVED CJ Williams (00-0041106): Source B: JAX status INA (not ACT on JAX) [no current-team stats]
- REMOVED Nick Mullens (00-0033319): Source B: JAX status DEV (not ACT on JAX)
## CHI: checked 17, passed 12 with 2026 CHI stats + 1 without, removed 4
- REMOVED Case Keenum (00-0028986): Source B: CHI status INA (not ACT on CHI)
- REMOVED Kaden Davis (00-0037380): Source B: CHI status DEV (not ACT on CHI) [no current-team stats]
- REMOVED Kyle Monangai (00-0040236): Source B: CHI status INA (not ACT on CHI)
- REMOVED Miller Moss (00-0041172): Source B: CHI status DEV (not ACT on CHI) [no current-team stats]
- FLAG Caleb Williams: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## ATL: checked 17, passed 13 with 2026 ATL stats + 1 without, removed 3
- REMOVED Andy Dalton (00-0027973): Source B (nflverse weekly roster wk6): not found -> cannot confirm [no current-team stats]
- REMOVED Cooper Rush (00-0033662): Source A (ESPN roster): not on ATL roster (not found on any pulled roster); Source B: ATL INA
- REMOVED Jack Strand (00-0041194): Source B: ATL status INA (not ACT on ATL)
## BAL: checked 18, passed 10 with 2026 BAL stats + 3 without, removed 5
- REMOVED Chris Moore (00-0032398): Source A: ESPN group practiceSquad
- REMOVED Durham Smythe (00-0034798): Source A: ESPN group injuredReserveOrOut
- REMOVED Elijah Sarratt (00-0040876): Source B: BAL status INA (not ACT on BAL)
- REMOVED Lamar Jackson (00-0034796): Source B: BAL status INA (not ACT on BAL)
- REMOVED Matt Hibner (00-0040879): Source B: BAL status INA (not ACT on BAL)
- FLAG Ja'Kobi Lane: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
- FLAG Rashod Bateman: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## CLE: checked 18, passed 11 with 2026 CLE stats + 4 without, removed 3
- REMOVED Quinshon Judkins (00-0040784): Source B: CLE status INA (not ACT on CLE)
- REMOVED Raheim Sanders (00-0040466): Source A: ESPN group injuredReserveOrOut
- REMOVED Taylen Green (00-0041092): Source B: CLE status INA (not ACT on CLE) [no current-team stats]
## TEN: checked 17, passed 10 with 2026 TEN stats + 4 without, removed 3
- REMOVED Kalel Mullings (00-0040205): Source B: TEN status DEV (not ACT on TEN)
- REMOVED Kylen Granson (00-0036876): Source B: TEN status INA (not ACT on TEN)
- REMOVED Nicholas Singleton (00-0040886): Source B: TEN status INA (not ACT on TEN)
- FLAG Tyjae Spears: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## IND: checked 19, passed 9 with 2026 IND stats + 5 without, removed 5
- REMOVED Alec Pierce (00-0037664): Source A: ESPN group injuredReserveOrOut
- REMOVED Ashton Dulin (00-0035021): Source B: IND status INA (not ACT on IND)
- REMOVED Nick Westbrook-Ikhine (00-0036182): Source B: IND status DEV (not ACT on IND)
- REMOVED Riley Leonard (00-0040206): Source B: IND status INA (not ACT on IND) [no current-team stats]
- REMOVED Tyler Warren (00-0040128): Source B: IND status INA (not ACT on IND)
- FLAG Anthony Gould: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## NYJ: checked 20, passed 10 with 2026 NYJ stats + 4 without, removed 6
- REMOVED Adonai Mitchell (00-0039890): Source B: NYJ status INA (not ACT on NYJ)
- REMOVED Arian Smith (00-0040582): Source A: ESPN group injuredReserveOrOut
- REMOVED Breece Hall (00-0038120): Source B: NYJ status INA (not ACT on NYJ)
- REMOVED Sterling Shepard (00-0032385): Source B: NYJ status DEV (not ACT on NYJ)
- REMOVED Tim Patrick (00-0033375): Source A: ESPN group injuredReserveOrOut
- REMOVED Will Levis (00-0039152): Source B: NYJ status DEV (not ACT on NYJ) [no current-team stats]
- FLAG Kenyon Sadiq: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
- FLAG Omar Cooper Jr.: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## NE: checked 19, passed 11 with 2026 NE stats + 1 without, removed 7
- REMOVED Behren Morton (00-0041123): Source B: NE status INA (not ACT on NE) [no current-team stats]
- REMOVED Jalen Hurd (00-0034971): Source B (nflverse weekly roster wk6): not found -> cannot confirm [no current-team stats]
- REMOVED Lan Larison (00-0040568): Source A (ESPN roster): not on NE roster (not found on any pulled roster); Source B: NE DEV
- REMOVED Mack Hollins (00-0033555): Source A: ESPN group injuredReserveOrOut
- REMOVED Reggie Gilliam (00-0036187): Source A: ESPN group injuredReserveOrOut
- REMOVED Romeo Doubs (00-0037816): Source A: ESPN group injuredReserveOrOut
- REMOVED Tanner Arkin (00-0041314): Source B: NE status INA (not ACT on NE) [no current-team stats]
- FLAG TreVeyon Henderson: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
- FLAG A.J. Brown: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## NO: checked 18, passed 12 with 2026 NO stats + 2 without, removed 4
- REMOVED Jalen Moreno-Cropper (00-0038740): Source B: NO status DEV (not ACT on NO) [no current-team stats]
- REMOVED Kevin Austin Jr. (00-0037231): Source A: ESPN group practiceSquad
- REMOVED Travis Etienne Jr. (00-0036973): Source A: ESPN group injuredReserveOrOut
- REMOVED Zach Wilson (00-0037013): Source B: NO status INA (not ACT on NO) [no current-team stats]
- FLAG Alvin Kamara: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
- FLAG Chris Olave: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## NYG: checked 20, passed 12 with 2026 NYG stats + 2 without, removed 6
- REMOVED Braxton Berrios (00-0034419): Source A: ESPN group injuredReserveOrOut
- REMOVED Dalen Cambre (00-0040431): Source B: NYG status DEV (not ACT on NYG) [no current-team stats]
- REMOVED Jake Haener (00-0038998): Source B: NYG status INA (not ACT on NYG) [no current-team stats]
- REMOVED Jaxson Dart (00-0040691): Source A: ESPN group injuredReserveOrOut
- REMOVED O.Beckham (00-0031235): Source A (ESPN roster): not on NYG roster (not found on any pulled roster); Source B: not found
- REMOVED Theo Johnson (00-0039847): Source B: NYG status INA (not ACT on NYG)
- FLAG Darnell Mooney: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## CAR: checked 21, passed 11 with 2026 CAR stats + 2 without, removed 8
- REMOVED AJ Dillon (00-0036265): Source B: CAR status INA (not ACT on CAR)
- REMOVED Anthony Tyus III (00-0040394): Transaction 2026-10-08: "Signed RB Anthony Tyus III to the practice squad." (both rosters active but transaction unresolved -> cannot confirm) [no current-team stats]
- REMOVED Haynes King (00-0041149): Source B: CAR status INA (not ACT on CAR) [no current-team stats]
- REMOVED Ja'Tavion Sanders (00-0039356): Source B: CAR status INA (not ACT on CAR) [no current-team stats]
- REMOVED Ja'seem Reed (00-0040265): Source B: CAR status DEV (not ACT on CAR)
- REMOVED Jimmy Horn Jr. (00-0040218): Source A: on CLE roster, not CAR (traded/claimed); former-team stats context only
- REMOVED Jonathon Brooks (00-0039344): Source A: ESPN group injuredReserveOrOut
- REMOVED Xavier Legette (00-0039342): Source A: ESPN group injuredReserveOrOut
- FLAG Trevor Etienne: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## PHI: checked 22, passed 7 with 2026 PHI stats + 7 without, removed 8
- REMOVED Andy Dalton (00-0027973): Source A: on ATL roster, not PHI (traded/claimed); former-team stats context only
- REMOVED Hollywood Brown (00-0035662): Source B: PHI status INA (not ACT on PHI)
- REMOVED Jalen Hurts (00-0036389): Source A: ESPN group injuredReserveOrOut
- REMOVED Joe Milton (00-0039398): Source B: PHI status INA (not ACT on PHI) [no current-team stats]
- REMOVED Saquon Barkley (00-0034844): Source B: PHI status INA (not ACT on PHI)
- REMOVED Tank Bigsby (00-0038555): Source B: PHI status RES (not ACT on PHI)
- REMOVED Will Shipley (00-0039746): Source A: ESPN group injuredReserveOrOut
- REMOVED Zach Ertz (00-0030061): Source B: PHI status DEV (not ACT on PHI)
- FLAG Carson Steele: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## PIT: checked 22, passed 12 with 2026 PIT stats + 4 without, removed 6
- REMOVED Ben Skowronek (00-0036862): Source B: PIT status INA (not ACT on PIT)
- REMOVED Drew Allar (00-0041565): Source B: PIT status INA (not ACT on PIT) [no current-team stats]
- REMOVED Eli Heidenreich (00-0041490): Source B: PIT status INA (not ACT on PIT) [no current-team stats]
- REMOVED Michael Pittman Jr. (00-0036252): Source A: ESPN group injuredReserveOrOut
- REMOVED Roman Wilson (00-0039739): Source A: ESPN group injuredReserveOrOut
- REMOVED Will Howard (00-0040203): Source B: PIT status INA (not ACT on PIT) [no current-team stats]
- FLAG Rico Dowdle: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
- FLAG Pat Freiermuth: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## TB: checked 17, passed 10 with 2026 TB stats + 4 without, removed 3
- REMOVED Baker Mayfield (00-0034855): Source B: TB status INA (not ACT on TB)
- REMOVED Jalen McMillan (00-0039855): Source A: ESPN group injuredReserveOrOut
- REMOVED Sean Tucker (00-0038951): Source B: TB status INA (not ACT on TB)
## ARI: checked 19, passed 10 with 2026 ARI stats + 5 without, removed 4
- REMOVED Carson Beck (00-0041561): Source B: ARI status INA (not ACT on ARI) [no current-team stats]
- REMOVED Hunter Long (00-0037004): Source A: ESPN group injuredReserveOrOut
- REMOVED Jeremiyah Love (00-0041027): Source B: ARI status INA (not ACT on ARI)
- REMOVED Marvin Harrison Jr. (00-0039849): Source A: on HOU roster, not ARI (traded/claimed); former-team stats context only
## LA: checked 20, passed 10 with 2026 LA stats + 3 without, removed 7
- REMOVED CJ Daniels (00-0041399): Source B: LA status INA (not ACT on LA) [no current-team stats]
- REMOVED Davante Adams (00-0031381): Injury: NFL.com not listed, ESPN ['Out']
- REMOVED Ronnie Rivers (00-0037557): Source A: ESPN group injuredReserveOrOut
- REMOVED Terrance Ferguson (00-0040737): Source A: ESPN group injuredReserveOrOut
- REMOVED Tutu Atwell (00-0036849): Source B: LA status INA (not ACT on LA)
- REMOVED Ty Simpson (00-0041568): Source B: LA status INA (not ACT on LA) [no current-team stats]
- REMOVED Xavier Smith (00-0038359): Source A: on SF roster, not LA (traded/claimed); former-team stats context only
## LAC: checked 20, passed 12 with 2026 LAC stats + 3 without, removed 5
- REMOVED Alec Ingold (00-0035125): Source A: ESPN group injuredReserveOrOut
- REMOVED David Njoku (00-0033885): Source A: ESPN group injuredReserveOrOut
- REMOVED Marquez Valdes-Scantling (00-0034272): Source A (ESPN roster): not on LAC roster (not found on any pulled roster); Source B: LAC CUT
- REMOVED Patrick Herbert (00-0040331): Source B: LAC status DEV (not ACT on LAC) [no current-team stats]
- REMOVED Tre' Harris (00-0040727): Source B: LAC status INA (not ACT on LAC)
- FLAG Ladd McConkey: QUESTIONABLE (inactives not yet released)
- FLAG Brenen Thompson: QUESTIONABLE (inactives not yet released)
- FLAG KeAndre Lambert-Smith: QUESTIONABLE (inactives not yet released)
## KC: checked 21, passed 12 with 2026 KC stats + 5 without, removed 4
- REMOVED Garrett Nussmeier (00-0040906): Source B: KC status INA (not ACT on KC) [no current-team stats]
- REMOVED Jared Wiley (00-0039824): Source B: KC status INA (not ACT on KC) [no current-team stats]
- REMOVED Rashee Rice (00-0039067): Source B: KC status INA (not ACT on KC)
- REMOVED Tyquan Thornton (00-0038104): Source A: ESPN group injuredReserveOrOut
## BUF: checked 16, passed 11 with 2026 BUF stats + 3 without, removed 2
- REMOVED DJ Moore (00-0034827): Source B: BUF status INA (not ACT on BUF)
- REMOVED Frank Gore Jr. (00-0039471): Source A: ESPN group practiceSquad
## LV: checked 19, passed 14 with 2026 LV stats + 0 without, removed 5
- REMOVED Aidan O'Connell (00-0038579): Source B: LV status INA (not ACT on LV) [no current-team stats]
- REMOVED Chris Myarick (00-0035345): Source B: LV status DEV (not ACT on LV) [no current-team stats]
- REMOVED Deven Thompkins (00-0037487): Source B: LV status DEV (not ACT on LV)
- REMOVED Jack Bech (00-0040729): Source A: ESPN group injuredReserveOrOut
- REMOVED Roman Hemby (00-0040998): Source B: LV status DEV (not ACT on LV) [no current-team stats]
## DAL: checked 15, passed 12 with 2026 DAL stats + 1 without, removed 2
- REMOVED Camden Brown (00-0040930): Source B: DAL status INA (not ACT on DAL) [no current-team stats]
- REMOVED Emari Demercado (00-0038705): Source B: DAL status INA (not ACT on DAL)
- FLAG KaVontae Turpin: QUESTIONABLE (inactives not yet released)
## GB: checked 19, passed 12 with 2026 GB stats + 3 without, removed 4
- REMOVED Chris Brooks (00-0038685): Source A: ESPN group injuredReserveOrOut
- REMOVED Jayden Reed (00-0039146): Source A: ESPN group injuredReserveOrOut
- REMOVED Josh Jacobs (00-0035700): Source B: GB status EXE (not ACT on GB) [no current-team stats]
- REMOVED Skyy Moore (00-0038090): Source A: ESPN group injuredReserveOrOut
- FLAG Savion Williams: QUESTIONABLE (inactives not yet released)
## WAS: checked 21, passed 13 with 2026 WAS stats + 1 without, removed 7
- REMOVED Craig Reynolds (00-0035567): Source B: WAS status DEV (not ACT on WAS)
- REMOVED Jacory Croskey-Merritt (00-0040242): Transaction 2026-10-19: "Reinstated CB Trey Amos, LB Jordan Magee and RB Jeremy McNichols from injured reserve. Elevated LB T.J. Maguranyanga from the practice squad" (both rosters active but transaction unresolved -> cannot confirm)
- REMOVED Jaylin Lane (00-0040164): Source B: WAS status RES (not ACT on WAS)
- REMOVED K.Allen (00-0041096): Source A (ESPN roster): not on WAS roster (not found on any pulled roster); Source B: not found
- REMOVED Marcus Mariota (00-0032268): OFFICIAL INACTIVE Oct 18 (sources: MNF Oct 19: X @NickiJhabvala 6:47 PM ET; John Keim via X @The_NSMT 6:52 PM ET; X @FF_Today 6:52 PM ET)
- REMOVED Terry McLaurin (00-0035659): Injury: NFL.com not listed, ESPN ['Out'] (not on official inactive list, but injury report says out -> cannot confirm active)
- REMOVED Van Jefferson (00-0036415): Source B: WAS status DEV (not ACT on WAS) [no current-team stats]
- FLAG Stefon Diggs: was QUESTIONABLE -> ACTIVE (not on official 11:30 ET inactive list)
## SF: checked 22, passed 12 with 2026 SF stats + 1 without, removed 9
- REMOVED Brandon Aiyuk (00-0036261): Source B (nflverse weekly roster wk6): not found -> cannot confirm [no current-team stats]
- REMOVED Christian Kirk (00-0034775): Source B: SF status RES (not ACT on SF) [no current-team stats]
- REMOVED Deebo Samuel Sr. (00-0035719): OFFICIAL INACTIVE Oct 18 (sources: MNF Oct 19: X @MaioccoNBCS 6:47 PM ET; X @mattbarrows 6:46 PM ET; X @nwagoner 6:46 PM ET; X @JoshDubowAP 6:46 PM ET)
- REMOVED Demarcus Robinson (00-0032775): Source A: ESPN group injuredReserveOrOut
- REMOVED Jack Stoll (00-0036741): Source B: SF status DEV (not ACT on SF) [no current-team stats]
- REMOVED K.Hodge (00-0034854): Source A (ESPN roster): not on SF roster (not found on any pulled roster); Source B: not found
- REMOVED Kurtis Rourke (00-0040589): OFFICIAL INACTIVE Oct 18 (sources: MNF Oct 19: X @MaioccoNBCS; X @mattbarrows; X @nwagoner (emergency 3rd QB)) [no current-team stats]
- REMOVED Malik Turner (00-0034867): Source B: SF status DEV (not ACT on SF) [no current-team stats]
- REMOVED Mike Evans (00-0031408): Injury: NFL.com Questionable, ESPN ['Doubtful'] (not on official inactive list, but injury report says out -> cannot confirm active)