# What is NOT in this repo, and why (staging pass Nov 12 2026)

Originals stay on the shared box; nothing was moved or deleted there.

## 1. Failed the betting/line-data scan (James's Oct 27 2026 rule) — excluded
| file (path in /workspace/football/backtest/) | reason |
|---|---|
| improve_round12_20261026/batchC.py | reads spread_line / total_line / implied total (quarantined, raises SystemExit) |
| improve_round12_20261026/batchD.py | reads moneylines / spread / total (quarantined) |
| improve_round12_20261026/batchD2.py | market feature group (quarantined) |
| improve_round12_20261026/batchE.py | market / full feature sets with spread_line, total_line (quarantined) |
| improve_round12_20261026/batchF.py | market-total tests incl. raw closing total_line (quarantined) |
| IMPROVE_ROUND12_20261026.md | reports results of the market-input tests (closing spread / moneyline / total MAEs) |
| WEEK7_TNF_REVIEW.md | grades against the closing DraftKings line from ESPN pickcenter (sections marked INVALID) |
| WEEK6_FINAL_REVIEW.md | lists combo legs with market lines (e.g. "Over 38.5 total points") |
| r2_extra.py | scores medians against a market total ("Over 38.5 total") from the Week 6 combo |
| ../audit/AUDIT_NOTES.md (football/audit/) | contains a DraftKings spread and O/U quote ("data point only") |
| grading_bak_market_20261023/ (folder) | market-graded backups; folder name contains "market" |

**Redacted, not excluded:** `backtest/HYPOTHESES.md` — 221 Round 12 rows that used market inputs
(already marked INVALID on Oct 27) were removed; every other row is unchanged and a header line says so. Removed IDs:
```
R12-0737 R12-0738 R12-0739 R12-0740 R12-0741 R12-0742 R12-0743 R12-0744 R12-0746 R12-0755 R12-0756 R12-0757 R12-0758 R12-0759 R12-0760 R12-0761 R12-07
62 R12-0764 R12-0765 R12-0766 R12-0775 R12-0776 R12-0777 R12-0778 R12-0779 R12-0780 R12-0781 R12-0782 R12-0784 R12-0793 R12-0794 R12-0795 R12-0796 R12
-0797 R12-0798 R12-0799 R12-0800 R12-0802 R12-0803 R12-0804 R12-0813 R12-0814 R12-0815 R12-0816 R12-0817 R12-0818 R12-0819 R12-0820 R12-0822 R12-0831 
R12-0832 R12-0833 R12-0834 R12-0835 R12-0836 R12-0837 R12-0838 R12-0840 R12-0841 R12-0842 R12-0844 R12-0845 R12-0846 R12-0847 R12-0848 R12-0850 R12-08
51 R12-0852 R12-0854 R12-0855 R12-0856 R12-0857 R12-0858 R12-0859 R12-0906 R12-0907 R12-0908 R12-0909 R12-0910 R12-0911 R12-0917 R12-0918 R12-0919 R12
-0920 R12-0921 R12-0922 R12-0928 R12-0929 R12-0930 R12-0931 R12-0932 R12-0933 R12-0939 R12-0940 R12-0941 R12-0942 R12-0943 R12-0944 R12-0950 R12-0951 
R12-0952 R12-0953 R12-0954 R12-0955 R12-0961 R12-0962 R12-0963 R12-0964 R12-0965 R12-0966 R12-0969 R12-0970 R12-0971 R12-0972 R12-0973 R12-0974 R12-09
75 R12-0976 R12-0977 R12-0978 R12-0979 R12-0980 R12-0981 R12-0982 R12-0983 R12-0984 R12-0985 R12-0986 R12-0987 R12-0988 R12-0989 R12-0990 R12-0991 R12
-0992 R12-0993 R12-0994 R12-0995 R12-0996 R12-0997 R12-0998 R12-0999 R12-1000 R12-1001 R12-1002 R12-1003 R12-1004 R12-1005 R12-1006 R12-1007 R12-1008 
R12-1009 R12-1010 R12-1011 R12-1012 R12-1013 R12-1014 R12-1015 R12-1016 R12-1017 R12-1018 R12-1019 R12-1020 R12-1021 R12-1022 R12-1023 R12-1024 R12-10
25 R12-1026 R12-1027 R12-1028 R12-1029 R12-0655 R12-0660 R12-0664 R12-0667 R12-0670 R12-0671 R12-0674 R12-0677 R12-0680 R12-0681 R12-0683 R12-0686 R12
-0687 R12-0689 R12-0690 R12-0692 R12-0693 R12-0696 R12-0697 R12-0699 R12-0700 R12-0702 R12-0703 R12-0704 R12-0706 R12-0707 R12-0708 R12-0709 R12-0711 
R12-0712 R12-0713 R12-0714 R12-0719 R12-0722 R12-0723 R12-0724 R12-0726 R12-0727 R12-0728 R12-0912 R12-0913 R12-0923 R12-0924 R12-0934 R12-0935 R12-09
45 R12-0946 R12-0956 R12-0957 R12-0967 R12-0968
```
**Redacted, not excluded:** `backtest/LOG.md` line 277 quoted a sleep/travel study result measured against betting spreads
(ATS record and points vs the spread); the line now keeps only the paper citations.

**Flag, left unchanged (live model code):** `football/gen.py` line 175 has a comment citing the same study's against-the-spread
number as the source for `CIRC_PTS=-1.5`. The code reads no line data; the sizing question is already an open James decision
(LOG.md line 538). The repo keeps gen.py byte-identical to the live file; edit the comment on the box first if wanted.

Files that only *state* the rule or *strip/guard* market fields are kept on purpose: football/market_guard.py,
football-db/no_market_guard.py, football-db/LINEMATE-NOTE.md (explains Linemate is barred and lives in Parlay Bot's DB; no data),
FIELDS-FOR-CTO.md (DROP list), README_BETTING_DATA_BARRED.md, rulebooks.

## 2. Data / warehouse (size; regenerable or runtime-only)
| item | size | where it lives |
|---|---|---|
| football-db/football.duckdb | ~1.3 GB | box runtime ($FDB); cold-archive candidate |
| football-db/raw/ (nflverse downloads) | ~55 MB | rebuilt by fetch_nflverse.py / update.py |
| football/*.pkl (all.pkl, clean.pkl, R.pkl, US.pkl, VP*.pkl, off.pkl, st.pkl, de.pkl) | multi-GB total | box; rebuilt by stats.py / gen.py |
| football/pbp_20xx.parquet, pbp.csv.gz, depth.csv.gz, ftn/inj/ngs/pp/snaps csv.gz, sched.csv, players.csv, snaps.csv | large | box; refreshed by data_refresh.py |
| football/espn*/ JSON, inactives/ HTML+JSON, gate_src/sleeper.json (14 MB), gate_src/rw.csv (6 MB), espn_BAL.json | ~40 MB | box; refetched each run (gate_src/refresh.json kept) |
| football/audit_bak/ | ~600 MB | box; historical backups (publish archives, flag backups) |
| football/week*/ , week*_build*/, week*_window*/, snap_pre_inactives/, src_hist/, scratch_* | per-week outputs | box; published slates are runtime artifacts |
| football/run*.log, football-db/logs/* | logs | box (logs/.gitkeep only) |
| football/.venv | env | box; see requirements.txt |
| football/backtest data: 290 *.pkl (~1.46 GB), 30 *.parquet (~5 MB), 73 *.csv (~4 MB), 64 *.json (~22 MB), 3 *.gz (~17 MB), *.bak*, *.log | ~1.5 GB | box; reproducible from the scripts |
| football-db/backtest/baseline.duckdb, *.csv, predictions.parquet, run_info.json | small data | box |
| football/ order.json, gate.json, qb_check.json, wx*.json, RECON.json, td_model_probs.csv, kick_wind.csv, qb_wind.csv, sched.csv | per-run state | box; regenerated every build |

## 3. Never included
- Secrets: /workspace/.secrets, any .env, nocodebackend.env, notte_api_key, vault material, logins. Not read during staging.
- Parlay Bot's /workspace/betting-db/ and /workspace/betting/ (betting side; separate owner).
- The shared /workspace/knowledge tree (personal, finance, health rules for every bot). Only Football IQ's own docs were copied
  (knowledge/rulebooks/, knowledge/team/).

## 4. Known gaps
- Some historical backtest scripts import modules that are not on the box any more (`cons3`, `r3lib`, `ev3`; they lived
  in a removed /workspace/fb_improve tree). Those scripts are kept as method records; they will not run as-is.
- Copied scripts still use box paths (/workspace/football, /workspace/football-db/football.duckdb). `FDB` overrides the DB
  path in football-db; model paths are fixed. New wrappers (box/, code/notte/) take paths from env or run inputs.
