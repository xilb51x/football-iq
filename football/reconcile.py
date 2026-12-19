"""Arithmetic chain + reconciliation for every player line (James, Dec 5 2026: "explain your math and analysis").

Pure functions, no I/O, football numbers only. For one line it rebuilds, from the model's own printed intermediate values,
    start value -> each stated adjustment (with its number) -> uncalibrated median -> season calibration -> model median
    -> published starting number (rounding) -> football-factor layer (multiplier) -> prediction (rounding)
    -> floor / ceiling (10th / 90th percentile of the model's range)
and compares each hop with the number the model actually published. A hop that does not match, an adjustment that has no
number, or a start value that was never stated is recorded as an issue. Nothing here changes a projection; it only reports.

Result dict:  {"ok": bool, "steps": [...], "issues": [{"code","severity","text"}], "summary": str}
    ok is False when any issue has severity "break" (the chain does not add up) or "gap" (a number is missing).
    severity "note" is shown in the audit but does not flag the line.
"""
from __future__ import annotations

import math
import re

Z = 1.2815515655446004      # standard-normal 90th percentile (10th = minus)
Z_BAND = 0.84
YARD = {"pass yds", "rush yds", "rec yds", "rush+rec yds"}
COUNT = {"pass att", "completions", "rush att", "receptions"}


def r5(x):
    return int(5 * round(float(x) / 5))


def rnd(x, stat):
    return r5(x) if stat in YARD else int(round(float(x)))


def _f(x, nd=1):
    if x is None:
        return "—"
    return f"{x:.{nd}f}".rstrip("0").rstrip(".") if nd else str(int(round(x)))


def num(x, stat=None):
    """Plain number text: yards whole, counts one decimal."""
    if x is None:
        return "—"
    if stat in YARD:
        return str(int(round(x))) if abs(x - round(x)) < 0.05 else f"{x:.1f}"
    return f"{x:.1f}".rstrip("0").rstrip(".") if abs(x - round(x)) >= 0.05 else str(int(round(x)))


def tol(v, stat):
    return max(0.6 if stat in YARD else 0.06, 0.02 * abs(v))


_PCT = re.compile(r"(?P<label>[^;]*?)\s*(?P<pct>[+-]\d+(?:\.\d+)?)%")
_MULT = re.compile(r"(?P<label>team-reconciled|published calibration)\s+x(?P<f>\d+(?:\.\d+)?)")
_UNCAL = re.compile(r"uncalibrated median (?P<u>\d+(?:\.\d+)?)")


def _strip_in_play(d):
    """Remove the nested '(modifiers in play: ...)' clause (balanced parentheses). Returns (text_without, in_play_text)."""
    i = d.find("(modifiers in play:")
    if i < 0:
        return d, ""
    depth, j = 0, i
    while j < len(d):
        if d[j] == "(":
            depth += 1
        elif d[j] == ")":
            depth -= 1
            if depth == 0:
                break
        j += 1
    return d[:i] + d[j + 1:], d[i + 1:j]


def parse_driver(stat, driver, vol_by_stat=None):
    """Pull the numbers the volume model printed. Returns dict(start, start_text, mods, uncal, cal, no_number, cap, in_play)."""
    d0 = str(driver or "")
    d, in_play = _strip_in_play(d0)
    out = {"start": None, "start_text": None, "mods": [], "uncal": None, "cal": None, "no_number": [], "ypa": None,
           "cap": None, "in_play": in_play}
    um = _UNCAL.search(d)
    if um:
        out["uncal"] = float(um.group("u"))
    cm = re.search(r"TWO-NOTCH CAP: modifiers moved median ([+-]\d+(?:\.\d+)?)% vs core ([\d.]+), trimmed to ([+-]\d+(?:\.\d+)?)%", d)
    if cm:
        out["cap"] = {"moved": float(cm.group(1)), "core": float(cm.group(2)), "trimmed": float(cm.group(3))}
    for m in _MULT.finditer(d):
        if m.group("label") == "published calibration":
            out["cal"] = float(m.group("f"))
        else:
            out["mods"].append({"label": "Fit to his quarterback's projected total", "factor": float(m.group("f")), "kind": "mult"})
    for chunk in re.split(r";\s*", d):
        if "calibration" in chunk or "team-reconciled" in chunk or "uncalibrated" in chunk or "TWO-NOTCH" in chunk or "stacked cut capped" in chunk:
            continue
        pm = re.search(r"(?P<label>[A-Za-z0-9./§ \-]+?)\s*(?P<pct>[+-]\d+(?:\.\d+)?)%", chunk)
        if pm and not re.search(r"share|rate|pass rate|catch%|comp%|\bn=|season|last", pm.group("label")):
            lab = re.sub(r"^\d+\.\d+\s*", "", pm.group("label").strip())
            lab = {"check-down": "Check-down role (backs and tight ends catch more when the QB is pressured)",
                   "outside WR": "Outside receiver in a tough coverage matchup",
                   "wind": "Wind", "IQ fade": "Defense-advantage fade", "IQ lead-cut": "Lead-script cut"}.get(lab, lab)
            out["mods"].append({"label": lab, "factor": 1 + float(pm.group("pct")) / 100.0, "kind": "pct", "pct": float(pm.group("pct"))})
    # Fix D (Dec 5 2026): the volume model now prints these factors; read them instead of flagging them as unnumbered
    for fm in re.finditer(r"(?P<label>script (?:LEAD|TRAIL)|IQ lead-cut|8\.2 circadian|wind|7\.3 coverage) x(?P<f>\d+(?:\.\d+)?)", d):
        f = float(fm.group("f"))
        if abs(f - 1.0) > 1e-9:
            lab = {"IQ lead-cut": "Lead-script cut", "8.2 circadian": "Body-clock (circadian) efficiency", "wind": "Wind",
                   "7.3 coverage": "Coverage defender matchup"}.get(fm.group("label"), "Game script (" + fm.group("label").split()[-1].lower() + ")")
            out["mods"].append({"label": lab, "factor": f, "kind": "pct", "pct": (f - 1.0) * 100.0})
    pm_ = re.search(r"median pulled to floor band (?P<a>\d+(?:\.\d+)?) -> (?P<b>\d+(?:\.\d+)?)", d)
    if pm_:
        out["pull"] = (float(pm_.group("a")), float(pm_.group("b")))
    for tag in ("script TRAIL", "script LEAD", "median pulled to floor band"):
        if tag in d and not re.search(re.escape(tag) + r" (x\d|\d+ -> \d+)", d):
            out["no_number"].append(tag)
    if out["cap"] and in_play:
        # the modifiers inside a cap clause carry no individual numbers, only their net effect
        bits = [b.strip() for b in re.split(r"[;,]\s", in_play.split("modifiers in play:", 1)[-1]) if b.strip()]
        names = [b for b in bits if re.search(r"check-down|wind|script|pace|pulled|comp|QB yds|trail pass|dropback", b)]
        out["cap"]["names"] = names[:6]
    m = re.search(r"team targets (?P<T>[\d.]+) x tgt share (?P<S>[\d.]+)%.*?x catch% (?P<C>[\d.]+)%", d)
    if m:
        T, S, C = float(m.group("T")), float(m.group("S")) / 100, float(m.group("C")) / 100
        out["start"] = T * S * C
        out["start_text"] = f"{_f(T)} team targets × {S*100:.1f}% of them × {C*100:.0f}% catch rate"
        out["targets"] = T * S
    m = re.search(r"team non-QB-designed rushes (?P<R>[\d.]+) x non-QB carry share (?P<S>[\d.]+)%", d)
    if m:
        R, S = float(m.group("R")), float(m.group("S")) / 100
        out["start"] = R * S
        out["start_text"] = f"{_f(R)} team designed runs × {S*100:.1f}% of the carries"
    m = re.search(r"(?:carries|rush att(?: [\d.]+)?) x YPC (?P<Y>[\d.]+)", d)
    if m:
        out["ypc"] = float(m.group("Y"))
    # P0 Dec 18 2026: a QB's rush attempts start from his designed runs plus scrambles (volume.py prints both)
    m = re.search(r"designed runs (?P<D>[\d.]+)/g \+ scrambles (?P<S>[\d.]+)", d)
    if m and out["start"] is None:
        out["start"] = float(m.group("D")) + float(m.group("S"))
        out["start_text"] = f"{m.group('D')} designed runs per game + {m.group('S')} scrambles"
    m = re.search(r"targets x yds/tgt (?P<Y>[\d.]+)", d)
    if m:
        out["ypt"] = float(m.group("Y"))
    # P0 Dec 18 2026: volume.py now prints the target count and every yards factor, so the start is exact
    m = re.search(r"targets x yds/tgt (?P<Y>[\d.]+) \(targets (?P<T>[\d.]+)\)", d)
    if m and out["start"] is None:
        out["start"] = float(m.group("T")) * float(m.group("Y"))
        out["start_text"] = f"{m.group('T')} targets × {m.group('Y')} yards per target"
    m = re.search(r"rush att (?P<A>[\d.]+) x YPC (?P<Y>[\d.]+)", d)
    if m and out["start"] is None:
        out["start"] = float(m.group("A")) * float(m.group("Y"))
        out["start_text"] = f"{m.group('A')} rush attempts × {m.group('Y')} yards per carry"
    m = re.search(r"stacked cut capped at (?P<c>[+-]?\d+(?:\.\d+)?)%", d)
    if m:
        out["stack_cap"] = float(m.group("c"))
    m = re.search(r"att x YPA (?P<Y>[\d.]+)", d)
    if m:
        out["ypa"] = float(m.group("Y"))
    return out


def _issue(code, severity, text):
    return {"code": code, "severity": severity, "text": text}


def reconcile_volume_line(stat, vol, layer=None, pub=None, sibling=None):
    """vol = volume row (model_floor / model_prediction / model_ceiling / driver), layer = METRICS_APPLIED line or None,
    pub = published {floor, prediction, ceiling}, sibling = {stat: volume row} for the same player (to cross-check start values)."""
    sibling = sibling or {}
    steps, issues = [], []
    drv = parse_driver(stat, (vol or {}).get("driver"))
    med = (vol or {}).get("model_prediction")
    run = None
    # ---- 1. start value
    if drv["start"] is not None:
        run = drv["start"]
        steps.append({"id": "start", "label": f"Start: {drv['start_text']}", "after": run, "source": "stated"})
    elif stat == "rec yds" and drv.get("ypt") and (sibling.get("receptions") or {}).get("targets"):
        t = sibling["receptions"]["targets"]
        run = t * drv["ypt"]
        steps.append({"id": "start", "label": f"Start: about {_f(t)} targets (from his catch line) × {drv['ypt']:.1f} yards per target", "after": run, "source": "cross-line"})
    elif stat == "rush yds" and drv.get("ypc") and (sibling.get("rush att") or {}).get("median") is not None:
        c = sibling["rush att"].get("uncal") or sibling["rush att"]["median"]
        run = c * drv["ypc"]
        steps.append({"id": "start", "label": f"Start: {_f(c)} carries × {drv['ypc']:.2f} yards per carry", "after": run, "source": "cross-line"})
    elif stat in ("pass yds",) and drv.get("ypa") and (sibling.get("pass att") or {}).get("median") is not None:
        a = sibling["pass att"]["median"]
        run = a * drv["ypa"]
        steps.append({"id": "start", "label": f"Start: {_f(a)} pass attempts × {drv['ypa']:.2f} yards per attempt", "after": run, "source": "cross-line"})
    # ---- 2. stated modifiers, each with its number (percentage modifiers first, then the fit to the QB's total)
    pct_mods = [m for m in drv["mods"] if m["kind"] == "pct"]
    fit_mods = [m for m in drv["mods"] if m["kind"] == "mult"]
    cap = drv.get("cap")
    for m in pct_mods:
        if run is None:
            break
        before = run
        run = run * m["factor"]
        steps.append({"id": "mod", "label": m["label"] + f" ({m['pct']:+.0f}%)", "before": before, "factor": m["factor"], "after": run, "source": "stated"})
    if cap:
        core = cap["core"]
        moved_to = core * (1 + cap["moved"] / 100.0)
        cross_now = any(st_["id"] == "start" and st_.get("source") == "cross-line" for st_ in steps)
        if run is not None and not cross_now:
            ok = abs(run - moved_to) <= max(tol(moved_to, stat), 0.04 * abs(moved_to))
            steps.append({"id": "capin", "label": f"= core {num(core, stat)} moved {cap['moved']:+.0f}% by the situation modifiers", "after": run, "stated": moved_to, "ok": ok, "source": "stated"})
            if not ok:
                issues.append(_issue("chain_break", "break", f"The start value and stated adjustments give {num(run, stat)}, but the model says its core {num(core, stat)} moved {cap['moved']:+.0f}% to {num(moved_to, stat)}."))
        capped = core * (1 + cap["trimmed"] / 100.0)
        before = run if run is not None else moved_to
        steps.append({"id": "cap", "label": f"Two-notch cap: the modifiers moved it {cap['moved']:+.0f}% but the cap limits that to {cap['trimmed']:+.0f}%", "before": before, "after": capped, "source": "stated"})
        run = capped
        names = cap.get("names") or []
        unnum = [n for n in names if not re.search(r"\d", n)]
        if unnum or names:
            issues.append(_issue("cap_names", "note", "The cap clause lists the situation modifiers (" + "; ".join(names[:5]) + "); only their combined effect is printed, and the cap replaces it."))
    for m in fit_mods:
        if run is None:
            break
        before = run
        run = run * m["factor"]
        steps.append({"id": "mod", "label": m["label"] + f" (×{m['factor']:.2f})", "before": before, "factor": m["factor"], "after": run, "source": "stated"})
    pending_tags = [t for t in drv["no_number"] if not (cap and t != "median pulled to floor band")]   # cap clause already reported once
    cross_start = any(st_["id"] == "start" and st_.get("source") == "cross-line" for st_ in steps)

    def implied(run_, target, where):
        """The model printed an adjustment without its number: the gap IS its size, so show it and flag it."""
        f = target / run_ if run_ else 1.0
        steps.append({"id": "implied", "label": "Unnumbered adjustment (" + ", ".join("'" + t + "'" for t in pending_tags) + f") — size inferred from the gap, not printed by the model (×{f:.3f})",
                      "before": run_, "factor": f, "after": target, "source": "inferred"})
        issues.append(_issue("no_number", "gap", "'" + "', '".join(pending_tags) + f"' changes this number but the model printed no number for it; the gap implies {num(target - run_, stat)} ({(f - 1) * 100:+.1f}%) {where}."))
        return target
    # ---- 3. uncalibrated median
    uncal = drv["uncal"]
    if uncal is not None:
        if run is not None:
            gap = uncal - run
            ok = abs(gap) <= max(tol(uncal, stat), (0.05 if cross_start else 0.03) * abs(uncal), 0.25 if stat in COUNT else 0.0)
            if pending_tags and abs(gap) > tol(uncal, stat):
                run = implied(run, uncal, "before calibration")
                pending_tags = []
                ok = True
            steps.append({"id": "uncal", "label": "= model median before calibration", "after": uncal, "stated": uncal, "recomputed": run, "ok": ok, "source": "stated"})
            if not ok and cross_start:
                issues.append(_issue("cross_line_gap", "gap",
                    f"His start value is not printed, so it was rebuilt from his other line ({num(run, stat)}); the model's own 'uncalibrated median' is {num(uncal, stat)} "
                    f"({gap/run*100:+.0f}%, {num(gap, stat)}). The difference is unexplained."))
            elif not ok:
                issues.append(_issue("chain_break", "break",
                    f"Multiplying the stated start and adjustments gives {num(run, stat)}, but the model's own 'uncalibrated median' is {num(uncal, stat)} "
                    f"({gap/run*100:+.0f}%, {num(gap, stat)}). Something was applied that is not stated."))
            run = uncal
        else:
            run = uncal
            steps.append({"id": "uncal", "label": "Model median before calibration (the start value and early steps were not stated)", "after": uncal, "source": "stated"})
            issues.append(_issue("start_not_stated", "gap",
                "The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown."))
    # ---- 4. calibration
    if drv["cal"] is not None and run is not None:
        before = run
        run = run * drv["cal"]
        steps.append({"id": "cal", "label": f"Season calibration (×{drv['cal']:.2f}): our earlier weeks ran {'high' if drv['cal'] < 1 else 'low'} on this stat", "before": before, "factor": drv["cal"], "after": run, "source": "stated"})
    # ---- 4b. Fix D: the 3.3 pull toward the floor band, now printed as 'A -> B'. Applied as a step only when the chain
    # reaches A; otherwise (for example the IQ+3.3 stacked cap) it stays an inferred step so no false break is shown.
    if drv.get("pull") and run is not None:
        a_, b_ = drv["pull"]
        if abs(run - a_) <= max(1.0, 0.03 * a_):
            steps.append({"id": "mod", "label": f"Pulled halfway toward the floor band (rule 3.3): {num(a_, stat)} -> {num(b_, stat)} ({(b_ / a_ - 1) * 100:+.0f}%)",
                          "before": run, "factor": (b_ / a_ if a_ else 1.0), "after": b_, "source": "stated"})
            run = b_
            sc = drv.get("stack_cap")
            if sc is not None:
                iq = any(m_["label"] == "Defense-advantage fade" for m_ in drv["mods"])
                ref = a_ / 0.9 if iq else a_
                lim = ref * (1 + sc / 100.0)
                if run < lim:
                    steps.append({"id": "mod", "label": f"Combined cut limited to {sc:+.0f}% of {num(ref, stat)}, the number before "
                                  + ("the defense fade and " if iq else "") + f"the floor-band pull: {num(run, stat)} -> {num(lim, stat)}",
                                  "before": run, "factor": lim / run if run else 1.0, "after": lim, "source": "stated"})
                    run = lim
        else:
            pending_tags.append("median pulled to floor band")
    elif drv.get("pull"):
        pending_tags.append("median pulled to floor band")
    # ---- 5. model median vs printed median
    if med is not None and run is not None:
        ok = abs(run - med) <= tol(med, stat) + (0.05 if stat in COUNT else 0.6)
        if not ok and pending_tags:
            run = implied(run, med, "to reach the printed median")
            pending_tags = []
            ok = True
        steps.append({"id": "median", "label": "= model median", "after": run, "stated": med, "ok": ok, "source": "stated"})
        if not ok:
            issues.append(_issue("chain_break", "break", f"The chain ends at {num(run, stat)} but the model's printed median is {num(med, stat)}."))
    elif med is not None:
        run = med
        steps.append({"id": "median", "label": "Model median", "after": med, "source": "stated"})
    for t in pending_tags:
        issues.append(_issue("no_number", "gap", f"'{t}' changes this number but the model printed no number for it, so the chain cannot show its size."))
    # ---- 6. published starting number (rounding)
    pin = layer.get("pred_in") if layer else (pub or {}).get("prediction")
    if pin is not None and med is not None:
        exp = rnd(med, stat)
        steps.append({"id": "round_in", "label": ("Rounded to the nearest 5 yards" if stat in YARD else "Rounded to a whole number") + f" for the published starting number: {num(pin, stat)}",
                      "after": float(pin), "source": "rule"})
        if abs(exp - pin) > (5 if stat in YARD else 1) * 0.0 + 1e-9 and abs(med - round(med)) > 0.06 and abs(exp - pin) > 0:
            # printed medians are themselves rounded, so allow one rounding step on a boundary
            step = 5 if stat in YARD else 1
            if abs(exp - pin) > step:
                issues.append(_issue("round_break", "break", f"Median {num(med, stat)} rounds to {exp}, but the layer started from {num(pin, stat)}."))
        if stat in YARD and abs(pin - med) >= 2.0:
            issues.append(_issue("rounding_moves_number", "note",
                f"Rounding to the nearest 5 yards moved the starting number from {num(med, stat)} to {num(pin, stat)} ({pin - med:+.1f} yards, {(pin - med)/med*100:+.0f}%) before any football factor was applied."))
    # ---- 7. football-factor layer
    pred_raw = None
    if layer:
        pin = float(layer["pred_in"])
        mult = float(layer.get("mult_raw", layer["mult"]))   # Dec 18 2026: exact multiplier (the 4-decimal one can flip a .5 rounding)
        pred_raw = pin * mult
        applied = [m for m in layer.get("metrics", []) if m.get("applied")]
        sd = sum(float(m.get("delta") or 0) for m in applied)
        steps.append({"id": "layer", "label": f"Football factors (×{mult:.3f}, {pred_raw - pin:+.2f} {'yards' if stat in YARD else ''})".replace(" )", ")"),
                      "before": pin, "factor": mult, "after": pred_raw, "source": "stated"})
        want = pin * (mult - 1)
        slack = 0.06 + 0.01 * len(layer.get("metrics", [])) + (0.02 * abs(want))
        if abs(sd - want) > slack:
            issues.append(_issue("layer_break", "break",
                f"The football factors add up to {sd:+.2f} but the multiplier ×{mult:.3f} implies {want:+.2f}."))
        lo, hi = (layer.get("cap") or {}).get("lo"), (layer.get("cap") or {}).get("hi")
        if lo is not None and hi is not None and not (lo - 1e-3 <= mult <= hi + 1e-3):
            issues.append(_issue("cap_break", "break", f"The multiplier ×{mult:.3f} is outside its own cap ({lo:.3f} to {hi:.3f})."))
        pr = rnd(pred_raw, stat)
        steps.append({"id": "round_out", "label": f"Rounded ({'nearest 5 yards' if stat in YARD else 'whole number'}) = prediction {pr}", "after": float(pr), "source": "rule"})
        if layer.get("pred") is not None and pr != layer["pred"]:
            issues.append(_issue("round_break", "break", f"{num(pred_raw, stat)} rounds to {pr}, but the layer reports {layer['pred']}."))
        if stat in YARD and abs(pred_raw - pr) >= 2.0 and abs(pr - pin) < 1e-9 and abs(pred_raw - pin) >= 0.5:
            issues.append(_issue("layer_erased", "note",
                f"The football factors moved the number by {pred_raw - pin:+.1f} yards, but rounding to the nearest 5 returned it to {pr}, so they did not change the published prediction."))
        # ---- 8. range
        if vol and vol.get("model_floor") is not None and vol.get("model_ceiling") is not None and med is not None:
            p20, p80 = float(vol["model_floor"]), float(vol["model_ceiling"])
            sd_hi = (p80 - med) / Z_BAND * mult if p80 > med else None
            sd_lo = (med - p20) / Z_BAND * mult if 0 < p20 < med else (sd_hi if p20 <= 0 else None)
            if sd_hi is not None and sd_lo is not None:
                fl_raw, ce_raw = pred_raw - Z * sd_lo, pred_raw + Z * sd_hi
                rfl, rce = max(0, min(rnd(max(fl_raw, 0), stat), pr)), max(rnd(ce_raw, stat), pr)
                steps.append({"id": "range", "label": f"Range: 10th percentile {num(fl_raw, stat)}, 90th percentile {num(ce_raw, stat)} (spread {num(sd_lo, stat)} below / {num(sd_hi, stat)} above, from his 20th–80th percentile band {num(p20, stat)}–{num(p80, stat)})",
                              "floor_raw": fl_raw, "ceiling_raw": ce_raw, "after": None, "source": "stated"})
                step = 5 if stat in YARD else 1
                bad_f = abs(rfl - layer["floor"]) > step + (0.0 if stat in YARD else 0.0)
                bad_c = abs(rce - layer["ceiling"]) > step
                if bad_f or bad_c:
                    issues.append(_issue("range_break", "break",
                        f"The 10th/90th percentile recomputed from the stated range is {rfl} / {rce}, but the published floor / ceiling are {layer['floor']} / {layer['ceiling']}."))
    if pub and all(pub.get(k) is not None for k in ("floor", "prediction", "ceiling")) and steps:
        steps.append({"id": "text", "label": f"Published: floor {pub['floor']}, prediction {pub['prediction']}, ceiling {pub['ceiling']}."})
    # ---- 9. published vs layer
    if pub and layer:
        for k, a, b in (("floor", pub.get("floor"), layer.get("floor")), ("prediction", pub.get("prediction"), layer.get("pred")), ("ceiling", pub.get("ceiling"), layer.get("ceiling"))):
            if a is not None and b is not None and a != b:
                issues.append(_issue("published_differs", "break", f"Published {k} is {a} but the factor layer produced {b}."))
    if pub and pub.get("floor") is not None and pub.get("prediction") is not None and pub.get("ceiling") is not None:
        if not (pub["floor"] <= pub["prediction"] <= pub["ceiling"]):
            issues.append(_issue("order_break", "break", f"Floor {pub['floor']}, prediction {pub['prediction']}, ceiling {pub['ceiling']} are not in order."))
    if layer is None and not (pub or {}).get("prediction") is None:
        issues.append(_issue("no_layer", "note", "No football-factor record was attached to this line, so the factor step is not shown."))
    breaks = [i for i in issues if i["severity"] in ("break", "gap")]
    return {"ok": not breaks, "steps": steps, "issues": issues,
            "summary": ("Adds up." if not breaks else (("Math doesn't add up yet: " if any(i["severity"] == "break" for i in breaks) else "Some steps have no number yet: ") + "; ".join(i["text"] for i in breaks[:2])))}


def chain_lines(res, stat):
    """Plain-English lines for the write-up (each step shows its number and the running total)."""
    out = []
    for s in res.get("steps", []):
        sid = s["id"]
        if sid == "start":
            out.append(f"- {s['label']} = {num(s['after'], stat)}" + (" (start value derived from the same player's other line)" if s.get("source") == "cross-line" else ""))
        elif sid == "text":
            out.append(f"- {s['label']}")
        elif sid == "implied":
            out.append(f"- {s['label']}: {num(s['before'], stat)} → {num(s['after'], stat)}")
        elif sid in ("mod", "cal", "layer"):
            out.append(f"- {s['label']}: {num(s['before'], stat)} → {num(s['after'], stat)}")
        elif sid in ("uncal", "median"):
            lab = s["label"]
            extra = ""
            if s.get("recomputed") is not None and not s.get("ok", True):
                extra = f" (the steps above multiply to {num(s['recomputed'], stat)}, not {num(s['stated'], stat)})"
            elif s.get("stated") is not None and s.get("recomputed") is None and sid == "median" and abs(s["after"] - s["stated"]) > 1e-9:
                extra = f" (the model printed {num(s['stated'], stat)})"
            out.append(f"- {lab}: {num(s['after'], stat)}{extra}")
        else:
            out.append(f"- {s['label']}")
    return out


# ---------------------------------------------------------------------------------------------------- Poisson count lines
def _pois_cdf(k, lam):
    if lam <= 0:
        return 1.0
    term, tot = math.exp(-lam), 0.0
    for i in range(0, int(k) + 1):
        tot += term
        term *= lam / (i + 1)
    return tot


def _pois_q(q, lam):
    k = 0
    while _pois_cdf(k, lam) < q and k < 60:
        k += 1
    return k


def reconcile_poisson_line(stat, pub):
    """pass TD / INT: counts modelled as Poisson(lambda). Check the published floor / prediction / ceiling are the 10th percentile,
    median and 90th percentile of a single Poisson mean, and say which means fit. The mean itself is not on the line."""
    fl, pv, ce = (pub or {}).get("floor"), (pub or {}).get("prediction"), (pub or {}).get("ceiling")
    steps, issues = [], []
    if fl is None or pv is None or ce is None:
        return {"ok": False, "steps": steps, "issues": [_issue("no_layer", "gap", "Floor, prediction or ceiling missing, so nothing can be recomputed.")], "summary": "Some steps have no number yet."}
    fits = [x / 100.0 for x in range(5, 600) if _pois_q(0.10, x / 100.0) == round(fl) and _pois_q(0.50, x / 100.0) == round(pv) and _pois_q(0.90, x / 100.0) == round(ce)]
    steps.append({"id": "text", "label": "This count is modelled as a Poisson: the number of events in a game follows one average (the mean), and the floor / prediction / ceiling are that curve's 10th percentile, median and 90th percentile."})
    if fits:
        steps.append({"id": "text", "label": f"Check: a mean between {fits[0]:.2f} and {fits[-1]:.2f} gives exactly floor {num(fl, stat)}, prediction {num(pv, stat)}, ceiling {num(ce, stat)}."})
    else:
        issues.append(_issue("range_break", "break", f"No single Poisson mean gives floor {num(fl, stat)}, prediction {num(pv, stat)} and ceiling {num(ce, stat)} as 10th percentile, median and 90th percentile."))
    issues.append(_issue("no_number", "gap", "The mean (expected count) comes from the team touchdown model and is not printed on this line, so the steps before it cannot be shown here."))
    breaks = [i for i in issues if i["severity"] in ("break", "gap")]
    return {"ok": not any(i["severity"] == "break" for i in issues), "steps": steps, "issues": issues,
            "summary": "Some steps have no number yet: " + "; ".join(i["text"] for i in breaks[:2])}


def reconcile_sum_line(pub, comp):
    """rush+rec yds: the model sums his rushing and receiving medians (never below the rushing median). Show that sum against the
    published prediction. comp = {'rush yds': {floor, prediction, ceiling} | None, 'rec yds': ... }."""
    fl, pv, ce = (pub or {}).get("floor"), (pub or {}).get("prediction"), (pub or {}).get("ceiling")
    r, c = (comp or {}).get("rush yds"), (comp or {}).get("rec yds")
    steps, issues = [], []
    parts = [(n, x) for n, x in (("rushing", r), ("receiving", c)) if x and x.get("prediction") is not None]
    if not parts or pv is None:
        issues.append(_issue("no_number", "gap", "His rushing and receiving lines are not both on the published list, so the sum cannot be shown here."))
        return {"ok": True, "steps": steps, "issues": issues, "summary": "Some steps have no number yet: " + issues[0]["text"]}
    tot = sum(x["prediction"] for _, x in parts)
    steps.append({"id": "text", "label": " + ".join(f"{n} prediction {num(x['prediction'], 'rush yds')}" for n, x in parts) + f" = {num(tot, 'rush yds')}."})
    steps.append({"id": "text", "label": f"Published rush + receiving prediction: {num(pv, 'rush yds')}" + (f" (a difference of {pv - tot:+.0f} yards)." if abs(pv - tot) >= 0.5 else " (matches).")})
    if abs(pv - tot) > max(5.0, 0.10 * tot):
        issues.append(_issue("sum_break", "break", f"Rush + receiving prediction {num(pv, 'rush yds')} does not match the sum of its two parts ({num(tot, 'rush yds')}); the model's rule is the sum, never below the rushing part."))
    if r and r.get("prediction") is not None and pv < r["prediction"] - 0.5:
        issues.append(_issue("sum_break", "break", f"Rush + receiving prediction {num(pv, 'rush yds')} is below his rushing prediction {num(r['prediction'], 'rush yds')}, which the model's own rule forbids."))
    steps.append({"id": "text", "label": "The floor and ceiling use partial covariance between the two parts (not a plain sum), and that step has no printed number."})
    issues.append(_issue("no_number", "gap", "The rush + receiving floor and ceiling use 'partial covariance' with no printed number, so they cannot be recomputed."))
    br = [i for i in issues if i["severity"] in ("break", "gap")]
    return {"ok": not any(i["severity"] == "break" for i in issues), "steps": steps, "issues": issues,
            "summary": ("Math doesn't add up yet: " if any(i["severity"] == "break" for i in issues) else "Some steps have no number yet: ") + "; ".join(i["text"] for i in br[:2])}


def reconcile_missing(stat):
    """No volume record for this line at all: still a result, flagged, so every line carries a chain section."""
    i = _issue("no_number", "gap", "The model's step-by-step record (start value, adjustments, running total) was not attached to this line, so the arithmetic cannot be shown.")
    return {"ok": True, "steps": [], "issues": [i], "summary": "Some steps have no number yet: " + i["text"]}


# ---------------------------------------------------------------------------------------------------- R23 learned-model lines
# P0 Dec 18 2026 (James, Week 15: "326 of 1,248 lines failing"): since R23 (Dec 16) the published number for rush att, rush yds,
# receptions, rec yds and rush+rec yds is the R23 learned-model median, not the factor-layer number. The write-up kept printing the
# factor-layer arithmetic (for example McCaffrey rush att: factor layer 11, published 13), so the chain never reached the published
# number. This chain shows the real steps: the factor baseline (the old model's median and its rounded starting number), the R23
# learned-model median as a ratio of that starting number with its guard (clamp), the rounding, and the model range scaled by the
# same ratio, ending at the exact published floor / prediction / ceiling.
R23_CLAMP_DEFAULT = (0.5, 1.8)


def _r23_range_from_vol(vol):
    """Model range inputs for older builds that did not save them: the volume band printed in VOLUME_ALL.md (20th / 50th / 80th)."""
    if not vol or vol.get("model_floor") is None or vol.get("model_ceiling") is None:
        return None
    return {"kind": "normal", "p20": float(vol["model_floor"]), "p50": vol.get("model_prediction"), "p80": float(vol["model_ceiling"]), "n": vol.get("n")}


def reconcile_r23_line(stat, vol, r23, layer=None, pub=None, sibling=None, sib_ceil=None):
    """vol = volume row or None (rush+rec has none), r23 = R23_APPLIED.json line (or the older-build stand-in with exact=False),
    layer = the factor-layer record this line used to carry (now superseded), pub = published {floor, prediction, ceiling}."""
    import model_range as MR
    pub = pub or {}
    issues = []
    if vol:
        base = reconcile_volume_line(stat, vol, layer=None, pub=None, sibling=sibling)
        steps = list(base["steps"])
        issues = [i for i in base["issues"] if i["code"] != "no_layer"]
    else:
        steps = []
    v0 = r23.get("v0")
    clamp = tuple(r23.get("clamp") or R23_CLAMP_DEFAULT)
    pv = pub.get("prediction")
    exact = r23.get("exact", True)
    if v0 is None:
        issues.append(_issue("no_number", "gap", "The learned model's starting number for this line was not recorded, so its step cannot be shown."))
        return _r23_result(steps, issues)
    v0 = float(v0)
    med = (vol or {}).get("model_prediction")
    # ---- starting number (the factor baseline every older write-up began from)
    if vol and med is not None:
        exp = rnd(med, stat)
        steps.append({"id": "round_in", "label": ("Rounded to the nearest 5 yards" if stat in YARD else "Rounded to a whole number")
                      + f" for the starting number: {num(v0, stat)}", "after": v0, "source": "rule"})
        if abs(exp - v0) > (5 if stat in YARD else 1):
            issues.append(_issue("round_break", "break", f"Median {num(med, stat)} rounds to {exp}, but the learned model started from {num(v0, stat)}."))
    else:
        what = "his rushing + receiving yards" if stat == "rush+rec yds" else "this line"
        steps.append({"id": "start", "label": f"Start: the volume model's starting number for {what}", "after": v0, "source": "stated"})
    # ---- the old football-factor layer, shown but not used
    fl0 = r23.get("factor_layer") or ({"pred_in": layer.get("pred_in"), "mult": layer.get("mult_info") if layer.get("info_only") else layer.get("mult"),
                                       "pred": layer.get("pred"), "info_only": bool(layer.get("info_only"))} if layer else None)
    if fl0 and fl0.get("mult") is not None and fl0.get("pred_in") is not None:
        would = float(fl0["pred_in"]) * float(fl0["mult"])
        steps.append({"id": "text", "label": f"Football-factor layer (×{float(fl0['mult']):.3f}) would give {num(would, stat)}"
                      + (f", rounded {fl0['pred']}" if fl0.get("pred") is not None and not fl0.get("info_only") else "")
                      + ". Not used: the learned model below replaces it for this stat, so it does not change the published number."})
    # ---- R23 learned model
    r = r23.get("r23")
    if r is None:
        r = float(pv) if pv is not None else None
    if r is None:
        issues.append(_issue("no_number", "gap", "The learned model's median for this line was not recorded."))
        return _r23_result(steps, issues)
    r = float(r)
    ratio = float(r23.get("ratio") or (r / v0 if v0 else 1.0))
    inside = clamp[0] - 1e-9 <= ratio <= clamp[1] + 1e-9
    if not r23.get("ratio") and v0:
        # Only rounded numbers were recorded (older builds): 2 -> 4 reads as x2.0 though the real numbers (say 2.4 -> 3.6)
        # were inside the guard. Accept any ratio the rounding allows.
        lo, hi = max(r - 0.5, 0.0) / (v0 + 0.5), (r + 0.5) / max(v0 - 0.5, 0.5)
        inside = hi >= clamp[0] - 1e-9 and lo <= clamp[1] + 1e-9
    steps.append({"id": "mod", "label": f"Learned model (trained on past games, checked only on games it had not seen) predicts {num(r, stat)}: "
                  f"×{ratio:.3f} of the starting number (the guard only allows ×{clamp[0]:g} to ×{clamp[1]:g})",
                  "before": v0, "factor": ratio, "after": r, "source": "stated" if exact else "published"})
    if not inside:
        issues.append(_issue("clamp_break", "break", f"The learned-model ratio ×{ratio:.3f} is outside its guard (×{clamp[0]:g} to ×{clamp[1]:g}), so it should not have been used."))
    if abs(v0 * ratio - r) > max(0.01, 0.001 * abs(r)):
        issues.append(_issue("chain_break", "break", f"The starting number {num(v0, stat)} × {ratio:.3f} is {num(v0 * ratio, stat)}, not the learned-model median {num(r, stat)}."))
    pr = int(round(r))
    steps.append({"id": "round_out", "label": f"Rounded to a whole number = prediction {pr}", "after": float(pr), "source": "rule"})
    if not exact:
        issues.append(_issue("r23_raw_not_saved", "note", "This build did not save the learned model's unrounded median, so the step shows the published (rounded) value."))
    if pv is not None and pr != pv:
        issues.append(_issue("published_differs", "break", f"The learned model rounds to {pr} but the published prediction is {pv}."))
    # ---- model range, scaled by the same ratio
    rg = r23.get("range") or _r23_range_from_vol(vol)
    fl, ce = pub.get("floor"), pub.get("ceiling")
    b = None
    if rg:
        try:
            b = MR.band(stat, v0 * ratio, rg, scale=ratio)
        except Exception:  # noqa: BLE001
            b = None
    if b is not None:
        rfl, rce = min(int(b[0]), pr), max(int(b[1]), pr)
        src = "the model range" if exact and r23.get("range") else "the volume band printed for this line"
        steps.append({"id": "range", "label": f"Range: {src} (20th–80th percentile {num(rg.get('p20'), stat)}–{num(rg.get('p80'), stat)}"
                      + (f", {rg.get('n')} games" if rg.get("n") else "") + f") scaled by the same ×{ratio:.3f} gives 10th percentile {rfl} and 90th percentile {rce}",
                      "floor_raw": rfl, "ceiling_raw": rce, "after": None, "source": "stated"})
        rce = _ceiling_rule(stat, rce, pub.get("ceiling"), sib_ceil, steps)
        step = 5 if stat in YARD else 1
        if fl is not None and ce is not None:
            off = max(abs(rfl - fl), abs(rce - ce))
            if exact and r23.get("range") and off > 0:
                issues.append(_issue("range_break", "break", f"The 10th/90th percentile recomputed from the saved range is {rfl} / {rce}, but the published floor / ceiling are {fl} / {ce}."))
            elif off > step:
                issues.append(_issue("range_break", "break", f"The 10th/90th percentile recomputed from the volume band is {rfl} / {rce}, but the published floor / ceiling are {fl} / {ce}."))
            elif off > 0:
                issues.append(_issue("range_rounding", "note", f"Recomputed from the printed band the floor / ceiling are {rfl} / {rce}; published {fl} / {ce} (one rounding step, from the unrounded band this build did not save)."))
    elif fl is not None and ce is not None:
        issues.append(_issue("range_not_saved", "note", "This build did not save the range inputs for this line, so the floor and ceiling are shown as published."))
    if fl is not None and pv is not None and ce is not None:
        steps.append({"id": "text", "label": f"Published: floor {fl}, prediction {pv}, ceiling {ce}."})
        if not (fl <= pv <= ce):
            issues.append(_issue("order_break", "break", f"Floor {fl}, prediction {pv}, ceiling {ce} are not in order."))
    if stat == "rush+rec yds":
        issues.append(_issue("r23_combined", "note", "The learned model predicts rushing + receiving yards as one number, so it is not the sum of the separate rushing and receiving lines."))
    return _r23_result(steps, issues)


def _r23_result(steps, issues):
    breaks = [i for i in issues if i["severity"] in ("break", "gap")]
    return {"ok": not breaks, "steps": steps, "issues": issues,
            "summary": ("Adds up." if not breaks else (("Math doesn't add up yet: " if any(i["severity"] == "break" for i in breaks) else "Some steps have no number yet: ")
                                                     + "; ".join(i["text"] for i in breaks[:2])))}


def _ceiling_rule(stat, rce, ce, sib_ceil, steps):
    """rush + receiving yards: the published ceiling is never below his rushing or receiving ceiling (thresholds.py display rule).
    When that rule raised it, show the step and return the raised ceiling; otherwise return rce unchanged."""
    if stat != "rush+rec yds" or ce is None or sib_ceil is None or rce is None:
        return rce
    if rce < ce and int(sib_ceil) == int(ce):
        steps.append({"id": "text", "label": f"Ceiling raised from {rce} to {ce}: a rush + receiving ceiling is never below his own rushing or receiving ceiling ({ce})."})
        return int(ce)
    return rce


# ---------------------------------------------------------------------------------------------------- lines with no volume chain
# P0 Dec 18 2026 (Week 15: team lines, pass TD / INT, team FGs / sacks and rush + receiving lines said "Some steps have no number
# yet"). thresholds.py now saves LINE_MATH.json with every number behind each published line; this chain prints them all and ends at
# the exact published floor / prediction / ceiling.
_LM_START = {
    "team points": "Projected team points from the game simulation",
    "team total yards": "Projected team total yards (team model median)",
    "team sacks": "Expected sacks from the team sack-rate model (the Poisson mean)",
    "team FGs": "Expected field goals from the team scoring model (the Poisson mean)",
    "pass TD": "Expected passing touchdowns from the team touchdown model (the Poisson mean)",
    "INT": "Expected interceptions from the team turnover model (the Poisson mean)",
    "rush+rec yds": "Rush + receiving yards median from the volume model (his rushing and receiving parts combined, never below the rushing part)",
}


def reconcile_line_math(stat, lm, pub=None, sib_ceil=None, parts=None):
    """lm = LINE_MATH.json record for this line; pub = published {floor, prediction, ceiling}; sib_ceil = his highest rushing /
    receiving ceiling in the same game (rush + receiving lines); parts = {'rush yds': pred, 'rec yds': pred} for a context note."""
    import model_range as MR
    pub = pub or {}
    steps, issues = [], []
    det = lm.get("detail") or {}
    fl, pv, ce = pub.get("floor"), pub.get("prediction"), pub.get("ceiling")
    mode = lm.get("mode")
    kind = det.get("kind")
    step = 5 if stat in YARD or stat == "team total yards" else 1
    if kind == "poisson":
        lam0 = lm.get("lam", lm.get("v0"))
        steps.append({"id": "text", "label": f"Start: {_LM_START.get(stat, 'Expected count (the Poisson mean)')} = {float(lam0):.2f}"})
        lam = float(det.get("lam", lam0))
        if mode == "ml":
            mult = float(lm.get("mult") or 1.0)
            steps.append({"id": "text", "label": f"Football-factor layer (×{mult:.3f}): {float(lam0):.2f} → {lam:.2f}"})
            pr = int(round(lam))
            steps.append({"id": "text", "label": f"Rounded to a whole number = prediction {pr}"})
        else:
            from scipy.stats import poisson
            pr = int(poisson.median(max(lam, 1e-9)))
            steps.append({"id": "text", "label": f"Median of a Poisson count with that mean = prediction {pr}"})
        b = MR.poisson_band(lam)
        rfl, rce = (min(b[0], pr), max(b[1], pr)) if b else (None, None)
        if mode == "ml" and lm.get("old_floor") is not None and rfl is not None:
            rfl = min(rfl, int(lm["old_floor"]))
        steps.append({"id": "text", "label": f"Floor = the largest count reached at least 90% of the time with mean {lam:.2f}: {rfl}"
                      + ("; never above the prediction" if b and b[0] > pr else "")
                      + ("; never above the floor before the factor layer" if mode == "ml" and lm.get("old_floor") is not None else "")
                      + f". Ceiling = the 90th percentile: {rce}" + ("; never below the prediction" if b and b[1] < pr else "") + "."})
    elif kind == "samples":
        v0 = float(lm.get("v0"))
        steps.append({"id": "start", "label": _LM_START.get(stat, "Start"), "after": v0, "source": "stated"})
        sc = float(det.get("scale") or 1.0)
        if mode == "ml" and abs(sc - 1.0) > 1e-9:
            steps.append({"id": "mod", "label": f"Football-factor layer (×{sc:.3f})", "before": v0, "factor": sc, "after": v0 * sc, "source": "stated"})
        pr = int(lm.get("pred"))
        steps.append({"id": "text", "label": f"Rounded = prediction {pr}"})
        lo, hi = det.get("lo"), det.get("hi")
        rfl = max(0, min(MR.rnd(max(lo, 0.0), stat), pr)) if lo is not None else None
        rce = max(MR.rnd(hi, stat), pr) if hi is not None else None
        steps.append({"id": "text", "label": f"Range: across {det.get('n_sims')} simulated games the 10th percentile is {lo:.1f} and the 90th percentile is {hi:.1f}"
                      + (f" (scaled ×{sc:.3f})" if abs(sc - 1.0) > 1e-9 else "") + f", rounded = floor {rfl}, ceiling {rce}."})
    elif kind == "normal":
        v0 = float(lm.get("v0"))
        steps.append({"id": "start", "label": _LM_START.get(stat, "Model median"), "after": v0, "source": "stated"})
        sc = float(det.get("scale") or 1.0)
        if mode == "ml" and abs(sc - 1.0) > 1e-9:
            steps.append({"id": "mod", "label": f"Football-factor layer (×{sc:.3f})", "before": v0, "factor": sc, "after": v0 * sc, "source": "stated"})
        pr = int(lm.get("pred"))
        steps.append({"id": "text", "label": ("Rounded to the nearest 5 yards" if step == 5 else "Rounded to a whole number") + f" = prediction {pr}"})
        med = float(det.get("med"))
        z, sdl, sdh, lo, hi = det.get("z"), det.get("sd_lo"), det.get("sd_hi"), det.get("lo"), det.get("hi")
        if det.get("sd") is not None:
            sp = f"its spread (standard deviation {num(det['sd'], stat)}" + (f" × {sc:.3f}" if abs(sc - 1.0) > 1e-9 else "") + ")"
        else:
            sp = (f"its 20th–80th percentile band {num(det.get('p20'), stat)}–{num(det.get('p80'), stat) if det.get('p80') is not None else num(det.get('p50'), stat)}"
                  f" around {num(det.get('p50'), stat)}, read as a spread of {sdl:.1f} below and {sdh:.1f} above")
        zt = (f"{z:.2f} (the 90th-percentile multiplier for a {det.get('n')}-game sample)" if det.get("small_n") else f"{z:.2f}")
        rfl = max(0, min(MR.rnd(max(lo, 0.0), stat), pr))
        rce = max(MR.rnd(hi, stat), pr)
        steps.append({"id": "text", "label": f"Range: from {sp}: floor = {med:.1f} − {zt} × {sdl:.1f} = {lo:.1f}, rounded {rfl}; "
                      f"ceiling = {med:.1f} + {z:.2f} × {sdh:.1f} = {hi:.1f}, rounded {rce}."})
    else:
        issues.append(_issue("no_number", "gap", "The numbers behind this line's range were not saved, so the floor and ceiling cannot be recomputed."))
        return _r23_result(steps, issues)
    rce = _ceiling_rule(stat, rce, ce, sib_ceil if sib_ceil is not None else ((lm.get("ceiling_rule") or {}).get("to")), steps)
    if stat == "rush+rec yds" and parts:
        tot = sum(v for v in parts.values() if v is not None)
        if parts and tot:
            issues.append(_issue("parts_note", "note", f"His separate rushing and receiving predictions add to {num(tot, stat)}; this line uses the volume model's own combined median."))
    if fl is not None and pv is not None and ce is not None:
        steps.append({"id": "text", "label": f"Published: floor {fl}, prediction {pv}, ceiling {ce}."})
        if pr != pv:
            issues.append(_issue("published_differs", "break", f"The steps above give prediction {pr}, but the published prediction is {pv}."))
        if rfl is None or rce is None or rfl != fl or rce != ce:
            issues.append(_issue("range_break", "break", f"The steps above give floor {rfl} / ceiling {rce}, but the published floor / ceiling are {fl} / {ce}."))
        if not (fl <= pv <= ce):
            issues.append(_issue("order_break", "break", f"Floor {fl}, prediction {pv}, ceiling {ce} are not in order."))
    return _r23_result(steps, issues)
