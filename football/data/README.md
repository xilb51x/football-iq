# football/data

`referee_history.csv` is a compact, football-only table (game_id, season, week, referee, pens, plays_g) used to compute R21 referee tendencies (`ref_pen`, `ref_plays`) when the crew is known.

- Built from nflverse regular-season play-by-play (accepted penalties and pass/run plays) joined to `games.csv` referee, 2024–2026.
- 2026 weeks 5–12+ are missing from this file when `games.csv` referee is empty; those weeks are backfilled at runtime from Football Zebras / officials.csv / ESPN, and the next R21 refit extends the history.
- No betting, line, odds, or Kalshi columns.

`football/cache/` holds runtime Football Zebras fetches and is not committed.

`espn_trench_2026.json` seeds the free ESPN trench win-rate history (team PBWR / RBWR / PRWR / RSWR as fractions, 32 teams per snapshot, keyed by the "Through Week N games" stamp). It is a one-time seed of the week-12 article (Dec 1 2026); the R21 refit appends one snapshot per week from the public ESPN page and keeps the latest good history on the `football-metrics` branch (`free_sources_snapshot.json`) and in NCB `source_snapshots`. Football data only, no betting, line, odds or Kalshi columns. A feature only reads a snapshot from a strictly earlier week than the game it describes.
