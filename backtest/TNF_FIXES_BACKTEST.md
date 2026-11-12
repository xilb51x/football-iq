# TNF refinement backtest (Oct 23 2026)
I ran this in the scratch copy /workspace/fb_tnf_scratch (made with cp -a), using the walk-forward ev2/sc2 harness with PYTHONHASHSEED=0.
- Test sets: TUNE = wk2-4, HOLD = wk5 + SEA@DEN, W6 = the other 13 week-6 games, W7 = NE@CHI TNF (an extra point).
- Keep rule: nMAE must be strictly lower on TUNE, HOLD and W6, and winners must not drop. Winners were 47/77 in every run, and the TNF winner was correct in every run.
- Deltas are nMAE changes against the base. Negative is better.

## C1 stacked QB pass-yd cut cap plus a fixed decline-only cut: PASS, live
- Base is O = V1 + the live 3.3/IQ overlay.
- C1 uses cap 0.15 and a 0.03 decline-only cut, both set before testing.

| Run | TUNE | HOLD | W6 | W7 |
|---|---|---|---|---|
| C1 vs O | −.0023 (1.6830) | −.0087 (1.6715) | −.0081 (1.4144) | −.1089 (1.4718) |
| Cap alone | −.0053 | −.0043 | −.0048 | −.0474 |
| Decline-cut alone | +.0042 (fails) | −.0048 | −.0030 | −.0728 |
| O vs V1 | +.0120 | +.0083 | +.0291 | +.2185 |

- Cap 0.10 tested better after the fact, but I did not adopt it.
- The whole overlay is worse than V1 on every set. Removing it was not a candidate here, so it needs a separate test.
- TNF pass yards:
  - NE: actual 321. V1 245, O 194, C1 209.
  - CHI: actual 308. V1 200, O 165, C1 194.

## C2 RB vacated carries to the lead back (f=0.7): FAIL
- TUNE −.0025, HOLD +.0079, W6 +.0067, W7 −.0384.
- Variants also fail: f=0.5, RB-only, and the O base.

## C3 LB-out TE/RB receiving boost (k=.05): FAIL
- TUNE +.0003, HOLD .0000, W6 .0000, W7 −.0040.
- k=.03 and the O base also fail.

## C4 CB-out boost scaled by the number of CBs out: FAIL
- Scaled vs none: TUNE +.0017, HOLD +.0013, W6 −.0018, W7 −.0008.
- Scaled vs flat: TUNE +.0005, HOLD +.0006, W6 −.0023, W7 +.0007.

## C5 blank leader picks when |margin|<0.5: FAIL (correct picks drop)
- Correct picks, even → blank:
  - TUNE 110 → 101
  - HOLD 43 → 40
  - W6 26 → 23
  - Actual W6 published 12 → 12 (of 26 → 22)
  - W7 TNF 3/6 → 0
- Hit rate rises only because the denominator shrinks.

## Live change
- Backups are in audit_bak/pre_tnf_fixes/: volume.py (md5 fd7a…3903) and backtest_LOG.md.
- model_flags.json sets qb_overlay_cap 0.15 and qb_overlay_decline_cut 0.03. To roll back, set them to 0/null or restore the backup.
- IE inactives sit outside the cap, as tested, because bt cannot model IE.
- I checked a full build in the cp -a check copy (/workspace/fb_tnf_check): volume, user_stats, thresholds, slate, published_sync, verify.
  - Old and new builds both pass verify.
  - Week-7 Maye median moves 190 → 202.
- I did not run ./run.sh or republish week7. The 5:30 PM ET routine picks the change up.
