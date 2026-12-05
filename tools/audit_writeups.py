#!/usr/bin/env python3
"""Audit every projected line in a built week for math that does not add up (football numbers only, read-only).

Reads one week's artifacts (VOLUME_ALL.md, PUBLISHED.json, METRICS_APPLIED.json, <AWAY>_at_<HOME>.md, USER_STATS.md, and
optionally full_dist.json + a slate.json) and writes a ranked report. Never writes into the model folders and never prints
secrets. Exit 0 always (it reports; the dashboard flags are set by football/reconcile.py at build time).

  python3 tools/audit_writeups.py --week-dir /path/to/week13 [--full-dist full_dist.json] [--slate slate.json] \
      --out-json docs/audit/WRITEUP-AUDIT-w13.json --out-md docs/audit/WRITEUP-AUDIT-w13.md
"""
import argparse, collections, glob, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
sys.path.insert(0, os.path.join(HERE, "..", "football-db"))
import explain as E            # noqa: E402
import reconcile as RC         # noqa: E402

SEV = {"break": 3, "gap": 2, "note": 1}


def pkey(team, player, stat):
    return (team, E._last(player), stat)


def load(week_dir, full_dist=None):
    vol = E.parse_volume_all(open(os.path.join(week_dir, "VOLUME_ALL.md")).read())
    pub = E.parse_published_triplets(json.load(open(os.path.join(week_dir, "PUBLISHED.json"))))
    ml = json.load(open(os.path.join(week_dir, "METRICS_APPLIED.json")))
    layers = {pkey(l["team"], l["name"], l["stat"]): l for l in ml.get("lines", [])}
    V = {pkey(r["team"], r["player"], r["stat"]): r for r in vol}
    P = {pkey(r["team"], r["player"], r["stat"]): r for r in pub}
    dist = json.load(open(full_dist))["lines"] if full_dist and os.path.exists(full_dist) else []
    return vol, pub, V, P, layers, dist


def siblings(V, team, player):
    out = {}
    for stat in ("receptions", "rec yds", "rush att", "rush yds", "pass att", "pass yds", "completions"):
        r = V.get(pkey(team, player, stat))
        if not r:
            continue
        d = RC.parse_driver(stat, r.get("driver"))
        out[stat] = {"median": r["model_prediction"], "uncal": d.get("uncal"), "targets": d.get("targets")}
    return out


def audit_lines(week_dir, full_dist=None):
    vol, pub, V, P, layers, dist = load(week_dir, full_dist)
    findings, lines_out = [], []
    seen = set()
    for r in vol:
        k = pkey(r["team"], r["player"], r["stat"])
        if k in seen or r["stat"] not in ("pass att", "completions", "pass yds", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds"):
            continue
        seen.add(k)
        p = P.get(k)
        pubd = None if not p else {"floor": p["floor"], "prediction": p["prediction"], "ceiling": p["ceiling"]}
        layer = layers.get(k)
        res = RC.reconcile_volume_line(r["stat"], r, layer=layer, pub=pubd, sibling=siblings(V, r["team"], r["player"]))
        lines_out.append({"team": r["team"], "player": r["player"], "stat": r["stat"], "game": f"{r['away']}@{r['home']}",
                          "published": bool(p), "ok": res["ok"], "issues": res["issues"],
                          "median": r["model_prediction"], "pub": pubd})
        for i in res["issues"]:
            findings.append({"code": i["code"], "severity": i["severity"], "team": r["team"], "player": r["player"], "stat": r["stat"],
                             "game": f"{r['away']}@{r['home']}", "published": bool(p), "text": i["text"],
                             "pred": (pubd or {}).get("prediction", r["model_prediction"])})
    return vol, pub, V, P, layers, dist, findings, lines_out


def coherence(vol, V, P):
    """Cross-stat sanity (model medians): reported as findings, not as chain breaks."""
    out = []
    by_player = collections.defaultdict(dict)
    for r in vol:
        by_player[(r["team"], E._last(r["player"]), r["player"])][r["stat"]] = r
    for (team, _l, name), d in by_player.items():
        g = f"{next(iter(d.values()))['away']}@{next(iter(d.values()))['home']}"
        def add(code, sev, stat, text):
            out.append({"code": code, "severity": sev, "team": team, "player": name, "stat": stat, "game": g, "published": False, "text": text, "pred": d[stat]["model_prediction"] if stat in d else None})
        for st, r in d.items():
            if not (r["model_floor"] <= r["model_prediction"] <= r["model_ceiling"]):
                add("order_break", "break", st, f"Volume floor {r['model_floor']}, median {r['model_prediction']}, ceiling {r['model_ceiling']} are not in order.")
        if "pass att" in d and "completions" in d and d["completions"]["model_prediction"] > d["pass att"]["model_prediction"]:
            add("comp_gt_att", "break", "completions", f"{name}: {d['completions']['model_prediction']} completions projected on {d['pass att']['model_prediction']} attempts.")
        if "pass att" in d and "pass yds" in d:
            ypa = d["pass yds"]["model_prediction"] / max(1, d["pass att"]["model_prediction"])
            if ypa < 5.0 or ypa > 10.0:
                add("ypa_odd", "note", "pass yds", f"{name}: {ypa:.1f} yards per attempt in the projection.")
        if "rush att" in d and "rush yds" in d and d["rush att"]["model_prediction"] >= 3:
            ypc = d["rush yds"]["model_prediction"] / d["rush att"]["model_prediction"]
            if ypc < 2.5 or ypc > 7.0:
                add("ypc_odd", "note", "rush yds", f"{name}: {ypc:.1f} yards per carry in the projection.")
        if "receptions" in d and "rec yds" in d and d["receptions"]["model_prediction"] >= 1.5:
            ypr = d["rec yds"]["model_prediction"] / d["receptions"]["model_prediction"]
            if ypr < 5 or ypr > 20:
                add("ypr_odd", "note", "rec yds", f"{name}: {ypr:.1f} yards per catch in the projection.")
        if "rush+rec yds" in d and ("rush yds" in d or "rec yds" in d):
            s = (d.get("rush yds", {}).get("model_prediction") or 0) + (d.get("rec yds", {}).get("model_prediction") or 0)
            t = d["rush+rec yds"]["model_prediction"]
            if abs(t - s) > max(3, 0.1 * s):
                add("sum_break", "break", "rush+rec yds", f"{name}: rush+rec median {t} but rush {d.get('rush yds', {}).get('model_prediction')} + rec {d.get('rec yds', {}).get('model_prediction')} = {s}.")
    # published prediction vs the model median it came from
    for k, p in P.items():
        v = V.get(k)
        if not v or p["prediction"] is None:
            continue
        if p["stat"] in RC.YARD and v["model_prediction"] >= 10:
            gap = p["prediction"] - v["model_prediction"]
            if abs(gap) / v["model_prediction"] > 0.10:
                out.append({"code": "published_vs_median", "severity": "note", "team": p["team"], "player": p["player"], "stat": p["stat"], "game": f"{p['away']}@{p['home']}",
                            "published": True, "text": f"Published {p['prediction']} vs model median {v['model_prediction']} ({gap/v['model_prediction']*100:+.0f}%), mostly rounding to the nearest 5 yards.", "pred": p["prediction"]})
    return out


def td_coherence(dist, week_dir):
    """Team sums of the anytime-TD rates against the team's projected points."""
    out = []
    pts = {}
    for f in glob.glob(os.path.join(week_dir, "*_at_*.md")):
        t = open(f).read()
        m = re.search(r"Projected score: \*\*(\w+) ([\d.]+) – (\w+) ([\d.]+)\*\*", t)
        if m:
            pts[m.group(1)] = float(m.group(2)); pts[m.group(3)] = float(m.group(4))
    etd = collections.defaultdict(float)
    n = collections.Counter()
    for l in dist:
        if l["stat"] == "anytime TD" and l.get("td_prob") is not None:
            p = min(max(l["td_prob"], 0), 0.99)
            etd[(l["game_id"], l["team"])] += -math.log(1 - p)
            n[(l["game_id"], l["team"])] += 1
    rows = []
    for (gid, team), e in sorted(etd.items()):
        p = pts.get(team)
        if p is None:
            continue
        rows.append((gid, team, e, p, p / 6.95))
        implied_fg_pts = p - 6.95 * e
        if implied_fg_pts < -3 or implied_fg_pts > 12:
            out.append({"code": "td_team_sum", "severity": "break" if implied_fg_pts < -3 else "gap", "team": team, "player": "(team)", "stat": "anytime TD", "game": gid, "published": False,
                        "text": f"{team}: player TD rates add up to {e:.2f} expected TDs (= {e*6.95:.1f} points) against {p:.1f} projected points, leaving {implied_fg_pts:+.1f} points for field goals and everything else.",
                        "pred": None})
    return out, rows


def text_claims(slate_path):
    """Claims in the live write-ups that cannot be true as printed."""
    out = []
    if not slate_path or not os.path.exists(slate_path):
        return out
    s = json.load(open(slate_path))
    for l in s.get("lines", []):
        t = (l.get("why") or {}).get("text") or ""
        m = re.search(r"take the starting number from ([\d.]+) to ([\d.]+)\.", t)
        if m:
            a, b = float(m.group(1)), float(m.group(2))
            deltas = [float(x) for x in re.findall(r"^- [^:\n]+: ([+-][\d.]+) (?:yards|catches|carries|attempts|completions)", t, re.M)]
            sm = re.search(r"Smaller effects: (.+?)\.\n", t)
            if sm:
                deltas += [float(x) for x in re.findall(r"\(([+-][\d.]+)\)", sm.group(1))]
            if deltas and abs(a - b) < 0.5 and sum(abs(x) for x in deltas) >= 0.15:
                out.append({"code": "text_from_to_equal", "severity": "gap", "team": l.get("team"), "player": l.get("player"), "stat": l.get("stat"), "game": l.get("game_id"), "published": True,
                            "text": f"Write-up says the factors take the number from {m.group(1)} to {m.group(2)} while listing {len(deltas)} effects ({', '.join(f'{x:+.1f}' for x in deltas)}, net {sum(deltas):+.2f}).",
                            "pred": l.get("prediction")})
        for tag, msg in (("Under pressure, throws get shorter", "'Under pressure, throws get shorter' is listed with no number"),
                         ("we trimmed passing numbers", "weather 'trimmed passing numbers' with no number")):
            if tag in t and not re.search(re.escape(tag) + r".*?[+-]?\d+%", t.split("\n")[0] if False else t[t.find(tag):t.find(tag) + 160]):
                out.append({"code": "text_no_number", "severity": "gap", "team": l.get("team"), "player": l.get("player"), "stat": l.get("stat"), "game": l.get("game_id"), "published": True, "text": msg + ".", "pred": l.get("prediction")})
    return out


def calibration_findings(slate_path):
    """Floors are labelled 10th percentile and ceilings 90th. Graded history says how often that was true."""
    out = []
    if not slate_path or not os.path.exists(slate_path):
        return out
    cal = json.load(open(slate_path)).get("calibration") or {}
    for stat, c in cal.items():
        n = c.get("n") or 0
        if n < 20:
            continue
        for key, want, word, sev_cut in (("p_floor", 0.90, "floor", 0.10), ("p_ceil", 0.10, "ceiling", 0.05)):
            have = c.get(key)
            if have is None:
                continue
            gap = have - want
            if abs(gap) >= 0.05:
                if word == "floor":
                    txt = f"Floor is labelled the 10th percentile (about 90% of players should reach it) but {have*100:.0f}% did over {n} graded lines ({gap*100:+.0f} points)."
                else:
                    txt = f"Ceiling is labelled the 90th percentile (about 10% should exceed it) but {have*100:.0f}% did over {n} graded lines ({gap*100:+.0f} points)."
                out.append({"code": f"range_calibration_{word}", "severity": "break" if abs(gap) >= sev_cut else "gap", "team": "(all)", "player": "(all players)", "stat": stat, "game": "(slate)",
                            "published": True, "text": txt, "pred": None, "size_pct": abs(gap) * 100})
    return out


def dist_band_finding(vol, dist):
    """Unpublished (full-distribution) lines carry the volume model's 20th/80th band as floor/ceiling."""
    V = {pkey(r["team"], r["player"], r["stat"]): r for r in vol}
    n = same = 0
    for l in dist:
        if l["stat"] == "anytime TD":
            continue
        r = V.get(pkey(l["team"], l["player"], l["stat"]))
        if r is None:
            continue
        n += 1
        if l.get("floor") is not None and abs(float(l["floor"]) - r["model_floor"]) < 1e-6 and abs(float(l["ceiling"]) - r["model_ceiling"]) < 1e-6:
            same += 1
    if not n:
        return []
    return [{"code": "dist_band_is_20_80", "severity": "break", "team": "(all)", "player": "(unpublished lines)", "stat": "all stats", "game": "(slate)", "published": False,
             "text": f"{same} of {n} full-distribution lines show the model's 20th/80th percentile band as 'floor' and 'ceiling' (volume model p20/p80), a band about 34% narrower than the 10th/90th that published lines use (0.84 vs 1.28 standard deviations). Same label, narrower range, and the same probability curve is applied to both.",
             "pred": None, "size_pct": 34.0}]


def td_usage_findings(vol, dist, V):
    """Expected TDs against usage (carries and catches). A running back with the same touches as a receiver should not get a third of the TD share."""
    etd = {}
    for l in dist:
        if l["stat"] == "anytime TD" and l.get("td_prob") is not None:
            etd[(l["team"], E._last(l["player"]))] = (l["player"], -math.log(1 - min(l["td_prob"], 0.99)), l["game_id"])
    use = collections.defaultdict(dict)
    for r in vol:
        if r["stat"] in ("rush att", "receptions"):
            use[(r["team"], E._last(r["player"]))][r["stat"]] = r["model_prediction"]
    by = collections.defaultdict(list)
    for k, u in use.items():
        if k in etd:
            by[k[0]].append((k, u.get("rush att", 0), u.get("receptions", 0), etd[k]))
    out, rb_ratios, wr_ratios = [], [], []
    for team, L in by.items():
        S_ = sum(a * .55 + b * .45 for _, a, b, _ in L) or 1
        T_ = sum(e[1] for *_, e in L) or 1
        for k, a, b, (name, e, gid) in L:
            sh, esh = (a * .55 + b * .45) / S_, e / T_
            if sh < 0.04:
                continue
            ratio = esh / sh
            (rb_ratios if a >= 2.5 else wr_ratios).append(ratio)
            if ratio < 0.4 or ratio > 2.5:
                out.append({"code": "td_vs_usage", "severity": "gap", "team": team, "player": name, "stat": "anytime TD", "game": gid, "published": False, "pred": None,
                            "size_pct": abs(ratio - 1) * 100,
                            "text": f"{name}: {e:.2f} expected TDs is {esh*100:.0f}% of the team's TD total but his touches (projected carries {a:.1f}, catches {b:.1f}) are {sh*100:.0f}% of the team's rush+catch volume (ratio {ratio:.2f}x)."})
    summ = {"rb_mean_ratio": (sum(rb_ratios) / len(rb_ratios)) if rb_ratios else None, "pass_catcher_mean_ratio": (sum(wr_ratios) / len(wr_ratios)) if wr_ratios else None}
    return out, summ


def registry_findings(week_dir):
    """Metrics in the registry that no line in this build used (unwired or never reached a line)."""
    try:
        ml = json.load(open(os.path.join(week_dir, "METRICS_APPLIED.json")))
    except OSError:
        return []
    reg = ml.get("registry")
    ids = set()
    for ln in ml.get("lines", []):
        for m in ln.get("metrics", []):
            ids.add(m.get("metric_id"))
    names = []
    if isinstance(reg, dict):
        names = list(reg.keys())
    elif isinstance(reg, list):
        names = [r.get("metric_id") or r.get("id") or r.get("name") for r in reg if isinstance(r, dict)]
    unused = [n for n in names if n and n not in ids and n != "player_bands"]   # player_bands is the floor/ceiling band itself, explained in the range section
    if not unused:
        return []
    return [{"code": "metric_not_on_any_line", "severity": "gap", "team": "(all)", "player": "(registry)", "stat": "metrics", "game": "(slate)", "published": False, "pred": None,
             "text": f"{len(unused)} registered metric(s) reached no line in this build: {', '.join(sorted(unused)[:12])}.", "size_pct": 0}]


def header_findings(week_dir):
    out = []
    try:
        t = open(os.path.join(week_dir, "USER_STATS.md"), encoding="utf-8", errors="replace").read(3000)
    except OSError:
        return out
    if "CONSERVATIVE PUBLISHING" in t:
        out.append({"code": "conservative_header", "severity": "gap", "team": "(all)", "player": "(USER_STATS)", "stat": "anytime TD", "game": "(slate)", "published": False, "pred": None, "size_pct": 0,
                    "text": "USER_STATS.md (the file that feeds the TD model's yardage shares) still opens with the Oct 25 'CONSERVATIVE PUBLISHING ... hit = actual >= it' rule, and its cells are the published conservative numbers (for example CIN 12 points, CLE 9 points), not model medians. That contradicts the Nov 30 rule (no hit-rate targets, floors/ceilings from the model's own range)."})
    return out


def _size(f):
    """Typical size of the effect in percent (where the finding has one), for ranking by how much it moves numbers."""
    if f.get("size_pct") is not None:
        return float(f["size_pct"])
    m = re.search(r"\(([+-]?\d+(?:\.\d+)?)%", f.get("text", "")) or re.search(r"([+-]\d+(?:\.\d+)?)%", f.get("text", ""))
    return abs(float(m.group(1))) if m else 0.0


def rank(findings):
    agg = collections.defaultdict(lambda: {"n": 0, "sev": 0, "size": 0.0, "examples": []})
    for f in findings:
        a = agg[(f["code"], f["severity"])]
        a["n"] += 1
        a["sev"] = max(a["sev"], SEV[f["severity"]])
        a["size"] += _size(f)
        a["examples"].append(f)
    for a in agg.values():
        a["mean_size"] = a["size"] / max(a["n"], 1)
        a["impact"] = a["n"] * a["mean_size"]          # lines x typical % move: how much the finding can move the slate
    return agg


def write_md(path, findings, lines_out, week_dir, td_rows, td_summary=None):
    agg = rank(findings)
    tot = len(lines_out)
    flagged = sum(1 for l in lines_out if not l["ok"])
    L = ["# Write-up math audit", "",
         f"Source: `{os.path.basename(week_dir.rstrip("/"))}` from the GitHub Actions football-publish run artifact (the week as built before this audit). Football numbers only. Read-only report.", "",
         f"- Player lines reconciled: {tot}. Lines whose math does not add up yet (break or missing number): **{flagged}** ({flagged*100//max(tot,1)}%).",
         f"- Published lines among them: {sum(1 for l in lines_out if l['published'])}; unpublished (full-distribution) lines: {sum(1 for l in lines_out if not l['published'])}.", ""]
    L.append("## Ranked issues (severity, then lines x typical size of the move)")
    L.append("Impact = lines affected x typical size of the effect in percent. A break means the printed arithmetic or label is provably wrong; a gap means a step has no number or cannot be verified; a note is context.")
    L.append("")
    L.append("| rank | issue | severity | lines | typical size | impact | what is wrong |")
    L.append("|---|---|---|---|---|---|---|")
    order = sorted(agg.items(), key=lambda kv: (-kv[1]["sev"], -kv[1]["impact"], -kv[1]["n"]))
    for i, ((code, sev), a) in enumerate(order, 1):
        ex = a["examples"][0]
        L.append(f"| {i} | `{code}` | {sev} | {a['n']} | {a['mean_size']:.1f}% | {a['impact']:.0f} | {ex['text'][:200].replace('|', '/')} (e.g. {ex['player']}, {ex['stat']}) |")
    L.append("")
    if td_summary and td_summary.get("rb_mean_ratio") is not None:
        L.append(f"TD model vs usage: running backs' share of team TDs is on average {td_summary['rb_mean_ratio']:.2f}x their share of touches; pass catchers' is {td_summary['pass_catcher_mean_ratio']:.2f}x. (1.0x = TDs follow touches.)")
        L.append("")
    for (code, sev), a in order:
        L.append(f"### {code} ({sev}, {a['n']} lines)")
        for ex in a["examples"][:12]:
            L.append(f"- {ex['game']} {ex['player']} {ex['stat']}: {ex['text']}")
        if a["n"] > 12:
            L.append(f"- … and {a['n'] - 12} more (see the JSON).")
        L.append("")
    open(path, "w").write("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--week-dir", required=True)
    ap.add_argument("--full-dist")
    ap.add_argument("--slate")
    ap.add_argument("--out-json")
    ap.add_argument("--out-md")
    a = ap.parse_args(argv)
    vol, pub, V, P, layers, dist, findings, lines_out = audit_lines(a.week_dir, a.full_dist)
    findings += coherence(vol, V, P)
    tdf, td_rows = td_coherence(dist, a.week_dir)
    findings += tdf
    findings += text_claims(a.slate)
    findings += calibration_findings(a.slate)
    findings += dist_band_finding(vol, dist)
    tdu, td_summary = td_usage_findings(vol, dist, V)
    findings += tdu
    findings += registry_findings(a.week_dir)
    findings += header_findings(a.week_dir)
    if a.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(a.out_json)), exist_ok=True)
        json.dump({"lines": lines_out, "findings": findings}, open(a.out_json, "w"), indent=1)
    if a.out_md:
        os.makedirs(os.path.dirname(os.path.abspath(a.out_md)), exist_ok=True)
        write_md(a.out_md, findings, lines_out, a.week_dir, td_rows, td_summary)
    c = collections.Counter((f["code"], f["severity"]) for f in findings)
    print(f"AUDIT: {len(lines_out)} lines, {sum(1 for l in lines_out if not l['ok'])} not reconciled, {len(findings)} findings")
    for (code, sev), n in sorted(c.items(), key=lambda kv: (-SEV[kv[0][1]], -kv[1])):
        print(f"  {sev:5} {n:4} {code}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
