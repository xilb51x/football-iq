#!/usr/bin/env python3
"""Re-export the model's full prediction distribution and upload it to Netlify Blobs (store football, key full_dist.json).

Called from the weekly (action=full) step of .github/workflows/football-publish.yml after the slate is built. Not a box
job. Same storage pattern as slate.json (blobs.mjs next to this file, @netlify/blobs pinned by package-lock.json, npm ci).
The dashboard functions read the blob at runtime (dashboard/netlify/lib/full_dist.mjs), so a new week never needs a
site deploy: this script never runs netlify deploy and never calls netlify-cli.

No recompute: dashboard/full_dist.py only reads that week's frozen-run VOLUME_ALL.md + US.pkl (football metrics only,
never betting data). US.pkl stays on the runner; only the JSON export is uploaded.

--upload (live only) puts the blob. Repeatable: if the blob already holds the same bytes the put is skipped, and after a
put the blob is read back and compared. --no-upload writes the export only (shadow / tests). The token is read by
blobs.mjs from NETLIFY_TOKEN_FILE and is never printed. BLOBS_MOCK_DIR=<dir> uses a local folder (tests).
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
BLOBS = os.environ.get("BLOBS", os.path.join(HERE, "blobs.mjs"))
STORE, KEY = "football", "full_dist.json"


class ExportError(Exception):
    pass


def fail(msg: str, code: int = 1) -> None:
    print("FAIL publish_full_dist_blob: " + msg)
    sys.exit(code)


def validate_export(dist, season: int, week: int) -> None:
    """Same rule as distExportError() in dashboard/netlify/lib/full_dist.mjs. Raises ExportError."""
    if not isinstance(dist, dict):
        raise ExportError("export is not a JSON object")
    lines = dist.get("lines")
    if not isinstance(lines, list) or not lines:
        raise ExportError("export lines is not a non-empty list")
    def _strict_int(x):
        # Match distExportError() in full_dist.mjs: reject floats, numeric strings, and bool (bool is an int subclass).
        if isinstance(x, bool) or not isinstance(x, int):
            raise ExportError("export has no season/week")
        return x
    s, w = _strict_int(dist.get("season")), _strict_int(dist.get("week"))
    if s != int(season) or w != int(week):
        raise ExportError("export is season=%s week=%s, expected %s week %s" % (s, w, season, week))
    prefix = "%d_%02d_" % (int(season), int(week))
    for i, l in enumerate(lines):
        if not isinstance(l, dict):
            raise ExportError("line %d is not an object" % i)
        lid = l.get("line_id")
        if not isinstance(lid, str) or len(lid.split("|")) < 2 or lid.split("|")[1] != "dist":
            raise ExportError("line %d has no |dist| line_id" % i)
        gid = l.get("game_id")
        if not isinstance(gid, str) or not gid.startswith(prefix):
            raise ExportError("line %s game_id %r does not start with %s" % (lid, gid, prefix))


def export(season: int, week: int, repo: str, football_root: str, postinact_root: str, out: str) -> dict:
    script = os.path.join(repo, "dashboard", "full_dist.py")
    if not os.path.isfile(script):
        fail("dashboard/full_dist.py is missing")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    r = subprocess.run([sys.executable, script, "--season", str(season), "--week", str(week),
                        "--football-root", football_root, "--postinact-root", postinact_root, "--out", out],
                       cwd=repo, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode != 0:
        fail("full_dist.py exit %d" % r.returncode)
    try:
        dist = json.load(open(out, encoding="utf-8"))
    except Exception:
        fail("full_dist.json is not JSON")
    try:
        validate_export(dist, season, week)
    except ExportError as e:
        fail(str(e))
    print("FULL DIST EXPORT OK: %s wk%s %d lines -> %s" % (season, week, len(dist["lines"]), out))
    return dist


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _blobs(*args, timeout=120):
    try:
        return subprocess.run(["node", BLOBS, *args], capture_output=True, timeout=timeout)
    except Exception as e:   # never echo the environment
        fail("blobs helper error %s" % type(e).__name__)


def upload(path: str) -> str:
    """Put the export at football/full_dist.json. Safe to repeat. Returns 'unchanged' or 'uploaded'."""
    if not os.environ.get("BLOBS_MOCK_DIR"):
        tf = os.environ.get("NETLIFY_TOKEN_FILE") or ""
        if not tf or not os.path.isfile(tf):
            fail("NETLIFY_TOKEN_FILE missing; not uploading (live only)")
    want = _sha(open(path, "rb").read())
    with tempfile.TemporaryDirectory() as td:
        cur = os.path.join(td, "cur.json")
        r = _blobs("get", STORE, KEY, cur)
        if r.returncode == 0 and os.path.isfile(cur) and _sha(open(cur, "rb").read()) == want:
            print("FULL DIST BLOB unchanged (%s/%s sha256 %s); nothing to do" % (STORE, KEY, want[:12]))
            return "unchanged"
        if r.returncode not in (0, 4):   # 4 = not found
            fail("blob read failed (exit %d)" % r.returncode)
        r = _blobs("put", STORE, KEY, path)
        if r.returncode != 0:
            fail("blob put failed (exit %d)" % r.returncode)
        r = _blobs("get", STORE, KEY, cur)
        if r.returncode != 0 or _sha(open(cur, "rb").read()) != want:
            fail("blob read-back does not match the export")
    print("FULL DIST BLOB OK: %s/%s sha256 %s" % (STORE, KEY, want[:12]))
    return "uploaded"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Re-export full-dist and upload it to Netlify Blobs (no site deploy).")
    ap.add_argument("--season", required=True)
    ap.add_argument("--week", required=True)
    ap.add_argument("--repo", default=os.environ.get("FIQ_REPO", REPO))
    ap.add_argument("--football-root", default=os.environ.get("FOOTBALL_ROOT", "/workspace/football"))
    ap.add_argument("--postinact-root", default=os.environ.get("FOOTBALL_POSTINACT", "/workspace/football_postinact"))
    ap.add_argument("--out", default=os.environ.get("FULL_DIST_OUT", "/tmp/out/full_dist.json"),
                    help="Where the export JSON is written (workflow artifact folder). Never inside the deployed site.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--upload", action="store_true", help="Put the blob (live weekly publish only).")
    g.add_argument("--no-upload", action="store_true", help="Write the export only (shadow / tests).")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[0-9]{4}", a.season) or not re.fullmatch(r"[0-9]{1,2}", a.week):
        fail("season must match ^[0-9]{4}$ and week ^[0-9]{1,2}$", 2)
    season, week = int(a.season), int(a.week)
    if not 1 <= week <= 22:
        fail("week out of range", 2)
    export(season, week, os.path.abspath(a.repo), a.football_root, a.postinact_root, os.path.abspath(a.out))
    if a.upload:
        upload(os.path.abspath(a.out))
    else:
        print("full-dist export written; upload skipped (shadow)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
