
## Run Sun Oct 18 2026, 4:37 PM ET
Source: ESPN summary API box scores (site.api.espn.com/apis/site/v2/sports/football/nfl/summary), pulled 4:38 PM ET; nflverse not used (lags). Scorer: backtest/track_week6.py. No model changes.
Newly final: Houston Texans at Jacksonville Jaguars 34-31 (9:30 AM, frozen version only; dropped from post-inactives file as already final), Carolina Panthers at Philadelphia Eagles 25-14, New Orleans Saints at New York Giants 34-27, Chicago Bears at Atlanta Falcons 31-23, Baltimore Ravens at Cleveland Browns 10-13, New York Jets at New England Patriots 19-26, Tennessee Titans at Indianapolis Colts 26-20.

### Running hit rate, frozen version
| stat | hits/n | rate |
|---|---|---|
| winner | 3/7 | 43% |
| margin | 3/7 | 43% |
| total | 3/7 | 43% |
| team points | 6/14 | 43% |
| team sacks | 5/14 | 36% |
| team total yards | 3/14 | 21% |
| pass att | 5/11 | 45% |
| completions | 7/11 | 64% |
| pass yds | 4/11 | 36% |
| rush att | 8/14 | 57% |
| rush yds | 7/16 | 44% |
| receptions | 30/61 | 49% |
| rec yds | 20/52 | 38% |
| all lines | 104/239 | 44% |

### Running hit rate, post_inactives version
| stat | hits/n | rate |
|---|---|---|
| winner | 4/6 | 67% |
| margin | 3/6 | 50% |
| total | 4/6 | 67% |
| team points | 6/12 | 50% |
| team sacks | 5/12 | 42% |
| team total yards | 3/12 | 25% |
| pass att | 5/9 | 56% |
| completions | 6/9 | 67% |
| pass yds | 3/9 | 33% |
| rush att | 7/14 | 50% |
| rush yds | 9/16 | 56% |
| receptions | 24/52 | 46% |
| rec yds | 17/43 | 40% |
| all lines | 96/206 | 47% |

### Per-game detail
Every scored line, both versions (full list also in week6_tracking.csv).
## HOU@JAX frozen {'HOU': (23.0, 34), 'JAX': (25.0, 31)} winner pick JAX actual HOU hit 0 16/42
    HIT  margin HOU@JAX 1.7 -3 4.7
    miss total HOU@JAX 48.0 65 -17.0
    miss team points HOU 23.0 34 -11.0
    miss team sacks HOU 2.0 0 2.0
    miss team total yards HOU 340.0 426 -86.0
    HIT  pass att C.J. Stroud (HOU) 37.0 34 3.0
    HIT  completions C.J. Stroud (HOU) 24.0 24 0.0
    HIT  pass yds C.J. Stroud (HOU) 285.0 312 -27.0
    HIT  receptions Woody Marks (HOU) 2.0 2 0.0
    miss receptions Nico Collins (HOU) 7.0 3 4.0
    miss rec yds Nico Collins (HOU) 90.0 74 16.0
    HIT  receptions Xavier Hutchinson (HOU) 3.0 2 1.0
    miss rec yds Xavier Hutchinson (HOU) 50.0 10 40.0
    HIT  receptions Jaylin Noel (HOU) 3.0 4 -1.0
    miss rec yds Jaylin Noel (HOU) 45.0 107 -62.0
    HIT  receptions Dalton Schultz (HOU) 4.0 4 0.0
    HIT  receptions Kayshon Boutte (HOU) 3.0 2 1.0
    miss rec yds Kayshon Boutte (HOU) 40.0 16 24.0
    HIT  receptions Foster Moreau (HOU) 2.0 2 0.0
    HIT  rec yds Foster Moreau (HOU) 15.0 7 8.0
    miss team points JAX 25.0 31 -6.0
    miss team sacks JAX 2.0 0 2.0
    miss team total yards JAX 290.0 412 -122.0
    miss pass att Trevor Lawrence (JAX) 30.0 41 -11.0
    miss completions Trevor Lawrence (JAX) 19.0 24 -5.0
    miss pass yds Trevor Lawrence (JAX) 205.0 306 -101.0
    HIT  rush att Bhayshul Tuten (JAX) 15.0 12 3.0
    miss rush yds Bhayshul Tuten (JAX) 65.0 39 26.0
    miss receptions Bhayshul Tuten (JAX) 2.0 4 -2.0
    miss rec yds Bhayshul Tuten (JAX) 15.0 48 -33.0
    miss rush att Chris Rodriguez Jr. (JAX) 5.0 11 -6.0
    miss rush yds Chris Rodriguez Jr. (JAX) 20.0 55 -35.0
    HIT  receptions Parker Washington (JAX) 4.0 4 0.0
    HIT  rec yds Parker Washington (JAX) 55.0 64 -9.0
    HIT  receptions Brenton Strange (JAX) 5.0 5 0.0
    HIT  rec yds Brenton Strange (JAX) 50.0 44 6.0
    miss receptions Jakobi Meyers (JAX) 3.0 5 -2.0
    miss rec yds Jakobi Meyers (JAX) 35.0 83 -48.0
    miss receptions Josh Cameron (JAX) 2.0 0 2.0
    miss rec yds Josh Cameron (JAX) 20.0 0 20.0
    miss receptions Brian Thomas Jr. (JAX) 2.0 0 2.0
    miss rec yds Brian Thomas Jr. (JAX) 20.0 0 20.0
## CAR@PHI frozen {'CAR': (24.0, 25), 'PHI': (21.0, 14)} winner pick CAR actual CAR hit 1 18/31
    miss margin CAR@PHI -3.6 -11 7.4
    HIT  total CAR@PHI 45.0 39 6.0
    HIT  team points CAR 24.0 25 -1.0
    HIT  team sacks CAR 2.0 3 -1.0
    miss team total yards CAR 325.0 399 -74.0
    HIT  pass att Bryce Young (CAR) 36.0 39 -3.0
    HIT  completions Bryce Young (CAR) 22.0 20 2.0
    miss pass yds Bryce Young (CAR) 215.0 281 -66.0
    HIT  rush att Chuba Hubbard (CAR) 26.0 28 -2.0
    HIT  rush yds Chuba Hubbard (CAR) 110.0 120 -10.0
    HIT  receptions Chuba Hubbard (CAR) 2.0 1 1.0
    HIT  rec yds Chuba Hubbard (CAR) 15.0 1 14.0
    HIT  receptions Tetairoa McMillan (CAR) 5.0 6 -1.0
    HIT  rec yds Tetairoa McMillan (CAR) 80.0 86 -6.0
    HIT  receptions Jalen Coker (CAR) 5.0 6 -1.0
    miss rec yds Jalen Coker (CAR) 60.0 97 -37.0
    miss receptions Darren Waller (CAR) 3.0 0 3.0
    miss rec yds Darren Waller (CAR) 35.0 0 35.0
    miss receptions Tommy Tremble (CAR) 2.0 4 -2.0
    miss rec yds Tommy Tremble (CAR) 20.0 46 -26.0
    miss team points PHI 21.0 14 7.0
    HIT  team sacks PHI 3.0 2 1.0
    miss team total yards PHI 310.0 222 88.0
    HIT  receptions DeVonta Smith (PHI) 7.0 7 0.0
    HIT  rec yds DeVonta Smith (PHI) 90.0 75 15.0
    HIT  receptions Dontayvion Wicks (PHI) 3.0 2 1.0
    miss rec yds Dontayvion Wicks (PHI) 50.0 24 26.0
    miss receptions Dallas Goedert (PHI) 3.0 6 -3.0
    miss rec yds Dallas Goedert (PHI) 35.0 61 -26.0
    HIT  receptions Makai Lemon (PHI) 2.0 3 -1.0
    HIT  rec yds Makai Lemon (PHI) 20.0 19 1.0
## CAR@PHI post_inactives {'CAR': (24.0, 25), 'PHI': (21.0, 14)} winner pick CAR actual CAR hit 1 17/31
    miss margin CAR@PHI -3.6 -11 7.4
    HIT  total CAR@PHI 45.0 39 6.0
    HIT  team points CAR 24.0 25 -1.0
    HIT  team sacks CAR 2.0 3 -1.0
    miss team total yards CAR 325.0 399 -74.0
    HIT  pass att Bryce Young (CAR) 36.0 39 -3.0
    HIT  completions Bryce Young (CAR) 22.0 20 2.0
    miss pass yds Bryce Young (CAR) 215.0 281 -66.0
    miss rush att Chuba Hubbard (CAR) 24.0 28 -4.0
    HIT  rush yds Chuba Hubbard (CAR) 105.0 120 -15.0
    HIT  receptions Chuba Hubbard (CAR) 2.0 1 1.0
    HIT  rec yds Chuba Hubbard (CAR) 15.0 1 14.0
    HIT  receptions Tetairoa McMillan (CAR) 5.0 6 -1.0
    HIT  rec yds Tetairoa McMillan (CAR) 80.0 86 -6.0
    HIT  receptions Jalen Coker (CAR) 5.0 6 -1.0
    miss rec yds Jalen Coker (CAR) 60.0 97 -37.0
    miss receptions Darren Waller (CAR) 3.0 0 3.0
    miss rec yds Darren Waller (CAR) 35.0 0 35.0
    miss receptions Tommy Tremble (CAR) 2.0 4 -2.0
    miss rec yds Tommy Tremble (CAR) 20.0 46 -26.0
    miss team points PHI 21.0 14 7.0
    HIT  team sacks PHI 3.0 2 1.0
    miss team total yards PHI 315.0 222 93.0
    HIT  receptions DeVonta Smith (PHI) 7.0 7 0.0
    HIT  rec yds DeVonta Smith (PHI) 90.0 75 15.0
    HIT  receptions Dontayvion Wicks (PHI) 3.0 2 1.0
    miss rec yds Dontayvion Wicks (PHI) 50.0 24 26.0
    miss receptions Dallas Goedert (PHI) 3.0 6 -3.0
    miss rec yds Dallas Goedert (PHI) 35.0 61 -26.0
    HIT  receptions Makai Lemon (PHI) 2.0 3 -1.0
    HIT  rec yds Makai Lemon (PHI) 20.0 19 1.0
## NO@NYG frozen {'NO': (20.0, 34), 'NYG': (25.0, 27)} winner pick NYG actual NO hit 0 11/30
    miss margin NO@NYG 5.1 -7 12.1
    miss total NO@NYG 45.0 61 -16.0
    miss team points NO 20.0 34 -14.0
    miss team sacks NO 3.0 5 -2.0
    HIT  team total yards NO 315.0 319 -4.0
    miss pass att Tyler Shough (NO) 36.0 30 6.0
    miss completions Tyler Shough (NO) 24.0 16 8.0
    miss pass yds Tyler Shough (NO) 230.0 144 86.0
    miss rush att Kendre Miller (NO) 11.0 20 -9.0
    miss rush yds Kendre Miller (NO) 35.0 70 -35.0
    miss receptions Devaughn Vele (NO) 5.0 3 2.0
    HIT  rec yds Devaughn Vele (NO) 50.0 42 8.0
    miss receptions Juwan Johnson (NO) 5.0 0 5.0
    miss rec yds Juwan Johnson (NO) 45.0 0 45.0
    HIT  receptions Bryce Lance (NO) 2.0 2 0.0
    HIT  rec yds Bryce Lance (NO) 20.0 9 11.0
    miss receptions Noah Fant (NO) 2.0 0 2.0
    HIT  rec yds Noah Fant (NO) 15.0 0 15.0
    HIT  team points NYG 25.0 27 -2.0
    miss team sacks NYG 2.0 0 2.0
    miss team total yards NYG 270.0 461 -191.0
    HIT  pass att Jameis Winston (NYG) 28.0 26 2.0
    HIT  completions Jameis Winston (NYG) 17.0 14 3.0
    HIT  pass yds Jameis Winston (NYG) 150.0 152 -2.0
    HIT  rush att Najee Harris (NYG) 7.0 4 3.0
    miss rush yds Najee Harris (NYG) 25.0 2 23.0
    miss receptions Malik Nabers (NYG) 4.0 12 -8.0
    miss rec yds Malik Nabers (NYG) 50.0 165 -115.0
    HIT  receptions Isaiah Likely (NYG) 5.0 6 -1.0
    miss rec yds Isaiah Likely (NYG) 50.0 99 -49.0
## NO@NYG post_inactives {'NO': (20.0, 34), 'NYG': (25.0, 27)} winner pick NYG actual NO hit 0 14/35
    miss margin NO@NYG 5.1 -7 12.1
    miss total NO@NYG 45.0 61 -16.0
    miss team points NO 20.0 34 -14.0
    miss team sacks NO 3.0 5 -2.0
    HIT  team total yards NO 315.0 319 -4.0
    miss pass att Tyler Shough (NO) 36.0 30 6.0
    miss completions Tyler Shough (NO) 24.0 16 8.0
    miss pass yds Tyler Shough (NO) 230.0 144 86.0
    miss rush att Kendre Miller (NO) 11.0 20 -9.0
    miss rush yds Kendre Miller (NO) 35.0 70 -35.0
    HIT  rush att Alvin Kamara (NO) 9.0 7 2.0
    HIT  rush yds Alvin Kamara (NO) 35.0 34 1.0
    HIT  receptions Alvin Kamara (NO) 3.0 2 1.0
    miss receptions Chris Olave (NO) 7.0 4 3.0
    miss rec yds Chris Olave (NO) 95.0 43 52.0
    miss receptions Devaughn Vele (NO) 5.0 3 2.0
    HIT  rec yds Devaughn Vele (NO) 50.0 42 8.0
    miss receptions Juwan Johnson (NO) 5.0 0 5.0
    miss rec yds Juwan Johnson (NO) 45.0 0 45.0
    HIT  receptions Bryce Lance (NO) 2.0 2 0.0
    HIT  rec yds Bryce Lance (NO) 20.0 9 11.0
    miss receptions Noah Fant (NO) 2.0 0 2.0
    HIT  rec yds Noah Fant (NO) 15.0 0 15.0
    HIT  team points NYG 25.0 27 -2.0
    miss team sacks NYG 2.0 0 2.0
    miss team total yards NYG 270.0 461 -191.0
    HIT  pass att Jameis Winston (NYG) 28.0 26 2.0
    HIT  completions Jameis Winston (NYG) 17.0 14 3.0
    HIT  pass yds Jameis Winston (NYG) 150.0 152 -2.0
    HIT  rush att Najee Harris (NYG) 7.0 4 3.0
    miss rush yds Najee Harris (NYG) 25.0 2 23.0
    miss receptions Malik Nabers (NYG) 4.0 12 -8.0
    miss rec yds Malik Nabers (NYG) 50.0 165 -115.0
    HIT  receptions Isaiah Likely (NYG) 5.0 6 -1.0
    miss rec yds Isaiah Likely (NYG) 50.0 99 -49.0
## CHI@ATL frozen {'CHI': (19.0, 31), 'ATL': (24.0, 23)} winner pick ATL actual CHI hit 0 10/32
    miss margin CHI@ATL 4.9 -8 12.9
    miss total CHI@ATL 43.0 54 -11.0
    miss team points CHI 19.0 31 -12.0
    miss team sacks CHI 1.0 5 -4.0
    HIT  team total yards CHI 330.0 368 -38.0
    HIT  rush att D'Andre Swift (CHI) 17.0 16 1.0
    miss rush yds D'Andre Swift (CHI) 75.0 44 31.0
    miss receptions D'Andre Swift (CHI) 2.0 4 -2.0
    miss receptions Luther Burden III (CHI) 4.0 8 -4.0
    miss rec yds Luther Burden III (CHI) 55.0 95 -40.0
    HIT  receptions Rome Odunze (CHI) 3.0 3 0.0
    HIT  rec yds Rome Odunze (CHI) 50.0 39 11.0
    miss receptions Kalif Raymond (CHI) 4.0 2 2.0
    miss rec yds Kalif Raymond (CHI) 40.0 18 22.0
    miss receptions Colston Loveland (CHI) 3.0 6 -3.0
    miss rec yds Colston Loveland (CHI) 30.0 65 -35.0
    HIT  team points ATL 24.0 23 1.0
    miss team sacks ATL 2.0 4 -2.0
    miss team total yards ATL 340.0 257 83.0
    miss pass att Michael Penix Jr. (ATL) 28.0 33 -5.0
    HIT  completions Michael Penix Jr. (ATL) 18.0 19 -1.0
    HIT  pass yds Michael Penix Jr. (ATL) 200.0 225 -25.0
    miss rush att Bijan Robinson (ATL) 19.0 9 10.0
    miss rush yds Bijan Robinson (ATL) 105.0 61 44.0
    HIT  receptions Bijan Robinson (ATL) 3.0 2 1.0
    miss rush att Brian Robinson (ATL) 10.0 2 8.0
    miss rush yds Brian Robinson (ATL) 40.0 1 39.0
    HIT  receptions Drake London (ATL) 5.0 4 1.0
    miss rec yds Drake London (ATL) 90.0 62 28.0
    HIT  receptions Jahan Dotson (ATL) 2.0 3 -1.0
    miss rec yds Jahan Dotson (ATL) 30.0 87 -57.0
    miss receptions Kyle Pitts (ATL) 2.0 5 -3.0
## CHI@ATL post_inactives {'CHI': (25.0, 31), 'ATL': (24.0, 23)} winner pick CHI actual CHI hit 1 13/32
    HIT  margin CHI@ATL -1.1 -8 6.9
    HIT  total CHI@ATL 49.0 54 -5.0
    miss team points CHI 25.0 31 -6.0
    miss team sacks CHI 1.0 5 -4.0
    HIT  team total yards CHI 360.0 368 -8.0
    HIT  rush att D'Andre Swift (CHI) 18.0 16 2.0
    miss rush yds D'Andre Swift (CHI) 80.0 44 36.0
    miss receptions D'Andre Swift (CHI) 2.0 4 -2.0
    miss receptions Luther Burden III (CHI) 4.0 8 -4.0
    miss rec yds Luther Burden III (CHI) 45.0 95 -50.0
    HIT  receptions Rome Odunze (CHI) 3.0 3 0.0
    HIT  rec yds Rome Odunze (CHI) 45.0 39 6.0
    HIT  receptions Kalif Raymond (CHI) 3.0 2 1.0
    HIT  rec yds Kalif Raymond (CHI) 30.0 18 12.0
    miss receptions Colston Loveland (CHI) 2.0 6 -4.0
    miss rec yds Colston Loveland (CHI) 25.0 65 -40.0
    HIT  team points ATL 24.0 23 1.0
    miss team sacks ATL 2.0 4 -2.0
    miss team total yards ATL 340.0 257 83.0
    HIT  pass att Michael Penix Jr. (ATL) 30.0 33 -3.0
    HIT  completions Michael Penix Jr. (ATL) 19.0 19 0.0
    HIT  pass yds Michael Penix Jr. (ATL) 215.0 225 -10.0
    miss rush att Bijan Robinson (ATL) 18.0 9 9.0
    miss rush yds Bijan Robinson (ATL) 90.0 61 29.0
    miss receptions Bijan Robinson (ATL) 4.0 2 2.0
    miss rush att Brian Robinson (ATL) 9.0 2 7.0
    miss rush yds Brian Robinson (ATL) 35.0 1 34.0
    miss receptions Drake London (ATL) 6.0 4 2.0
    miss rec yds Drake London (ATL) 95.0 62 33.0
    HIT  receptions Jahan Dotson (ATL) 2.0 3 -1.0
    miss rec yds Jahan Dotson (ATL) 30.0 87 -57.0
    miss receptions Kyle Pitts (ATL) 2.0 5 -3.0
## BAL@CLE frozen {'BAL': (21.0, 10), 'CLE': (25.0, 13)} winner pick CLE actual CLE hit 1 10/28
    HIT  margin BAL@CLE 4.5 3 1.5
    miss total BAL@CLE 46.0 23 23.0
    miss team points BAL 21.0 10 11.0
    miss team sacks BAL 3.0 5 -2.0
    HIT  team total yards BAL 265.0 235 30.0
    miss rush att Derrick Henry (BAL) 21.0 17 4.0
    miss rush yds Derrick Henry (BAL) 80.0 58 22.0
    HIT  receptions Zay Flowers (BAL) 5.0 6 -1.0
    HIT  rec yds Zay Flowers (BAL) 80.0 66 14.0
    miss receptions Mark Andrews (BAL) 4.0 1 3.0
    miss rec yds Mark Andrews (BAL) 40.0 4 36.0
    miss receptions Rashod Bateman (BAL) 2.0 0 2.0
    miss rec yds Rashod Bateman (BAL) 30.0 0 30.0
    miss team points CLE 25.0 13 12.0
    HIT  team sacks CLE 2.0 3 -1.0
    miss team total yards CLE 285.0 237 48.0
    miss pass att Deshaun Watson (CLE) 31.0 26 5.0
    HIT  completions Deshaun Watson (CLE) 19.0 16 3.0
    HIT  pass yds Deshaun Watson (CLE) 185.0 164 21.0
    HIT  rush yds Deshaun Watson (CLE) 35.0 29 6.0
    miss receptions Denzel Boston (CLE) 3.0 1 2.0
    miss rec yds Denzel Boston (CLE) 50.0 15 35.0
    miss receptions Harold Fannin Jr. (CLE) 4.0 1 3.0
    miss rec yds Harold Fannin Jr. (CLE) 30.0 9 21.0
    HIT  receptions KC Concepcion (CLE) 3.0 4 -1.0
    HIT  rec yds KC Concepcion (CLE) 30.0 37 -7.0
    miss receptions Jerry Jeudy (CLE) 2.0 4 -2.0
    miss rec yds Jerry Jeudy (CLE) 20.0 69 -49.0
## BAL@CLE post_inactives {'BAL': (21.0, 10), 'CLE': (25.0, 13)} winner pick CLE actual CLE hit 1 10/28
    HIT  margin BAL@CLE 4.5 3 1.5
    miss total BAL@CLE 46.0 23 23.0
    miss team points BAL 21.0 10 11.0
    miss team sacks BAL 3.0 5 -2.0
    HIT  team total yards BAL 265.0 235 30.0
    miss rush att Derrick Henry (BAL) 21.0 17 4.0
    miss rush yds Derrick Henry (BAL) 80.0 58 22.0
    HIT  receptions Zay Flowers (BAL) 5.0 6 -1.0
    HIT  rec yds Zay Flowers (BAL) 75.0 66 9.0
    miss receptions Mark Andrews (BAL) 4.0 1 3.0
    miss rec yds Mark Andrews (BAL) 35.0 4 31.0
    miss receptions Rashod Bateman (BAL) 2.0 0 2.0
    miss rec yds Rashod Bateman (BAL) 25.0 0 25.0
    miss team points CLE 25.0 13 12.0
    HIT  team sacks CLE 2.0 3 -1.0
    miss team total yards CLE 300.0 237 63.0
    miss pass att Deshaun Watson (CLE) 31.0 26 5.0
    HIT  completions Deshaun Watson (CLE) 19.0 16 3.0
    HIT  pass yds Deshaun Watson (CLE) 185.0 164 21.0
    HIT  rush yds Deshaun Watson (CLE) 35.0 29 6.0
    miss receptions Denzel Boston (CLE) 4.0 1 3.0
    miss rec yds Denzel Boston (CLE) 55.0 15 40.0
    miss receptions Harold Fannin Jr. (CLE) 4.0 1 3.0
    miss rec yds Harold Fannin Jr. (CLE) 35.0 9 26.0
    HIT  receptions KC Concepcion (CLE) 4.0 4 0.0
    HIT  rec yds KC Concepcion (CLE) 35.0 37 -2.0
    miss receptions Jerry Jeudy (CLE) 2.0 4 -2.0
    miss rec yds Jerry Jeudy (CLE) 20.0 69 -49.0
## NYJ@NE frozen {'NYJ': (19.0, 19), 'NE': (25.0, 26)} winner pick NE actual NE hit 1 18/35
    HIT  margin NYJ@NE 5.8 7 -1.2
    HIT  total NYJ@NE 44.0 45 -1.0
    HIT  team points NYJ 19.0 19 0.0
    miss team sacks NYJ 2.0 0 2.0
    miss team total yards NYJ 255.0 324 -69.0
    HIT  pass att Geno Smith (NYJ) 34.0 30 4.0
    HIT  completions Geno Smith (NYJ) 22.0 20 2.0
    miss pass yds Geno Smith (NYJ) 185.0 252 -67.0
    HIT  receptions Braelon Allen (NYJ) 2.0 2 0.0
    HIT  rec yds Braelon Allen (NYJ) 15.0 26 -11.0
    miss receptions Garrett Wilson (NYJ) 7.0 4 3.0
    miss rec yds Garrett Wilson (NYJ) 90.0 44 46.0
    miss receptions Isaiah Williams (NYJ) 2.0 0 2.0
    miss receptions Mason Taylor (NYJ) 2.0 4 -2.0
    HIT  team points NE 25.0 26 -1.0
    HIT  team sacks NE 3.0 3 0.0
    miss team total yards NE 330.0 383 -53.0
    HIT  pass att Drake Maye (NE) 28.0 32 -4.0
    HIT  completions Drake Maye (NE) 18.0 18 0.0
    miss pass yds Drake Maye (NE) 185.0 235 -50.0
    HIT  rush yds Drake Maye (NE) 35.0 24 11.0
    HIT  rush att Rhamondre Stevenson (NE) 11.0 14 -3.0
    HIT  rush yds Rhamondre Stevenson (NE) 45.0 36 9.0
    miss receptions Rhamondre Stevenson (NE) 3.0 0 3.0
    miss rec yds Rhamondre Stevenson (NE) 20.0 0 20.0
    miss rush att Corey Kiner (NE) 6.0 11 -5.0
    miss rush yds Corey Kiner (NE) 25.0 57 -32.0
    miss receptions Romeo Doubs (NE) 3.0 1 2.0
    HIT  rec yds Romeo Doubs (NE) 40.0 42 -2.0
    HIT  receptions Hunter Henry (NE) 3.0 4 -1.0
    HIT  rec yds Hunter Henry (NE) 35.0 48 -13.0
    miss receptions DeMario Douglas (NE) 3.0 7 -4.0
    miss rec yds DeMario Douglas (NE) 30.0 86 -56.0
    miss receptions Efton Chism III (NE) 2.0 0 2.0
    HIT  receptions Eli Raridon (NE) 2.0 1 1.0
## NYJ@NE post_inactives {'NYJ': (19.0, 19), 'NE': (25.0, 26)} winner pick NE actual NE hit 1 20/38
    HIT  margin NYJ@NE 5.8 7 -1.2
    HIT  total NYJ@NE 44.0 45 -1.0
    HIT  team points NYJ 19.0 19 0.0
    miss team sacks NYJ 2.0 0 2.0
    miss team total yards NYJ 255.0 324 -69.0
    HIT  pass att Geno Smith (NYJ) 34.0 30 4.0
    HIT  completions Geno Smith (NYJ) 22.0 20 2.0
    miss pass yds Geno Smith (NYJ) 185.0 252 -67.0
    HIT  receptions Braelon Allen (NYJ) 2.0 2 0.0
    HIT  rec yds Braelon Allen (NYJ) 15.0 26 -11.0
    miss receptions Garrett Wilson (NYJ) 7.0 4 3.0
    miss rec yds Garrett Wilson (NYJ) 90.0 44 46.0
    miss receptions Kenyon Sadiq (NYJ) 4.0 1 3.0
    miss receptions Isaiah Williams (NYJ) 2.0 0 2.0
    miss receptions Mason Taylor (NYJ) 2.0 4 -2.0
    HIT  team points NE 25.0 26 -1.0
    HIT  team sacks NE 3.0 3 0.0
    miss team total yards NE 330.0 383 -53.0
    HIT  pass att Drake Maye (NE) 28.0 32 -4.0
    HIT  completions Drake Maye (NE) 18.0 18 0.0
    miss pass yds Drake Maye (NE) 185.0 235 -50.0
    HIT  rush yds Drake Maye (NE) 35.0 24 11.0
    HIT  rush att Rhamondre Stevenson (NE) 11.0 14 -3.0
    HIT  rush yds Rhamondre Stevenson (NE) 45.0 36 9.0
    miss receptions Rhamondre Stevenson (NE) 3.0 0 3.0
    miss rec yds Rhamondre Stevenson (NE) 20.0 0 20.0
    HIT  rush att TreVeyon Henderson (NE) 9.0 7 2.0
    HIT  rush yds TreVeyon Henderson (NE) 40.0 31 9.0
    miss rush att Corey Kiner (NE) 6.0 11 -5.0
    miss rush yds Corey Kiner (NE) 25.0 57 -32.0
    HIT  receptions Romeo Doubs (NE) 2.0 1 1.0
    HIT  rec yds Romeo Doubs (NE) 35.0 42 -7.0
    HIT  receptions Hunter Henry (NE) 3.0 4 -1.0
    miss rec yds Hunter Henry (NE) 30.0 48 -18.0
    miss receptions DeMario Douglas (NE) 2.0 7 -5.0
    miss rec yds DeMario Douglas (NE) 25.0 86 -61.0
    miss receptions Efton Chism III (NE) 2.0 0 2.0
    HIT  receptions Eli Raridon (NE) 2.0 1 1.0
## TEN@IND frozen {'TEN': (16.0, 26), 'IND': (23.0, 20)} winner pick IND actual TEN hit 0 18/34
    miss margin TEN@IND 6.9 -6 12.9
    HIT  total TEN@IND 39.0 46 -7.0
    miss team points TEN 16.0 26 -10.0
    miss team sacks TEN 2.0 6 -4.0
    miss team total yards TEN 280.0 186 94.0
    miss pass att Cam Ward (TEN) 30.0 22 8.0
    miss completions Cam Ward (TEN) 19.0 11 8.0
    miss pass yds Cam Ward (TEN) 190.0 102 88.0
    HIT  rush att Tony Pollard (TEN) 17.0 19 -2.0
    HIT  rush yds Tony Pollard (TEN) 65.0 76 -11.0
    miss receptions Tony Pollard (TEN) 2.0 0 2.0
    HIT  rec yds Tony Pollard (TEN) 10.0 0 10.0
    HIT  receptions Carnell Tate (TEN) 5.0 6 -1.0
    HIT  rec yds Carnell Tate (TEN) 60.0 70 -10.0
    HIT  receptions Wan'Dale Robinson (TEN) 4.0 3 1.0
    miss rec yds Wan'Dale Robinson (TEN) 40.0 22 18.0
    HIT  team points IND 23.0 20 3.0
    HIT  team sacks IND 1.0 0 1.0
    miss team total yards IND 295.0 399 -104.0
    miss pass att Daniel Jones (IND) 28.0 42 -14.0
    miss completions Daniel Jones (IND) 18.0 22 -4.0
    miss pass yds Daniel Jones (IND) 170.0 269 -99.0
    HIT  rush att Jonathan Taylor (IND) 24.0 21 3.0
    HIT  rush yds Jonathan Taylor (IND) 100.0 94 6.0
    HIT  receptions Jonathan Taylor (IND) 2.0 2 0.0
    miss rec yds Jonathan Taylor (IND) 20.0 57 -37.0
    HIT  rush att Seth McGowan (IND) 6.0 4 2.0
    HIT  rush yds Seth McGowan (IND) 25.0 27 -2.0
    HIT  receptions Josh Downs (IND) 4.0 4 0.0
    HIT  rec yds Josh Downs (IND) 50.0 40 10.0
    miss receptions Keenan Allen (IND) 4.0 8 -4.0
    miss rec yds Keenan Allen (IND) 40.0 82 -42.0
    HIT  receptions Laquon Treadwell (IND) 2.0 2 0.0
    HIT  rec yds Laquon Treadwell (IND) 20.0 21 -1.0
## TEN@IND post_inactives {'TEN': (16.0, 26), 'IND': (23.0, 20)} winner pick IND actual TEN hit 0 18/36
    miss margin TEN@IND 6.9 -6 12.9
    HIT  total TEN@IND 39.0 46 -7.0
    miss team points TEN 16.0 26 -10.0
    miss team sacks TEN 2.0 6 -4.0
    miss team total yards TEN 280.0 186 94.0
    miss pass att Cam Ward (TEN) 30.0 22 8.0
    miss completions Cam Ward (TEN) 19.0 11 8.0
    miss pass yds Cam Ward (TEN) 190.0 102 88.0
    HIT  rush att Tony Pollard (TEN) 20.0 19 1.0
    HIT  rush yds Tony Pollard (TEN) 75.0 76 -1.0
    miss receptions Tony Pollard (TEN) 2.0 0 2.0
    HIT  rec yds Tony Pollard (TEN) 10.0 0 10.0
    HIT  receptions Tyjae Spears (TEN) 2.0 1 1.0
    HIT  rec yds Tyjae Spears (TEN) 15.0 7 8.0
    HIT  receptions Carnell Tate (TEN) 5.0 6 -1.0
    HIT  rec yds Carnell Tate (TEN) 60.0 70 -10.0
    HIT  receptions Wan'Dale Robinson (TEN) 4.0 3 1.0
    miss rec yds Wan'Dale Robinson (TEN) 40.0 22 18.0
    HIT  team points IND 23.0 20 3.0
    HIT  team sacks IND 1.0 0 1.0
    miss team total yards IND 300.0 399 -99.0
    miss pass att Daniel Jones (IND) 28.0 42 -14.0
    miss completions Daniel Jones (IND) 18.0 22 -4.0
    miss pass yds Daniel Jones (IND) 170.0 269 -99.0
    miss rush att Jonathan Taylor (IND) 25.0 21 4.0
    HIT  rush yds Jonathan Taylor (IND) 100.0 94 6.0
    HIT  receptions Jonathan Taylor (IND) 3.0 2 1.0
    miss rec yds Jonathan Taylor (IND) 25.0 57 -32.0
    HIT  rush att Seth McGowan (IND) 6.0 4 2.0
    HIT  rush yds Seth McGowan (IND) 25.0 27 -2.0
    HIT  receptions Josh Downs (IND) 5.0 4 1.0
    miss rec yds Josh Downs (IND) 65.0 40 25.0
    miss receptions Keenan Allen (IND) 5.0 8 -3.0
    miss rec yds Keenan Allen (IND) 50.0 82 -32.0
    HIT  receptions Laquon Treadwell (IND) 2.0 2 0.0
    HIT  rec yds Laquon Treadwell (IND) 30.0 21 9.0

### Miss patterns and likely causes (notes for Tuesday model review; nothing changed)
- Scoring environment under-projected in shootouts: HOU@JAX 65 vs 48, NO@NYG 61 vs 45, CHI@ATL 54 (frozen 43). Over-projected the low-scoring BAL@CLE (23 vs 46). Totals are swinging both ways by 15-23 points; team-points model is too compressed toward the mean.
- Winner misses were all home-favorite picks that lost (JAX, NYG, IND, and ATL in frozen). Road teams went 5-2 in finished games. Check the home-field term (+1.5 / R14 home20) and whether home edge is overstated.
- Team total yards is the weakest category (about 21-25%). Misses are large (NYG 461 vs 270, IND 399 vs 295, JAX 412 vs 290, TEN 186 vs 280). Plays-per-game and yards-per-play likely shrunk too hard toward league.
- Pass volume under-projected when a team trailed: Daniel Jones 42 att vs 28, Trevor Lawrence 41 vs 30. Over-projected when a team led or the QB struggled: Cam Ward 22 att vs 30, Tyler Shough 30 vs 36. Game-script sensitivity of pass rate is too weak.
- Pass yards systematically under (Bryce Young 281 vs 215, Geno Smith 252 vs 185, Drake Maye 235 vs 185, Lawrence 306 vs 205, Jones 269 vs 170). Bias is negative in most games: YPA prior likely too low.
- Team sacks: under-projected pass-rush outbursts (CHI 5 vs 1, TEN 6 vs 2, NO 5 vs 3, BAL 5 vs 3) and over-projected zeros (HOU/JAX/NYG/NYJ 0 vs 2).
- Target concentration: alpha receivers in trailing or pass-heavy scripts blew past projections (Malik Nabers 12-165 vs 4-50, Luther Burden III 8-95, DeMario Douglas 7-86, Keenan Allen 8-82). Projected-but-quiet: Darren Waller 0 catches, Juwan Johnson 0, Rashod Bateman 0 (listed Questionable, shoulder), Mark Andrews 1-4.
- Backup RB splits wrong: Corey Kiner 11-57 vs 6-25, Chris Rodriguez Jr. 11-55 vs 5-20, Kendre Miller 20-70 vs 11-35, while Bijan Robinson had only 9 carries (vs 18-19) and Brian Robinson 2 (vs 9-10). Cause unverified (game script vs usage shift); check snap counts.
- Did not play / no stat recorded: Cam Skattebo (NYG; projected 16 rush att, NYG RBs were Tyrone Tracy, Devin Singletary, Najee Harris) and Gunnar Helm (TEN). Not in official_inactives.csv; roster/inactives gate missed them or they were healthy scratches. Investigate.
- Post-inactives version beat frozen on winner (4/6 vs 3/7) and total, mainly from flipping CHI@ATL to Chicago.

## Run Sun Oct 18 2026, 8:37 PM ET
Source: ESPN summary API box scores (site.api.espn.com/apis/site/v2/sports/football/nfl/summary), pulled 8:38 PM ET; nflverse not used (lags). Scorer: backtest/track_week6.py. No model changes.
Newly final: Pittsburgh Steelers at Tampa Bay Buccaneers 26-19 (1:00 PM), Arizona Cardinals at Los Angeles Rams 18-16 (4:05 PM), Los Angeles Chargers at Kansas City Chiefs 6-22 (4:25 PM), Buffalo Bills at Las Vegas Raiders 33-30 (4:25 PM). Dallas Cowboys at Green Bay Packers was in progress at run time (scored on the Oct 19 9 AM run).

### Running hit rate (11 games), frozen version
| stat | hits/n | rate |
|---|---|---|
| winner | 4/11 | 36% |
| margin | 6/11 | 55% |
| total | 4/11 | 36% |
| team points | 8/22 | 36% |
| team sacks | 10/22 | 45% |
| team total yards | 6/22 | 27% |
| pass att | 7/18 | 39% |
| completions | 10/18 | 56% |
| pass yds | 6/18 | 33% |
| rush att | 14/25 | 56% |
| rush yds | 14/29 | 48% |
| receptions | 47/95 | 49% |
| rec yds | 32/78 | 41% |
| all lines | 168/380 | 44% |

### Running hit rate (11 games), post_inactives version
| stat | hits/n | rate |
|---|---|---|
| winner | 5/10 | 50% |
| margin | 6/10 | 60% |
| total | 5/10 | 50% |
| team points | 8/20 | 40% |
| team sacks | 10/20 | 50% |
| team total yards | 7/20 | 35% |
| pass att | 7/16 | 44% |
| completions | 9/16 | 56% |
| pass yds | 5/16 | 31% |
| rush att | 13/25 | 52% |
| rush yds | 16/29 | 55% |
| receptions | 41/87 | 47% |
| rec yds | 29/70 | 41% |
| all lines | 161/349 | 46% |

### Per-game detail
## PIT@TB frozen {'PIT': (21.0, 26), 'TB': (25.0, 19)} winner pick TB actual PIT hit 0 15/33
    miss margin PIT@TB 3.8 -7 10.8
    HIT  total PIT@TB 47.0 45 2.0
    miss team points PIT 21.0 26 -5.0
    miss team sacks PIT 2.0 5 -3.0
    HIT  team total yards PIT 315.0 300 15.0
    miss pass att Aaron Rodgers (PIT) 35.0 49 -14.0
    miss completions Aaron Rodgers (PIT) 21.0 33 -12.0
    HIT  pass yds Aaron Rodgers (PIT) 230.0 253 -23.0
    HIT  rush att Jaylen Warren (PIT) 13.0 14 -1.0
    HIT  rush yds Jaylen Warren (PIT) 65.0 50 15.0
    miss receptions Jaylen Warren (PIT) 4.0 2 2.0
    miss rec yds Jaylen Warren (PIT) 45.0 28 17.0
    miss receptions DK Metcalf (PIT) 4.0 11 -7.0
    miss rec yds DK Metcalf (PIT) 50.0 93 -43.0
    miss receptions Germie Bernard (PIT) 3.0 11 -8.0
    miss rec yds Germie Bernard (PIT) 40.0 87 -47.0
    HIT  receptions Darnell Washington (PIT) 3.0 4 -1.0
    miss team points TB 25.0 19 6.0
    miss team sacks TB 2.0 5 -3.0
    miss team total yards TB 290.0 224 66.0
    HIT  rush att Bucky Irving (TB) 19.0 19 0.0
    miss rush yds Bucky Irving (TB) 95.0 46 49.0
    HIT  receptions Bucky Irving (TB) 2.0 2 0.0
    HIT  rush att Kenny Gainwell (TB) 4.0 2 2.0
    HIT  rush yds Kenny Gainwell (TB) 15.0 17 -2.0
    HIT  receptions Kenny Gainwell (TB) 2.0 1 1.0
    HIT  rec yds Kenny Gainwell (TB) 10.0 7 3.0
    miss receptions Emeka Egbuka (TB) 3.0 7 -4.0
    HIT  rec yds Emeka Egbuka (TB) 35.0 48 -13.0
    miss receptions Cade Otton (TB) 3.0 1 2.0
    miss rec yds Cade Otton (TB) 30.0 4 26.0
    HIT  receptions Chris Godwin Jr. (TB) 3.0 4 -1.0
    HIT  rec yds Chris Godwin Jr. (TB) 25.0 37 -12.0
## PIT@TB post_inactives {'PIT': (21.0, 26), 'TB': (25.0, 19)} winner pick TB actual PIT hit 0 15/35
    miss margin PIT@TB 3.8 -7 10.8
    HIT  total PIT@TB 47.0 45 2.0
    miss team points PIT 21.0 26 -5.0
    miss team sacks PIT 2.0 5 -3.0
    HIT  team total yards PIT 315.0 300 15.0
    miss pass att Aaron Rodgers (PIT) 35.0 49 -14.0
    miss completions Aaron Rodgers (PIT) 21.0 33 -12.0
    HIT  pass yds Aaron Rodgers (PIT) 230.0 253 -23.0
    HIT  rush att Jaylen Warren (PIT) 13.0 14 -1.0
    HIT  rush yds Jaylen Warren (PIT) 60.0 50 10.0
    miss receptions Jaylen Warren (PIT) 4.0 2 2.0
    miss rec yds Jaylen Warren (PIT) 45.0 28 17.0
    miss receptions DK Metcalf (PIT) 4.0 11 -7.0
    miss rec yds DK Metcalf (PIT) 50.0 93 -43.0
    miss receptions Germie Bernard (PIT) 3.0 11 -8.0
    miss rec yds Germie Bernard (PIT) 40.0 87 -47.0
    miss receptions Pat Freiermuth (PIT) 4.0 2 2.0
    miss rec yds Pat Freiermuth (PIT) 40.0 11 29.0
    HIT  receptions Darnell Washington (PIT) 3.0 4 -1.0
    miss team points TB 25.0 19 6.0
    miss team sacks TB 2.0 5 -3.0
    miss team total yards TB 290.0 224 66.0
    HIT  rush att Bucky Irving (TB) 19.0 19 0.0
    miss rush yds Bucky Irving (TB) 95.0 46 49.0
    HIT  receptions Bucky Irving (TB) 2.0 2 0.0
    HIT  rush att Kenny Gainwell (TB) 4.0 2 2.0
    HIT  rush yds Kenny Gainwell (TB) 15.0 17 -2.0
    HIT  receptions Kenny Gainwell (TB) 2.0 1 1.0
    HIT  rec yds Kenny Gainwell (TB) 10.0 7 3.0
    miss receptions Emeka Egbuka (TB) 3.0 7 -4.0
    HIT  rec yds Emeka Egbuka (TB) 35.0 48 -13.0
    miss receptions Cade Otton (TB) 3.0 1 2.0
    miss rec yds Cade Otton (TB) 30.0 4 26.0
    HIT  receptions Chris Godwin Jr. (TB) 3.0 4 -1.0
    HIT  rec yds Chris Godwin Jr. (TB) 25.0 37 -12.0
## ARI@LA frozen {'ARI': (21.0, 18), 'LA': (24.0, 16)} winner pick LA actual ARI hit 0 17/33
    HIT  margin ARI@LA 3.5 -2 5.5
    miss total ARI@LA 45.0 34 11.0
    HIT  team points ARI 21.0 18 3.0
    HIT  team sacks ARI 2.0 3 -1.0
    miss team total yards ARI 295.0 338 -43.0
    HIT  pass att Jacoby Brissett (ARI) 36.0 35 1.0
    HIT  completions Jacoby Brissett (ARI) 24.0 24 0.0
    HIT  pass yds Jacoby Brissett (ARI) 220.0 218 2.0
    HIT  receptions Tyler Allgeier (ARI) 2.0 1 1.0
    HIT  rec yds Tyler Allgeier (ARI) 10.0 10 0.0
    HIT  receptions Trey McBride (ARI) 7.0 7 0.0
    HIT  rec yds Trey McBride (ARI) 55.0 53 2.0
    HIT  receptions Michael Wilson (ARI) 5.0 4 1.0
    miss rec yds Michael Wilson (ARI) 55.0 32 23.0
    miss receptions Kendrick Bourne (ARI) 2.0 5 -3.0
    miss team points LA 24.0 16 8.0
    miss team sacks LA 2.0 0 2.0
    miss team total yards LA 410.0 286 124.0
    miss pass att Matthew Stafford (LA) 42.0 33 9.0
    HIT  completions Matthew Stafford (LA) 27.0 25 2.0
    miss pass yds Matthew Stafford (LA) 295.0 222 73.0
    miss rush att Kyren Williams (LA) 18.0 10 8.0
    miss rush yds Kyren Williams (LA) 85.0 50 35.0
    miss receptions Kyren Williams (LA) 5.0 3 2.0
    miss rec yds Kyren Williams (LA) 40.0 17 23.0
    HIT  rush att Blake Corum (LA) 8.0 9 -1.0
    HIT  rush yds Blake Corum (LA) 35.0 42 -7.0
    miss receptions Puka Nacua (LA) 9.0 6 3.0
    miss rec yds Puka Nacua (LA) 105.0 80 25.0
    HIT  receptions Davante Adams (LA) 4.0 3 1.0
    miss rec yds Davante Adams (LA) 65.0 39 26.0
    HIT  receptions Tyler Higbee (LA) 3.0 4 -1.0
    HIT  rec yds Tyler Higbee (LA) 35.0 22 13.0
## ARI@LA post_inactives {'ARI': (21.0, 18), 'LA': (24.0, 16)} winner pick LA actual ARI hit 0 18/33
    HIT  margin ARI@LA 3.5 -2 5.5
    miss total ARI@LA 45.0 34 11.0
    HIT  team points ARI 21.0 18 3.0
    HIT  team sacks ARI 2.0 3 -1.0
    HIT  team total yards ARI 310.0 338 -28.0
    HIT  pass att Jacoby Brissett (ARI) 36.0 35 1.0
    HIT  completions Jacoby Brissett (ARI) 24.0 24 0.0
    HIT  pass yds Jacoby Brissett (ARI) 220.0 218 2.0
    HIT  receptions Tyler Allgeier (ARI) 2.0 1 1.0
    HIT  rec yds Tyler Allgeier (ARI) 10.0 10 0.0
    HIT  receptions Trey McBride (ARI) 7.0 7 0.0
    HIT  rec yds Trey McBride (ARI) 55.0 53 2.0
    HIT  receptions Michael Wilson (ARI) 5.0 4 1.0
    miss rec yds Michael Wilson (ARI) 55.0 32 23.0
    miss receptions Kendrick Bourne (ARI) 2.0 5 -3.0
    miss team points LA 24.0 16 8.0
    miss team sacks LA 2.0 0 2.0
    miss team total yards LA 415.0 286 129.0
    miss pass att Matthew Stafford (LA) 42.0 33 9.0
    HIT  completions Matthew Stafford (LA) 27.0 25 2.0
    miss pass yds Matthew Stafford (LA) 295.0 222 73.0
    miss rush att Kyren Williams (LA) 18.0 10 8.0
    miss rush yds Kyren Williams (LA) 85.0 50 35.0
    miss receptions Kyren Williams (LA) 5.0 3 2.0
    miss rec yds Kyren Williams (LA) 40.0 17 23.0
    HIT  rush att Blake Corum (LA) 8.0 9 -1.0
    HIT  rush yds Blake Corum (LA) 35.0 42 -7.0
    miss receptions Puka Nacua (LA) 9.0 6 3.0
    miss rec yds Puka Nacua (LA) 105.0 80 25.0
    HIT  receptions Davante Adams (LA) 4.0 3 1.0
    miss rec yds Davante Adams (LA) 65.0 39 26.0
    HIT  receptions Tyler Higbee (LA) 3.0 4 -1.0
    HIT  rec yds Tyler Higbee (LA) 35.0 22 13.0
## LAC@KC frozen {'LAC': (19.0, 6), 'KC': (30.0, 22)} winner pick KC actual KC hit 1 18/37
    HIT  margin LAC@KC 10.9 16 -5.1
    miss total LAC@KC 48.0 28 20.0
    miss team points LAC 19.0 6 13.0
    HIT  team sacks LAC 1.0 0 1.0
    HIT  team total yards LAC 295.0 259 36.0
    miss pass att Justin Herbert (LAC) 29.0 37 -8.0
    miss completions Justin Herbert (LAC) 17.0 22 -5.0
    miss pass yds Justin Herbert (LAC) 170.0 204 -34.0
    HIT  rush yds Justin Herbert (LAC) 30.0 26 4.0
    miss rush att Omarion Hampton (LAC) 14.0 7 7.0
    miss rush yds Omarion Hampton (LAC) 50.0 18 32.0
    miss receptions Keaton Mitchell (LAC) 2.0 0 2.0
    HIT  rec yds Keaton Mitchell (LAC) 15.0 0 15.0
    HIT  receptions Kimani Vidal (LAC) 2.0 3 -1.0
    HIT  rec yds Kimani Vidal (LAC) 15.0 19 -4.0
    miss receptions Ladd McConkey (LAC) 3.0 1 2.0
    miss rec yds Ladd McConkey (LAC) 40.0 17 23.0
    HIT  receptions Quentin Johnston (LAC) 2.0 1 1.0
    miss rec yds Quentin Johnston (LAC) 35.0 57 -22.0
    HIT  receptions Oronde Gadsden II (LAC) 3.0 3 0.0
    HIT  rec yds Oronde Gadsden II (LAC) 25.0 17 8.0
    miss team points KC 30.0 22 8.0
    HIT  team sacks KC 3.0 4 -1.0
    miss team total yards KC 325.0 422 -97.0
    HIT  pass att Patrick Mahomes (KC) 27.0 30 -3.0
    miss completions Patrick Mahomes (KC) 17.0 23 -6.0
    miss pass yds Patrick Mahomes (KC) 185.0 272 -87.0
    miss rush att Kenneth Walker III (KC) 24.0 19 5.0
    HIT  rush yds Kenneth Walker III (KC) 125.0 128 -3.0
    miss receptions Kenneth Walker III (KC) 4.0 2 2.0
    HIT  rush att Emmett Johnson (KC) 4.0 3 1.0
    HIT  rush yds Emmett Johnson (KC) 15.0 6 9.0
    HIT  receptions Travis Kelce (KC) 4.0 4 0.0
    HIT  rec yds Travis Kelce (KC) 55.0 53 2.0
    miss receptions Xavier Worthy (KC) 4.0 7 -3.0
    miss rec yds Xavier Worthy (KC) 40.0 73 -33.0
    HIT  receptions Noah Gray (KC) 2.0 3 -1.0
## LAC@KC post_inactives {'LAC': (19.0, 6), 'KC': (30.0, 22)} winner pick KC actual KC hit 1 18/37
    HIT  margin LAC@KC 10.9 16 -5.1
    miss total LAC@KC 48.0 28 20.0
    miss team points LAC 19.0 6 13.0
    HIT  team sacks LAC 1.0 0 1.0
    HIT  team total yards LAC 295.0 259 36.0
    miss pass att Justin Herbert (LAC) 29.0 37 -8.0
    miss completions Justin Herbert (LAC) 17.0 22 -5.0
    miss pass yds Justin Herbert (LAC) 170.0 204 -34.0
    HIT  rush yds Justin Herbert (LAC) 30.0 26 4.0
    miss rush att Omarion Hampton (LAC) 14.0 7 7.0
    miss rush yds Omarion Hampton (LAC) 50.0 18 32.0
    miss receptions Keaton Mitchell (LAC) 2.0 0 2.0
    HIT  rec yds Keaton Mitchell (LAC) 15.0 0 15.0
    HIT  receptions Kimani Vidal (LAC) 2.0 3 -1.0
    HIT  rec yds Kimani Vidal (LAC) 15.0 19 -4.0
    miss receptions Ladd McConkey (LAC) 3.0 1 2.0
    miss rec yds Ladd McConkey (LAC) 40.0 17 23.0
    HIT  receptions Quentin Johnston (LAC) 2.0 1 1.0
    miss rec yds Quentin Johnston (LAC) 35.0 57 -22.0
    HIT  receptions Oronde Gadsden II (LAC) 3.0 3 0.0
    HIT  rec yds Oronde Gadsden II (LAC) 25.0 17 8.0
    miss team points KC 30.0 22 8.0
    HIT  team sacks KC 3.0 4 -1.0
    miss team total yards KC 325.0 422 -97.0
    HIT  pass att Patrick Mahomes (KC) 27.0 30 -3.0
    miss completions Patrick Mahomes (KC) 17.0 23 -6.0
    miss pass yds Patrick Mahomes (KC) 185.0 272 -87.0
    miss rush att Kenneth Walker III (KC) 24.0 19 5.0
    HIT  rush yds Kenneth Walker III (KC) 125.0 128 -3.0
    miss receptions Kenneth Walker III (KC) 4.0 2 2.0
    HIT  rush att Emmett Johnson (KC) 4.0 3 1.0
    HIT  rush yds Emmett Johnson (KC) 15.0 6 9.0
    HIT  receptions Travis Kelce (KC) 4.0 4 0.0
    HIT  rec yds Travis Kelce (KC) 55.0 53 2.0
    miss receptions Xavier Worthy (KC) 4.0 7 -3.0
    miss rec yds Xavier Worthy (KC) 40.0 73 -33.0
    HIT  receptions Noah Gray (KC) 2.0 3 -1.0
## BUF@LV frozen {'BUF': (25.0, 33), 'LV': (26.0, 30)} winner pick LV actual BUF hit 0 13/34
    HIT  margin BUF@LV 1.5 -3 4.5
    miss total BUF@LV 51.0 63 -12.0
    miss team points BUF 25.0 33 -8.0
    HIT  team sacks BUF 1.0 0 1.0
    HIT  team total yards BUF 360.0 345 15.0
    miss pass att Josh Allen (BUF) 28.0 33 -5.0
    miss completions Josh Allen (BUF) 18.0 23 -5.0
    miss pass yds Josh Allen (BUF) 220.0 255 -35.0
    miss rush yds Josh Allen (BUF) 45.0 1 44.0
    HIT  rush att James Cook (BUF) 19.0 22 -3.0
    HIT  rush yds James Cook (BUF) 95.0 95 0.0
    HIT  receptions Khalil Shakir (BUF) 3.0 4 -1.0
    HIT  rec yds Khalil Shakir (BUF) 40.0 34 6.0
    miss receptions Dalton Kincaid (BUF) 3.0 7 -4.0
    miss receptions Keon Coleman (BUF) 2.0 4 -2.0
    HIT  receptions Ty Johnson (BUF) 2.0 2 0.0
    HIT  team points LV 26.0 30 -4.0
    HIT  team sacks LV 2.0 2 0.0
    miss team total yards LV 305.0 378 -73.0
    miss pass att Kirk Cousins (LV) 35.0 41 -6.0
    HIT  completions Kirk Cousins (LV) 22.0 23 -1.0
    miss pass yds Kirk Cousins (LV) 220.0 313 -93.0
    miss rush att Ashton Jeanty (LV) 17.0 10 7.0
    miss rush yds Ashton Jeanty (LV) 60.0 22 38.0
    HIT  receptions Ashton Jeanty (LV) 4.0 4 0.0
    HIT  rec yds Ashton Jeanty (LV) 35.0 36 -1.0
    miss rush att Mike Washington Jr. (LV) 5.0 9 -4.0
    miss rush yds Mike Washington Jr. (LV) 25.0 43 -18.0
    miss receptions Brock Bowers (LV) 7.0 4 3.0
    miss rec yds Brock Bowers (LV) 95.0 70 25.0
    miss receptions Tre Tucker (LV) 3.0 5 -2.0
    miss rec yds Tre Tucker (LV) 45.0 97 -52.0
    miss receptions Michael Mayer (LV) 3.0 7 -4.0
    miss rec yds Michael Mayer (LV) 30.0 95 -65.0
## BUF@LV post_inactives {'BUF': (25.0, 33), 'LV': (26.0, 30)} winner pick LV actual BUF hit 0 13/34
    HIT  margin BUF@LV 1.5 -3 4.5
    miss total BUF@LV 51.0 63 -12.0
    miss team points BUF 25.0 33 -8.0
    HIT  team sacks BUF 1.0 0 1.0
    HIT  team total yards BUF 360.0 345 15.0
    miss pass att Josh Allen (BUF) 28.0 33 -5.0
    miss completions Josh Allen (BUF) 18.0 23 -5.0
    miss pass yds Josh Allen (BUF) 220.0 255 -35.0
    miss rush yds Josh Allen (BUF) 45.0 1 44.0
    HIT  rush att James Cook (BUF) 19.0 22 -3.0
    HIT  rush yds James Cook (BUF) 95.0 95 0.0
    HIT  receptions Khalil Shakir (BUF) 3.0 4 -1.0
    HIT  rec yds Khalil Shakir (BUF) 40.0 34 6.0
    miss receptions Dalton Kincaid (BUF) 3.0 7 -4.0
    miss receptions Keon Coleman (BUF) 2.0 4 -2.0
    DNP  DJ Moore (BUF) receptions proj 2.0 (no stat in box score)
    HIT  receptions Ty Johnson (BUF) 2.0 2 0.0
    HIT  team points LV 26.0 30 -4.0
    HIT  team sacks LV 2.0 2 0.0
    miss team total yards LV 305.0 378 -73.0
    miss pass att Kirk Cousins (LV) 35.0 41 -6.0
    HIT  completions Kirk Cousins (LV) 22.0 23 -1.0
    miss pass yds Kirk Cousins (LV) 220.0 313 -93.0
    miss rush att Ashton Jeanty (LV) 17.0 10 7.0
    miss rush yds Ashton Jeanty (LV) 60.0 22 38.0
    HIT  receptions Ashton Jeanty (LV) 4.0 4 0.0
    HIT  rec yds Ashton Jeanty (LV) 35.0 36 -1.0
    miss rush att Mike Washington Jr. (LV) 5.0 9 -4.0
    miss rush yds Mike Washington Jr. (LV) 25.0 43 -18.0
    miss receptions Brock Bowers (LV) 7.0 4 3.0
    miss rec yds Brock Bowers (LV) 95.0 70 25.0
    miss receptions Tre Tucker (LV) 3.0 5 -2.0
    miss rec yds Tre Tucker (LV) 45.0 97 -52.0
    miss receptions Michael Mayer (LV) 3.0 7 -4.0
    miss rec yds Michael Mayer (LV) 30.0 95 -65.0

### Miss patterns and likely causes, 8:37 PM batch (notes for Tuesday model review; nothing changed)
- Road teams won again: PIT, ARI and BUF beat projected home favorites (TB, LA, LV). Season-to-date this week, road teams are 8-3 in finished games and every winner miss (both versions) is a home pick. The home-field term is the top suspect.
- Totals missed in both directions by 11-20: LAC@KC 28 vs 48 (Chargers held to 6), ARI@LA 34 vs 45, BUF@LV 63 vs 51. Team-points model still too compressed toward the mean; it doesn't capture offensive collapses or shootouts.
- Pass yards under-projected again in three of four games (Mahomes 272 vs 185, Kirk Cousins 313 vs 220, Josh Allen 255 vs 220), and over for Matthew Stafford (222 vs 295 on 33 attempts vs 42 projected). The negative pass-yards bias from the early games persists.
- Trailing-QB volume under-projected again: Aaron Rodgers 49 att / 33 comp vs 35 / 21, Justin Herbert 37 att vs 29. Pass-rate game-script sensitivity is too weak.
- Lead RBs over-projected on carries when the team trailed or was shut down: Kyren Williams 10 att vs 18, Ashton Jeanty 10 vs 17, Omarion Hampton 7 vs 14; Bucky Irving had his 19 carries but only 46 yards vs 95 (efficiency, not volume). Backups out-carried projections (Mike Washington Jr. 9 vs 5).
- Josh Allen rush yds 1 vs 45: QB scramble/designed-run projection can't see a game where he doesn't run. Consider leaving QB rushing blank or wider.
- Target concentration again: DK Metcalf 11-93 and Germie Bernard 11-87 (vs 4-50, 3-40) in Rodgers' 49-attempt game; Michael Mayer 7-95 and Tre Tucker 5-97 while Brock Bowers was held to 4-70; Xavier Worthy 7-73.
- Team sacks: PIT and TB each had 5 vs 2 projected; LA 0 vs 2. Same pass-rush outburst pattern as earlier games.
- Team total yards still the weakest category: LA 286 vs 410-415, KC 422 vs 325, LV 378 vs 305, TB 224 vs 290.
- Gate miss: DJ Moore (BUF) was in the post-inactives file with 2 receptions but did not play (shoulder, second straight week, per the ESPN game recap). The frozen file correctly left him blank as Questionable. Same failure class as Cam Skattebo and Gunnar Helm earlier today: official_inactives.csv was missing him. Investigate the inactives source.
- Post-inactives version and frozen were nearly identical in this batch (only small changes on PIT receivers, Jaylen Warren, ARI team yards).


## Run Mon Oct 19 2026, 3:53 AM ET
Source: ESPN summary API box score (site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=401873007), pulled 3:53 AM ET. Scorer: backtest/track_week6.py. No model changes.
Newly final: Dallas Cowboys at Green Bay Packers 13-23 (8:20 PM SNF). Washington Commanders at San Francisco 49ers (MNF, Mon 8:15 PM) still to play.

### Running hit rate (12 games), frozen version
| stat | hits/n | rate |
|---|---|---|
| winner | 5/12 | 42% |
| margin | 6/12 | 50% |
| total | 4/12 | 33% |
| team points | 9/24 | 38% |
| team sacks | 12/24 | 50% |
| team total yards | 8/24 | 33% |
| pass att | 7/20 | 35% |
| completions | 10/20 | 50% |
| pass yds | 6/20 | 30% |
| rush att | 16/28 | 57% |
| rush yds | 15/32 | 47% |
| receptions | 50/104 | 48% |
| rec yds | 38/86 | 44% |
| all lines | 186/418 | 44% |

### Running hit rate (12 games), post_inactives version
| stat | hits/n | rate |
|---|---|---|
| winner | 6/11 | 55% |
| margin | 6/11 | 55% |
| total | 5/11 | 45% |
| team points | 9/22 | 41% |
| team sacks | 12/22 | 55% |
| team total yards | 9/22 | 41% |
| pass att | 7/18 | 39% |
| completions | 9/18 | 50% |
| pass yds | 5/18 | 28% |
| rush att | 15/28 | 54% |
| rush yds | 17/32 | 53% |
| receptions | 44/96 | 46% |
| rec yds | 34/77 | 44% |
| all lines | 178/386 | 46% |

### Per-game detail
## DAL@GB frozen {'DAL': (22.0, 13), 'GB': (23.0, 23)} winner pick GB actual GB hit 1 17/37
    miss margin DAL@GB 0.6 10 -9.4
    miss total DAL@GB 45.0 36 9.0
    miss team points DAL 22.0 13 9.0
    HIT  team sacks DAL 2.0 3 -1.0
    HIT  team total yards DAL 280.0 303 -23.0
    miss pass att Dak Prescott (DAL) 33.0 54 -21.0
    miss completions Dak Prescott (DAL) 21.0 34 -13.0
    miss pass yds Dak Prescott (DAL) 200.0 258 -58.0
    HIT  rush att Javonte Williams (DAL) 14.0 11 3.0
    HIT  rush yds Javonte Williams (DAL) 55.0 41 14.0
    HIT  receptions Javonte Williams (DAL) 3.0 2 1.0
    HIT  rec yds Javonte Williams (DAL) 15.0 9 6.0
    miss receptions CeeDee Lamb (DAL) 6.0 9 -3.0
    HIT  rec yds CeeDee Lamb (DAL) 70.0 70 0.0
    miss receptions George Pickens (DAL) 4.0 6 -2.0
    miss rec yds George Pickens (DAL) 50.0 73 -23.0
    miss receptions Ryan Flournoy (DAL) 3.0 7 -4.0
    HIT  rec yds Ryan Flournoy (DAL) 30.0 40 -10.0
    HIT  receptions Jake Ferguson (DAL) 3.0 2 1.0
    HIT  rec yds Jake Ferguson (DAL) 20.0 13 7.0
    HIT  team points GB 23.0 23 0.0
    HIT  team sacks GB 1.0 1 0.0
    HIT  team total yards GB 310.0 318 -8.0
    miss pass att Jordan Love (GB) 29.0 41 -12.0
    miss completions Jordan Love (GB) 18.0 23 -5.0
    miss pass yds Jordan Love (GB) 210.0 276 -66.0
    HIT  rush att MarShawn Lloyd (GB) 11.0 8 3.0
    miss rush yds MarShawn Lloyd (GB) 40.0 10 30.0
    miss receptions MarShawn Lloyd (GB) 2.0 0 2.0
    miss rush att Kaleb Johnson (GB) 10.0 1 9.0
    miss rush yds Kaleb Johnson (GB) 40.0 -2 42.0
    HIT  receptions Christian Watson (GB) 4.0 3 1.0
    HIT  rec yds Christian Watson (GB) 65.0 64 1.0
    miss receptions Matthew Golden (GB) 4.0 6 -2.0
    miss rec yds Matthew Golden (GB) 60.0 104 -44.0
    miss receptions Tucker Kraft (GB) 3.0 5 -2.0
    HIT  rec yds Tucker Kraft (GB) 35.0 37 -2.0
## DAL@GB post_inactives {'DAL': (23.0, 13), 'GB': (24.0, 23)} winner pick GB actual GB hit 1 16/36
    miss margin DAL@GB 0.6 10 -9.4
    miss total DAL@GB 47.0 36 11.0
    miss team points DAL 23.0 13 10.0
    HIT  team sacks DAL 2.0 3 -1.0
    HIT  team total yards DAL 295.0 303 -8.0
    miss pass att Dak Prescott (DAL) 34.0 54 -20.0
    miss completions Dak Prescott (DAL) 22.0 34 -12.0
    miss pass yds Dak Prescott (DAL) 220.0 258 -38.0
    HIT  rush att Javonte Williams (DAL) 13.0 11 2.0
    HIT  rush yds Javonte Williams (DAL) 50.0 41 9.0
    HIT  receptions Javonte Williams (DAL) 3.0 2 1.0
    HIT  rec yds Javonte Williams (DAL) 20.0 9 11.0
    miss receptions CeeDee Lamb (DAL) 6.0 9 -3.0
    HIT  rec yds CeeDee Lamb (DAL) 75.0 70 5.0
    miss receptions George Pickens (DAL) 4.0 6 -2.0
    miss rec yds George Pickens (DAL) 55.0 73 -18.0
    miss receptions Ryan Flournoy (DAL) 3.0 7 -4.0
    HIT  rec yds Ryan Flournoy (DAL) 35.0 40 -5.0
    HIT  receptions Jake Ferguson (DAL) 3.0 2 1.0
    HIT  rec yds Jake Ferguson (DAL) 20.0 13 7.0
    HIT  team points GB 24.0 23 1.0
    HIT  team sacks GB 1.0 1 0.0
    HIT  team total yards GB 325.0 318 7.0
    miss pass att Jordan Love (GB) 30.0 41 -11.0
    miss completions Jordan Love (GB) 19.0 23 -4.0
    miss pass yds Jordan Love (GB) 230.0 276 -46.0
    HIT  rush att MarShawn Lloyd (GB) 10.0 8 2.0
    miss rush yds MarShawn Lloyd (GB) 40.0 10 30.0
    miss receptions MarShawn Lloyd (GB) 2.0 0 2.0
    miss rush att Kaleb Johnson (GB) 9.0 1 8.0
    miss rush yds Kaleb Johnson (GB) 40.0 -2 42.0
    HIT  receptions Christian Watson (GB) 4.0 3 1.0
    miss receptions Matthew Golden (GB) 4.0 6 -2.0
    miss rec yds Matthew Golden (GB) 65.0 104 -39.0
    miss receptions Tucker Kraft (GB) 3.0 5 -2.0
    HIT  rec yds Tucker Kraft (GB) 35.0 37 -2.0

### Miss patterns and likely causes, Dallas Cowboys at Green Bay Packers (notes for Tuesday model review; nothing changed)
- Pass volume was badly under on both sides: Dak Prescott 54 attempts vs 33-34 projected, Jordan Love 41 vs 29-30. Dallas trailed most of the night and abandoned the run (14 team carries), which is a game-script miss from the near pick'em margin (GB by 0.6 projected, GB by 10 actual).
- Green Bay backfield usage shift: Pierre Strong Jr. led with 11 carries but had no projection line; Kaleb Johnson got 1 carry (projected 9-10), MarShawn Lloyd 8 for 10 yds. The model's RB split for GB was wrong, and GB's run game was ineffective overall (2.0 yds/carry).
- Total came in low (36 vs 45-47) because Dallas scored only 13 against a projected 22-23.
- Receivers on the trailing team over-delivered on catches (Lamb 9, Flournoy 7, Pickens 6) as a direct result of the 54 attempts; Matthew Golden 104 rec yds vs 60-65.

## Run Mon Oct 19 2026, 9:12 AM ET (final run of this routine)
No game went Final since the 3:53 AM ET pull; Dallas Cowboys at Green Bay Packers (SNF) was already scored above from the ESPN summary box score (event 401873007, status STATUS_FINAL). Washington Commanders at San Francisco 49ers (MNF) is left for the Tuesday review. Week-so-far hit rates are the 12-game tables in the 3:53 AM ET section. Routine deleted after this run per its saved instruction.

## Run Tue Oct 20 2026, 7:30 AM ET — Washington Commanders at San Francisco 49ers (MNF), Tuesday review
Label note: model/data = NFL Week 6 (Sun Oct 18 / Mon Oct 19); output folder is named week7/ and holds the MNF files. Actuals: ESPN summary box score, event 401873008, STATUS_FINAL, pulled Tue Oct 20 ~7:20 AM ET. Final: Washington Commanders 17, San Francisco 49ers 23 (quarters WAS 3-0-7-7, SF 13-7-3-0).
Three versions scored: frozen = backtest/week6_published (Sat 11:42 PM ET); post_inactives = Sunday-built MNF block (audit_bak/mnf_1550/week7_sun1305/THRESHOLDS.md, Sun 11:49 AM ET build, Evans and Diggs blanked as Questionable); mnf_final = week7/THRESHOLDS.md = week7/MNF_PUBLISHED_LOCKED_1951.json (Mon 7:14 PM ET rescript, locked 7:51 PM ET).

### WAS@SF frozen {'WAS': (23.0, 17), 'SF': (26.0, 23)} — 14/33 LOG-tolerance lines hit (42%); by stat: margin 1/1, winner 1/1, total 0/1, team points 1/2, team sacks 0/2, team total yards 2/2, pass att 1/2, completions 1/2, pass yds 0/2, rush yds 3/5, rush att 1/3, receptions 2/6, rec yds 1/4
    HIT  margin WAS@SF 3.0 6 -3.0
    HIT  winner pick SF actual SF
    miss total WAS@SF 50.0 40 +10.0
    miss team points WAS 23.0 17 +6.0
    miss team sacks WAS 0.0 2 -2.0
    HIT  team total yards WAS 340.0 314 +26.0
    miss pass att Jayden Daniels (WAS) 29.0 40 -11.0
    miss completions Jayden Daniels (WAS) 18.0 29 -11.0
    miss pass yds Jayden Daniels (WAS) 190.0 300 -110.0
    miss rush yds Jayden Daniels (WAS) 55.0 10 +45.0
    miss rush att Rachaad White (WAS) 13.0 7 +6.0
    miss rush yds Rachaad White (WAS) 55.0 27 +28.0
    miss receptions Rachaad White (WAS) 2.0 4 -2.0
    miss receptions Terry McLaurin (WAS) 3.0 1 +2.0
    miss rec yds Terry McLaurin (WAS) 45.0 27 +18.0
    miss receptions Chig Okonkwo (WAS) 2.0 7 -5.0
    HIT  receptions Antonio Williams (WAS) 2.0 3 -1.0
    miss rec yds Antonio Williams (WAS) 20.0 50 -30.0
    HIT  team points SF 26.0 23 +3.0
    miss team sacks SF 1.0 4 -3.0
    HIT  team total yards SF 345.0 375 -30.0
    HIT  pass att Brock Purdy (SF) 30.0 29 +1.0
    HIT  completions Brock Purdy (SF) 20.0 21 -1.0
    miss pass yds Brock Purdy (SF) 225.0 264 -39.0
    HIT  rush yds Brock Purdy (SF) 25.0 28 -3.0
    miss rush att Christian McCaffrey (SF) 12.0 16 -4.0
    HIT  rush yds Christian McCaffrey (SF) 55.0 64 -9.0
    miss receptions Christian McCaffrey (SF) 4.0 9 -5.0
    miss rec yds Christian McCaffrey (SF) 30.0 53 -23.0
    HIT  rush att Kaelon Black (SF) 6.0 8 -2.0
    HIT  rush yds Kaelon Black (SF) 25.0 34 -9.0
    HIT  receptions George Kittle (SF) 5.0 5 +0.0
    HIT  rec yds George Kittle (SF) 60.0 69 -9.0
### WAS@SF post_inactives {'WAS': (23.0, 17), 'SF': (26.0, 23)} — 16/37 LOG-tolerance lines hit (43%); by stat: margin 1/1, winner 1/1, total 0/1, team points 1/2, team sacks 0/2, team total yards 2/2, pass att 1/2, completions 1/2, pass yds 0/2, rush yds 3/5, rush att 1/3, receptions 2/8, rec yds 3/6
    HIT  margin WAS@SF 3.0 6 -3.0
    HIT  winner pick SF actual SF
    miss total WAS@SF 50.0 40 +10.0
    miss team points WAS 23.0 17 +6.0
    miss team sacks WAS 0.0 2 -2.0
    HIT  team total yards WAS 340.0 314 +26.0
    miss pass att Jayden Daniels (WAS) 29.0 40 -11.0
    miss completions Jayden Daniels (WAS) 18.0 29 -11.0
    miss pass yds Jayden Daniels (WAS) 190.0 300 -110.0
    miss rush yds Jayden Daniels (WAS) 55.0 10 +45.0
    miss rush att Rachaad White (WAS) 13.0 7 +6.0
    miss rush yds Rachaad White (WAS) 55.0 27 +28.0
    miss receptions Rachaad White (WAS) 2.0 4 -2.0
    miss receptions Terry McLaurin (WAS) 3.0 1 +2.0
    miss rec yds Terry McLaurin (WAS) 45.0 27 +18.0
    miss receptions Stefon Diggs (WAS) 3.0 6 -3.0
    HIT  rec yds Stefon Diggs (WAS) 40.0 44 -4.0
    miss receptions Chig Okonkwo (WAS) 2.0 7 -5.0
    HIT  receptions Antonio Williams (WAS) 2.0 3 -1.0
    miss rec yds Antonio Williams (WAS) 20.0 50 -30.0
    HIT  team points SF 26.0 23 +3.0
    miss team sacks SF 1.0 4 -3.0
    HIT  team total yards SF 345.0 375 -30.0
    HIT  pass att Brock Purdy (SF) 30.0 29 +1.0
    HIT  completions Brock Purdy (SF) 20.0 21 -1.0
    miss pass yds Brock Purdy (SF) 225.0 264 -39.0
    HIT  rush yds Brock Purdy (SF) 25.0 28 -3.0
    miss rush att Christian McCaffrey (SF) 12.0 16 -4.0
    HIT  rush yds Christian McCaffrey (SF) 55.0 64 -9.0
    miss receptions Christian McCaffrey (SF) 4.0 9 -5.0
    miss rec yds Christian McCaffrey (SF) 30.0 53 -23.0
    HIT  rush att Kaelon Black (SF) 6.0 8 -2.0
    HIT  rush yds Kaelon Black (SF) 25.0 34 -9.0
    miss receptions Mike Evans (SF) 6.0 3 +3.0
    HIT  rec yds Mike Evans (SF) 80.0 94 -14.0
    HIT  receptions George Kittle (SF) 5.0 5 +0.0
    HIT  rec yds George Kittle (SF) 60.0 69 -9.0
### WAS@SF mnf_final {'WAS': (21.0, 17), 'SF': (26.0, 23)} — 18/39 LOG-tolerance lines hit (46%); by stat: margin 1/1, winner 1/1, total 0/1, team points 2/2, team sacks 1/2, team total yards 1/2, pass att 1/2, completions 1/2, pass yds 0/2, rush att 2/5, rush yds 3/5, receptions 2/8, rec yds 3/6
    HIT  margin WAS@SF 4.9 6 -1.1
    HIT  winner pick SF actual SF
    miss total WAS@SF 48.0 40 +8.0
    HIT  team points WAS 21.0 17 +4.0
    HIT  team sacks WAS 1.0 2 -1.0
    HIT  team total yards WAS 325.0 314 +11.0
    miss pass att Jayden Daniels (WAS) 29.0 40 -11.0
    miss completions Jayden Daniels (WAS) 18.0 29 -11.0
    miss pass yds Jayden Daniels (WAS) 185.0 300 -115.0
    miss rush att Jayden Daniels (WAS) 8.0 4 +4.0
    miss rush yds Jayden Daniels (WAS) 55.0 10 +45.0
    miss rush att Rachaad White (WAS) 13.0 7 +6.0
    miss rush yds Rachaad White (WAS) 50.0 27 +23.0
    miss receptions Rachaad White (WAS) 2.0 4 -2.0
    miss receptions Terry McLaurin (WAS) 3.0 1 +2.0
    HIT  rec yds Terry McLaurin (WAS) 40.0 27 +13.0
    miss receptions Stefon Diggs (WAS) 3.0 6 -3.0
    HIT  rec yds Stefon Diggs (WAS) 35.0 44 -9.0
    miss receptions Chig Okonkwo (WAS) 2.0 7 -5.0
    HIT  receptions Antonio Williams (WAS) 2.0 3 -1.0
    miss rec yds Antonio Williams (WAS) 20.0 50 -30.0
    HIT  team points SF 26.0 23 +3.0
    miss team sacks SF 0.0 4 -4.0
    miss team total yards SF 320.0 375 -55.0
    HIT  pass att Brock Purdy (SF) 29.0 29 +0.0
    HIT  completions Brock Purdy (SF) 19.0 21 -2.0
    miss pass yds Brock Purdy (SF) 200.0 264 -64.0
    HIT  rush att Brock Purdy (SF) 5.0 5 +0.0
    HIT  rush yds Brock Purdy (SF) 25.0 28 -3.0
    miss rush att Christian McCaffrey (SF) 12.0 16 -4.0
    HIT  rush yds Christian McCaffrey (SF) 55.0 64 -9.0
    miss receptions Christian McCaffrey (SF) 4.0 9 -5.0
    miss rec yds Christian McCaffrey (SF) 30.0 53 -23.0
    HIT  rush att Kaelon Black (SF) 6.0 8 -2.0
    HIT  rush yds Kaelon Black (SF) 25.0 34 -9.0
    miss receptions Mike Evans (SF) 5.0 3 +2.0
    miss rec yds Mike Evans (SF) 65.0 94 -29.0
    HIT  receptions George Kittle (SF) 5.0 5 +0.0
    HIT  rec yds George Kittle (SF) 55.0 69 -14.0

### Week 6 complete (13 Sun/Mon games) — LOG-tolerance lines, ESPN boxes
Frozen Saturday (13 games): see backtest/WEEK6_FINAL_REVIEW.md "Totals by version" (winner 6/13; all LOG-tolerance numeric lines 194/438 = 44%). nflverse play-by-play cross-check (score_week6.py, 14/14 games final in pbp, SEA@DEN excluded): backtest/w6final/WEEK6_SCORE.md (winner 6/13).
As published (last pre-kickoff version per game): winner 7/13, LOG-tolerance numeric lines 205/455 = 45%. Post-inactives (11 Sunday + Sunday-built MNF): winner 7/12, 187/411 = 45%.
### Miss patterns, Washington Commanders at San Francisco 49ers (inputs to the Tuesday model review)
- Trailing-QB volume again: Jayden Daniels threw 40 times for 300 yds vs 29 / 185 projected after falling behind 20-3 at half; WAS ran only 17 times (Rachaad White 7 carries vs 13). Same pattern as Prescott, Lawrence, Jones, Cousins on Sunday.
- Daniels rushing badly over (4 carries / 10 yds vs 8 / 55): the projection came from his 2026 rushing role and did not cut designed runs for a pass-heavy trailing script.
- SF pass rush: 4 sacks vs 0 projected (final version; Bosa OUT lowered it to 0). The Bosa downgrade was too large.
- McCaffrey under on usage: 16 carries / 9 catches vs 12 / 4 (SF led all game; lead-back carries when leading under-projected).
- Second-half script reversed (WAS 14-3 in the 2nd half) - the 2nd/3rd/4th-quarter picks missed.
