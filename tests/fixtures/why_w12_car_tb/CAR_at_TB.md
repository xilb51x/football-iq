# CAR @ TB, Mon Nov 30 2026, 8:15 PM ET, Raymond James Stadium, grass, outdoors

Projected score: **CAR 23.0 – TB 23.4** (margin TB by 0.4, total 46.4). Script: TB LEAD / CAR TRAIL (low confidence - present both scripts), confidence low

## 8. Environment
- Weather: Raymond James Stadium: weather.gov hourly NOT FOUND (run wx.py); ESPN: {'temperature': 68, 'gust': 8, 'precipitation': 43}
- Travel 8.2 CAR: no flags (rest 8 days; source nflverse schedule)
- Travel 8.2 TB: no flags (rest 8 days; source nflverse schedule)
- Referee crew: NOT FOUND (assignment not pulled; nflpenalties.com not queried) -> no adjustment

## 9. Script and score
- CAR: base = 11.4 drives x 2.08 pts/drive (lg 2.03 + 0.56x(off 2.12-lg); opponent D term dropped per backtest R17) = 23.8; adjustments: 4.2 QB form (L2 vs season, 50/50) -1.3; 9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2) +0.4; F14.64 rest diff 8-8 days x0.25 (cap ±1.5; BACKTEST R17 kept) +0.0; R13-01 Elo total blend: game total 0.75x model 46.2 + 0.25x Elo 46.8 = 46.4, split by model share +0.1 -> **23.0**
- TB: base = 11.4 drives x 1.80 pts/drive (lg 2.03 + 0.56x(off 1.61-lg); opponent D term dropped per backtest R17) = 20.6; adjustments: 4.2 QB form (L2 vs season, 50/50) +1.4; 9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2) +0.3; F14.64 rest diff 8-8 days x0.25 (cap ±1.5; BACKTEST R17 kept) +0.0; home field (JUDGMENT, rulebook silent; +1.5 per backtest W6 review K1; division game -0.5 (REFINE R1, 8.6 division familiarity, schedule-sourced)) +1.0; R13-01 Elo total blend: game total 0.75x model 46.2 + 0.25x Elo 46.8 = 46.4, split by model share +0.1 -> **23.4**
- Margin: TB by 0.4; total 46.4.
