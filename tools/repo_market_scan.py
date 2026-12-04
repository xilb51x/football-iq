#!/usr/bin/env python3
"""Repo-level no-market scan (run before every push).  python3 tools/repo_market_scan.py   exit 0 = clean
1) Column/key level: every CSV/TSV header and every JSON key in the repo is checked with football-db/no_market_guard.banned().
2) Text level: betting-data tokens (column names, sportsbook names, money-flow fields, 'Over/Under NN.5' style lines) are
   reported per file; files on ALLOW (guards, rule statements, the DROP-list spec) are expected to mention them.
Any hit outside ALLOW fails."""
import re, sys, json, csv, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "football-db"))
from no_market_guard import banned
ALLOW = {  # files that state the rule, strip/guard market fields, or document the DROP list (no data)
 "football-db/no_market_guard.py", "football/market_guard.py", "football-db/LINEMATE-NOTE.md", "football-db/FIELDS-FOR-CTO.md",
 "docs/FIELDS-FOR-CTO.md", "football-db/README.md", "football-db/SCHEMA.md", "docs/SCHEMA.md", "football-db/QUALITY.md",
 "docs/QUALITY.md", "football-db/gen_docs.py", "football-db/update.py", "football/data_refresh.py", "football/stats.py",
 "football/gen.py", "football/elo_pick.py", "football/run_tnf_window_w8.sh", "football/rules/rulebook.md",
 "knowledge/RULES.md", "knowledge/rulebooks/football-iq-bot.md", "knowledge/team/sops_football-iq-bot.md",
 "knowledge/team/routine-review_Football_IQ_Bot.md", "knowledge/team/library-by-bot_football-iq.md",
 "knowledge/team/library-problems-football.md", "knowledge/team/technology_football-model-notes.md",
 "backtest/HYPOTHESES.md", "backtest/LOG.md", "backtest/IMPROVE_ROUND5_20261025.md", "backtest/round8_prepared/elo_pick.py",
 "backtest/r18/r18_volfloor.py", "backtest/r19/r19_lib.py", "football/postinactives.py", "docs/BROWSERACT-INACTIVES.md", "backtest/improve_round12_20261026/README_BETTING_DATA_BARRED.md", "backtest/full_review_w6.py",
 "football-db/backtest/make_report.py", "football-db/backtest/baseline_report.md",
 "docs/EXCLUSIONS.md", "docs/NCB-SCHEMA.md", "docs/ROUTINES.md", "docs/KNOWLEDGE_TRANSFER.md", "README.md", "code/notte/README.md", "STAGING-REPORT.md",
 "box/sync_duckdb_to_ncb.py", "tools/repo_market_scan.py", "knowledge/team/kpis_football-iq-bot.md",
 # Display-only Linemate market-activity labels (Dec 3 2026): their own function, endpoint, panel and tests. Isolation is enforced by
 # tests/test_market_flags_isolation.py (no projection, slate, grading or backtest file may mention them).
 "docs/MARKET-FLAGS.md", "dashboard/netlify/functions/market_flags.mts", "dashboard/netlify/lib/market_flags.mjs",
 "dashboard/web/style.css", "dashboard/tests/market_flags_test.mts", "dashboard/tests/market_flags_preview.py",
 "tests/test_market_flags.py", "tests/test_market_flags_isolation.py", "tests/fixtures/linemate_lists_20261203.json",
 "code/notte/_shared/market_flags_config.json", "code/notte/_src/football-market-flags.py"}
ALLOW_PREFIX = ("code/notte/",)   # Notte sources only name the ESPN keys they DROP (strip_market)
TOK = re.compile(r"spread_line|total_line|moneyline|money_line|vegas_|over_odds|under_odds|implied_total|money_pct|bets_pct|"
                 r"draftkings|fanduel|kalshi|linemate|closing_line|opening_line|pickcenter|overunder|sportsbook|"
                 r"\b(over|under|o|u) ?\d{2}\.5\b|\bO/U\b|\bDK [A-Z]{2,3} [-+]\d|\bML\b ?[-+]\d{3}|[-+]\d{3,4} odds|\bATS\b", re.I)
bad = []
for p in sorted(ROOT.rglob("*")):
    if not p.is_file() or ".git" in p.parts or "__pycache__" in p.parts or "node_modules" in p.parts or ".netlify" in p.parts or p.suffix in (".pyc", ".png", ".jpg", ".pdf"): continue
    rel = p.relative_to(ROOT).as_posix()
    try: txt = p.read_text(errors="ignore")
    except Exception: continue
    if p.suffix in (".csv", ".tsv"):
        hdr = next(csv.reader([txt.splitlines()[0] if txt else ""], delimiter="\t" if p.suffix == ".tsv" else ","), [])
        bad += [f"{rel}: column {c}" for c in hdr if banned(c)]
    if p.suffix == ".json":
        def keys(o):
            if isinstance(o, dict):
                for k, v in o.items(): yield k; yield from keys(v)
            elif isinstance(o, list):
                for v in o: yield from keys(v)
        try: bad += [f"{rel}: json key {k}" for k in set(keys(json.loads(txt))) if banned(k) and not k.startswith("_")]
        except ValueError: pass
    if rel in ALLOW or rel.startswith(ALLOW_PREFIX): continue
    for i, line in enumerate(txt.splitlines(), 1):
        if TOK.search(line): bad.append(f"{rel}:{i}: {line.strip()[:140]}")
print("\n".join(bad) if bad else "REPO MARKET SCAN OK (no betting/line data outside guard/rule files)")
sys.exit(1 if bad else 0)
