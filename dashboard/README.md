# Football IQ dashboard

Pick Over / Under on our player projections, build a slip, and send it to the **trade bot**. The trade bot is Parlay
Bot's order side, owned by the CTO (RULES.md #7). This folder only produces football numbers. Prices, market matching,
sizing limits and order placement all happen on the trade bot's side, so nothing here reads market data (RULES.md #1).

```
football.duckdb (box)                     this folder                                trade bot (CTO / Parlay Bot)
 predictions view  ──► export_slate.py ──► data/slate.json ──► index.html ── POST slip ──► intake (/api/slips)
 prediction_grades ─┘  (calibration)                           (Over/Under picks)          match markets, price check,
                                                                                            caps, paper/live, place
                                                               ◄── GET /api/slips/<id> ──── status
```

## Files
| file | what |
|---|---|
| `index.html`, `style.css`, `app.js` | the page (static, no build step). Phone layout puts the slip in a bottom drawer. |
| `config.json` | `intake_url` (empty = slips download as JSON files), `default_paper`, `max_legs`, `max_stake_usd` |
| `export_slate.py` | builds `data/slate.json` from DuckDB. Run after every freeze / re-freeze. |
| `slip.schema.json` | the slip contract the trade bot must accept |
| `tests/make_sample.py` | builds a fixture DB with made-up players, runs the exporter, checks it, writes `sample/slate.sample.json` |
| `sample/slate.sample.json` | layout preview only (page shows a SAMPLE banner and refuses to send) |

## Run
```
/usr/bin/python3 dashboard/export_slate.py                 # latest frozen week -> dashboard/data/slate.json
python3 -m http.server -d dashboard 8080                    # local look (no intake: Send saves a file)
python3 dashboard/tests/make_sample.py                      # exporter test, exit 0 = pass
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
- Each player line shows floor / projection / ceiling and a whole number you can step (default = projection rounded;
  yards step by 5, counts by 1, or type any number).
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

## Probability curve (shared with the trade bot)
For each stat, `export_slate.py` measures on our graded history (weeks before the exported one only):
`p_floor` = share with actual >= floor, `p_pred` = share with actual >= prediction, `p_ceil` = share above ceiling.
Fewer than 30 graded lines -> defaults 0.80 / 0.50 / 0.15.

P(actual >= x) is linear through the points (0, 1), (floor, p_floor), (prediction, p_pred), (ceiling, p_ceil), kept
non-increasing, then `p_ceil * exp(-(x - ceiling) / max(1, ceiling - prediction))` past the ceiling; clamped to
0.01-0.99. Under = 1 - Over. Anytime TD = `td_prob`. Every leg carries these inputs in `model`, so the trade bot can
recompute the chance at a nearby whole number with the same curve (`pAtLeast()` in app.js).

## Intake contract (trade bot side)
- `POST /api/slips` body = slip JSON. Validate against `slip.schema.json`; same `slip_id` twice = same slip.
  Reply `200 {"slip_id", "status": "received", "message"}` or `4xx {"error": "<reason>"}`.
- `GET /api/slips/<slip_id>` -> `{"slip_id", "status", "legs": [{"line_id", "status", "reason"}], ...}`.
  Suggested statuses: `received`, `matching`, `placed`, `partially_placed`, `rejected`, `paper_filled`, `settled`.
- Fill details and prices stay in the trade bot's own database, not the football tables.
