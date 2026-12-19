"""Dec 18 2026: run.sh copies every build file into the published week folder. Since #170 the build has an audit/ folder (gate log
copy), and shutil.copy crashed on it ("IsADirectoryError: week7_build/audit"), stopping the Week 15 publish after GATE VERIFY OK."""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_SH = os.path.join(HERE, "..", "football", "run.sh")


def _copy_block():
    s = open(RUN_SH).read()
    m = re.search(r"python - <<'PY'\n(import json,shutil,glob,os\nfin=.*?)\nPY\n", s, re.S)
    assert m, "run.sh copy block moved"
    return m.group(1)


def test_build_folder_with_audit_subfolder_copies_into_pub(tmp_path):
    out, pub = tmp_path / "week7_build", tmp_path / "week15"
    (out / "audit").mkdir(parents=True)
    pub.mkdir()
    (out / "THRESHOLDS.md").write_text("- A 1 pass TD\n")
    (out / "audit" / "GATE_LOG.md").write_text("# GATE LOG\n- REMOVED X\n")
    (out / "audit" / "gate_removed.csv").write_text("team,gsis_id,name,reason_group,reason\n")
    (pub / "audit").mkdir()
    (pub / "audit" / "GATE_LOG.md").write_text("old\n")          # a second run copies over an existing audit/ folder
    (pub / "post_inactives").mkdir()                                # kept, as before
    (tmp_path / "order.json").write_text(json.dumps({"events": [{"a": "SF", "h": "LAC", "final": False}]}))
    env = dict(os.environ, OUT=str(out), PUB=str(pub))
    r = subprocess.run([sys.executable, "-c", _copy_block()], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (pub / "THRESHOLDS.md").exists()
    assert (pub / "audit" / "GATE_LOG.md").read_text().startswith("# GATE LOG")
    assert (pub / "audit" / "gate_removed.csv").exists()
    assert (pub / "post_inactives").is_dir()
