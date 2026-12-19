#!/usr/bin/env python3
"""Count write-up math-check failures (v1.0, Dec 18 2026, P0 item 1). Read-only, football numbers only, never prints secrets.

A player line fails the math check when its WHY.json record has math.flag set:
  "break" = the write-up shows "Math doesn't add up yet"
  "gap"   = the write-up shows "Some steps have no number yet"

  python3 tools/writeup_math_count.py --why week15/WHY.json [--why week15/pre_inactives/WHY.json ...]
  python3 tools/writeup_math_count.py --rebuild week15 --out /tmp/after   # rebuild WHY.json from the build files with THIS code, then count
  add --json out.json for a machine-readable copy, --samples N to print N example summaries per (flag, stat).
Exit 0 always unless --fail-on-any is given and any line fails.
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
VERSION = "writeup_math_count v1.4"   # v1.4: --dump-fails N prints the failing lines' numbers and steps


def ends_at_published(r):
    """True when the step-by-step chain shows the published prediction (v1.1): the line must END at its exact published number."""
    p = r.get("prediction")
    lines = (r.get("chain") or {}).get("lines") or []
    if p is None or not lines:
        return True   # no chain to check (counted by the math flag instead)
    try:
        pv = int(round(float(p))) if float(p).is_integer() else float(p)
    except (TypeError, ValueError):
        return True
    pat = re.compile(r"prediction:? " + re.escape(str(pv)) + r"(?![0-9.])")
    return any(pat.search(ln) for ln in lines)


def count_records(records, chain_end=False):
    tot, flags, by = 0, collections.Counter(), collections.Counter()
    samples = collections.defaultdict(list)
    for r in records:
        if r.get("kind") == "game":
            continue
        tot += 1
        if chain_end and not ends_at_published(r):
            flags["chain_end_miss"] += 1
            by[("end", r.get("stat"))] += 1
            samples[("end", r.get("stat"))].append(f"{r.get('team')} {r.get('player')} {r.get('stat')} pub {r.get('prediction')}: last steps {((r.get('chain') or {}).get('lines') or [])[-2:]}")
        f = (r.get("math") or {}).get("flag")
        if f:
            flags[f] += 1
            by[(f, r.get("stat"))] += 1
            samples[(f, r.get("stat"))].append(f"{r.get('team')} {r.get('player')} {r.get('stat')} pub {r.get('prediction')}: {(r.get('math') or {}).get('summary', '')[:300]}")
    return tot, flags, by, samples


def rebuild(week_dir, out_dir, flags_path=None):
    import explain as E
    os.makedirs(out_dir, exist_ok=True)
    vol = os.path.join(week_dir, "VOLUME_ALL.md")
    pub = os.path.join(week_dir, "PUBLISHED.json")
    mds = sorted(glob.glob(os.path.join(week_dir, "*_at_*.md")))
    out = os.path.join(out_dir, "WHY.json")
    recs = E.build_from_files(vol if os.path.exists(vol) else None, pub, mds, flags_path, asof="rebuild", out_path=out)
    if hasattr(E, "load_r23"):  # diagnostics: how many learned-model lines were found and attached (football numbers only)
        r23 = E.load_r23(week_dir) or []
        att = sum(1 for r in recs or [] if r.get("r23"))
        print(f"{VERSION} rebuild {week_dir}: learned-model records loaded {len(r23)} "
              f"(exact {sum(1 for x in r23 if x.get('exact'))}), attached to {att} published lines")
        for x in r23[:3]:
            print("   r23 sample:", {k: x.get(k) for k in ("game", "name", "team", "stat", "v0", "pred")})
        pm = os.path.join(week_dir, "PUBLISHED_MEDIANS.md")
        if os.path.exists(pm):
            ln = [l.rstrip() for l in open(pm) if "R23" in l][:2]
            for l in ln:
                print("   medians sample:", l[:220])
        lmn = E.load_line_math(week_dir) if hasattr(E, "load_line_math") else None
        print(f"   line-math records: {len(lmn or [])}")
        # the volume model's own driver text for lines that still fail, so the missing number can be found (football numbers only)
        vrows = E.parse_volume_all(open(vol).read()) if os.path.exists(vol) else []
        bad = [r for r in recs or [] if (r.get("math") or {}).get("flag")][:400]
        shown = collections.Counter()
        for r in bad:
            k = (r.get("stat"), ((r.get("math") or {}).get("summary") or "")[:60])
            if shown[k] >= 2:
                continue
            v = next((x for x in vrows if x.get("stat") == r.get("stat") and x.get("team") == r.get("team")
                      and E.same_player(x.get("player"), r.get("player"))), None)
            if v is None:
                continue
            shown[k] += 1
            print(f"   still failing {r.get('team')} {r.get('player')} {r.get('stat')}: driver = {str(v.get('driver'))[:600]} | median {v.get('model_prediction')}")
        pr = [r for r in E.parse_published_triplets(json.load(open(pub))) if r.get("stat") in ("rush att", "receptions")][:2]
        for r in pr:
            print("   published sample:", {k: r.get(k) for k in ("away", "home", "team", "player", "player_short", "stat", "prediction")})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--why", action="append", default=[])
    ap.add_argument("--rebuild", default=None, help="build folder (VOLUME_ALL.md, PUBLISHED.json, METRICS_APPLIED.json, game md)")
    ap.add_argument("--out", default="/tmp/writeup_math_rebuild")
    ap.add_argument("--flags", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--label", default="")
    ap.add_argument("--fail-on-any", action="store_true")
    ap.add_argument("--chain-end", action="store_true", help="also count lines whose chain does not show the published prediction")
    ap.add_argument("--dump-fails", type=int, default=0, help="print the numbers and steps of up to N failing lines (football numbers only)")
    a = ap.parse_args(argv)
    paths = list(a.why)
    if a.rebuild:
        paths.append(rebuild(a.rebuild, a.out, a.flags))
    report = {"version": VERSION, "label": a.label, "files": []}
    grand = collections.Counter()
    gtot = 0
    for p in paths:
        try:
            recs = json.load(open(p)).get("records") or []
        except Exception as e:  # noqa: BLE001
            print(f"{VERSION}: skip {p}: {e}")
            continue
        tot, flags, by, samples = count_records(recs, a.chain_end)
        gtot += tot
        grand.update(flags)
        n_fail = flags.get("break", 0) + flags.get("gap", 0)
        print(f"{a.label} {p}: {tot} player lines, {n_fail} failing the math check "
              f"(math doesn't add up {flags.get('break', 0)}, no number yet {flags.get('gap', 0)})"
              + (f"; chain does not end at the published number: {flags.get('chain_end_miss', 0)}" if a.chain_end else ""))
        for (f, st), n in sorted(by.items(), key=lambda kv: -kv[1]):
            print(f"    {f:5s} {st}: {n}")
            for s in samples[(f, st)][:a.samples]:
                print(f"        e.g. {s}")
        if a.dump_fails:
            dumped = 0
            for r in recs:
                if r.get("kind") == "game" or not (r.get("math") or {}).get("flag") or dumped >= a.dump_fails:
                    continue
                dumped += 1
                ml = r.get("metric_layer") or {}
                print(f"    DUMP {r.get('team')} {r.get('player')} {r.get('stat')}: published {r.get('floor')} / {r.get('prediction')} / {r.get('ceiling')}; "
                      f"factor layer {ml.get('floor')} / {ml.get('pred')} / {ml.get('ceiling')} superseded_by={ml.get('superseded_by')}; r23={r.get('r23')}")
                print(f"      factor layer record: " + json.dumps({k: v for k, v in ml.items() if k not in ("metrics",)}, default=str)[:900])
                lm_path = os.path.join(os.path.dirname(p), "LINE_MATH.json")
                if os.path.exists(lm_path):
                    try:
                        lm = json.load(open(lm_path))
                        rows = lm.get("lines") if isinstance(lm, dict) else lm
                        for x in rows or []:
                            if isinstance(x, dict) and x.get("name") == r.get("player") and x.get("stat") == r.get("stat"):
                                print("      LINE_MATH: " + json.dumps(x, default=str)[:900])
                    except Exception as e:  # noqa: BLE001
                        print("      LINE_MATH unreadable:", e)
                for i in (r.get("math") or {}).get("issues") or []:
                    print(f"      issue {i.get('id')} [{i.get('severity')}]: {i.get('text')}")
                for st in (r.get("math") or {}).get("steps") or []:
                    print(f"      step {st.get('id')}: {str(st.get('label'))[:220]}")
        report["files"].append({"path": p, "lines": tot, "fail": n_fail, "break": flags.get("break", 0), "gap": flags.get("gap", 0), "chain_end_miss": flags.get("chain_end_miss", 0),
                                "by_stat": {f"{f}|{st}": n for (f, st), n in by.items()}})
    report.update(lines=gtot, fail=grand.get("break", 0) + grand.get("gap", 0), brk=grand.get("break", 0), gap=grand.get("gap", 0),
                  chain_end_miss=grand.get("chain_end_miss", 0))
    print(f"{a.label} TOTAL: {gtot} player lines, {report['fail']} failing (break {report['brk']}, gap {report['gap']})"
          + (f", chain end misses {report['chain_end_miss']}" if a.chain_end else ""))
    if a.json:
        json.dump(report, open(a.json, "w"), indent=1)
    return 1 if (a.fail_on_any and (report["fail"] or report["chain_end_miss"])) else 0


if __name__ == "__main__":
    sys.exit(main())
