"""Isolation test: the Linemate market-activity labels are DISPLAY ONLY (James Oct 27 / Dec 3 2026; Board/CEO Oct 29 2026).
Fails if any projection, slate-export, grading, backtest, publish or other code reads or mentions the market-flags data.
Run: pytest tests/test_market_flags_isolation.py   or   python3 tests/test_market_flags_isolation.py"""
import pathlib, re, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]
TOKEN = re.compile(r"market[_-]?flags|market_flags|api/market-flags|football-market-flags", re.I)
# The ONLY files allowed to mention the market-flags data: the Notte function, its config/build, the endpoint + lib, the panel
# (page + style), their tests, the preview tool, the docs, the repo-wide scan allowlist. Everything else must stay clean.
ALLOW = {
    "code/notte/_src/football-market-flags.py", "code/notte/_shared/market_flags_config.json", "code/notte/_shared/build.py",
    "code/notte/README.md", "code/notte/FUNCTION-IDS.json",
    "dashboard/netlify/functions/market_flags.mts", "dashboard/netlify/lib/market_flags.mjs",
    "dashboard/web/app.js", "dashboard/web/style.css", "dashboard/README.md",
    "dashboard/tests/market_flags_test.mts", "dashboard/tests/market_flags_preview.py",
    "tests/test_market_flags.py", "tests/test_market_flags_isolation.py",
    "docs/MARKET-FLAGS.md", "tools/repo_market_scan.py",
    "CHANGELOG.md", "docs/KNOWLEDGE_TRANSFER.md", "docs/SYSTEM_MAP.md",   # prose docs that record the panel; not code
}
ALLOW_PREFIX = ("code/notte/football-market-flags/",)
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".netlify"}
TEXT = {".py", ".sh", ".mjs", ".mts", ".js", ".ts", ".json", ".yml", ".yaml", ".toml", ".md", ".html", ".css", ".txt", ".sql", ".csv"}

def files():
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or SKIP_DIRS & set(p.parts) or p.suffix not in TEXT: continue
        yield p.relative_to(ROOT).as_posix(), p

def test_nothing_outside_the_allowlist_mentions_market_flags():
    bad = []
    for rel, p in files():
        if rel in ALLOW or rel.startswith(ALLOW_PREFIX): continue
        try: txt = p.read_text(errors="ignore")
        except Exception: continue
        if TOKEN.search(txt): bad.append(rel)
    assert not bad, "market-flags data referenced outside the display layer: %s" % bad

def test_model_slate_grade_and_backtest_code_is_clean():
    must_be_clean = ["football", "football-db", "backtest", "box", "ncb", "dashboard/export_slate.py", "dashboard/game_bets.py", "dashboard/full_dist.py",
                     "dashboard/football-deploy-box", "dashboard/netlify/functions/slate.mts", "dashboard/netlify/functions/game_status.mts",
                     "dashboard/netlify/functions/kalshi_strikes.mts", "dashboard/netlify/functions/slips.mts",
                     "dashboard/netlify/lib/full_dist.mjs", "dashboard/netlify/lib/slips.mjs", "dashboard/netlify/lib/kalshi_strikes.mjs"]
    checked = 0
    for rel in must_be_clean:
        base = ROOT / rel
        paths = [base] if base.is_file() else [p for p in base.rglob("*") if p.is_file() and not (SKIP_DIRS & set(p.parts))]
        assert paths, rel
        for p in paths:
            checked += 1
            assert not TOKEN.search(p.read_text(errors="ignore")), p.relative_to(ROOT).as_posix()
    for src in (ROOT / "code/notte/_src").glob("*.py"):
        if src.name != "football-market-flags.py":
            checked += 1; assert not TOKEN.search(src.read_text()), src.name
    assert checked > 40

def test_the_notte_function_reads_only_the_game_list_and_writes_only_its_own_blob():
    src = (ROOT / "code/notte/_src/football-market-flags.py").read_text()
    body = src.split("#@@HELPERS@@", 1)[1]
    assert not re.search(r"ncb_(upsert|read|find)|log_row|duckdb|predictions|football\.duckdb|prediction_grades|inactives|NCB\b", body), "touches football data"
    assert body.count("blob_put(tok, OUT_STORE, OUT_KEY") == 1 and len(re.findall(r"(?<!def )blob_put\(", body)) == 1
    assert 'OUT_STORE = "site:market-flags"' in body and 'SLATE_STORE = "site:football"' in body
    assert len(re.findall(r"blob_get\(tok, SLATE_STORE, SLATE_KEY\)", body)) == 1       # the slate is read once, never written
    main = (ROOT / "code/notte/football-market-flags/main.py").read_text()
    assert main.count("blob_put(tok, OUT_STORE, OUT_KEY") == 1

def test_the_slate_only_supplies_game_ids_teams_and_kickoffs():
    body = (ROOT / "code/notte/_src/football-market-flags.py").read_text().split("#@@HELPERS@@", 1)[1]
    keys = set(re.findall(r'g\.get\("([a-z_]+)"\)', body.split("def slate_games", 1)[1].split("def cadence", 1)[0]))
    assert keys == {"game_id", "away", "home", "kickoff_et"}, keys

def test_repo_market_scan_allowlist_covers_exactly_the_display_files():
    scan = (ROOT / "tools/repo_market_scan.py").read_text()
    for rel in ("docs/MARKET-FLAGS.md", "dashboard/netlify/functions/market_flags.mts", "dashboard/netlify/lib/market_flags.mjs",
                "code/notte/_src/football-market-flags.py", "tests/test_market_flags_isolation.py"):
        assert '"%s"' % rel in scan, rel

if __name__ == "__main__":
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v): v(); print("ok  ", k)
