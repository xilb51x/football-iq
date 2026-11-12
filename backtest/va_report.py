import json,pandas as pd
F=json.load(open('r2/VA_F0.json'));V=json.load(open('r2/VA_V1.json'))
wk=pd.read_csv('r2/week_table_v.csv',dtype=str).set_index('W')
L=[];A=L.append
A("# Variance analysis — why the misses are so wide, and what was fixed\n")
A("Written Tue Oct 20 2026 (ET). Walk-forward predictions, weeks 2–6 (77 games; each week predicted only from earlier weeks; game-day actives). Scripts: backtest/va.py (analysis), va_report.py (this file), ev2.py/sc2.py/chain.py (scoring and keep rule). Baseline F0 = refinement model R2 + the two user decisions applied today (completion-rate prior uses the 2026 league completion rate instead of a fixed 64%; inactives score adjustment kept ON). Probability recalibration (decision #1) was NOT applied — it still needs approval. Final = V1 = F0 + the two kept fixes below.\n")
A("Scaled error = |projection − actual| ÷ the stat's tolerance (pass yds 30, rush/rec yds 15, pass att 4, completions 3, rush att 3, receptions 1, sacks 1, team yds 40, team points 4, margin 7, total 7). Total error S = sum over stats of mean scaled error (F0 %.2f, V1 %.2f).\n"%(F['S_base'],V['S_base']))
A("## 1. Where the error comes from (V1: share of total scaled error removed if that source were known perfectly)\n")
A("Shares overlap (separate what-ifs, not slices of one pie).\n")
A("| Rank | Source | Share removed | Fixable before kickoff? |\n|---|---|---|---|")
rows=[("Per-game efficiency (yards per attempt/catch/carry, points per play)",'perfect efficiency',"Mostly NO: game-to-game noise; only the median can be improved, not the spread"),
("Per-game volume (attempts, targets, carries, plays)",'perfect volume',"PARTLY: roles/snap changes and inactives are partly knowable (practice reports, 90-min inactives); the rest is play-count noise"),
("All median error combined (each player's/team's own true walk-forward median)",'own-median oracle (irreducible floor)',"CEILING on what better medians can ever fix; ~84% of error remains even then"),
("Game script (if the final margin were known; linear)",'game script (perfect margin, linear)',"NO in practice: needs the result; only via better margin forecasts"),
("Stat-level average bias (in-sample)",'bias (stat-level, in-sample)',"Yes, but tiny"),
("Bias correction using only prior weeks",'bias (walk-forward, prior weeks only)',"Tested: makes it WORSE (bias moves week to week)")]
for i,(n,k,f) in enumerate(rows,1): A(f"| {i} | {n} | {V['share_removed'][k]*100:.1f}% | {f} |")
A(f"\nRole changes: {V['role']['n_chg']} of {V['role']['n']} player lines had a snap-share swing of 15+ points vs the player's prior average; they carry {V['role']['err_share']*100:.0f}% of player error. Snap up → projection too low by {abs(V['role']['bias_up']):.2f} tolerances; snap down → too high by {V['role']['bias_down']:.2f}. Late scratches: {V['late_scratch']['projected_but_dnp']} projected players did not play (scored separately, not in error). {V['unprojected_target_share']*100:.0f}% of team targets went to players we did not project.\n")
A("**Plain answer:** the wide misses are mostly the nature of single-game NFL stats. Even a model that knew every player's true median would still have ~84% of today's error. Of the fixable part, volume (who gets the ball, how many plays) is the biggest lever, and much of it is role news that arrives late in the week (practice reports, inactives).\n")
A("## 2. Volume vs efficiency split (F0; share of squared error from volume)\n")
A("| Stat | Volume share | Mean abs volume miss | Mean abs efficiency miss | Volume bias | Efficiency bias |\n|---|---|---|---|---|---|")
for k,d in F['decomp'].items(): A(f"| {k} | {d['vol_share']*100:.0f}% | {d['mean_abs_vol']:.1f} | {d['mean_abs_eff']:.1f} | {d['vol_bias']:+.1f} | {d['eff_bias']:+.1f} |")
A("\nTeam points = plays × points per play; points per play dominates. Pass yards had a −16 to −18 yard volume bias (too few attempts projected, especially for favourites).\n")
A("## 3. Game-script error (stat error regressed on margin error, V1)\n")
A("| Stat | Slope per point of margin miss | R² | n |\n|---|---|---|---|")
for k,d in V['script'].items(): A(f"| {k} | {d['slope']:+.3f} | {d['r2']:.3f} | {d['n']} |")
A("\nOnly rushing volume and team yards are meaningfully script-driven (R² 0.12–0.15); passing stats are not (R² ≈ 0). Team-points R² is mechanical (points make the margin).\n")
A("## 4. Bias by split (V1, mean signed error in tolerances; negative = projected too low)\n")
for grp in ['home','fav','mbucket']:
    d=V['bias'][grp];A(f"**{ {'home':'Home / away','fav':'Favourite / underdog','mbucket':'Projected margin bucket'}[grp]}**\n");cats=sorted({c for v in d.values() for c in v})
    A("| Group | "+" | ".join(cats)+" |\n|---|"+"---|"*len(cats))
    for g,v in d.items(): A(f"| {g} | "+" | ".join(f"{v[c]:+.2f}" if c in v and v[c]==v[c] else '' for c in cats)+" |")
    A("")
A("Overall raw-unit bias, F0 → V1: pass att −2.5 → −2.2; pass yds −9.3 → −7.0; rush att +0.94 → +0.72; rush yds +5.5 → +4.8; sacks −0.36; completions −0.97 → −0.77.\n")
A("Teams most under-projected (V1, tolerances): "+", ".join(f"{k} {v:+.2f}" for k,v in V['bias']['team_worst'].items())+". Most over-projected: "+", ".join(f"{k} {v:+.2f}" for k,v in V['bias']['team_worst_over'].items())+".\n")
A("## 5. Fixes tested (keep rule: tune W2–4, old holdout W5 + SEA@DEN, and W6 must all improve; combined winners not lower)\n")
A("| Change | Result | Tune | Holdout | W6 | All | Winners |\n|---|---|---|---|---|---|---|")
A("| lead_k 0.5 (halve the pass-rate shift when LEADING; trailing unchanged) | **KEPT** | better | better | better | 1.5913 → 1.5870 | 46 → 46 |")
A("| + ypt_k 40 (receiver target-share prior 20 → 40 targets) | **KEPT** | better | better | better | 1.5870 → 1.5852 | 46 → 46 |")
A("| V1 total vs F0 | — | 1.6856 → 1.6733 | 1.6771 → 1.6719 | 1.3958 → 1.3934 | 1.5913 → 1.5852 | 46 → 46 |")
for n,why in [("lead_k 0 (no leading shift)","W6 worse"),("lead_k 0.25 on top","W6 +0.0002"),("leadf 0; lead_k 0.5 + leadf 0","fails at least one set"),("ts_snap 0.5 / 1 (weight recent snap share)","fails"),("ypt_k 10 / 60","fails"),("cr_k 40 / 10 (carry-share prior)","fails"),("cs_snap 0.5","fails"),("scr_sd 10","holdout worse"),("trail 0","fails"),("script slope 0.004 (also on top of V1)","holdout worse"),("walk-forward bias correction, pass stats","worse"),("walk-forward bias correction, rush att/yds (k 0.5)","holdout −0.0044, W6 −0.0036, tune unchanged (no early-week player lines) → fails strict rule; not applied")]:
    A(f"| {n} | rejected | | | | {why} | |")
A("\n## 6. Error spread (scaled error per stat, F0 → V1)\n")
A("| Stat | SD before | SD after | IQR before | IQR after | Mean before | Mean after |\n|---|---|---|---|---|---|---|")
for k in V['spread']:
    a,b=F['spread'][k],V['spread'][k];A(f"| {k} | {a['sd']:.3f} | {b['sd']:.3f} | {a['iqr']:.3f} | {b['iqr']:.3f} | {a['mae']:.3f} | {b['mae']:.3f} |")
A("\nThe spread barely moves (SD changes ≤0.03 tolerance). That is expected: the spread is set by per-game randomness (section 1), which no pre-kickoff median can remove. The fixes cut average error and bias, not the tails.\n")
A("## 7. Headline numbers (all weeks 2–6)\n")
A("| Model | Winners | Exact hit % | Scaled error | Side of line (nearest standard rung) | High-confidence over (n) | High-confidence both sides |\n|---|---|---|---|---|---|---|")
r=wk.loc['All']
for m,lab in [('OLD','Old (pre-Week-6 review)'),('NEW2','R2 (after refinement rounds)'),('F0','F0 (+ user decisions #2, #3)'),('V1','**V1 (final, live)**'),('ORACLE','Oracle ceiling')]:
    A(f"| {lab} | {r[m+'_win']} | {r[m+'_hit']}% | {r[m+'_err']} | {r[m+'_side']}% | {r[m+'_hcO']}% ({r[m+'_hcOn']}) | {r[m+'_hc']}% |")
A("\nSide of line uses STANDARD RUNGS (not real posted lines; only the 7 MNF legs had real lines). 75% is reached only on high-confidence calls (~1,100 of ~1,900 lines). Exact-number hits top out near 57% even for the oracle, so 75% exact is not reachable.\n")
A("## 8. Live code changes\n- volume.py: completion-rate prior = 2026 league completion rate (user decision #2); leading-script pass shift ×0.5; receiver target-share prior 40 targets.\n- gen.py: inactives score adjustment unchanged (ON, user decision #3).\n- Not applied: probability recalibration (#1), pending approval.\n- Backups: audit_bak/pre_variance/.\n")
open('VARIANCE_ANALYSIS.md','w').write('\n'.join(L));print(len(L))
