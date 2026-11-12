# Architecture and data flow

```
 nflverse releases, ESPN (public JSON), NFL.com reports, weather.gov            (football sources; market fields stripped)
        |                                   |
        v                                   v
 football/data_refresh.py, refresh.py,   football-db/fetch_nflverse.py
 order.py, inactives_fetch.py, wx.py           |
        |                                       v
        |                         football-db/update.py  --->  football.duckdb (box, ~1.3 GB; 37 tables + 9 views)
        |                                (guard after each load: no_market_guard.py)        |
        v                                                                                   |
 football/run.sh  gate -> gen -> volume -> user_stats -> thresholds -> slate -> verify      |
        |  (model; config in football/config/model_flags.json)                              |
        v                                                                                   |
 football/weekN/PUBLISHED.json  ---- football-db/predict.py (freeze before kickoff) ------->| predictions_frozen(_lines)
                                     football-db/grade.py   (after games)  ---------------->| prediction_grades
                                     football-db/game_script.py ----------------------------->| game_script
                                     football-db/review.py  -> football/backtest/REVIEW_*.md
                                                                                            |
                         box/sync_duckdb_to_ncb.py (idempotent, slim tables only)           v
                                                    ------------------------->  NoCodeBackend (football instance)
                                                                                 games, game_script, inactives, injuries,
                                                                                 load_log, prediction_grades,
                                                                                 predictions_frozen(_lines)
                                                                                            ^
 Notte (code/notte/, disabled until approved): nightly game grades + freshness, inactives + re-freeze request,
 weekly review and daily-done reports  ---------------------------------------------------->|
                                                                                            |
 box/pull_reports.py  <-- report rows --  NCB load_log  ;  box/refreeze_post_inactives.sh <-- re-freeze request
```

## Where things live
| layer | holds | why |
|---|---|---|
| **Git (this repo)** | Python libraries, model code + config, backtest methods + reports, docs, knowledge, Notte sources, NCB definitions, box runners | versioned, reviewable, rebuildable |
| **DuckDB on the box** (`$FDB`, default /workspace/football-db/football.duckdb) | the warehouse: PBP 2005-2026 (~1.02 M plays), player/team logs, snaps, NGS, PFR, FTN, injuries, inactives, referees, weather, plus the prediction tables | size (1.3 GB) and columnar queries; cold-archive candidate |
| **NoCodeBackend** (dedicated football instance) | slim operational / publish tables (8) | readable by Notte functions and other bots without the box |
| **Notte** | 4 scheduled functions (code + schedule variables only) | cloud schedules without the box; bounded runs |
| **Grok routines** | LLM judgment work (self-improvement rounds, miss causes, ideas) | needs reasoning |

## Scheduling today vs proposed
Today (box scheduler, CTO, no LLM): nightly update 01:30, postgame grade 02:15/06:00, pregame freezes every 15 min,
weekly update Tue 06:30, weekly review Tue 04:30 (ops/box-scheduler/). Grok routines: all paused (docs/ROUTINES.md).
Proposed: Notte functions take the NCB-only steps; the box keeps the warehouse and model steps as fallback; NCB is the
hand-off point. Activation needs James's approval (Notte schedules ship disabled).
