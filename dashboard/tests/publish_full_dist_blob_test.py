#!/usr/bin/env python3
"""Tests for the weekly full-dist Blobs upload (CTO review of PR #23). No Netlify calls, no network:
blobs.mjs runs against BLOBS_MOCK_DIR. Also checks the workflow never deploys the site and never puts inputs in run:."""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
BOX = os.path.join(HERE, "..", "football-deploy-box")
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, BOX)
import publish_full_dist_blob as P
sys.path.insert(0, os.path.join(HERE, ".."))
from tests.full_dist_test import VOL

WF = os.path.join(ROOT, ".github", "workflows", "football-publish.yml")


def _week_tree(td, week=12):
    foot = os.path.join(td, "football")
    os.makedirs(os.path.join(foot, f"week{week}"))
    open(os.path.join(foot, f"week{week}", "VOLUME_ALL.md"), "w").write(VOL)
    repo = os.path.join(td, "repo")
    os.makedirs(os.path.join(repo, "dashboard"))
    shutil.copy(os.path.join(HERE, "..", "full_dist.py"), os.path.join(repo, "dashboard", "full_dist.py"))
    return foot, repo


def _good(week=12):
    return {"season": 2026, "week": week, "lines": [
        {"line_id": f"2026_{week:02d}_MIN_SF|dist|MIN|aaron-jones|rush yds", "game_id": f"2026_{week:02d}_MIN_SF"}]}


class TestValidate(unittest.TestCase):
    def test_good_export_passes(self):
        P.validate_export(_good(), 2026, 12)

    def test_rejects(self):
        g = _good()
        bad = {
            "not a dict": [g],
            "lines dict": {**g, "lines": {"a": 1}},
            "lines string": {**g, "lines": "abc"},
            "lines empty": {**g, "lines": []},
            "no week": {k: v for k, v in g.items() if k != "week"},
            "wrong week": {**g, "week": 11},
            "wrong season": {**g, "season": 2025},
            "non-dist line_id": {**g, "lines": g["lines"] + [{"line_id": "2026_12_MIN_SF|test|001", "game_id": "2026_12_MIN_SF"}]},
            "line_id missing": {**g, "lines": g["lines"] + [{"game_id": "2026_12_MIN_SF"}]},
            "game_id other week": {**g, "lines": g["lines"] + [{"line_id": "2026_02_MIN_SF|dist|x|y|z", "game_id": "2026_02_MIN_SF"}]},
            "game_id week 1 vs 12 prefix": {**g, "lines": g["lines"] + [{"line_id": "x|dist|y", "game_id": "2026_1_MIN_SF"}]},
            "line not object": {**g, "lines": g["lines"] + ["x"]},
        }
        for name, d in bad.items():
            with self.subTest(name), self.assertRaises(P.ExportError):
                P.validate_export(d, 2026, 12)

    def test_rejects_non_int_season_week(self):
        # int() would accept 11.5, "12", and True; the JS check (and this) does not.
        g = _good()
        bad = {
            "week float": {**g, "week": 12.5},
            "week string": {**g, "week": "12"},
            "week bool": {**g, "week": True},
            "season float": {**g, "season": 2026.0},
            "season string": {**g, "season": "2026"},
            "season bool": {**g, "season": False},
        }
        for name, d in bad.items():
            with self.subTest(name), self.assertRaises(P.ExportError):
                P.validate_export(d, 2026, 12)


class TestExportAndUpload(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.mock = os.path.join(self.td, "blobs")
        os.environ["BLOBS_MOCK_DIR"] = self.mock

    def tearDown(self):
        os.environ.pop("BLOBS_MOCK_DIR", None)
        shutil.rmtree(self.td, ignore_errors=True)

    def _blob(self):
        p = os.path.join(self.mock, "football", "full_dist.json")
        return json.load(open(p)) if os.path.isfile(p) else None

    def test_export_writes_only_the_out_file(self):
        foot, repo = _week_tree(self.td, 12)
        out = os.path.join(self.td, "out", "full_dist.json")
        dist = P.export(2026, 12, repo, foot, os.path.join(self.td, "missing"), out)
        self.assertEqual((dist["season"], dist["week"]), (2026, 12))
        self.assertTrue(os.path.isfile(out))
        self.assertFalse(os.path.exists(os.path.join(repo, "dashboard", "web")))
        self.assertFalse(os.path.exists(os.path.join(repo, "dashboard", "netlify")))

    def test_export_fails_when_week_has_no_artifacts(self):
        foot, repo = _week_tree(self.td, 11)
        with self.assertRaises(SystemExit) as ctx:
            P.export(2026, 12, repo, foot, os.path.join(self.td, "missing"), os.path.join(self.td, "o.json"))
        self.assertEqual(ctx.exception.code, 1)

    def test_upload_is_repeatable(self):
        foot, repo = _week_tree(self.td, 12)
        args = ["--season", "2026", "--week", "12", "--repo", repo, "--football-root", foot,
                "--postinact-root", os.path.join(self.td, "missing"), "--out", os.path.join(self.td, "out", "fd.json")]
        self.assertEqual(P.main(args + ["--upload"]), 0)
        self.assertEqual(self._blob()["week"], 12)
        self.assertEqual(P.upload(os.path.join(self.td, "out", "fd.json")), "unchanged")   # rerun: no-op
        self.assertEqual(P.main(args + ["--upload"]), 0)                                    # full rerun: still ok
        self.assertEqual(self._blob()["week"], 12)

    def test_upload_replaces_last_weeks_blob(self):
        os.makedirs(os.path.join(self.mock, "football"))
        json.dump(_good(11), open(os.path.join(self.mock, "football", "full_dist.json"), "w"))
        foot, repo = _week_tree(self.td, 12)
        out = os.path.join(self.td, "fd.json")
        P.export(2026, 12, repo, foot, os.path.join(self.td, "missing"), out)
        self.assertEqual(P.upload(out), "uploaded")
        self.assertEqual(self._blob()["week"], 12)

    def test_no_upload_leaves_blobs_alone(self):
        foot, repo = _week_tree(self.td, 12)
        rc = P.main(["--season", "2026", "--week", "12", "--repo", repo, "--football-root", foot,
                     "--postinact-root", os.path.join(self.td, "missing"), "--out", os.path.join(self.td, "fd.json"), "--no-upload"])
        self.assertEqual(rc, 0)
        self.assertIsNone(self._blob())

    def test_live_upload_without_token_file_fails_closed(self):
        os.environ.pop("BLOBS_MOCK_DIR", None)
        old = os.environ.pop("NETLIFY_TOKEN_FILE", None)
        try:
            p = os.path.join(self.td, "x.json"); json.dump(_good(), open(p, "w"))
            with self.assertRaises(SystemExit):
                P.upload(p)
        finally:
            if old is not None:
                os.environ["NETLIFY_TOKEN_FILE"] = old

    def test_bad_inputs_rejected(self):
        for s, w in (("2026;id", "12"), ("2026", "12; echo x"), ("26", "1"), ("2026", "123"), ("2026", "0")):
            with self.subTest((s, w)), self.assertRaises(SystemExit) as ctx:
                P.main(["--season", s, "--week", w, "--no-upload"])
            self.assertEqual(ctx.exception.code, 2)


class TestWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = open(WF).read()

    def test_no_site_deploy_and_no_cli(self):
        for bad in ("netlify deploy", "netlify-cli", "npx ", "npm install"):
            self.assertNotIn(bad, self.text, bad)
        self.assertIn("npm ci", self.text)

    def test_no_inputs_expanded_inside_run_blocks(self):
        import yaml
        wf = yaml.safe_load(self.text)
        for step in wf["jobs"]["publish"]["steps"]:
            run = step.get("run") or ""
            self.assertNotRegex(run, r"\$\{\{", f"expression inside run: of step {step.get('name')}")

    def test_inputs_validated(self):
        for rx in ("^[0-9]{4}$", "^[0-9]{1,2}$"):
            self.assertIn(rx, self.text)

    def test_token_only_on_live(self):
        import yaml
        wf = yaml.safe_load(self.text)
        for step in wf["jobs"]["publish"]["steps"]:
            for k, v in (step.get("env") or {}).items():
                if "secrets.NETLIFY_TOKEN" in str(v):
                    self.assertIn("vars.FOOTBALL_PUBLISH_LIVE == 'true' &&", str(v), f"{step.get('name')}:{k}")

    def test_lockfile_pins_blobs_client(self):
        lock = json.load(open(os.path.join(BOX, "package-lock.json")))
        pkg = json.load(open(os.path.join(BOX, "package.json")))
        ver = pkg["dependencies"]["@netlify/blobs"]
        self.assertRegex(ver, r"^[0-9]+\.[0-9]+\.[0-9]+$")
        self.assertEqual(lock["packages"]["node_modules/@netlify/blobs"]["version"], ver)

    def test_full_dist_action_retry_and_token_cleanup(self):
        import yaml
        wf = yaml.safe_load(self.text)
        steps = wf["jobs"]["publish"]["steps"]
        validate = next(s for s in steps if s.get("name") == "Validate inputs")
        self.assertIn("full|window|push|verify|full_dist", validate["run"])
        self.assertIn("full | window | push | verify | full_dist", self.text)
        pub = next(s for s in steps if s.get("id") == "publish")
        self.assertIn("inputs.action != 'full_dist'", str(pub.get("if")))
        self.assertIn('trap \'rm -f "$RUNNER_TEMP/netlify_token"\' EXIT', pub["run"])
        fd = next(s for s in steps if s.get("id") == "fulldist")
        self.assertIn("inputs.action == 'full_dist'", str(fd.get("if")))
        self.assertIn("for i in 1 2 3", fd["run"])
        self.assertIn("i * 15", fd["run"])
        mark = next(s for s in steps if s.get("name") == "Mark full-dist done in NCB load_log")
        self.assertIn("env.SHADOW == ''", str(mark.get("if")))

    def test_no_static_full_dist_file_or_fetch(self):
        app = open(os.path.join(ROOT, "dashboard", "web", "app.js"), encoding="utf-8").read()
        self.assertNotIn("ensureFullDist", app)
        self.assertNotIn('getJSON("full_dist.json")', app)
        doc = open(os.path.join(ROOT, "dashboard", "full_dist.py"), encoding="utf-8").read()
        self.assertNotIn("dashboard/web/full_dist.json", doc)


if __name__ == "__main__":
    unittest.main()
