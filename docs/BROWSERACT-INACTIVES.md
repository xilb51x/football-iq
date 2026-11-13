# BrowserAct workflow spec: official NFL inactives and practice reports (fallback only)

Status: **SPEC ONLY** (Round 19, Nov 13 2026). Not built, not run, no BrowserAct credits spent. The CTO wires it in after one free
test run. Owner of the wiring: CTO. Related: `football/postinactives.py` (R19-01), `football/gate.py` stale-Out rule (R19-02),
`code/notte/football-sunday-inactives` (CTO-owned; do not change its cron here).

## When to use it (fallback trigger)
Use BrowserAct only when the primary sources lag:
1. **Inactives**: at kickoff minus 75 minutes, `inactives_fetch.py` / `postinactives.py` still report a window team as not released
   (ESPN core game roster 404, or fewer than 3 `didNotPlay` entries), or ESPN `didNotPlay` is known stale (Oct 22 TNF case).
2. **Practice reports**: the NFL.com report for a practice day is missing from `inactives/practice_log.csv` / `injuries_nflcom` by
   7:00 PM ET that day (Week 9 had no rows), or nflverse `injuries_<season>` has not added the week by Friday 8:00 PM ET.
Never run it when the primary source is complete. One run per window (inactives) or per report day (practice) at most.

## Target pages (public, no login)
| purpose | page | notes |
|---|---|---|
| Official injury / practice report (all teams) | `https://www.nfl.com/injuries/league/<season>/reg<week>` | Wed/Thu/Fri practice participation + Fri game status; already the source of `refresh.py` |
| Team injury report (fallback per team) | team site injury report page, e.g. `https://www.giants.com/team/injury-report/` | only when the league page lacks a team |
| Game-day inactives (per game) | NFL.com game center for the game (`https://www.nfl.com/games/<away>-at-<home>-<season>-reg-<week>`) - "Inactives" section | posted ~90 min before kickoff |
| Game-day inactives (fallback) | team site / team X account "inactives" post for that game | list is also used as `--file inactives/manual_<window>.csv` |
| Cross-check (read only) | ESPN game page `https://www.espn.com/nfl/game/_/gameId/<eid>` | for ESPN ids; never read any odds/pick widgets |

## Extraction steps
1. Open the page; wait for the injury table / inactives section; do not click ads, odds, picks, or betting widgets.
2. Inactives: for each team in the window, read every player listed inactive: name, position, and the team abbreviation.
3. Practice report: for each team, read each player row: name, position, injury, Wed/Thu/Fri practice status, game status (Fri).
4. Resolve ids when shown on the page (NFL.com player link -> `gsis_id` is not exposed; ESPN link -> `espn_id`); otherwise leave null.
   The box joins ids afterwards from `players.csv` (gsis_id, espn_id) by team + normalized name.
5. Normalize team codes to nflverse (`LAR`->`LA`, `WSH`->`WAS`); times in America/New_York.
6. Emit CSV/JSON rows below; the box loads them (`--file` for inactives; `practice_log.csv` append for practice) - BrowserAct never writes to DuckDB, NCB, or git.

## Output schema
### inactives (matches NCB `inactives` and DuckDB `inactives`; NCB sends DuckDB `window` as `inactive_window`)
| field | type | example | rule |
|---|---|---|---|
| season | int | 2026 | |
| week | int | 10 | |
| team | text | NYG | nflverse code |
| name | text | Cam Skattebo | full name as listed |
| pos | text | RB | |
| sources | text | `NFL.com game center inactives (BrowserAct, pulled 2026-11-15 11:32 ET)` | page + pull time ET |
| inactive_window | text | 1pm | tnf, sat, early, 1pm, late, snf, mnf (same rules as inactives_fetch.py) |
| src | text | `browseract-nflcom` | natural-key part; `browseract-team` for team-site lists |
| gsis_id | text/null | 00-0040xxx | optional extra column (box-filled); not on NCB today |
| espn_id | text/null | 4xxxxxx | optional extra column; not on NCB today |
| report_date | date | 2026-11-15 | game day |
Natural key (same as Notte v1.1): season, week, team, name, inactive_window, src.

### practice_reports (matches DuckDB `practice_reports`; NOT an NCB table today - the CTO adds it to `ncb/tables.json` if wanted)
| field | type | example | rule |
|---|---|---|---|
| season | int | 2026 | |
| week | int | 10 | |
| report_day | date | 2026-11-12 | practice day the row describes |
| pulled | timestamp (ET) | 2026-11-12 19:05 | |
| team | text | GB | nflverse code |
| name | text | Josh Jacobs | |
| pos | text | RB | |
| inj | text | knee | |
| practice | text | `Did Not Participate In Practice` / `Limited Participation in Practice` / `Full Participation in Practice` | NFL.com wording |
| game_status | text/null | Out / Doubtful / Questionable / null | Friday (or final) report only |
| src | text | `browseract-nflcom` | |
| gsis_id / espn_id | text/null | | optional, box-filled |
| status_window | text/null | 1pm | optional: the kickoff window the team plays in |

## No-market rule (hard)
James's rule (Oct 27 2026): no betting or line data anywhere. The workflow must not open, read, or store spreads, totals, odds,
moneylines, implied probabilities, sportsbook names, pick/prediction widgets, or Linemate. Pages are injury/inactive lists only.
Every output column name is checked with `football-db/no_market_guard.banned()` before load, and `tools/repo_market_scan.py` before
any commit. Any hit -> drop the run output.

## Cost and safety
- Spec only. No BrowserAct schedule, no paid runs. The CTO does one free test run on a past week (e.g. Week 10 TNF WAS@NYG) and compares
  with `inactives/postgame_dnp.csv` and `inactives/practice_log.csv` before wiring.
- No login, no form submission, no account actions. Credentials never in git or output.
- Output only feeds the box loaders; freezes still go through `postinactives.py` -> `predict.py` (pre-kickoff only, never `--force-late`).
