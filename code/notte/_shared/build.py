#!/usr/bin/env python3
"""Build code/notte/<function>/main.py = code/notte/_src/<function>.py with _shared/helpers.py pasted at the #@@HELPERS@@ marker.
Notte deploys ONE file per function, so every main.py is self-contained. Edit _src/ or _shared/, then run:
    python3 code/notte/_shared/build.py          (from the repo root)   --check  : fail if a main.py is out of date
Also checks the Notte sandbox rules on the result: no `import os`, no `os.`, no threading, no lambda, no item `+=`,
and (v1.1) no quoted "row_key" key or "window": key anywhere (NCB has neither column)."""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
helpers = (ROOT / "_shared" / "helpers.py").read_text()
bad_re = re.compile(r"^\s*(import os\b|from os\b)|\bos\.(environ|getenv|path|system)|\bimport threading\b|\blambda\b|\bsubprocess\b", re.M)
check = "--check" in sys.argv
rc = 0
for src in sorted((ROOT / "_src").glob("*.py")):
    body = src.read_text()
    assert "#@@HELPERS@@" in body, f"{src.name}: missing #@@HELPERS@@ marker"
    out = body.replace("#@@HELPERS@@", helpers.rstrip("\n"))
    if "#@@MFCONFIG@@" in out:   # football-market-flags: thresholds JSON pasted in so the single deployed file carries its config
        out = out.replace("#@@MFCONFIG@@", (ROOT / "_shared" / "market_flags_config.json").read_text().strip())
    hits = [m.group(0) for m in bad_re.finditer(out)]
    if hits:
        print(f"FAIL {src.stem}: Notte-blocked constructs {hits}"); rc = 1
    aug = re.compile(r"^[\t ]*[A-Za-z_][\w.]*\[[^\]]+\]\s*\+=")
    aughits = [f"L{i}: {ln.strip()}" for i, ln in enumerate(out.splitlines(), 1)
               if aug.search(ln) and not ln.lstrip().startswith("#")]
    if aughits:
        print(f"FAIL {src.stem}: item += (Notte rejects this) {aughits}"); rc = 1
    keyhits = re.findall(r"[\"']row_key[\"']|[\"']window[\"']\s*:", out)
    if keyhits:
        print(f"FAIL {src.stem}: NCB has no row_key / window column (v1.1) {keyhits}"); rc = 1
    compile(out, src.stem, "exec")
    dst = ROOT / src.stem / "main.py"
    dst.parent.mkdir(exist_ok=True)
    if check:
        if not dst.exists() or dst.read_text() != out:
            print(f"OUT OF DATE {dst}"); rc = 1
    else:
        dst.write_text(out); print(f"built {dst.relative_to(ROOT.parents[1])}")
sys.exit(rc)
