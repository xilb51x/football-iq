#!/usr/bin/env python3
"""Deterministic secret scan (Nov 21 2026). Fails (exit 1) if any file under PATH contains
 (a) the literal value of any credential in /workspace/.secrets (values never printed; only file + secret NAME), or
 (b) a well-known token pattern (GitHub gho_/ghp_/github_pat_, Netlify nfp_, private-key PEM, AWS, Slack, OpenAI-style sk-).
--values-only skips (b). --git: scan only files tracked by git in PATH (a repo checkout)."""
import os, re, subprocess, sys
SEC = "/workspace/.secrets"
PAT = re.compile(rb"(gh[opsu]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|nfp_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|xox[abp]-[0-9A-Za-z-]{20,}|sk-[A-Za-z0-9]{32,})")
def values():
    out = {}
    for n in os.listdir(SEC):
        p = os.path.join(SEC, n)
        if not os.path.isfile(p) or os.path.getsize(p) > 20000: continue
        raw = open(p, "rb").read()
        for line in raw.splitlines() or [raw]:
            if n.endswith((".env", ".envline")) and b"=" in line:
                k, v = line.split(b"=", 1)
                if b"INSTANCE" in k.upper(): continue   # NCB instance names are identifiers, not credentials
            else: v = line
            v = v.strip().strip(b'"').strip(b"'")
            if len(v) >= 16 and b"BEGIN" not in v: out[v] = n
        if b"PRIVATE KEY" in raw:
            body = b"".join(l for l in raw.splitlines() if l and not l.startswith(b"-----"))
            if len(body) > 40: out[body[10:50]] = n
    return out
def files(root, git):
    if git:
        for f in subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True).stdout.split(b"\0"):
            if f: yield os.path.join(root, f.decode())
    else:
        for d, _, fs in os.walk(root):
            for f in fs: yield os.path.join(d, f)
def main():
    a = sys.argv[1:]; root = a[0]; vals = values(); bad = 0; n = 0
    for f in files(root, "--git" in a):
        try:
            if os.path.getsize(f) > 300_000_000 or os.path.islink(f): continue
            b = open(f, "rb").read()
        except OSError: continue
        n += 1
        for v, name in vals.items():
            if v in b: print(f"SECRET VALUE of {name} found in {f}"); bad += 1
        if "--values-only" not in a:
            for m in PAT.finditer(b): print(f"TOKEN PATTERN {m.group(0)[:6].decode(errors='replace')}... in {f}"); bad += 1
    print(f"SECRET SCAN {'FAIL' if bad else 'OK'}: {n} files, {len(vals)} known secret values, {bad} hits")
    return 1 if bad else 0
if __name__ == "__main__": sys.exit(main())
