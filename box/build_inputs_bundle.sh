#!/bin/bash
# Build + upload the GitHub Actions model-inputs bundle (Nov 21 2026, t768s3191). Football metrics only: football/ (code, data,
# pickles, notes; no auto_combos, no scratch/backtest/audit/history dirs, no logs) + football-db (consistent duckdb snapshot via
# COPY FROM DATABASE, scripts, raw). Market-word + secret-value scans run on the staged tree before upload.
# Usage: box/build_inputs_bundle.sh [--upload]   -> /workspace/_bundle/football-inputs.tar.gz (+ release football-inputs-latest)
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd); B=/workspace/_bundle; ST=$B/stage; 
X="--exclude=football/.venv --exclude=football/scratch* --exclude=football/audit_bak --exclude=football/src_hist --exclude=football/backtest
   --exclude=football/auto_combos --exclude=football/archive* --exclude=*.log --exclude=*.bak* --exclude=__pycache__ --exclude=*.html
   --exclude=football-db/football.duckdb --exclude=football-db/football.duckdb.* --exclude=football-db/*.db --exclude=football-db/logs
   --exclude=football-db/backtest"
set -f; rm -rf "$ST"; mkdir -p "$ST"; tar -C /workspace $X -cf - football football-db | tar -C "$ST" -xf -; set +f
# Nov 21: run.sh/slate.py read audit_bak/old (SLATE_SUMMARY template); td_live.py reads /workspace/r11data/pbp_2013-2020.parquet
tar -C /workspace -cf - football/audit_bak/old football/backtest/r19 $(cd /workspace && ls football/backtest/*.py football/backtest/*.json r11data/pbp_201[3-9].parquet r11data/pbp_2020.parquet) | tar -C "$ST" -xf -   # + backtest/*.py (verify.py imports grading)
# Nov 23 2026 (t847u, cloud football-db nightly): update.py also reads r11data part_/ftn_/inj_ parquet and backtest/*.csv
# (backtest_lines export); football_cycle.py postgame reads the scheduler state football_graded.json / football_predicted.json.
tar -C /workspace -cf - $(cd /workspace && ls football/backtest/*.csv football/backtest/*/lines.csv r11data/part_*.parquet r11data/ftn_*.parquet r11data/inj_*.parquet \
  knowledge/technology/state/football_graded.json knowledge/technology/state/football_predicted.json 2>/dev/null) | tar -C "$ST" -xf -
/usr/bin/python3 - "$ST/football-db/football.duckdb" <<'PY'
import duckdb, sys, time
con = duckdb.connect()   # in-memory; source attached READ_ONLY (retries while a writer holds the lock)
for i in range(20):
    try: con.execute("attach '/workspace/football-db/football.duckdb' as src (read_only)"); break
    except Exception as e:
        if i == 19: raise
        time.sleep(15)
con.execute(f"attach '{sys.argv[1]}' as snap"); con.execute("copy from database src to snap"); con.close(); print("duckdb snapshot ok")
PY
/usr/bin/python3 /workspace/football-db/no_market_guard.py "$ST/football-db/football.duckdb" | tail -1
/usr/bin/python3 "$REPO/tools/secret_scan.py" "$ST" --values-only
date -Iseconds > "$ST/BUNDLE_BUILT_AT"
tar -C "$ST" -czf "$B/football-inputs.tar.gz" football football-db r11data knowledge BUNDLE_BUILT_AT; ls -la "$B/football-inputs.tar.gz"
if [ "${1:-}" = "--upload" ]; then
  gh release view football-inputs-latest -R xilb51x/football-iq >/dev/null 2>&1 || gh release create football-inputs-latest -R xilb51x/football-iq \
    --title "football-inputs-latest (Actions model inputs, football metrics only)" --notes "Model inputs for .github/workflows/football-publish.yml. Rebuilt by box/build_inputs_bundle.sh --upload." --latest=false
  gh release upload football-inputs-latest "$B/football-inputs.tar.gz" -R xilb51x/football-iq --clobber && echo "UPLOAD OK"
fi
