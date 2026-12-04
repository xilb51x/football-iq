# DAL @ SEA, Mon Dec 7 2026, 8:15 PM ET, Lumen Field, fieldturf, outdoors

Week 13 of 2026 (folder week13). Data pulled: Dec 03 19:19 ET (pbp, 2026 wk1-12 for these teams); injuries NFL.com injury report + ESPN injuries API (pulled Dec 03 19:19 ET); weather.gov Dec 03 19:19 ET; depth chart Dec 03 [single source]. Status sources: NFL.com injury report + ESPN injuries API (pulled Dec 03 19:19 ET). 90-minute inactives NOT YET AVAILABLE - re-check required.

Projected score: **DAL 32.0 – SEA 19.7** (margin DAL by 12.3, total 51.7). Script: DAL LEAD / SEA TRAIL, confidence high

## 4. QBs
**DAL: Dak Prescott** — QB identity: Dak Prescott starts per dated QB note; injury status: not on injury report
**SEA: Sam Darnold** — QB identity: Sam Darnold starts per dated QB note; injury status: not on injury report

## 8. Environment
- Weather: weather.gov hourly @kickoff local 12-07T17:00: 47F, wind 2 mph S, PoP 15%, Slight Chance Light Rain; max gust that calendar day (UTC grid) 7 mph [weather.gov, pulled Dec 03 19:19 ET; kickoff-window gust/sustained {'sustained_max': 3, 'gust_kick_window': 6, 'source': 'weather.gov', 'pulled': '2026-12-03 19:19 ET'}] | ESPN/AccuWeather: 48F, gust 10 mph, precip 20% [ESPN summary API, pulled Dec 03 19:19 ET]
- Travel 8.2 DAL: no flags (rest 11 days; source nflverse schedule)
- Travel 8.2 SEA: no flags (rest 8 days; source nflverse schedule)
- Referee crew: A. Referee [ESPN game summary, single source [UNVERIFIED], pulled Dec 03 19:19 ET] -> R21 tendencies applied (ref_pen +0.518, ref_plays -1.166, n=20)

## 9. Script and score
- DAL: base = 10.9 drives x 2.58 pts/drive (lg 2.03 + 0.56x(off 2.5-lg); opponent D term dropped per backtest R17) = 28.2; adjustments: 4.2 QB form (L2 vs season, 50/50) +1.5; 9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2) -0.1; F14.64 rest diff 11-8 days x0.25 (cap ±1.5; BACKTEST R17 kept) +0.8; §2.3 short-field edge 6.9 yds +1.5; R13-01 Elo total blend: game total 0.75x model 51.4 + 0.25x Elo 52.6 = 51.7, split by model share +0.2 -> **32.0**
- SEA: base = 10.9 drives x 1.89 pts/drive (lg 2.03 + 0.56x(off 1.7-lg); opponent D term dropped per backtest R17) = 20.7; adjustments: 4.2 QB form (L2 vs season, 50/50) -1.3; 9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2) -0.5; F14.64 rest diff 8-11 days x0.25 (cap ±1.5; BACKTEST R17 kept) -0.8; home field (JUDGMENT, rulebook silent; +1.5 per backtest W6 review K1) +1.5; R13-01 Elo total blend: game total 0.75x model 51.4 + 0.25x Elo 52.6 = 51.7, split by model share +0.1 -> **19.7**
- Margin: DAL by 12.3; total 51.7.
