# Form study v1.0 (2027-01-01 19:01 UTC)

## build.py
```
lines 3201 Counter({16: 747, 15: 721, 14: 620, 13: 551, 12: 526, 17: 36})
with player history 3201
```

## study.py
```
feature | picks (wks14-17 walk-forward) | hit% over/under our projection | by week
form_l3_vs_pred | 1102 | 60.4 | w14 156/254 w15 260/407 w16 237/417 w17 13/24
form_avg_vs_pred | 1485 | 58.2 | w14 318/504 w15 294/543 w16 236/415 w17 17/23
last_game_vs_pred | 883 | 55.9 | w14 104/190 w15 195/334 w16 193/349 w17 2/10
snap_level | 1117 | 55.1 | w14 216/385 w15 182/339 w16 207/375 w17 11/18
target_share_trend | 527 | 53.5 | w14 104/184 w15 110/207 w16 66/132 w17 2/4
team_neutral_pass | 571 | 52.7 | w14 111/211 w15 123/232 w16 67/127 w17 0/1
snap_trend | 617 | 52.7 | w14 90/184 w15 80/153 w16 147/271 w17 8/9
rest_diff | 294 | 52.4 | w14 65/119 w15 65/125 w16 23/49 w17 1/1
opp_pass_def_epa | 793 | 52.3 | w14 115/199 w15 158/293 w16 140/292 w17 2/9
team_proe | 480 | 52.1 | w14 52/91 w15 135/259 w16 63/126 w17 0/4
proj_total | 468 | 51.9 | w14 93/178 w15 77/147 w16 70/139 w17 3/4
proj_margin | 401 | 51.6 | w14 90/173 w15 51/99 w16 63/126 w17 3/3
opp_def_epa_l3 | 448 | 51.6 | w14 51/90 w15 77/147 w16 102/206 w17 1/5
opp_rush_def_epa | 782 | 51.5 | w14 157/284 w15 114/203 w16 132/291 w17 0/4
volatility | 817 | 51.5 | w14 162/308 w15 160/307 w16 98/199 w17 1/3
carry_share_trend | 469 | 51.4 | w14 66/118 w15 93/183 w16 82/168
opp_off_epa | 709 | 51.3 | w14 112/183 w15 168/353 w16 76/164 w17 8/9
dome | 345 | 51.3 | w14 57/100 w15 61/119 w16 58/125 w17 1/1
div | 345 | 51.3 | w14 57/100 w15 61/119 w16 58/125 w17 1/1
team_off_epa | 534 | 51.1 | w14 59/116 w15 106/204 w16 104/208 w17 4/6
game_pace | 854 | 51.1 | w14 157/319 w15 119/230 w16 159/303 w17 1/2
opp_sack_rate | 515 | 50.7 | w14 114/206 w15 69/136 w16 78/172 w17 0/1
opp_def_epa | 509 | 50.5 | w14 87/174 w15 68/130 w16 100/202 w17 2/3
shootout_index | 506 | 49.4 | w14 95/187 w15 88/181 w16 67/137 w17 0/1
team_pace | 367 | 49.3 | w14 56/110 w15 80/152 w16 40/87 w17 5/18
home | 411 | 48.4 | w14 85/167 w15 68/148 w16 44/91 w17 2/5
team_off_epa_l3 | 362 | 47.2 | w14 69/135 w15 62/124 w16 39/102 w17 1/1
team_sacked | 410 | 45.9 | w14 51/121 w15 76/164 w16 61/124 w17 0/1

base over-rate by group: {'pass': 0.516, 'rush+rec': 0.544, 'rec': 0.503, 'INT': 0.427, 'passTD': 0.45, 'rush': 0.498}
```

## blend.py
```
ALL: lines 1999 MAE old 13.73 -> new 13.73 | side calls at old projection: 731/1248 = 58.6% w14 221/326 w15 250/450 w16 247/452 w17 13/20
INT n 56 MAE 0.82->0.85 side 6/7 fit(a,w3) wk17: (1.0, 0.25)
completions n 56 MAE 4.54->4.31 side 25/43 fit(a,w3) wk17: (0.8, 0.75)
pass TD n 56 MAE 0.93->0.93 side 0/0 fit(a,w3) wk17: (0.0, 0)
pass att n 56 MAE 6.11->5.95 side 29/47 fit(a,w3) wk17: (0.4, 0.75)
pass yds n 56 MAE 63.29->65.27 side 27/55 fit(a,w3) wk17: (0.6, 0.75)
rec yds n 495 MAE 19.56->19.53 side 231/426 fit(a,w3) wk17: (0.5, 0)
receptions n 580 MAE 1.39->1.40 side 63/96 fit(a,w3) wk17: (0.5, 0.5)
rush att n 149 MAE 4.21->3.68 side 73/101 fit(a,w3) wk17: (0.8, 0.25)
rush yds n 140 MAE 23.58->23.00 side 83/129 fit(a,w3) wk17: (0.7, 0.25)
rush+rec yds n 355 MAE 24.76->24.97 side 194/344 fit(a,w3) wk17: (0.7, 0)
```
