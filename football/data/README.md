# football/data

`referee_history.csv` is a compact, football-only table (game_id, season, week, referee, pens, plays_g) used to compute R21 referee tendencies (`ref_pen`, `ref_plays`) when the crew is known.

- Built from nflverse regular-season play-by-play (accepted penalties and pass/run plays) joined to `games.csv` referee, 2024–2026.
- 2026 weeks 5–12+ are missing from this file when `games.csv` referee is empty; those weeks are backfilled at runtime from Football Zebras / officials.csv / ESPN, and the next R21 refit extends the history.
- No betting, line, odds, or Kalshi columns.

`football/cache/` holds runtime Football Zebras fetches and is not committed.
