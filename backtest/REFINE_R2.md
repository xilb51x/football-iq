# Refinement rounds R1-R3 (Oct 20 2026, ET)

Base = this morning's new model (Week 6 review K1 + minor-role receivers published). Keep rule: scaled error must improve on tune (wk 2-4), holdout (wk 5 + SEA@DEN) and Week 6 (13 games), and combined winners must not drop. Walk-forward, game-day inactives, all 77 games. Side % = standard-rung nearest-line accuracy (not real lines); HC-over = high-confidence over picks.

## Round 1: single changes vs base

| Change | Tune (wk 2-4) | Holdout (wk 5 + SEA@DEN) | Week 6 (13) | All | Winners | Hit % | Side % (nearest rung) | HC-over % | Result |
|---|---|---|---|---|---|---|---|---|---|

| Script variance: pass rate averaged over a ±10-pt margin spread | 1.7163→1.7028 | 1.6921→1.6913 | 1.4525→1.4342 | 1.6257→1.6155 | 46→46 | 42.6→42.9 | 57.5→57.1 | 74.6→74.6 | KEEP |
| Script variance ±13.5 | 1.7163→1.6979 | 1.6921→1.6922 | 1.4525→1.4282 | 1.6257→1.6122 | 46→46 | 42.6→43.0 | 57.5→56.9 | 74.6→74.5 | reject |
| All-situation pass-rate offset (league all-situation minus neutral dropback rate) | 1.7163→1.7028 | 1.6921→1.6785 | 1.4525→1.4332 | 1.6257→1.6105 | 46→46 | 42.6→42.5 | 57.5→56.6 | 74.6→74.5 | KEEP |
| QB YPA prior 50 att (looser) | 1.7163→1.7158 | 1.6921→1.6951 | 1.4525→1.4454 | 1.6257→1.6244 | 46→46 | 42.6→42.6 | 57.5→57.8 | 74.6→74.4 | reject |
| QB YPA prior 200 att (tighter) | 1.7163→1.7197 | 1.6921→1.6912 | 1.4525→1.4609 | 1.6257→1.6291 | 46→46 | 42.6→42.9 | 57.5→57.8 | 74.6→74.3 | reject |
| Completion prior 75 att | 1.7163→1.7167 | 1.6921→1.6940 | 1.4525→1.4537 | 1.6257→1.6269 | 46→46 | 42.6→42.5 | 57.5→57.6 | 74.6→74.6 | reject |
| Completion prior 300 att | 1.7163→1.7180 | 1.6921→1.6906 | 1.4525→1.4509 | 1.6257→1.6253 | 46→46 | 42.6→42.7 | 57.5→57.8 | 74.6→74.5 | reject |
| Red-zone TD-share shrink k=10 | 1.7163→1.7180 | 1.6921→1.6933 | 1.4525→1.4586 | 1.6257→1.6289 | 46→45 | 42.6→42.4 | 57.5→58.0 | 74.6→74.6 | reject |
| Red-zone TD-share shrink k=25 | 1.7163→1.7185 | 1.6921→1.6970 | 1.4525→1.4566 | 1.6257→1.6298 | 46→44 | 42.6→42.2 | 57.5→57.8 | 74.6→74.4 | reject |
| Points from yards blend 30% | 1.7163→1.7098 | 1.6921→1.6898 | 1.4525→1.4503 | 1.6257→1.6210 | 46→43 | 42.6→42.6 | 57.5→57.8 | 74.6→75.0 | reject |
| Extra plays shrink k=3 | 1.7163→1.7144 | 1.6921→1.6986 | 1.4525→1.4401 | 1.6257→1.6229 | 46→46 | 42.6→42.7 | 57.5→57.5 | 74.6→74.9 | reject |
| Sack rate 70% QB / 30% defense | 1.7163→1.7146 | 1.6921→1.6897 | 1.4525→1.4543 | 1.6257→1.6250 | 46→46 | 42.6→42.5 | 57.5→58.5 | 74.6→74.6 | reject |
| Sack rate 50/50 QB/defense | 1.7163→1.7189 | 1.6921→1.6846 | 1.4525→1.4656 | 1.6257→1.6280 | 46→46 | 42.6→42.6 | 57.5→58.6 | 74.6→74.8 | reject |
| Defense sack factor (multiplicative) | 1.7163→1.7292 | 1.6921→1.6867 | 1.4525→1.4666 | 1.6257→1.6347 | 46→46 | 42.6→41.9 | 57.5→57.5 | 74.6→74.1 | reject |
| Missing pass rusher cut by pressure share (full) | 1.7163→1.7165 | 1.6921→1.6992 | 1.4525→1.4647 | 1.6257→1.6296 | 46→46 | 42.6→42.2 | 57.5→57.3 | 74.6→74.6 | reject |
| Team sacks = mean not Poisson median | 1.7163→1.7196 | 1.6921→1.6923 | 1.4525→1.4512 | 1.6257→1.6275 | 46→46 | 42.6→41.3 | 57.5→56.7 | 74.6→74.5 | reject |
| Rulebook 8.2 travel flags −1 each (cap −3) | 1.7163→1.7264 | 1.6921→1.6950 | 1.4525→1.4503 | 1.6257→1.6288 | 46→46 | 42.6→42.6 | 57.5→57.7 | 74.6→74.6 | reject |
| Neutral site = no home field (schedule) | 1.7163→1.7136 | 1.6921→1.6888 | 1.4525→1.4518 | 1.6257→1.6236 | 46→46 | 42.6→42.8 | 57.5→57.5 | 74.6→74.8 | KEEP |
| Division home game −0.5 | 1.7163→1.7115 | 1.6921→1.6894 | 1.4525→1.4501 | 1.6257→1.6226 | 46→47 | 42.6→42.4 | 57.5→57.6 | 74.6→74.9 | KEEP |
| Margin shrink 20% toward 0 | 1.7163→1.7144 | 1.6921→1.6914 | 1.4525→1.4529 | 1.6257→1.6245 | 46→46 | 42.6→42.5 | 57.5→57.6 | 74.6→74.8 | reject |
| RB carry share 40% last-2 weeks | 1.7163→1.7145 | 1.6921→1.6984 | 1.4525→1.4588 | 1.6257→1.6297 | 46→46 | 42.6→42.7 | 57.5→57.4 | 74.6→74.6 | reject |
| RB carry share × snap-share trend | 1.7163→1.7186 | 1.6921→1.6917 | 1.4525→1.4441 | 1.6257→1.6241 | 46→46 | 42.6→42.3 | 57.5→57.5 | 74.6→74.6 | reject |
| Monday fix: inactives score adjustment (7.4 cascade) | 1.7163→1.7109 | 1.6921→1.7121 | 1.4525→1.4523 | 1.6257→1.6274 | 46→45 | 42.6→42.7 | 57.5→57.7 | 74.6→74.1 | reject |
| RB YPC prior 100 carries | 1.7163→1.7184 | 1.6921→1.6932 | 1.4525→1.4482 | 1.6257→1.6257 | 46→46 | 42.6→42.7 | 57.5→57.3 | 74.6→74.6 | reject |

## Round 1 stacking

| Change | Tune (wk 2-4) | Holdout (wk 5 + SEA@DEN) | Week 6 (13) | All | Winners | Hit % | Side % (nearest rung) | HC-over % | Result |
|---|---|---|---|---|---|---|---|---|---|

| + pass-rate offset | 1.7163→1.7028 | 1.6921→1.6785 | 1.4525→1.4332 | 1.6257→1.6105 | 46→46 | 42.6→42.5 | 57.5→56.6 | 74.6→74.5 | KEEP |
| + script variance ±10 | 1.7028→1.6927 | 1.6785→1.6863 | 1.4332→1.4207 | 1.6105→1.6065 | 46→46 | 42.5→42.0 | 56.6→55.9 | 74.5→74.3 | reject |
| + script variance ±13.5 | 1.7028→1.6888 | 1.6785→1.6875 | 1.4332→1.4200 | 1.6105→1.6056 | 46→46 | 42.5→42.3 | 56.6→56.5 | 74.5→74.2 | reject |
| + neutral site | 1.7028→1.6994 | 1.6785→1.6755 | 1.4332→1.4321 | 1.6105→1.6081 | 46→46 | 42.5→42.5 | 56.6→56.8 | 74.5→74.6 | KEEP |
| + division −0.5 | 1.6994→1.6945 | 1.6755→1.6753 | 1.4321→1.4289 | 1.6081→1.6053 | 46→47 | 42.5→42.7 | 56.8→56.9 | 74.6→74.6 | KEEP |
| + division −1.0 | 1.6994→1.6917 | 1.6755→1.6751 | 1.4321→1.4279 | 1.6081→1.6039 | 46→46 | 42.5→42.7 | 56.8→57.1 | 74.6→74.9 | KEEP |
| division −0.5 → −1.0 | 1.6945→1.6917 | 1.6753→1.6751 | 1.4289→1.4279 | 1.6053→1.6039 | 47→46 | 42.7→42.7 | 56.9→57.1 | 74.6→74.9 | reject |

## Round 2: single changes vs R1 model

| Change | Tune (wk 2-4) | Holdout (wk 5 + SEA@DEN) | Week 6 (13) | All | Winners | Hit % | Side % (nearest rung) | HC-over % | Result |
|---|---|---|---|---|---|---|---|---|---|

| Script variance ±6 | 1.6945→1.6911 | 1.6753→1.6798 | 1.4289→1.4246 | 1.6053→1.6048 | 47→47 | 42.7→42.4 | 56.9→56.9 | 74.6→74.7 | reject |
| Script variance ±10 | 1.6945→1.6861 | 1.6753→1.6829 | 1.4289→1.4187 | 1.6053→1.6025 | 47→47 | 42.7→42.1 | 56.9→56.1 | 74.6→74.4 | reject |
| YPA prior 50 | 1.6945→1.6943 | 1.6753→1.6785 | 1.4289→1.4203 | 1.6053→1.6038 | 47→47 | 42.7→42.5 | 56.9→57.2 | 74.6→74.7 | reject |
| YPA last-2 weight 0 | 1.6945→1.6973 | 1.6753→1.6779 | 1.4289→1.4325 | 1.6053→1.6081 | 47→47 | 42.7→42.8 | 56.9→57.2 | 74.6→74.9 | reject |
| YPA last-2 weight 0.5 | 1.6945→1.6918 | 1.6753→1.6738 | 1.4289→1.4260 | 1.6053→1.6028 | 47→47 | 42.7→42.7 | 56.9→56.7 | 74.6→74.7 | KEEP |
| Completion prior 300 | 1.6945→1.6944 | 1.6753→1.6736 | 1.4289→1.4277 | 1.6053→1.6043 | 47→47 | 42.7→42.8 | 56.9→57.0 | 74.6→74.5 | KEEP |
| Points from yards 15% | 1.6945→1.6915 | 1.6753→1.6742 | 1.4289→1.4281 | 1.6053→1.6030 | 47→46 | 42.7→42.6 | 56.9→57.0 | 74.6→74.7 | reject |
| Extra plays shrink k=2 | 1.6945→1.6929 | 1.6753→1.6687 | 1.4289→1.4178 | 1.6053→1.5997 | 47→47 | 42.7→42.7 | 56.9→57.2 | 74.6→75.2 | KEEP |
| Extra plays shrink k=5 | 1.6945→1.6951 | 1.6753→1.6693 | 1.4289→1.4111 | 1.6053→1.5984 | 47→47 | 42.7→42.8 | 56.9→57.0 | 74.6→74.9 | reject |
| Sack rate 20% defense | 1.6945→1.6929 | 1.6753→1.6699 | 1.4289→1.4343 | 1.6053→1.6045 | 47→47 | 42.7→42.5 | 56.9→56.6 | 74.6→74.7 | reject |
| Sacks mean | 1.6945→1.6991 | 1.6753→1.6721 | 1.4289→1.4324 | 1.6053→1.6080 | 47→47 | 42.7→41.3 | 56.9→55.9 | 74.6→74.5 | reject |
| Margin shrink 10% | 1.6945→1.6938 | 1.6753→1.6749 | 1.4289→1.4292 | 1.6053→1.6048 | 47→47 | 42.7→42.6 | 56.9→56.6 | 74.6→74.7 | reject |
| Margin shrink 30% | 1.6945→1.6934 | 1.6753→1.6749 | 1.4289→1.4301 | 1.6053→1.6047 | 47→47 | 42.7→42.6 | 56.9→57.0 | 74.6→75.1 | reject |
| RB snap trend ^0.5 | 1.6945→1.6950 | 1.6753→1.6753 | 1.4289→1.4258 | 1.6053→1.6049 | 47→47 | 42.7→42.4 | 56.9→57.0 | 74.6→74.7 | reject |
| Travel flags −0.5 each | 1.6945→1.6946 | 1.6753→1.6741 | 1.4289→1.4284 | 1.6053→1.6050 | 47→48 | 42.7→42.7 | 56.9→57.1 | 74.6→74.8 | reject |
| Missing-rusher cut half strength | 1.6945→1.6960 | 1.6753→1.6763 | 1.4289→1.4354 | 1.6053→1.6077 | 47→47 | 42.7→42.5 | 56.9→56.7 | 74.6→74.5 | reject |
| Trail boost 0.005 | 1.6945→1.6956 | 1.6753→1.6697 | 1.4289→1.4347 | 1.6053→1.6059 | 47→47 | 42.7→42.4 | 56.9→57.2 | 74.6→74.7 | reject |
| Home field 1.0 | 1.6945→1.6916 | 1.6753→1.6750 | 1.4289→1.4294 | 1.6053→1.6051 | 47→44 | 42.7→42.6 | 56.9→57.3 | 74.6→75.1 | reject |
| Script slope 0.004 | 1.6945→1.6867 | 1.6753→1.6806 | 1.4289→1.4236 | 1.6053→1.6034 | 47→47 | 42.7→42.7 | 56.9→56.4 | 74.6→74.9 | reject |
| Script slope 0.008 | 1.6945→1.7037 | 1.6753→1.6715 | 1.4289→1.4413 | 1.6053→1.6109 | 47→47 | 42.7→42.2 | 56.9→57.2 | 74.6→74.6 | reject |

## Round 2 stacking

| Change | Tune (wk 2-4) | Holdout (wk 5 + SEA@DEN) | Week 6 (13) | All | Winners | Hit % | Side % (nearest rung) | HC-over % | Result |
|---|---|---|---|---|---|---|---|---|---|

| plays shrink k=3 | 1.6945→1.6937 | 1.6753→1.6688 | 1.4289→1.4145 | 1.6053→1.5989 | 47→47 | 42.7→42.9 | 56.9→56.8 | 74.6→75.0 | KEEP |
| plays k=2 + YPA weight 0.5 | 1.6929→1.6906 | 1.6687→1.6670 | 1.4178→1.4150 | 1.5997→1.5975 | 47→47 | 42.7→42.8 | 57.2→57.0 | 75.2→75.4 | KEEP |
| + completion prior 300 | 1.6906→1.6904 | 1.6670→1.6649 | 1.4150→1.4137 | 1.5975→1.5963 | 47→47 | 42.8→42.6 | 57.0→57.4 | 75.4→75.3 | KEEP |
| plays k=2 + completion prior 300 | 1.6929→1.6927 | 1.6687→1.6665 | 1.4178→1.4160 | 1.5997→1.5984 | 47→47 | 42.7→42.6 | 57.2→57.6 | 75.2→75.0 | KEEP |

## Round 3: single changes vs R2 model (no keeps, so the rounds stop)

| Change | Tune (wk 2-4) | Holdout (wk 5 + SEA@DEN) | Week 6 (13) | All | Winners | Hit % | Side % (nearest rung) | HC-over % | Result |
|---|---|---|---|---|---|---|---|---|---|

| Completion prior = current-season league rate (rule-compliance swap for fixed 0.64) | 1.6904→1.6903 | 1.6649→1.6652 | 1.4137→1.4137 | 1.5963→1.5964 | 47→47 | 42.6→42.6 | 57.4→57.3 | 75.3→75.2 | reject |
| Script variance ±6 | 1.6904→1.6850 | 1.6649→1.6665 | 1.4137→1.4070 | 1.5963→1.5927 | 47→47 | 42.6→42.8 | 57.4→57.1 | 75.3→75.4 | reject |
| Sack rate 20% defense | 1.6904→1.6888 | 1.6649→1.6619 | 1.4137→1.4178 | 1.5963→1.5956 | 47→47 | 42.6→42.6 | 57.4→57.6 | 75.3→75.6 | reject |
| Margin shrink 20% | 1.6904→1.6894 | 1.6649→1.6645 | 1.4137→1.4143 | 1.5963→1.5957 | 47→47 | 42.6→42.5 | 57.4→57.7 | 75.3→75.7 | reject |
| Travel flags −0.5 | 1.6904→1.6904 | 1.6649→1.6663 | 1.4137→1.4129 | 1.5963→1.5965 | 47→48 | 42.6→42.6 | 57.4→57.7 | 75.3→75.4 | reject |
| YPA prior 50 | 1.6904→1.6899 | 1.6649→1.6673 | 1.4137→1.4073 | 1.5963→1.5951 | 47→47 | 42.6→42.6 | 57.4→57.6 | 75.3→75.0 | reject |
| Script slope 0.005 | 1.6904→1.6853 | 1.6649→1.6672 | 1.4137→1.4103 | 1.5963→1.5941 | 47→47 | 42.6→42.6 | 57.4→57.2 | 75.3→75.3 | reject |
| Trail boost 0.004 | 1.6904→1.6905 | 1.6649→1.6652 | 1.4137→1.4157 | 1.5963→1.5966 | 47→47 | 42.6→42.8 | 57.4→57.7 | 75.3→75.0 | reject |
| Points from yards 10% | 1.6904→1.6880 | 1.6649→1.6634 | 1.4137→1.4126 | 1.5963→1.5943 | 47→46 | 42.6→42.6 | 57.4→57.7 | 75.3→75.3 | reject |
| YPC prior 75 | 1.6904→1.6914 | 1.6649→1.6653 | 1.4137→1.4120 | 1.5963→1.5965 | 47→47 | 42.6→42.6 | 57.4→57.4 | 75.3→75.2 | reject |
| Pass-rate last-4 weight 0.4 | 1.6904→1.6904 | 1.6649→1.6654 | 1.4137→1.4143 | 1.5963→1.5966 | 47→47 | 42.6→42.7 | 57.4→57.2 | 75.3→75.2 | reject |
| Pass-rate last-4 weight 0.8 | 1.6904→1.6904 | 1.6649→1.6643 | 1.4137→1.4132 | 1.5963→1.5960 | 47→47 | 42.6→42.8 | 57.4→57.2 | 75.3→75.2 | reject |
| Opponent shrink k=2 | 1.6904→1.6938 | 1.6649→1.6671 | 1.4137→1.4167 | 1.5963→1.5993 | 47→47 | 42.6→42.7 | 57.4→57.3 | 75.3→75.1 | reject |
| Opponent shrink k=5 | 1.6904→1.6889 | 1.6649→1.6652 | 1.4137→1.4102 | 1.5963→1.5942 | 47→47 | 42.6→42.9 | 57.4→57.3 | 75.3→75.2 | reject |
| Points-per-drive shrink 0.25 | 1.6904→1.6876 | 1.6649→1.6650 | 1.4137→1.4172 | 1.5963→1.5958 | 47→46 | 42.6→42.6 | 57.4→57.3 | 75.3→75.4 | reject |
| Points-per-drive shrink 0.35 | 1.6904→1.6949 | 1.6649→1.6706 | 1.4137→1.4151 | 1.5963→1.6003 | 47→45 | 42.6→42.7 | 57.4→58.0 | 75.3→75.2 | reject |
| Home field 1.75 | 1.6904→1.6925 | 1.6649→1.6665 | 1.4137→1.4162 | 1.5963→1.5979 | 47→47 | 42.6→42.5 | 57.4→57.8 | 75.3→75.0 | reject |

## Other checks
- **Calibration, Week 6 published probability markets** (only week with frozen published probabilities; r2/calib_w6.csv):
  - First TD scorer: stated 23% average, hit 1 of 13 (8%).
  - Most receiving yards: stated 51%, hit 3 of 13 (23%).
  - Most rushing yards: stated 71%, hit 7 of 11 (64%).
  - All three are overconfident. A shrink toward base rates is NOT applied: 13 picks is too few to fit one, and rulebook §12 says "change no rule from a handful of games". This needs user approval (see the report).
- **Longest reception, Monday floor (never below average catch)**: 271 published lines in weeks 4-6 (r2/longest_R2.csv).
  - The floor changed 34 of them; on those, MAE improved from 9.82 to 9.32 yds.
  - Across all 271 lines, nearest-rung side accuracy (10/15/20/25/30/40+) went from 48.3% to 42.8%. The floor raises a few lines just over a rung the player then misses.
  - The fix stays: it is a logic rule, and its error is better.
- **Inactives score adjustment** (Monday fix, gen.py inact_delta part a, now in bt as inact_pts):
  - Team-points error on the 87 affected teams improved slightly, from 6.95 to 6.84.
  - But holdout scaled error rose by 0.020 (its score shift moves the whole game script), so the keep rule rejects it. It is still LIVE in gen.py; this is the user's call.
  - Part (b), the opposing pass rusher out, needs depth charts the backtest doesn't have, so it was not tested.
- **Real posted lines**: only the 7 MNF legs (week7/MNF_LOCKED_PICKS.md). The final model's backtest medians call 6 of 7 correctly (miss: Antonio Williams 2+ receptions).
- **Oracle ceilings** (each player's/team's own 2026 median including the scored game; in-sample best case):
  - Tolerance hit 57.1% (model 42.6%).
  - Nearest-rung side 66.3% (model 57.4%).
  - High-confidence over picks 81.0% (model 75.3%).
  - Winners 49/76 (model 47/76).
