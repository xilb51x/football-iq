# Plain-football "Why these numbers" write-ups (Dec 4 2026)

James (Dec 4 2026): the old write-ups were full of rule codes, variable names and data-source notes. They now say what is
happening in football terms. **Wording and presentation only: no projection, floor, ceiling or model rule changed.**

| piece | file |
|---|---|
| Plain wording: team names, weather line, team-adjustment sentences, "how it should play out", factor vocabulary, leak guard | `football/plain_words.py` |
| `render_game()` / `render_player()` (plain, user-facing) and `render_game_tech()` / `render_player_tech()` (old engineering text) | `football/explain.py` |
| Dashboard rendering (headings, bullets, small print, collapsed "Technical details") | `dashboard/web/app.js` (`renderWhyText`), `style.css` |
| Tests | `tests/test_plain_writeups.py` (DAL at SEA fixture, leak scan), `tests/test_explain.py` (technical text still intact) |
| Sample | `docs/samples/why-plain-dal-at-sea-w13.md` |

## What the reader sees
- **What's not final yet:** a section near the top of each game write-up (and a short note on player cards) stating whether the weather forecast is preliminary or the game-time hourly pull, whether official inactives are out, whether the final injury report is in, whether starting QBs have been confirmed from the ESPN game-roster starter flag, and when late news was last checked. When inactives and game-time weather are in, it says "All final." Status is driven by timestamps already in the slate and game markdown; unknown is said plainly.
- **Game overview:** projected score (the model's team points) in one line. When the published board margin or rounded total differs from that score difference (the published margin blends a little of our long-run team ratings into the margin only), both numbers are shown and the difference is explained in plain words. Then a "how it should play out" sentence built from the model's own
  numbers (points per drive gap, QB form, rest, field position, home field), how each team's points were built, what moved each
  team's total with a football reason and its point effect, one weather line (source and pull time in small print), the
  referee crew, then the football factors grouped by theme (matchup, line, QB, coaching, pace, referees, situational spots,
  weather and stadium, roles, special teams) showing which moved numbers in this game and by how much, which are counted
  elsewhere so they are not added twice, and which are waiting on data. One short "What we can't see yet" paragraph.
- **Player card:** floor / prediction / ceiling in plain words ("in a bad game ... we expect ... in a big game ..."), how the
  number was built, game-situation adjustments, then the factors that moved it (biggest first, with the yard / catch / attempt
  effect), the ones checked with no effect, those counted elsewhere, and those waiting on data.
- **Technical details:** the old text (rule codes, fitted weights, source notes) is kept on the Game overview tab behind a
  collapsed control. Player cards do not carry it (the slate stays under the function size limit); use
  `python3 football/explain.py ... --tech` or `E.render_player_tech(rec)` to see it.

## Rules that stay in force
- Football-only text: no betting-market wording or data (see knowledge/RULES.md).
- Floors and ceilings are the model's own 10th and 90th percentiles; the plain text says "about 1 game in 10". No hit-rate
  language anywhere in user-facing text (the info-only graded history stays in the technical record).
- A new metric added to `metric_layer.METRICS` needs plain wording in `plain_words.FACTORS` (a test fails otherwise).
- `plain_words.find_leaks()` flags rule codes (F14.64, R21 ...), variable names (opp_pass ...), raw dicts, URLs and
  source-engineering notes; the tests run it over every generated card.

## One write-up per stat line, with the real arithmetic (Dec 5 2026, James)
James: the player-level card did not explain a single block (example: Dylan Sampson, Anytime TD, "Yes 13%, No 87% Strong No: how did we get 87%?"),
and "explain your math ... this could uncover lies and flawed analysis".

- **Every line shown gets its own "Why these numbers" button** (published lines, full-distribution lines, anytime TD, and one per game-bet group:
  game winner / margin / total). One write-up per stat line, not per Over/Under button; the outcomes (Yes/No, floor/prediction/ceiling) are explained inside it.
  The player name row keeps an "All stats for this player" button (one tab per line).
- **Anytime TD** (`football/line_why.py render_td`): Yes chance, No = 100% - Yes, what "Strong No" means (No side >= 65%; only No/Under is ever tagged, there is no "Strong Yes"),
  then the steps: team points -> minus 3 x field goals -> / 6.95 = team TDs -> pass/rush split -> his rushing piece and receiving piece (50% yards share + 50% red-zone / goal-line share)
  -> expected TDs -> 1 - e^(-expected TDs). The steps come from `US['etd_why']`, recorded by `football/user_stats.py` (recording only, the number is unchanged).
  A build that predates the recording shows only what can be checked (the exact Poisson inverse, and the team's points) and says the rest was not recorded. Nothing is estimated.
- **Yardage / count lines**: floor, prediction, ceiling meaning, then the arithmetic chain from `football/reconcile.py`: start value -> each stated adjustment with its number and running total
  -> uncalibrated median -> season calibration -> median -> rounded starting number -> football-factor multiplier (unrounded result) -> rounded prediction -> the 10th/90th range recomputed from the stated band.
- **Reconciliation** (`reconcile.py`): the chain is recomputed and compared with the published number. A line that does not multiply out is flagged on the dashboard
  **"math doesn't add up yet"** (break); a line with a step that has no number (for example "script TRAIL", "median pulled to floor band", the individual modifiers inside the two-notch cap)
  is flagged **"some steps missing"** and shows the size implied by the gap, labelled as inferred. Nothing is hidden or reworded to hide it.
- **Metrics**: used metrics are listed with their number; registered metrics that reached no line are flagged (not hidden).
- **Where it is built**: published lines in `explain.build_records` (stored in WHY.json -> slate); full-distribution lines in `dashboard/full_dist.py` (carried inside `full_dist.json`);
  anything still without a write-up gets a plain fallback from its own numbers in `attach_to_slate` (Python) and in `app.js` `whyFor()` (so an older publish still shows one), flagged as missing its step-by-step record.
- **Audit**: `python3 tools/audit_writeups.py --week-dir <week folder> --full-dist full_dist.json --slate slate.json --out-md ... --out-json ...` ranks flawed or unexplained analysis
  (report: `docs/audit/WRITEUP-AUDIT-w13.md`).
- **Tests**: `tests/test_reconcile.py`, `tests/test_line_why.py` (fails if any displayed line has no write-up; prints the coverage count), `dashboard/tests/why_coverage_test.mjs`.
