# Week 14 2026 Slate Summary (Thu Dec 10) — saved in build/
Built Thu Dec 10 18:48 ET. Games in kickoff order (ET), away team first; finished games dropped. Key numbers are the published THRESHOLDS.md medians. Schedule: nflverse games.csv + ESPN scoreboard API (1 games).
Sources: nflverse pbp 2026 (pulled Dec 10 18:46 ET); NFL.com injury report (Dec 10 18:46 ET; empty until this week's report posts); ESPN injuries API (Dec 10 18:46 ET); nflverse depth charts (Dec 10 18:46 ET); weather.gov hourly (Dec 10 18:46 ET). QB identity per game file §9 / roster gate (GATE_LOG.md).
Window rebuild (tnf, inactives pulled 2026-12-10 18:46 ET): MIN at NE re-projected from scratch with official inactives; other games unchanged from their last published build.

## Thu 8:15 PM ET | Minnesota Vikings at New England Patriots
- Projected: Minnesota Vikings 21.8 – New England Patriots 24.1 | margin NE by 2.3 | total 45.9 | script NE LEAD / MIN TRAIL (low confidence - present both scripts) | confidence low
- IQ audit MIN offense (K.Cousins): score 0 (no trigger); factors fired none; 3.3 pressure TRIGGERED
- IQ audit NE offense (T.DeVito): score 1 (no trigger); factors fired [('F3', -1)]; 3.3 pressure TRIGGERED
- Top drivers: QB: Kirk Cousins starting for MIN per dated QB note | QB: Tommy DeVito starting for NE per dated QB note | Pass rush vs protection: 3.3 TRIGGERED vs MIN (OL allowed hit% 15.7%/sack% 7.6% (>=18%/6.5%); NE D hit% 15.4%/sack% 7.0%)
- Key published medians: Kirk Cousins 145 pass yds; Tommy DeVito 95 pass yds

## Biggest data gaps (slate-wide)
- 2026 NGS, FTN charting and participation files return 404 on nflverse -> pressure rate, blitz rate, man/zone, time-to-throw, personnel groupings, pass-pro snap share all NOT FOUND (3.3 uses hit-rate proxy [UNVERIFIED]; F3 uses D hit% rank as blitz proxy [UNVERIFIED]).
- Play-caller identity/years and DC tenure (F2) NOT FOUND -> F2 scored 0 everywhere.
- Referee crews / nflpenalties.com not pulled -> NOT FOUND.
- Run-scheme tags, CB shadow assignments, situational spots, H2H not sourced.
- Home-field +1.5 pts is a JUDGMENT (rulebook silent).
