#!/usr/bin/env python3
"""Tests for the weekly full-dist re-export script. No Netlify calls, no network."""
import json, os, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
BOX = os.path.join(HERE, "..", "football-deploy-box")
sys.path.insert(0, BOX)
import publish_full_dist_bundle as P
sys.path.insert(0, os.path.join(HERE, ".."))
from tests.full_dist_test import VOL


def _week_tree(td, week=12):
    foot = os.path.join(td, "football")
    week_dir = os.path.join(foot, f"week{week}")
    os.makedirs(week_dir)
    open(os.path.join(week_dir, "VOLUME_ALL.md"), "w").write(VOL)
    repo = os.path.join(td, "repo")
    for sub in ("dashboard/web", "dashboard/netlify/lib", "dashboard/football-deploy-box"):
        os.makedirs(os.path.join(repo, sub))
    shutil.copy(os.path.join(HERE, "..", "full_dist.py"), os.path.join(repo, "dashboard", "full_dist.py"))
    return foot, repo


class TestPublishFullDistBundle(unittest.TestCase):
    def test_export_writes_both_bundle_files_for_the_requested_week(self):
        with tempfile.TemporaryDirectory() as td:
            foot, repo = _week_tree(td, 12)
            art = os.path.join(td, "out")
            dist = P.export_bundle(2026, 12, repo, foot, os.path.join(td, "missing"), copy_to=art)
            self.assertEqual(dist["season"], 2026)
            self.assertEqual(dist["week"], 12)
            self.assertGreater(len(dist["lines"]), 0)
            web = json.load(open(os.path.join(repo, "dashboard", "web", "full_dist.json")))
            lib = json.load(open(os.path.join(repo, "dashboard", "netlify", "lib", "full_dist_data.json")))
            self.assertEqual(web["week"], 12)
            self.assertEqual(lib["week"], 12)
            self.assertEqual(web["lines"], lib["lines"])
            self.assertTrue(os.path.isfile(os.path.join(art, "full_dist.json")))

    def test_export_fails_when_week_has_no_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            foot, repo = _week_tree(td, 11)
            with self.assertRaises(SystemExit) as ctx:
                P.export_bundle(2026, 12, repo, foot, os.path.join(td, "missing"))
            self.assertEqual(ctx.exception.code, 1)

    def test_dry_run_deploy_prints_command_and_does_not_need_a_token(self):
        with tempfile.TemporaryDirectory() as td:
            foot, repo = _week_tree(td, 12)
            rc = P.main(["--season", "2026", "--week", "12", "--repo", repo,
                         "--football-root", foot, "--postinact-root", os.path.join(td, "missing"),
                         "--dry-run-deploy"])
            self.assertEqual(rc, 0)

    def test_deploy_without_token_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            foot, repo = _week_tree(td, 12)
            env = os.environ.copy()
            for k in ("NETLIFY_AUTH_TOKEN", "NETLIFY_TOKEN", "NETLIFY_TOKEN_FILE"):
                env.pop(k, None)
            # call deploy_bundle after export, with env cleared
            P.export_bundle(2026, 12, repo, foot, os.path.join(td, "missing"))
            old = {k: os.environ.pop(k) for k in list(os.environ) if k in ("NETLIFY_AUTH_TOKEN", "NETLIFY_TOKEN", "NETLIFY_TOKEN_FILE")}
            try:
                with self.assertRaises(SystemExit):
                    P.deploy_bundle(repo, P.SITE_ID, dry_run=False)
            finally:
                os.environ.update(old)


if __name__ == "__main__":
    unittest.main()
