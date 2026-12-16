#!/usr/bin/env python3
"""ncb/backup.py OUT_DIR - back up every NoCodeBackend football table to gzipped JSON (James Dec 16 2026: "back up all databases to GitHub").
Run by .github/workflows/ncb-backup.yml, which pushes OUT_DIR to the `ncb-backup` data branch (never main).
Config from env only (NOCODEBACKEND_API_KEY, NCB_INSTANCE); values are never printed. Secret-looking columns (secret_key, *token*,
*password*, *api_key*) are DROPPED before writing, so no credential can land in git. A table that fails is logged and skipped."""
import gzip, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from client import NCB

TABLES = ["games", "game_script", "inactives", "injuries", "load_log", "prediction_grades", "predictions_frozen", "predictions_frozen_lines",
          "coaches", "referee_history", "source_snapshots"]
DROP = re.compile(r"secret|token|password|passcode|api_?key|cookie", re.I)


def scrub(rows):
    return [{k: v for k, v in r.items() if not DROP.search(str(k))} for r in rows]


def main(out):
    os.makedirs(out, exist_ok=True)
    c = NCB(); manifest = dict(built_utc=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), instance="football (NCB_INSTANCE secret)", tables={})
    for t in TABLES:
        try:
            rows = scrub(c.read_all(t, max_pages=400))
            with gzip.open(os.path.join(out, f"{t}.json.gz"), "wt", encoding="utf-8") as f:
                json.dump(rows, f, separators=(",", ":"), default=str)
            manifest["tables"][t] = dict(rows=len(rows), columns=sorted({k for r in rows for k in r}))
            print("backed up", t, len(rows))
        except Exception as e:  # noqa: BLE001
            manifest["tables"][t] = dict(error=str(e)[:200]); print("FAILED", t, str(e)[:200])
    json.dump(manifest, open(os.path.join(out, "MANIFEST.json"), "w"), indent=1)
    ok = sum(1 for v in manifest["tables"].values() if "rows" in v)
    print(f"{ok}/{len(TABLES)} tables backed up")
    if ok == 0:
        raise SystemExit("no table backed up")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ncb_backup")
