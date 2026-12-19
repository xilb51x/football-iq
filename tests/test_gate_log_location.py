"""Dec 18 2026: the Week 15 publish (run 50397697208) failed GATE VERIFY because gate.py wrote GATE_LOG.md into the build folder and
verify.py treats every .md there as user-facing ("gate log text in user-facing file"). The copy now goes to OUT/audit/."""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def test_gate_writes_its_copy_under_audit_not_the_build_root():
    src = open(os.path.join(ROOT, "football", "gate.py")).read()
    assert "os.path.join(OUT,'GATE_LOG.md'),'w')" not in src
    assert re.search(r"_AUD=os\.path\.join\(OUT,'audit'\)", src)
    assert "open(os.path.join(_AUD,'GATE_LOG.md'),'w')" in src
    assert "os.remove(os.path.join(OUT,'GATE_LOG.md'))" in src   # an old copy left in the folder is removed


def test_verify_md_check_does_not_see_the_audit_copy(tmp_path):
    vsrc = open(os.path.join(ROOT, "football", "verify.py")).read()
    m = re.search(r"for fn in glob\.glob\(f'\{OUT\}/(\*\.md)'\):", vsrc)
    assert m, "verify.py's user-facing .md check moved; re-check where the gate log copy goes"
    out = tmp_path / "week7_build"
    (out / "audit").mkdir(parents=True)
    (out / "audit" / "GATE_LOG.md").write_text("# GATE LOG\n- REMOVED X (00-1): Out\n")
    (out / "THRESHOLDS.md").write_text("- A 1 pass TD\n")
    hits = [fn for fn in glob.glob(f"{out}/{m.group(1)}") if "REMOVED" in open(fn).read()]
    assert hits == []
