# Football IQ dashboard

Pick Over / Under on our player projections, build a slip, and send it to the **trade bot**. The trade bot is Parlay
Bot's order side, owned by the CTO (RULES.md #7). This folder produces football numbers for the slate and, separately, fetches listed Kalshi strikes for the slip picker only (`GET /api/kalshi-strikes`, Netlify function + `betting-picker` blob cache). That path is betting/execution data: no prices, and it must never enter projections, model files, grading or backtests (RULES.md #1). Market matching and order placement still happen on the trade bot.

```
football.duckdb (box)                       Netlify (project football-iq-dash, Private)                 trade bot (box)
 predictions view  ─► export_slate.py ─► Blobs "football"/slate.json ─► GET /data/slate.json ─► page
 prediction_grades ─┘  (box job uploads)                                  page ─► POST /api/slips
                                             Blobs "trade-slips"/<slip_id>  ◄────────────────┘
                                               status received ──────────────────────────────► bot reads, matches,
                                               status + public result ◄──────────────────────── prices, places
                                                                         page ◄─ GET /api/slips/<id>
```

## Hosting (Netlify)
- `netlify.toml` (repo root): base `dashboard`, page `dashboard/web`, functions `dashboard/netlify/functions`. Build command stamps `web/version.json` (short commit SHA) for the header label; there is no frontend bundle step.
- **Access:** set the project to **Private** (Project configuration > General > Visitor access > Project visibility).
  Netlify then asks for your Netlify login before anything loads. Netlify's Private protection does not pass a user to
  functions (`context.user` is Netlify Identity only), so it is not proof of who is posting (`netlify/lib/auth.mjs`):
  - `GET /data/slate.json` is not gated (football numbers only).
  - `GET /api/slips/:id` (public status of one slip) needs site env var `SITE_PROTECTION=private` or an Identity user.
  - `GET /api/slips?limit=50` (My bets list, public view of recent dashboard slips, newest first) needs the
    `X-Slip-Passcode` header. `SITE_PROTECTION=private` or an Identity login does not open the list (the site is public).
  - `POST /api/slips` needs the `X-Slip-Passcode` header to match the site env secret `SLIP_PASSCODE` (12+ characters,
    functions scope, never committed). The page asks for it once and keeps it in that device's local storage; a wrong
    passcode clears it so the next Send asks again. Alternative: a Netlify Identity user listed in `ALLOWED_USER_IDS`.
    `SITE_PROTECTION=private` alone never opens POST. Anything else is 401.
- **Storage:** Netlify Blobs, site-wide stores:
  - `football` / key `slate.json`: written by the box job, read by `GET /data/slate.json`.
  - `slip-draft` / key `book`: the Queued slips (one document, a list of draft slips; the old v1 key `current` is migrated and left alone; `docs/QUEUED-SLIP.md`). Previews use `slip-draft-preview`, `trade-slips-preview`, `slip-dedupe-preview`.
  - `trade-slips` / key `<slip_id>`: row `{slip_id, created_at, paper, mode, stake_usd, status, slip_json, result_json,
    submitted_by}` (same row shape as the old Worker). The intake writes it with `status: "received"`.
- **The box reaches Blobs directly**, not through the website (a Private project blocks non-logged-in requests): Node
  `@netlify/blobs` `getStore({ name, siteID, token })` with the site id and a Netlify personal access token kept on the
  box. The bot reads `received` rows, sets `matching` / final status, and writes only page-safe fields into
  `result_json` (`message`, `legs[].line_id/status/reason`, paper cost / payout / P&L). Prices and tickers stay in
  Parlay Bot's betting.duckdb.

## Files
| file | what |
|---|---|
| `web/index.html`, `web/style.css`, `web/app.js` | the page (static). Phone layout puts the slip in a bottom drawer. "Why these numbers" under each player opens one tab per stat line plus a game-level tab. |
| `web/config.json` | `intake_url` (`/api/slips`; empty = slips download as JSON files), `default_paper` (no stake cap and no max-legs cap on the page; dashboard live slips are limited only by available cash; combos still need at least 2 legs, Kalshi's minimum) |
| `netlify/functions/slate.mts`, `slips.mts`, `kalshi_strikes.mts` | slate + slip intake + listed-strike picker feed (betting layer only); `netlify/lib/slips.mjs`, `kalshi_strikes.mjs`, `auth.mjs` |
| `tests/why_coverage_test.mjs` | every line and game-bet group has a write-up (page fallback `whyFor`); see `../docs/PLAIN-WRITEUPS.md` |
| `export_slate.py` | builds `data/slate.json` from DuckDB. Run after every freeze / re-freeze, then upload to Blobs. |
| `full_dist.py` + `football-deploy-box/publish_full_dist_blob.py` | weekly full-distribution export (frozen-run VOLUME_ALL.md + US.pkl, no recompute) uploaded to Blobs `football/full_dist.json` by the weekly GitHub Actions publish. `netlify/lib/full_dist.mjs` reads it at runtime (strict: non-empty list, `|dist|` ids, `{season}_{week:02d}_` games, same week as the slate; otherwise fail closed). No site deploy per week. |
| `netlify/functions/slip_draft.mts`, `netlify/lib/draft.mjs`, `netlify/lib/env_guard.mjs`, `scripts/load_queued_slip.mjs` | Queued slips: the list of slips saved server-side (`/api/slip-draft`), bot loader, preview isolation; the page client is `web/slips.js`. See `../docs/QUEUED-SLIP.md` |
| `slip.schema.json` | the slip contract the trade bot must accept |
| `tests/make_sample.py` | exporter test on a fixture DB with made-up players; writes `web/sample/slate.sample.json` |
| `tests/netlify_functions_test.mts` | functions against a local Blobs server: gate, slate, every intake rule, full-dist blob fail-closed cases |
| `netlify/functions/market_flags.mts`, `netlify/lib/market_flags.mjs`, `tests/market_flags_test.mts` | display-only Linemate market-activity labels (`GET /api/market-flags`); see `docs/MARKET-FLAGS.md`. Never read by projections or picks |
| `tests/kalshi_strikes_test.mjs` | strike indexing (no network) and publicSlip snap fields |
| `tests/publish_full_dist_blob_test.py` | export validator, repeatable blob upload (mock Blobs), workflow guards (no deploy/CLI, no inputs in run:, token live-only) |
| `tests/fixtures/full_dist_week11.json` | week-11 export used by the function tests (not deployed) |
| `web/sample/slate.sample.json` | layout preview only (page shows a SAMPLE banner and refuses to send) |

## Run
```
/usr/bin/python3 dashboard/export_slate.py                 # latest frozen week -> dashboard/data/slate.json
python3 -m http.server -d dashboard/web 8080                # local look (sample data; Send is disabled)
node dashboard/scripts/stamp-version.mjs                    # optional: write web/version.json (git SHA); otherwise the header shows "build dev"
python3 dashboard/tests/make_sample.py                      # exporter test, exit 0 = pass
cd dashboard && npm install && npx --yes tsx tests/netlify_functions_test.mts   # function tests, exit 0 = pass
cd dashboard && npx --yes tsx tests/slip_draft_test.mts                  # queued slip + preview isolation, exit 0 = pass
cd dashboard && npx --yes tsx tests/market_flags_test.mts                 # market-activity endpoint + isolation, exit 0 = pass
node dashboard/tests/kalshi_strikes_test.mjs                              # strike picker helpers, exit 0 = pass
node dashboard/tests/build_label_test.mjs                                 # header version-label formatter, exit 0 = pass
```
`data/slate.json` is runtime output and is git-ignored. The exporter refuses to write if any key trips
`no_market_guard.banned()`. Player lines only. Default week = the week of the next game that hasn't kicked off.
- **Frozen games:** latest freeze per game (a post-inactives re-freeze replaces the first one).
- **Not frozen yet:** games freeze only 60-90 min before kickoff, so every other upcoming game comes from the newest
  `football/week{N}/PUBLISHED.json` made before kickoff, parsed with `pred_lib.parse_game` (same as `predict.py`).
  Their `model_version` is `published-<sha12>`, the game has `"frozen": false`, and the page shows a
  "not frozen yet" badge: the numbers can change at the freeze (inactives). `--published GLOB` points at another file;
  `--no-published` gives frozen games only.
- When a game freezes its line_ids change. A leg already in the slip moves to the new line for the same game + player +
  stat (threshold and side kept); the model chance updates to the frozen numbers.

## How the page works
- **Why these numbers:** a button under each player's name (and on the game header) opens a write-up of how that line's floor, prediction and ceiling were built: the baseline, each adjustment with its delta, how the floor and ceiling were derived, the historical hit rate, and metrics that were checked but not applied. The text is generated by templates in `football/explain.py` during the GitHub Actions / Notte publish (no LLM). One write-up per player-stat, not per over/under strike. Football metrics only.
- Each player line shows floor / projection / ceiling as model reference. Tap buttons are the live listed Kalshi strikes
  for that player and stat (Over/Under N). A player/stat with no Kalshi market is greyed out. If the strike feed is down,
  the page falls back to model floor/proj/ceil steps until it recovers.
- **Over N** = N or more. **Under N** = fewer than N. Anytime TD is Yes / No.
- Games lock at kickoff (can't add legs; a slip with a locked leg won't send).
- Games not frozen yet are pickable, with a "not frozen yet" badge. The trade bot can tell from
  `model.model_version` starting with `published-`.
- The slip shows each leg's model chance and, in Combo mode, the product. Legs from the same game get a warning:
  they are correlated (rulebook R-26), so the product is only an estimate.
- **Paper trade** is on by default. Turning it off asks for confirmation. The trade bot needs its own live switch on too.
- Send POSTs the slip (JSON, `slip.schema.json`) to `intake_url` with the page's same-origin cookie. If the intake
  is missing or down, the slip downloads as a file and nothing is placed. A 4xx from the intake shows its `error`.
- Sent slips are listed under "Sent slips"; tapping a status calls `GET intake_url/<slip_id>`.
- The **My bets** tab calls `GET /api/slips?limit=50` with the passcode stored on first Send (or entered on that tab).
  It auto-refreshes about every 45 seconds and shows only the public status view (no prices or tickers). Cost and P&L
  appear only after the trade bot has written them onto that public view.

## Probability curve (shared with the trade bot)
For each stat, `export_slate.py` measures on our graded history (weeks before the exported one only):
`p_floor` = share with actual >= floor, `p_pred` = share with actual >= prediction, `p_ceil` = share above ceiling.
Fewer than 30 graded lines -> defaults 0.80 / 0.50 / 0.15.

P(actual >= x) is linear through the points (0, 1), (floor, p_floor), (prediction, p_pred), (ceiling + 1, p_ceil), kept
non-increasing, then `p_ceil * exp(-(x - (ceiling + 1)) / max(1, ceiling + 1 - prediction))` past it (p_ceil is the share *above* the ceiling, i.e. >= ceiling + 1 for whole numbers; backtest R20-01b); clamped to
0.01-0.99. Under = 1 - Over. Anytime TD = `td_prob`. Every leg carries these inputs in `model`, so the trade bot can
recompute the chance at a nearby whole number with the same curve (`pAtLeast()` in app.js).

## Chance model v2 (Dec 21 2026; replaces the curve above wherever a line has `chance_at`)
`dashboard/chance_v2.py` (v2.0), called by `export_slate.py` and `full_dist.py` (both fail-soft; off with `FIQ_CHANCE_V2=0`):
- center = 0.5 x prediction + 0.5 x the player's recent games in that stat (nflverse weekly stats, this season + last;
  newest game counts most, half weight lost every 6 games, last 24 games, last season's games at half weight).
- spread = graded past misses of the same stat, `(actual - center) / sqrt(center)`, weighted toward lines with a
  similar center (kernel 0.25 on log(center + 1)); each whole-number result spread over +-0.5. A stat needs 30 graded lines.
- Each line gets `chance_at` = `[[x, P(stat >= x)], ...]` (every 1 for counts, every 5 yds) and `chance_center`.
  `pAtLeast()` in app.js and the slip intake (`chanceAt()` in netlify/lib/slips.mjs) read it with straight lines between
  steps (anytime TD for 1-3 TDs; `td_prob` past that or with no ladder). The leg's `model` block is unchanged, so the trade bot's own recompute at a snapped
  strike still uses the old curve (bot change pending).
- Anytime TD (v2.1): expected TDs = 0.5 x the model's (from `td_prob`) + 0.5 x (0.2 x recent TDs + 0.8 x recent
  carries and targets x the position's TDs per carry / per target); `chance_at` holds 1, 2 and 3+ TDs (Poisson).
  TD legs weeks 13-15: Brier 0.1537 -> 0.1483; 39,796 games 2019-2026 calibrated every season (`backtest/TD_CHANCE_V21_20261221.md`).
- Walk-forward on every graded week (10-15): Brier 0.1419 -> 0.1351, log loss 0.4433 -> 0.4214, better in 5 of 6 weeks and on all 10
  stats (`backtest/CHANCE_V2_WALKFORWARD_20261221.md`).


**Spread from every week (chance v2.2, Dec 22 2026).** The spread table comes from R23's walk-forward predictions on every
regular-season week of the last 5 seasons (`football/r23_model.py --history` -> football-metrics `r23_residuals.json`), used
only when its history ends before the week being priced; a stat without 30 rows there keeps our graded lines. Test:
`backtest/CHANCE_V22_EVERY_WEEK_20261222.md`.
**Legs carry their chance to the trade bot (slips.mjs 1.1, Dec 22 2026).** The intake copies the slate line's `chance_at` points
from threshold - 6 to threshold + 6 (plus one point each side; anytime TD 1-3) into `leg.model.chance_at`, so the bot can price
a snapped strike (snap cap 5) with the same chance the page showed. Bot side: `docs/grok/BOT_CHANCE_AT_PATCH_20261222.md`.
To grade every leg of a week's slips (a combo settles on its first lost leg, so the bot records few leg results), run
`backtest/slip_leg_review.py` on an export of trade_slips legs (never commit the export).
## Intake contract (trade bot side)
- `POST /api/slips` body = slip JSON. Checked against `slip.schema.json` and the current slate; each leg's `model` and
  `model_p` are replaced with the slate's numbers. Same `slip_id` twice = the stored row (`duplicate: true`).
  Replies `200 {"slip_id", "status": "received", "message"}` or `4xx {"error": "<reason>"}` (400 shape, 401 no or wrong
  passcode (`code` passcode / passcode_unset), 413 too big, 422 not on the slate / game over (scoreboard final, else kickoff + 4.5 h; games in progress are OK since t173) / no readable kickoff / wrong week, 503 no slate).
- `GET /api/slips/<slip_id>` -> `{"slip_id", "status", "mode", "stake_usd", "created_at", "legs": [{"line_id", "player", "stat", "side", "threshold", "status", "reason"}], "message", ...}`. Cost/P&L fields only if the bot already wrote them.
- `GET /api/slips?limit=50` (passcode required) -> `{"slips":[<same public view>...]}` newest first (default 50, max 100).
- `GET /api/slip-grades` (passcode required, Dec 27 2026) -> this week's slip report: by bucket (High / Medium / Low / Game winners / Stack / Other) slips won, open, legs hit vs the model's expected legs, cost and P&L (the bot's settle `pnl_usd`), slips sent twice, leg kinds that keep missing, and every lost leg with what happened next to our published range and the grader's cause tags. `?week=16` = that week; `?refresh=1` = grade again now. Built by `netlify/lib/slip_grades.mjs` (plain code, no AI) every 20 minutes by the scheduled function `slip_grades_job` (`*/20 * * * *`) from the `trade-slips` Blobs rows and the public `football-results` CSVs (`grades_lines.csv`, `grades_games.csv`). Stored in the private Blobs store `slip-grades` (`latest.json`, `week-NN.json`); never in the repo or the `football` store. Bucket: a Quick slip's note `quick:<tier>` (slips.js 1.6), else the band all its legs fall in (High 78%+, Medium 55-78%, Low 30-55%), else Other. Leg result: the bot's leg `won` (bot 2.7.2+), else our actual vs the threshold. Shown at the top of the "Slip results & why we missed" panel (app.js 1.5).
- `GET /api/slips?ids=<id>,<id>,...` (passcode required, up to 100 ids) -> the same view for those slips only, whatever their age.
  The Sent section uses it (Dec 18 2026). A combo leg with no per-leg result shows the slip's final status; `filled` and
  `executed` are shown as placed.
  Statuses: `received`, `matching`, `paper_filled`, `paper_partial`, `placed`, `partially_placed`, `rejected`,
  `needs_review`, `settled`.
- Fill details and prices stay in the trade bot's own database, never in the Blobs row or the football tables.
