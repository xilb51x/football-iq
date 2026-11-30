# Football IQ Bot — hard rules for this repo

1. **No betting or line data, ever (James, Oct 27 2026, 5:41 AM ET).** Never look at, test, cite or use betting or line
   data — spreads, totals, odds, DraftKings, market lines, Kalshi prices, Linemate — in football projections, backtests,
   survivor picks or messages. Football metrics only.
   - `football/market_guard.py` strips market fields on download/load; `football-db/no_market_guard.py` fails any DuckDB
     table/view with a banned column; the Notte functions drop ESPN `odds`/`pickcenter`/`againstTheSpread` keys on receipt;
     `box/sync_duckdb_to_ncb.py` aborts if any synced column matches the guard.
   - **Bets and slips are betting data too (James, Nov 17 2026).** Prediction work — reviews, grading, calibration,
     backtests, improvement rounds — never reviews bet slips, bet legs, which side was bet, slip wins/losses or P&L, not
     even as a "list of legs" or a case study. Stats are judged only on football data: our frozen projections graded
     against box scores, across all published lines. What the trade bot bet is the trade bot's business (Parlay Bot).
   - Oct 29 2026 CEO ruling: Linemate data lives only in Parlay Bot's `/workspace/betting-db/` and may become a model input
     only after a walk-forward add-on backtest improves out-of-sample results. It is not in this repo and nothing here reads it.
2. **Keep rule for model changes.** A change goes live only if a walk-forward backtest improves every test set, does not
   lower winner accuracy, and uses no look-ahead. Live changes go through `football/config/model_flags.json` off switches
   with a backup (audit_bak/ on the box, not in git).
3. **Floors.** (James t236u, Nov 30 2026: "No hit rates it's flawed and you block things that may not be true".) Floor = the model's own 10th percentile, ceiling = its 90th percentile, fixed and documented; never tuned to a hit-rate target, and no leg, line, pick or bet is blocked or demoted because of hit-rate history. Hit rates may be shown for information only. Winners >= 75% (90% stretch).
4. **Freezes.** Predictions are frozen before kickoff (`football-db/predict.py`); post-inactives re-freezes use a new
   `<model>_post_inactives` model version and never `--force-late`. Frozen rows are never overwritten.
5. **No automation on James's own computer.** Everything runs in the cloud: the shared box, Notte, GitHub Actions, Oracle
   Always Free, Windmill.
6. **No secrets in git or chat.** Keys live in Notte run variables or the box environment (names only in docs).
7. **Ownership.** Football IQ owns football.duckdb, update.py, SCHEMA.md, predictions and grading. The CTO owns scheduling,
   the Notte deployment and the NCB instance. Staking, bet placement and betting-side data belong to Parlay Bot / CEO / CTO.

Full rule sets: `football/rules/rulebook.md` (model rulebook) and `knowledge/rulebooks/football-iq-bot.md` (book-derived rules).
