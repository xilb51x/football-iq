#!/usr/bin/env python3
"""Tests for push_slate_netlify.py unchanged-path behavior (CTO review of PR #24). No Netlify calls:
blobs.mjs runs against BLOBS_MOCK_DIR."""
import hashlib, importlib.util, json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.abspath(os.path.join(HERE, "..", "football-deploy-box", "push_slate_netlify.py"))


def load():
    spec = importlib.util.spec_from_file_location("push_slate_netlify", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _slate():
    return {
        "generated_at": "2026-11-22T17:00:00+00:00",
        "season": 2026,
        "week": 12,
        "games": [{"game_id": "2026_12_MIN_SF", "kickoff_et": "2026-11-22T13:00:00-05:00", "frozen": False}],
        "lines": [{"game_id": "2026_12_MIN_SF", "player": "x", "stat": "pass yds"}],
    }


class TestUnchangedPath(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.repo = os.path.join(self.td, "repo")
        self.state_dir = os.path.join(self.td, "state")
        self.mock = os.path.join(self.td, "blobs")
        os.makedirs(os.path.join(self.repo, "dashboard", "data"))
        os.makedirs(self.state_dir)
        os.makedirs(os.path.join(self.mock, "football"))
        open(os.path.join(self.repo, "dashboard", "export_slate.py"), "w").write("raise SystemExit(0)\n")
        self.path = os.path.join(self.repo, "dashboard", "data", "slate.json")
        json.dump(_slate(), open(self.path, "w"))
        json.dump(_slate(), open(os.path.join(self.mock, "football", "slate.json"), "w"))
        self.old_env = {k: os.environ.get(k) for k in ("BLOBS_MOCK_DIR", "FIQ_NO_GIT", "SLATE_BYTES_SHA256_FILE")}
        os.environ["BLOBS_MOCK_DIR"] = self.mock
        os.environ["FIQ_NO_GIT"] = "1"
        os.environ.pop("SLATE_BYTES_SHA256_FILE", None)
        self.mod = load()
        self.mod.REPO = self.repo
        self.mod.STATE_DIR = self.state_dir
        self.mod.STATE = os.path.join(self.state_dir, "slate_hash.json")
        # Match the hash main() will compute after protect().
        d, _kept = self.mod.protect(_slate(), _slate())
        body = {k: v for k, v in d.items() if k != "generated_at"}
        h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        json.dump({"sha256": h}, open(self.mod.STATE, "w"))

    def tearDown(self):
        for k, v in self.old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.td, ignore_errors=True)

    def _run_main(self):
        old_argv = sys.argv
        sys.argv = ["push_slate_netlify.py"]
        try:
            self.mod.main()
        finally:
            sys.argv = old_argv

    def test_unchanged_path_makes_no_blobs_get_when_sha_file_unset(self):
        gets = []
        orig = self.mod.live_slate_raw

        def wrapped():
            gets.append(1)
            return orig()

        self.mod.live_slate_raw = wrapped
        try:
            self._run_main()
        finally:
            self.mod.live_slate_raw = orig
        # One GET for frozen-game protection; the unchanged path must not make another.
        self.assertEqual(len(gets), 1)
        self.assertFalse(os.path.isfile(os.path.join(self.td, "slate_bytes.sha256")))


if __name__ == "__main__":
    unittest.main()
