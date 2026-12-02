#!/usr/bin/env python3
"""Tests for the weekly full-dist Blobs upload (CTO review of PR #23). No Netlify calls, no network:
blobs.mjs runs against BLOBS_MOCK_DIR. Also checks the workflow never deploys the site and never puts inputs in run:."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, unittest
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


def _good(week=12, generated_at_et=None, generated_at=None):
    d = {"season": 2026, "week": week, "lines": [
        {"line_id": f"2026_{week:02d}_MIN_SF|dist|MIN|aaron-jones|rush yds", "game_id": f"2026_{week:02d}_MIN_SF"}]}
    if generated_at_et is not None:
        d["generated_at_et"] = generated_at_et
    if generated_at is not None:
        d["generated_at"] = generated_at
    return d


def _slate(season=2026, week=12, generated_at="2026-11-22T17:00:00+00:00"):
    return {"season": season, "week": week, "generated_at": generated_at, "games": [], "lines": []}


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
        sha = os.path.join(self.td, "slate.sha256")
        open(sha, "w").write("a" * 64 + "\n")
        args = ["--season", "2026", "--week", "12", "--repo", repo, "--football-root", foot,
                "--postinact-root", os.path.join(self.td, "missing"), "--out", os.path.join(self.td, "out", "fd.json"),
                "--run-id", "123456789", "--slate-sha256-file", sha]
        self.assertEqual(P.main(args + ["--upload"]), 0)
        self.assertEqual(self._blob()["week"], 12)
        meta = json.load(open(os.path.join(self.td, "out", "full_dist.meta.json")))
        self.assertEqual(meta, {"live": True, "run_id": "123456789", "slate_sha256": "a" * 64})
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


class TestFreshness(unittest.TestCase):
    def test_accepts_export_not_older_than_slate(self):
        dist = _good(generated_at_et="2026-11-22T12:00:00")  # EST = 17:00 UTC
        P.check_against_live_slate(dist, _slate(generated_at="2026-11-22T17:00:00+00:00"), 2026, 12)
        P.check_against_live_slate(dist, _slate(generated_at="2026-11-22T16:59:00+00:00"), 2026, 12)

    def test_refuses_older_export(self):
        dist = _good(generated_at_et="2026-11-22T12:00:00")
        with self.assertRaises(P.ExportError) as ctx:
            P.check_against_live_slate(dist, _slate(generated_at="2026-11-22T17:00:01+00:00"), 2026, 12)
        self.assertIn("older than live slate", str(ctx.exception))

    def test_refuses_season_or_week_mismatch(self):
        dist = _good(generated_at_et="2026-11-22T18:00:00")
        with self.assertRaises(P.ExportError):
            P.check_against_live_slate(dist, _slate(season=2025), 2026, 12)
        with self.assertRaises(P.ExportError):
            P.check_against_live_slate(dist, _slate(week=11), 2026, 12)
        with self.assertRaises(P.ExportError):
            P.check_against_live_slate(dist, _slate(), 2026, 11)

    def test_refuses_missing_generated_at(self):
        with self.assertRaises(P.ExportError) as ctx:
            P.check_against_live_slate(_good(), _slate(), 2026, 12)
        self.assertIn("generated_at", str(ctx.exception))

    def test_prefers_generated_at_over_et(self):
        dist = _good(generated_at="2026-11-22T18:00:00+00:00", generated_at_et="2026-11-22T01:00:00")
        P.check_against_live_slate(dist, _slate(generated_at="2026-11-22T17:00:00+00:00"), 2026, 12)


class TestFromFile(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.mock = os.path.join(self.td, "blobs")
        os.environ["BLOBS_MOCK_DIR"] = self.mock

    def tearDown(self):
        os.environ.pop("BLOBS_MOCK_DIR", None)
        shutil.rmtree(self.td, ignore_errors=True)

    def _write(self, dist, name="full_dist.json"):
        path = os.path.join(self.td, name)
        json.dump(dist, open(path, "w"))
        return path

    def _put_slate(self, slate):
        os.makedirs(os.path.join(self.mock, "football"), exist_ok=True)
        path = os.path.join(self.mock, "football", "slate.json")
        json.dump(slate, open(path, "w"))
        return open(path, "rb").read()

    def _write_meta(self, run_id="123456789", live=True, slate_bytes=b"", slate_sha256=None, name="full_dist.meta.json"):
        if slate_sha256 is None:
            slate_sha256 = hashlib.sha256(slate_bytes).hexdigest()
        path = os.path.join(self.td, name)
        json.dump({"live": live, "run_id": run_id, "slate_sha256": slate_sha256}, open(path, "w"))
        return path

    def _from_file_args(self, path, meta, run_id="123456789", flag="--upload"):
        return ["--season", "2026", "--week", "12", "--from-file", path, "--meta", meta, "--run-id", run_id, flag]

    def _blob(self):
        p = os.path.join(self.mock, "football", "full_dist.json")
        return json.load(open(p)) if os.path.isfile(p) else None

    def test_from_file_no_upload_does_not_rebuild(self):
        path = self._write(_good(generated_at_et="2026-11-22T18:00:00"))
        meta = self._write_meta(slate_sha256="b" * 64)
        rc = P.main(self._from_file_args(path, meta, flag="--no-upload") +
                    ["--football-root", os.path.join(self.td, "missing-football"),
                     "--repo", os.path.join(self.td, "missing-repo")])
        self.assertEqual(rc, 0)
        self.assertIsNone(self._blob())
        self.assertFalse(os.path.isdir(os.path.join(self.td, "missing-football")))

    def test_from_file_upload_ok_when_fresh(self):
        path = self._write(_good(generated_at_et="2026-11-22T13:00:00"))  # EST = 18:00 UTC
        raw = self._put_slate(_slate(generated_at="2026-11-22T17:00:00+00:00"))
        meta = self._write_meta(slate_bytes=raw)
        self.assertEqual(P.main(self._from_file_args(path, meta)), 0)
        self.assertEqual(self._blob()["week"], 12)

    def test_from_file_upload_refuses_older_than_slate(self):
        path = self._write(_good(generated_at_et="2026-11-22T12:00:00"))  # EST = 17:00 UTC
        raw = self._put_slate(_slate(generated_at="2026-11-22T18:00:00+00:00"))
        meta = self._write_meta(slate_bytes=raw)
        with self.assertRaises(SystemExit):
            P.main(self._from_file_args(path, meta))
        self.assertIsNone(self._blob())

    def test_from_file_upload_refuses_week_mismatch_vs_slate(self):
        path = self._write(_good(week=12, generated_at_et="2026-11-22T18:00:00"))
        raw = self._put_slate(_slate(week=11, generated_at="2026-11-22T17:00:00+00:00"))
        meta = self._write_meta(slate_bytes=raw)
        with self.assertRaises(SystemExit):
            P.main(self._from_file_args(path, meta))
        self.assertIsNone(self._blob())

    def test_from_file_upload_refuses_shadow_meta(self):
        path = self._write(_good(generated_at_et="2026-11-22T13:00:00"))
        raw = self._put_slate(_slate(generated_at="2026-11-22T17:00:00+00:00"))
        meta = self._write_meta(live=False, slate_bytes=raw)
        with self.assertRaises(SystemExit):
            P.main(self._from_file_args(path, meta))
        self.assertIsNone(self._blob())

    def test_from_file_upload_refuses_run_id_mismatch(self):
        path = self._write(_good(generated_at_et="2026-11-22T13:00:00"))
        raw = self._put_slate(_slate(generated_at="2026-11-22T17:00:00+00:00"))
        meta = self._write_meta(run_id="111", slate_bytes=raw)
        with self.assertRaises(SystemExit):
            P.main(self._from_file_args(path, meta, run_id="222"))
        self.assertIsNone(self._blob())

    def test_from_file_upload_refuses_slate_hash_mismatch(self):
        path = self._write(_good(generated_at_et="2026-11-22T13:00:00"))
        raw = self._put_slate(_slate(generated_at="2026-11-22T17:00:00+00:00"))
        meta = self._write_meta(slate_bytes=raw + b"x")
        with self.assertRaises(SystemExit):
            P.main(self._from_file_args(path, meta))
        self.assertIsNone(self._blob())

    def test_from_file_wrong_week_fails_without_rebuild(self):
        path = self._write(_good(week=11, generated_at_et="2026-11-22T18:00:00"))
        with self.assertRaises(SystemExit):
            P.main(["--season", "2026", "--week", "12", "--from-file", path, "--no-upload",
                    "--football-root", os.path.join(self.td, "missing-football")])
        self.assertFalse(os.path.isdir(os.path.join(self.td, "missing-football")))

    def test_from_file_missing_fails(self):
        with self.assertRaises(SystemExit):
            P.main(["--season", "2026", "--week", "12", "--from-file", os.path.join(self.td, "nope.json"), "--no-upload"])

    def test_from_file_upload_without_live_slate_fails_closed(self):
        path = self._write(_good(generated_at_et="2026-11-22T18:00:00"))
        os.makedirs(os.path.join(self.mock, "football"), exist_ok=True)
        with self.assertRaises(SystemExit):
            P.main(["--season", "2026", "--week", "12", "--from-file", path, "--upload"])
        self.assertIsNone(self._blob())


class TestSourceRun(unittest.TestCase):
    def _ok(self, **over):
        info = {"workflowName": "football-publish", "event": "workflow_dispatch", "headBranch": "main"}
        info.update(over)
        return info

    def test_accepts_main_workflow_dispatch(self):
        P.check_source_run(self._ok())
        P.check_source_run(self._ok(conclusion="failure"))  # failed source runs stay allowed

    def test_refuses_wrong_branch(self):
        with self.assertRaises(P.ExportError) as ctx:
            P.check_source_run(self._ok(headBranch="cto-followup-full-dist"))
        self.assertIn("not main", str(ctx.exception))

    def test_refuses_wrong_event(self):
        with self.assertRaises(P.ExportError) as ctx:
            P.check_source_run(self._ok(event="push"))
        self.assertIn("not workflow_dispatch", str(ctx.exception))

    def test_refuses_wrong_workflow(self):
        with self.assertRaises(P.ExportError):
            P.check_source_run(self._ok(workflowName="notte-usage-check"))

    def test_check_source_run_cli(self):
        td = tempfile.mkdtemp()
        try:
            good = os.path.join(td, "ok.json")
            bad = os.path.join(td, "bad.json")
            json.dump(self._ok(conclusion="failure"), open(good, "w"))
            json.dump(self._ok(event="pull_request"), open(bad, "w"))
            self.assertEqual(P.main(["--check-source-run", good]), 0)
            with self.assertRaises(SystemExit):
                P.main(["--check-source-run", bad])
        finally:
            shutil.rmtree(td, ignore_errors=True)


class TestMeta(unittest.TestCase):
    def test_write_and_validate_live_meta(self):
        td = tempfile.mkdtemp()
        try:
            raw = b'{"season":2026}'
            path = os.path.join(td, "full_dist.meta.json")
            meta = P.write_live_meta(path, "123456789", hashlib.sha256(raw).hexdigest())
            self.assertEqual(meta["live"], True)
            self.assertEqual(meta["run_id"], "123456789")
            self.assertEqual(meta["slate_sha256"], hashlib.sha256(raw).hexdigest())
            P.validate_meta(json.load(open(path)), "123456789")
            P.check_meta_slate_hash(meta, raw)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_validate_meta_rejects_shadow_run_id_and_hash(self):
        raw = b"slate-bytes"
        good = {"live": True, "run_id": "99", "slate_sha256": hashlib.sha256(raw).hexdigest()}
        P.validate_meta(good, "99")
        with self.assertRaises(P.ExportError) as ctx:
            P.validate_meta({**good, "live": False}, "99")
        self.assertIn("meta.live is not true", str(ctx.exception))
        with self.assertRaises(P.ExportError) as ctx:
            P.validate_meta({**good, "run_id": "88"}, "99")
        self.assertIn("does not match the source run", str(ctx.exception))
        with self.assertRaises(P.ExportError) as ctx:
            P.check_meta_slate_hash(good, raw + b"nope")
        self.assertIn("does not match the live slate.json blob", str(ctx.exception))


class TestWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = open(WF).read()

    def test_no_site_deploy_and_no_cli(self):
        for bad in ("netlify deploy", "netlify-cli", "npx ", "npm install"):
            self.assertNotIn(bad, self.text, bad)
        self.assertIn("npm ci", self.text)

    def _jobs(self):
        import yaml
        return yaml.safe_load(self.text)["jobs"]

    def test_no_inputs_expanded_inside_run_blocks(self):
        for job_name, job in self._jobs().items():
            for step in job["steps"]:
                run = step.get("run") or ""
                self.assertNotRegex(run, r"\$\{\{", f"expression inside run: of {job_name}/{step.get('name')}")

    def test_inputs_validated(self):
        for rx in ("^[0-9]{4}$", "^[0-9]{1,2}$", "^[0-9]{1,20}$"):
            self.assertIn(rx, self.text)

    def test_token_only_on_live(self):
        for job_name, job in self._jobs().items():
            for step in job["steps"]:
                for k, v in (step.get("env") or {}).items():
                    if "secrets.NETLIFY_TOKEN" in str(v):
                        self.assertIn("vars.FOOTBALL_PUBLISH_LIVE == 'true' &&", str(v), f"{job_name}/{step.get('name')}:{k}")

    def test_lockfile_pins_blobs_client(self):
        lock = json.load(open(os.path.join(BOX, "package-lock.json")))
        pkg = json.load(open(os.path.join(BOX, "package.json")))
        ver = pkg["dependencies"]["@netlify/blobs"]
        self.assertRegex(ver, r"^[0-9]+\.[0-9]+\.[0-9]+$")
        self.assertEqual(lock["packages"]["node_modules/@netlify/blobs"]["version"], ver)

    def test_full_dist_action_retry_and_token_cleanup(self):
        jobs = self._jobs()
        steps = jobs["publish"]["steps"]
        validate = next(s for s in steps if s.get("name") == "Validate inputs")
        self.assertIn("full|window|push|verify|full_dist", validate["run"])
        self.assertIn("full | window | push | verify | full_dist", self.text)
        self.assertIn("inputs.action != 'full_dist'", str(jobs["publish"].get("if")))
        pub = next(s for s in steps if s.get("id") == "publish")
        self.assertIn('trap \'rm -f "$RUNNER_TEMP/netlify_token"\' EXIT', pub["run"])
        fd = next(s for s in steps if s.get("id") == "fulldist")
        self.assertIn("inputs.action == 'full'", str(fd.get("if")))
        self.assertNotIn("full_dist", str(fd.get("if")))
        self.assertIn("for i in 1 2 3", fd["run"])
        self.assertIn("i * 15", fd["run"])
        self.assertIn("/tmp/out/full_dist.json", self.text)
        art = next(s for s in steps if str(s.get("uses", "")).startswith("actions/upload-artifact"))
        self.assertEqual(art.get("with", {}).get("path"), "/tmp/out")
        mark = next(s for s in steps if s.get("name") == "Mark full-dist done in NCB load_log")
        self.assertIn("env.SHADOW == ''", str(mark.get("if")))

    def test_full_dist_job_uses_run_artifact_not_bundle(self):
        jobs = self._jobs()
        # Window runs restore the week snapshot with gh run list/download (box/publish_runner.sh), which needs actions:read.
        self.assertEqual(jobs["publish"]["permissions"], {"contents": "read", "actions": "read"})
        fd = jobs["full_dist"]
        self.assertEqual(fd["permissions"], {"contents": "read", "actions": "read"})
        self.assertIn("inputs.action == 'full_dist'", str(fd.get("if")))
        self.assertEqual(str(fd["env"].get("IN_RUN_ID")), "${{ inputs.run_id }}")
        runs = "\n".join(s.get("run") or "" for s in fd["steps"])
        self.assertIn("gh run download", runs)
        self.assertIn("--from-file", runs)
        self.assertIn("$IN_RUN_ID", runs)
        self.assertIn("for i in 1 2 3", runs)
        self.assertNotIn("football-inputs-latest", runs)
        self.assertNotIn("gh release download", runs)
        self.assertNotIn("full_dist.py", runs)
        self.assertIn("run_id is required and must be digits only", runs)
        self.assertIn("--check-source-run", runs)
        self.assertIn("workflowName,event,headBranch", runs)
        self.assertNotIn("conclusion", runs)
        self.assertIn("full_dist.meta.json", runs)
        self.assertIn("--meta", runs)
        mark = next(s for s in fd["steps"] if s.get("name") == "Mark full-dist done in NCB load_log")
        self.assertIn("env.SHADOW == ''", str(mark.get("if")))
        pub_runs = "\n".join(s.get("run") or "" for s in jobs["publish"]["steps"])
        self.assertIn("SLATE_BYTES_SHA256_FILE=/tmp/out/slate_bytes.sha256", pub_runs)
        self.assertIn("--slate-sha256-file", pub_runs)
        self.assertIn("/tmp/out/full_dist.meta.json", self.text)

    def test_no_static_full_dist_file_or_fetch(self):
        app = open(os.path.join(ROOT, "dashboard", "web", "app.js"), encoding="utf-8").read()
        self.assertNotIn("ensureFullDist", app)
        self.assertNotIn("mergeFullDist", app)
        self.assertNotIn('getJSON("full_dist.json")', app)
        doc = open(os.path.join(ROOT, "dashboard", "full_dist.py"), encoding="utf-8").read()
        self.assertNotIn("dashboard/web/full_dist.json", doc)


if __name__ == "__main__":
    unittest.main()
