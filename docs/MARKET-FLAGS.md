# Market activity labels (display only)

A panel on the Football IQ dashboard that shows five plain-English warning labels taken from Linemate's Prediction Market Hub
(Kalshi, Polymarket and Novig prices for NFL games and players). **The labels do not change projections, floors, ceilings, picks, grading or
backtests.** Football projections stay football-only (James Oct 27 2026; Board/CEO Oct 29 2026): this data is a separate betting-side view.

## Data flow
```
Linemate public lists (no login) --> Notte function football-market-flags (never the Grok box)
        --> Netlify Blob  market-flags / market_flags.json   (its own store; NOT the slate store)
        --> GET /api/market-flags  (dashboard/netlify/functions/market_flags.mts, lib/market_flags.mjs)
        --> "Market activity" panel in dashboard/web/app.js
```
* The function reads the slate blob (`football/slate.json`) **only** for game ids, team names and kickoff times, and writes **only** the
  `market-flags` blob. It never touches DuckDB, NoCodeBackend, predictions, grades or inactives.
* Linemate lists pulled each run (first 100 each): Most Volume, Largest Trades, Biggest Movers, Markets Split, Most Activity.
* Thresholds, minimum-volume floors and the plain-English text live in `code/notte/_shared/market_flags_config.json`
  (`build.py` inlines it into `code/notte/football-market-flags/main.py`; `build.py --check` fails if they drift).

## The five labels
Each flag shows the number behind it. A "strong" flag clears the higher `strong_at` value. Classes: `game_line` (moneyline, spread, totals,
team totals, half and quarter lines) and `prop` (player markets).

| Label | Linemate list | Field | Fires when | Minimum-volume floor |
|---|---|---|---|---|
| High volume | Most Volume | `aggregateTradeMetrics.volume` | game line ≥ $250K; prop ≥ $50K (strong $1M / $250K) | the threshold is itself a volume |
| Large trade | Largest Trades | `aggregateTradeMetrics.largestTrade` | one trade ≥ $100K (game line) or ≥ $50K (prop) (strong $500K / $150K) | market volume ≥ $50K / $25K |
| Big mover | Biggest Movers | `exchangeTradeMetrics.<ex>.priceMovement` | an exchange's price moved ≥ 10 points (strong 25) | that exchange ≥ $25K / $5K traded and ≥ 10 trades |
| Exchanges disagree | Markets Split | `exchangeTradeMetrics.<ex>.probability` | top and bottom exchange differ ≥ 5 points (strong 10), at least 2 exchanges | each counted exchange ≥ $10K / $2K |
| Heavy activity | Most Activity | `aggregateTradeMetrics.tradeCount` | ≥ 2,500 trades (game line) or ≥ 150 (prop) (strong 10,000 / 500) | market volume ≥ $50K / $10K |

Markets priced at or below 2% or at or above 98% are ignored (already decided). At most 3 flags per label per game are shown, with the true count kept.

## Refresh, freeze, stale
* Cadence (the function decides whether it is due; the cron only sets how finely it can react): every 30 min midweek, 15 min on game days,
  5 min inside the last 90 min before the next kickoff.
* At kickoff a game's flags freeze at their last pre-kickoff value. A game never captured before kickoff is frozen empty and says so.
* A failed Linemate pull keeps the previous flags and does not advance `fetched_at`; the endpoint marks data stale after
  max(15 min, 2.5 x cadence) and the page shows a stale banner. Frozen games are never stale.
* Notte schedule (UTC 6-field crons, created disabled until approved): `0/30 * ? * * *`, `0/5 12-23 ? * THU,SAT,SUN,MON *`, `0/5 0-4 ? * FRI,SUN,MON,TUE *`.

## Isolation (enforced)
* `tests/test_market_flags_isolation.py`: no file outside the display layer may mention the labels, the function's blob writes are limited to
  `site:market-flags`, and it reads only game id, teams and kickoff from the slate.
* `dashboard/tests/market_flags_test.mts`: endpoint behaviour on a local Blobs server and a check that the page's model and pick functions
  (`pAtLeast`, `legP`, `enforceRules`, `toggleLeg`, `submit`, ...) never read the labels.
* `tests/test_market_flags.py`: thresholds, floors, cadence, freeze and failure handling against real Linemate data (fixture pulled Dec 3 2026).

## Run the tests
```
python3 tests/test_market_flags.py && python3 tests/test_market_flags_isolation.py
cd dashboard && npm install && npx --yes tsx tests/market_flags_test.mts
python3 code/notte/_shared/build.py --check
```
