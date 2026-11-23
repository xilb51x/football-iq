#!/usr/bin/env python3
"""Re-export the model's full prediction distribution into the dashboard Netlify bundle.

Called from the weekly (action=full) step of .github/workflows/football-publish.yml after the
slate is built. Not a box job and not invoked by the box scheduler.

Writes dashboard/web/full_dist.json and dashboard/netlify/lib/full_dist_data.json from that
week's frozen-run VOLUME_ALL.md + US.pkl (football metrics only; never betting data).
--deploy (live publish only) then deploys the checkout plus this export to Netlify production
so intake and the page stay on the current week. --no-deploy writes the files and stops
(shadow / verify / tests). The token is read from NETLIFY_AUTH_TOKEN or NETLIFY_TOKEN_FILE
and is never printed.
"""
from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys

SITE_ID = os.environ.get("NETLIFY_SITE_ID", "fd0a87e5-6bc5-4a22-8b14-43ff11b347e7")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))


def fail(msg: str, code: int = 1) -> None:
    print("FAIL publish_full_dist_bundle: " + msg)
    sys.exit(code)


def export_bundle(season: int, week: int, repo: str, football_root: str, postinact_root: str,
                  copy_to: str | None = None) -> dict:
    web = os.path.join(repo, "dashboard", "web", "full_dist.json")
    lib = os.path.join(repo, "dashboard", "netlify", "lib", "full_dist_data.json")
    script = os.path.join(repo, "dashboard", "full_dist.py")
    if not os.path.isfile(script):
        fail("dashboard/full_dist.py is missing")
    r = subprocess.run(
        [sys.executable, script, "--season", str(season), "--week", str(week),
         "--football-root", football_root, "--postinact-root", postinact_root, "--out", web],
        cwd=repo, capture_output=True, text=True,
    )
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode != 0:
        fail("full_dist.py exit %d" % r.returncode)
    try:
        dist = json.load(open(web))
    except Exception:
        fail("full_dist.json is not JSON")
    if int(dist.get("season") or 0) != int(season) or int(dist.get("week") or 0) != int(week):
        fail("export is season=%s week=%s, expected %s week %s" % (dist.get("season"), dist.get("week"), season, week))
    if not dist.get("lines"):
        fail("export for %s week %s has no lines" % (season, week))
    os.makedirs(os.path.dirname(lib), exist_ok=True)
    shutil.copyfile(web, lib)
    if copy_to:
        os.makedirs(copy_to, exist_ok=True)
        shutil.copyfile(web, os.path.join(copy_to, "full_dist.json"))
    print("FULL DIST BUNDLE OK: %s wk%s %d lines -> %s and %s" % (season, week, len(dist["lines"]), web, lib))
    return dist


def auth_token() -> str:
    t = (os.environ.get("NETLIFY_AUTH_TOKEN") or os.environ.get("NETLIFY_TOKEN") or "").strip()
    if t:
        return t
    path = os.environ.get("NETLIFY_TOKEN_FILE") or ""
    if path and os.path.isfile(path):
        try:
            return open(path, encoding="utf-8").read().strip()
        except OSError:
            return ""
    return ""


def deploy_bundle(repo: str, site: str, dry_run: bool = False) -> int:
    cmd = ["npx", "--yes", "netlify-cli", "deploy", "--prod", "--no-build",
           "--dir", "dashboard/web", "--functions", "dashboard/netlify/functions", "--site", site]
    if dry_run:
        print("DRY-RUN deploy: " + " ".join(cmd))
        return 0
    if not auth_token():
        fail("NETLIFY_AUTH_TOKEN / NETLIFY_TOKEN_FILE missing; not deploying a stale bundle")
    npm = subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=os.path.join(repo, "dashboard"),
                         capture_output=True, text=True)
    if npm.returncode != 0:
        sys.stderr.write(npm.stderr[-500:] if npm.stderr else "")
        fail("npm install in dashboard/ failed")
    env = os.environ.copy()
    env["NETLIFY_AUTH_TOKEN"] = auth_token()
    # token stays in env for the child; we never print it
    r = subprocess.run(cmd, cwd=repo, env=env)
    if r.returncode != 0:
        fail("netlify deploy exit %d" % r.returncode)
    print("FULL DIST DEPLOY OK")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Re-export full-dist into the dashboard bundle and optionally redeploy functions.")
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--week", type=int, required=True)
    ap.add_argument("--repo", default=os.environ.get("FIQ_REPO", REPO))
    ap.add_argument("--football-root", default=os.environ.get("FOOTBALL_ROOT", "/workspace/football"))
    ap.add_argument("--postinact-root", default=os.environ.get("FOOTBALL_POSTINACT", "/workspace/football_postinact"))
    ap.add_argument("--copy-to", default=os.environ.get("FULL_DIST_COPY_TO", ""),
                    help="Optional folder to also copy full_dist.json into (workflow artifact).")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--deploy", action="store_true", help="Redeploy Netlify production (live weekly publish only).")
    g.add_argument("--no-deploy", action="store_true", help="Write the bundle only (shadow / tests).")
    ap.add_argument("--dry-run-deploy", action="store_true", help="Print the deploy command; do not call Netlify.")
    a = ap.parse_args(argv)
    export_bundle(a.season, a.week, os.path.abspath(a.repo), a.football_root, a.postinact_root,
                  copy_to=(a.copy_to or None))
    if a.deploy or a.dry_run_deploy:
        return deploy_bundle(os.path.abspath(a.repo), SITE_ID, dry_run=a.dry_run_deploy)
    print("full-dist bundle written; deploy skipped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
