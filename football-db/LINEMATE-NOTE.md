# LINEMATE-NOTE - betting data is NOT in this database

James's rule (Oct 27 2026): betting/line data (spreads, totals, odds, moneylines, implied totals, Linemate money flow) never goes into football.duckdb and never feeds Football IQ projections, backtests or survivor picks.

Linemate money-flow / betting splits live in Parlay Bot's separate database **/workspace/betting-db/** (Parlay Bot owns it; Football IQ does not open it). Its intended schema:

| column | meaning |
|---|---|
| snapshot_ts | time of the snapshot |
| game | game key (Parlay Bot maps it to nflverse game_id) |
| market | market name |
| side | side / selection |
| money_pct | share of money |
| bets_pct | share of bets |
| source | where it came from (e.g. Linemate) |

- No table, view or macro in football.duckdb reads /workspace/betting-db/. `no_market_guard.py` fails the build if any betting/line column appears here.
- Anyone who needs both joins **outside** this DB on `game_id`, `season`, `week` (e.g. attach both read-only in their own session). Football IQ never runs such a join.
