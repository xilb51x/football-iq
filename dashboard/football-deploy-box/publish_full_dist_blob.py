#!/usr/bin/env python3
"""Re-export the model's full prediction distribution and upload it to Netlify Blobs (store football, key full_dist.json).

Called from the weekly (action=full) step of .github/workflows/football-publish.yml after the slate is built. Not a box
job. Same storage pattern as slate.json (blobs.mjs next to this file, @netlify/blobs pinned by package-lock.json, npm ci).
The dashboard functions read the blob at runtime (dashboard/netlify/lib/full_dist.mjs), so a new week never needs a
site deploy: this script never runs netlify deploy and never calls netlify-cli.

No recompute: dashboard/full_dist.py only reads that week's frozen-run VOLUME_ALL.md + US.pkl (football metrics only,
never betting data). US.pkl stays on the runner; only the JSON export is uploaded.

action=full_dist never rebuilds. It re-uploads an existing export (--from-file) taken from a prior action=full artifact.
The source run must be football-publish on main via workflow_dispatch (failed runs are allowed). Live action=full writes
full_dist.meta.json {live:true, run_id, slate_sha256} of the exact slate.json bytes that run pushed. A re-upload refuses
when meta.live is not true, meta.run_id does not match, or meta.slate_sha256 does not match the current football/slate.json
blob bytes, and also when the export's generated_at is older than the live slate's or season/week do not match.

--upload (live only) puts the blob. Repeatable: if the blob already holds the same bytes the put is skipped, and after a
put the blob is read back and compared. --no-upload writes the export only (shadow / tests). The token is read by
blobs.mjs from NETLIFY_TOKEN_FILE and is never printed. BLOBS_MOCK_DIR=<dir> uses a local folder (tests).
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, subprocess, sys, tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
BLOBS = os.environ.get("BLOBS", os.path.join(HERE, "blobs.mjs"))
STORE, KEY = "football", "full_dist.json"


class ExportError(Exception):
    pass


def fail(msg: str, code: int = 1) -> None:
    print("FAIL publish_full_dist_blob: " + msg)
    sys.exit(code)


def strict_int(x, what: str = "value") -> int:
    # Match distExportError() in full_dist.mjs: reject floats, numeric strings, and bool (bool is an int subclass).
    if isinstance(x, bool) or not isinstance(x, int):
        raise ExportError("%s is not an int" % what)
    return x


ET = ZoneInfo("America/New_York")


def parse_when(value, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ExportError("%s is missing" % field)
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        raise ExportError("%s is not a timestamp" % field) from None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ET)
    return dt


def export_when(dist) -> datetime:
    if dist.get("generated_at") is not None:
        return parse_when(dist.get("generated_at"), "generated_at")
    if dist.get("generated_at_et") is not None:
        return parse_when(dist.get("generated_at_et"), "generated_at_et")
    raise ExportError("export has no generated_at")


def check_against_live_slate(dist, slate, season: int, week: int) -> None:
    """Refuse a re-upload whose season/week does not match, or whose generated_at is older than the live slate."""
    if not isinstance(slate, dict):
        raise ExportError("live slate is not a JSON object")
    try:
        ss = strict_int(slate.get("season"), "live slate season")
        sw = strict_int(slate.get("week"), "live slate week")
    except ExportError:
        raise ExportError("live slate has no season/week") from None
    ds = strict_int(dist.get("season"), "export season")
    dw = strict_int(dist.get("week"), "export week")
    if ds != int(season) or dw != int(week):
        raise ExportError("export is season=%s week=%s, expected %s week %s" % (ds, dw, season, week))
    if ss != ds or sw != dw:
        raise ExportError("export is season=%s week=%s, live slate is season=%s week=%s" % (ds, dw, ss, sw))
    exp_t = export_when(dist)
    slate_t = parse_when(slate.get("generated_at"), "live slate generated_at")
    if exp_t < slate_t:
        raise ExportError("export generated_at %s is older than live slate generated_at %s"
                          % (exp_t.isoformat(), slate_t.isoformat()))


def validate_export(dist, season: int, week: int) -> None:
    """Same rule as distExportError() in dashboard/netlify/lib/full_dist.mjs. Raises ExportError."""
    if not isinstance(dist, dict):
        raise ExportError("export is not a JSON object")
    lines = dist.get("lines")
    if not isinstance(lines, list) or not lines:
        raise ExportError("export lines is not a non-empty list")
    try:
        s, w = strict_int(dist.get("season"), "export season"), strict_int(dist.get("week"), "export week")
    except ExportError:
        raise ExportError("export has no season/week")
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


def check_source_run(info) -> None:
    """Accept only a football-publish workflow_dispatch on main. Do not check conclusion (failed runs stay allowed)."""
    if not isinstance(info, dict):
        raise ExportError("source run is not a JSON object")
    name, event, branch = info.get("workflowName"), info.get("event"), info.get("headBranch")
    if name != "football-publish":
        raise ExportError("source run is %s, not football-publish" % (name or "unknown"))
    if event != "workflow_dispatch":
        raise ExportError("source run event is %s, not workflow_dispatch" % (event or "unknown"))
    if branch != "main":
        raise ExportError("source run branch is %s, not main" % (branch or "unknown"))


def normalize_run_id(value, what: str = "run_id") -> str:
    if isinstance(value, int) and not isinstance(value, bool):
        value = str(value)
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,20}", value):
        raise ExportError("%s is missing or not digits" % what)
    return value


def validate_meta(meta, run_id) -> dict:
    """Raise ExportError if this is not a live meta for run_id."""
    if not isinstance(meta, dict):
        raise ExportError("meta is not a JSON object")
    if meta.get("live") is not True:
        raise ExportError("meta.live is not true (shadow or untrusted source run)")
    rid = normalize_run_id(meta.get("run_id"), "meta.run_id")
    want = normalize_run_id(run_id, "run_id")
    if rid != want:
        raise ExportError("meta.run_id does not match the source run")
    sha = meta.get("slate_sha256")
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ExportError("meta.slate_sha256 is missing or not a sha256")
    return meta


def check_meta_slate_hash(meta, slate_bytes: bytes) -> None:
    if _sha(slate_bytes) != meta["slate_sha256"]:
        raise ExportError("meta.slate_sha256 does not match the live slate.json blob")


def write_live_meta(path: str, run_id, slate_sha256: str) -> dict:
    rid = normalize_run_id(run_id, "run_id")
    if not isinstance(slate_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", slate_sha256):
        raise ExportError("slate_sha256 is missing or not a sha256")
    meta = {"live": True, "run_id": rid, "slate_sha256": slate_sha256}
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f)
        f.write("\n")
    print("FULL DIST META OK: live run %s slate sha256 %s -> %s" % (rid, slate_sha256[:12], path))
    return meta


def load_slate_sha256_file(path: str) -> str:
    try:
        s = open(path, encoding="utf-8").read().strip()
    except Exception:
        fail("slate sha256 file is missing")
    if not re.fullmatch(r"[0-9a-f]{64}", s):
        fail("slate sha256 file is not a sha256")
    return s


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


def load_json_file(path: str, what: str) -> dict:
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception:
        fail("%s is not JSON" % what)
    if not isinstance(data, dict):
        fail("%s is not a JSON object" % what)
    return data


def load_live_slate_bytes() -> bytes:
    with tempfile.TemporaryDirectory() as td:
        cur = os.path.join(td, "slate.json")
        r = _blobs("get", STORE, "slate.json", cur)
        if r.returncode != 0 or not os.path.isfile(cur):
            fail("cannot read the live slate (exit %d); not uploading" % r.returncode)
        return open(cur, "rb").read()


def parse_slate_bytes(raw: bytes) -> dict:
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        fail("live slate.json is not JSON")
    if not isinstance(data, dict):
        fail("live slate.json is not a JSON object")
    return data


def load_live_slate() -> dict:
    return parse_slate_bytes(load_live_slate_bytes())


def load_from_file(path: str, season: int, week: int) -> str:
    """Load and validate an existing export. Never rebuilds. Returns the absolute path."""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        fail("from-file is missing")
    dist = load_json_file(path, "full_dist.json")
    try:
        validate_export(dist, season, week)
    except ExportError as e:
        fail(str(e))
    return path


def default_meta_path(out: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(out)), "full_dist.meta.json")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--check-source-run"]:
        if len(argv) != 2:
            fail("usage: --check-source-run FILE")
        try:
            check_source_run(load_json_file(argv[1], "source run"))
        except ExportError as e:
            fail(str(e))
        print("source run ok")
        return 0
    ap = argparse.ArgumentParser(description="Re-export full-dist and upload it to Netlify Blobs (no site deploy).")
    ap.add_argument("--season", required=True)
    ap.add_argument("--week", required=True)
    ap.add_argument("--repo", default=os.environ.get("FIQ_REPO", REPO))
    ap.add_argument("--football-root", default=os.environ.get("FOOTBALL_ROOT", "/workspace/football"))
    ap.add_argument("--postinact-root", default=os.environ.get("FOOTBALL_POSTINACT", "/workspace/football_postinact"))
    ap.add_argument("--out", default=os.environ.get("FULL_DIST_OUT", "/tmp/out/full_dist.json"),
                    help="Where the export JSON is written (workflow artifact folder). Never inside the deployed site.")
    ap.add_argument("--from-file", default="",
                    help="Re-upload this existing export (action=full_dist). Never rebuilds from the inputs bundle.")
    ap.add_argument("--meta", default="", help="Path to full_dist.meta.json from the source run artifact.")
    ap.add_argument("--run-id", default="", help="Source (or this) Actions run id, digits only.")
    ap.add_argument("--slate-sha256-file", default="",
                    help="File written by push_slate_netlify.py with the sha256 of the exact slate.json bytes this run pushed.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--upload", action="store_true", help="Put the blob (live weekly publish only).")
    g.add_argument("--no-upload", action="store_true", help="Write the export only (shadow / tests).")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[0-9]{4}", a.season) or not re.fullmatch(r"[0-9]{1,2}", a.week):
        fail("season must match ^[0-9]{4}$ and week ^[0-9]{1,2}$", 2)
    season, week = int(a.season), int(a.week)
    if not 1 <= week <= 22:
        fail("week out of range", 2)
    if a.from_file:
        path = load_from_file(a.from_file, season, week)
        if not a.meta or not a.run_id:
            fail("from-file requires --meta and --run-id")
        try:
            meta = validate_meta(load_json_file(a.meta, "full_dist.meta.json"), a.run_id)
        except ExportError as e:
            fail(str(e))
        if a.upload:
            raw = load_live_slate_bytes()
            try:
                check_meta_slate_hash(meta, raw)
                check_against_live_slate(load_json_file(path, "full_dist.json"), parse_slate_bytes(raw), season, week)
            except ExportError as e:
                fail(str(e))
            upload(path)
        else:
            print("full-dist from-file validated; upload skipped (shadow)")
        return 0
    export(season, week, os.path.abspath(a.repo), a.football_root, a.postinact_root, os.path.abspath(a.out))
    if a.upload:
        if not a.run_id or not a.slate_sha256_file:
            fail("live export requires --run-id and --slate-sha256-file to write full_dist.meta.json")
        try:
            write_live_meta(default_meta_path(a.out), a.run_id, load_slate_sha256_file(a.slate_sha256_file))
        except ExportError as e:
            fail(str(e))
        upload(os.path.abspath(a.out))
    else:
        print("full-dist export written; upload skipped (shadow)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
