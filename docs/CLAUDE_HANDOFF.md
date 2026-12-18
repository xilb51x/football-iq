# Claude → Grok CTO handoff log (Football IQ)

Newest first. Times are ET. Claude appends one block per finished task (see `CLAUDE.md`).
Grok CTO: after reading a block, update `docs/KNOWLEDGE_TRANSFER.md` if needed, mirror docs to NCB
(`opsshareddb.reports`), and run the SOP checks.

## Dec 18 2026, 12:40 PM ET — P1: gate removal log, injured-reserve holds, dashboard holds, write-up text, ET times, freeze snapshot
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: claude/p1-week15-gate-writeups PR (stacked on PR #164) | STATUS: open (draft, needs James's OK) | DEPLOY_ID: none | TESTS: py 539 pass / 18 fail (same network-only failures as main), 11 new pass; fresh Week 15 build 0 of 716 write-up math failures | SECRETS_SCAN: clean (gitleaks 0) | CTO_TODO: update docs/KNOWLEDGE_TRANSFER.md, mirror to NCB, run SOP checks | NOTES: gate removals 178 -> 173 of 664 (Addison, Pacheco, Harvey pass); dashboard holds 66 players (57 had an anytime-TD price); freeze snapshot table predictions_frozen_snapshot is DuckDB only

## Dec 18 2026, 1:30 PM ET — P0 before Week 15: write-up math, NCB note length, QB notes check
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: https://github.com/xilb51x/football-iq/pull/164 | STATUS: open (draft, needs James's OK) | DEPLOY_ID: none | TESTS: py 528 pass / 18 fail (same network-only as main), 29 new/changed pass; fresh Week 15 write-up math 0 of 705 failing (was 519 of 752) | SECRETS_SCAN: clean | CTO_TODO: update docs/KNOWLEDGE_TRANSFER.md, mirror to NCB, run SOP checks | NOTES: - write-up chains end at the published number (LINE_MATH.json) - NCB sync v2.0 cuts VARCHAR text and logs it - stale_qb_check v2.0 checks STALE/DRIFT vs ESPN, fails real conflicts; qb_notes_auto v2.0 covers an Out projected QB (JAX)

## Dec 16 2026, 4:30 AM ET — backups + system map
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: claude/backup-and-system-map PR | STATUS: merged | DEPLOY_ID: none | TESTS: backup scrub check; gitleaks clean | SECRETS_SCAN: clean | CTO_TODO: update KT docs, mirror docs/SYSTEM_MAP.md to NCB reports, run SOP checks | NOTES: - New docs/SYSTEM_MAP.md (start here). - New weekly ncb-backup.yml -> ncb-backup branch (11 football tables, secret columns dropped). - Other NCB DBs (bettingdb, parlaydb, ...) are not backed up: no keys in this repo; CTO decides.

## Dec 16 2026, 4:05 AM ET — R23 learned model live + Quick slips no leg limit
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: https://github.com/xilb51x/football-iq/pull/157 (a35a9fab) | STATUS: deployed | DEPLOY_ID: 6b220bf624d10b9a8b4c5b71 | TESTS: py 433 pass / 18 fail (network, same as main) + 5 new; dashboard all pass | SECRETS_SCAN: clean | CTO_TODO: update KT docs, mirror to NCB, run SOP checks | NOTES: - R23 replaces predictions for rush att, rush yds, receptions, rec yds, rush+rec yds (flag r23.enabled). - New workflow football-r23-refit.yml pushes r23_state.json to football-metrics. - Verify the publish log shows "R23 learned model: ON" on the week 15 TNF build.

## Dec 16 2026, 3:20 AM ET — Quick slips (deployed) + R23 learned-model backtest
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: https://github.com/xilb51x/football-iq/pull/155 (1ee67fdd) + R23 docs PR | STATUS: deployed | DEPLOY_ID: 6b21fe05a60c032810b64ab4 (rollback 6b21a03d25e63d2785be61cb) | TESTS: dashboard all pass + 17 new | SECRETS_SCAN: clean | CTO_TODO: update KT docs, mirror to NCB, run SOP checks | NOTES: - Quick slips: one-tap High/Medium/Low/stack slips, Kalshi-listed strikes only. - R23 (run 49705926508): learned model beats plain averages 1.6-4.6% MAE on all stats, every season on 5 rush/receiving stats; not live yet (step 2 wire-in pending).

## Dec 16 2026, 2:05 AM ET — receiving-yards ranges: small-sample correction (R22)
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: https://github.com/xilb51x/football-iq/pull/154 | STATUS: merged | DEPLOY_ID: none (no dashboard change; next football-publish run uses it) | TESTS: py 428 pass / 18 fail (same network-only failures as main), 2 new | SECRETS_SCAN: clean | CTO_TODO: update KT docs, mirror to NCB, run SOP checks | NOTES: - rec yds ranges use t(0.90,n-1) x sqrt(1+1/n) instead of 1.2816 (n = player's games this season, n>=3); textbook, not fit to hit rates. - R22 walk-forward backtest (Actions run 49696039888): rec yds loss -1.7%, floor reached 91.1%->95.2%, over ceiling 14.5%->11.5%; every other stat failed the every-season rule and stays off. - Model change: Grok please note it in KT 'Model range' section (already added by Claude) and confirm on next publish.

## Dec 15 2026, 3:08 PM ET — post-game results check on the dashboard
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: https://github.com/xilb51x/football-iq/pull/152 (a70c1ae9) | STATUS: deployed | DEPLOY_ID: 6b21a03d25e63d2785be61cb (rollback 6b20a5bcc8a15f7f9175cc20) | TESTS: py 20 pass (4 new), dashboard JS all pass | SECRETS_SCAN: clean | CTO_TODO: update KT docs, mirror to NCB, run SOP checks | NOTES: - Grading already ran after every game; the page now shows it. - Weekly summary keeps every graded game, so grade_catchup stops re-grading. - Grade workflow pushes Blobs football/grades.json with secret NETLIFY_TOKEN (name only).

## Dec 14 2026, 8:15 PM ET — stale slip line_ids after a republish (P0)
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: https://github.com/xilb51x/football-iq/pull/149 (23978cbd) | STATUS: deployed | DEPLOY_ID: 6b20a5bcc8a15f7f9175cc20 (rollback 6b1b3bd57ab62cd7b2f87145) | TESTS: dashboard tests all pass + 7 new | SECRETS_SCAN: clean | CTO_TODO: update KT docs, mirror to NCB, run SOP checks | NOTES: - Slip intake re-points legs whose versioned line_id was replaced by a republish (same game/team/player/stat, unique match only). - No model change.

## Dec 14 2026, 4:05 PM ET — handoff log added
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: this PR (docs only) | STATUS: merged | DEPLOY_ID: none | TESTS: n/a (docs only) | SECRETS_SCAN: clean | CTO_TODO: update KT docs, mirror to NCB, run SOP checks | NOTES: - Adds this file. - Claude mirrored this file to NCB `opsshareddb.reports` (`report_id` `file:football-iq/docs/CLAUDE_HANDOFF.md`).

## Dec 13 2026, 1:10 PM ET — window publishes no longer hang (PR #141)
CLAUDE-SYNC | REPO: xilb51x/football-iq | PR/COMMIT: https://github.com/xilb51x/football-iq/pull/141 (8041ddeb) | STATUS: merged | DEPLOY_ID: none (dashboard updates through football-publish runs; 4 PM window run 49153576096 published 2:44 PM ET Dec 13, SNF 8:17 PM ET) | TESTS: 422 pass / 18 fail (same 18 fail on main: network) + 5 new pass | SECRETS_SCAN: clean | CTO_TODO: update KT docs, mirror to NCB, run SOP checks | NOTES: - `football/explain.py` no-market guard now loads once; build step went from 12+ min to under 2 min. No model change. - Merged before the "merge only when James approves" rule existed. - Open: unmerged branch `claude/diag-thresholds-hang-1797184286` to delete; slip a3158f7b needs a manual Kalshi check.
