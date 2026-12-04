#!/usr/bin/env python3
"""One-time Wayback backfill of the ESPN trench article and the two Sharp Football team tables.

Runs inside the football-metrics-r21 refit (no write token). The publish job does not run this script.
Fetches with curl --compressed because Wayback id_ responses are gzip. Each page is parsed with the
existing strict parsers. ESPN asof_week is the page's "Through Week N". Sharp asof_week comes from the
page's updated ISO date, never the archive capture date. A snapshot is stored under
{"<season>": {"<asof_week>": {...}}} and is readable only for weeks strictly after that asof_week.

Football pages only. No betting, lines, odds, or Kalshi URLs. Nothing here is printed from the environment.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
import urllib.parse

import free_sources as FS

# Daily ESPN captures exist from Sep 15 through Dec 3 2026. Sharp captures are the known days plus our saved copy.
ESPN_FROM, ESPN_TO = "20260915", "20261203"
SHARP_PERSONNEL_DAYS = ("20260918", "20260923", "20261019", "20261020", "20261120", "20261121", "20261202")
SHARP_COVERAGE_DAYS = ("20260923", "20261002", "20261103", "20261105", "20261108", "20261109", "20261112", "20261202")
MIN_INTERVAL_S = 1.0
COMPLETED_THROUGH = 12  # live page is Through Week 12; week 13 is the upcoming slate


def wayback_id_url(original, timestamp):
    return f"https://web.archive.org/web/{timestamp}id_/{original}"


def cdx_url(original, start, end):
    q = urllib.parse.urlencode({
        "url": original,
        "from": start,
        "to": end,
        "output": "json",
        "fl": "timestamp,original,statuscode,digest",
        "filter": "statuscode:200",
        "collapse": "digest",
    })
    return "https://web.archive.org/cdx/search/cdx?" + q


def curl_compressed(url, timeout=60):
    """One GET. --compressed sends Accept-Encoding and unwraps it. A leftover gzip body is unwrapped again."""
    FS.check_url(url)
    time.sleep(MIN_INTERVAL_S)  # polite: one request at a time, at least 1 s apart (same spacing as free_sources.Fetcher)
    proc = subprocess.run(
        ["curl", "--compressed", "--fail", "--silent", "--show-error", "--location",
         "--max-time", str(int(timeout)), "--retry", "2", "--retry-delay", "1",
         "-A", FS.UA, url],
        capture_output=True,
    )
    if proc.returncode != 0:
        err = (proc.stderr or b"").decode("utf-8", "ignore")[:180]
        raise FS.FetchError(f"curl {proc.returncode} {err}")
    data = FS.decode_body(proc.stdout)
    if not data:
        raise FS.FetchError(f"empty body {url}")
    return data


def cdx_timestamps(fetch, original, start, end):
    """Unique capture timestamps (newest digest last). Empty when CDX has nothing. Raises on a bad body."""
    raw = fetch(cdx_url(original, start, end))
    text = raw.decode("utf-8", "ignore") if isinstance(raw, (bytes, bytearray)) else str(raw)
    rows = json.loads(text)
    if not isinstance(rows, list) or len(rows) < 2:
        return []
    out = []
    for row in rows[1:]:
        if not row or row[2] not in (None, "200", 200):
            continue
        ts = str(row[0])
        if ts.isdigit():
            out.append(ts)
    return out


def _keep(history, snap):
    return FS.history_put_newer(history, snap)


def backfill(fetch, personnel_html=None, coverage_html=None, completed_through=COMPLETED_THROUGH):
    """Parse every capture `fetch` can read. `fetch(url) -> bytes`. One bad page is skipped, not fatal."""
    report = {"errors": [], "espn_fetched": 0, "personnel_fetched": 0, "coverage_fetched": 0}
    espn_hist, pers_hist, cov_hist = {}, {}, {}

    def take(bucket, name, url, parse):
        try:
            body = FS.decode_body(fetch(url))
            html = body.decode("utf-8", "ignore") if isinstance(body, (bytes, bytearray)) else str(body)
            snap = parse(html)
            return snap
        except Exception as e:  # noqa: BLE001
            report["errors"].append(f"{name}: {type(e).__name__}: {str(e)[:140]}")
            return None

    try:
        stamps = cdx_timestamps(fetch, FS.ESPN_TRENCH_URL, ESPN_FROM, ESPN_TO)
    except Exception as e:  # noqa: BLE001
        stamps = []
        report["errors"].append(f"espn cdx: {type(e).__name__}: {str(e)[:140]}")
    for ts in stamps:
        snap = take("espn", ts, wayback_id_url(FS.ESPN_TRENCH_URL, ts),
                    lambda html: FS.parse_espn_trench(html, expect_season=2026))
        if snap:
            # Capture id sorts oldest to newest, so a later page of the same Through Week replaces the earlier one.
            espn_hist = _keep(espn_hist, dict(snap, updated=str(ts)))
            report["espn_fetched"] += 1

    def sharp_days(url, days, parser, key):
        hist = {}
        seen = set()
        for day in days:
            try:
                found = cdx_timestamps(fetch, url, day, day)
            except Exception as e:  # noqa: BLE001
                found = []
                report["errors"].append(f"{key} cdx {day}: {type(e).__name__}: {str(e)[:120]}")
            for ts in found:
                if ts in seen:
                    continue
                seen.add(ts)
                snap = take(key, f"{key}:{day}", wayback_id_url(url, ts), parser)
                if not snap:
                    continue
                try:
                    stamped = FS.stamp_sharp_week(snap, FS.asof_week_from_updated(snap.get("updated"), snap["season"]))
                except Exception as e:  # noqa: BLE001
                    report["errors"].append(f"{key} stamp {day}: {type(e).__name__}: {str(e)[:120]}")
                    continue
                hist = _keep(hist, stamped)
                report[f"{key}_fetched"] += 1
        return hist

    pers_hist = sharp_days(FS.SHARP_PERSONNEL_URL, SHARP_PERSONNEL_DAYS,
                           lambda html: FS.parse_sharp_personnel(html, expect_season=2026), "personnel")
    cov_hist = sharp_days(FS.SHARP_COVERAGE_URL, SHARP_COVERAGE_DAYS,
                          lambda html: FS.parse_sharp_coverage(html, expect_season=2026), "coverage")

    def from_file(html, parser, hist, key):
        if not html:
            return hist
        try:
            # A filesystem path is a string that is not markup. A caller may also pass the HTML itself.
            if isinstance(html, str) and not html.lstrip().startswith("<"):
                text = open(html, encoding="utf-8", errors="ignore").read()
            elif isinstance(html, str):
                text = html
            else:
                text = FS.decode_body(html).decode("utf-8", "ignore")
            snap = parser(text)
            stamped = FS.stamp_sharp_week(snap, FS.asof_week_from_updated(snap.get("updated"), snap["season"]))
            report[f"{key}_copy_asof"] = int(stamped["asof_week"])
            report[f"{key}_copy_updated"] = stamped.get("updated")
            return _keep(hist, stamped)
        except Exception as e:  # noqa: BLE001
            report["errors"].append(f"{key} copy: {type(e).__name__}: {str(e)[:140]}")
            return hist

    pers_hist = from_file(personnel_html, lambda t: FS.parse_sharp_personnel(t, expect_season=2026), pers_hist, "personnel")
    cov_hist = from_file(coverage_html, lambda t: FS.parse_sharp_coverage(t, expect_season=2026), cov_hist, "coverage")

    def weeks(hist):
        return sorted(int(w) for w in (hist.get("2026") or {}))

    ew, pw, cw = weeks(espn_hist), weeks(pers_hist), weeks(cov_hist)
    report.update({
        "espn_asof_weeks": ew,
        "personnel_asof_weeks": pw,
        "coverage_asof_weeks": cw,
        "completed_through": int(completed_through),
        "espn_rows": FS.snapshot_rows_after(ew, completed_through),
        "personnel_rows": FS.snapshot_rows_after(pw, completed_through),
        "coverage_rows": FS.snapshot_rows_after(cw, completed_through),
        "team_min_rows": FS.TEAM_MIN_ROWS,
    })
    for name, rows in (("espn", report["espn_rows"]), ("personnel", report["personnel_rows"]), ("coverage", report["coverage_rows"])):
        report[f"{name}_gate_160"] = rows >= FS.TEAM_MIN_ROWS
    # Which Sharp-only / trench features have enough completed rows to leave the coverage gate.
    report["turns_on"] = {
        "ol_pbwr": report["espn_gate_160"],
        "ol_rbwr": report["espn_gate_160"],
        "opp_dl_prwr": report["espn_gate_160"],
        "opp_dl_rswr": report["espn_gate_160"],
        "pers13": report["personnel_gate_160"],
        "pers22": report["personnel_gate_160"],
        "pers_2te": report["personnel_gate_160"],
        "pers_2rb": report["personnel_gate_160"],
        "pers_3wr": report["personnel_gate_160"],
        "opp_zone": report["coverage_gate_160"],
        "opp_mid_closed": report["coverage_gate_160"],
        "opp_mid_open": report["coverage_gate_160"],
    }
    return {"espn_trench": espn_hist, "sharp_personnel": pers_hist, "sharp_coverage": cov_hist, "report": report}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    ap.add_argument("--personnel-html", default="")
    ap.add_argument("--coverage-html", default="")
    ap.add_argument("--through-week", type=int, default=COMPLETED_THROUGH)
    args = ap.parse_args()
    result = backfill(curl_compressed, args.personnel_html or None, args.coverage_html or None, args.through_week)
    # The report is counts and week numbers only. Team rates stay in the history blocks.
    FS._scan_keys({k: v for k, v in result.items() if k != "report"})
    with open(args.out, "w") as f:
        json.dump(result, f)
    rep = result["report"]
    print(
        "wayback backfill"
        f" espn_weeks={rep['espn_asof_weeks']} rows={rep['espn_rows']} gate160={rep['espn_gate_160']}"
        f" personnel_weeks={rep['personnel_asof_weeks']} rows={rep['personnel_rows']} gate160={rep['personnel_gate_160']}"
        f" coverage_weeks={rep['coverage_asof_weeks']} rows={rep['coverage_rows']} gate160={rep['coverage_gate_160']}"
        f" errors={len(rep['errors'])}"
    )
    for err in rep["errors"][:12]:
        print("wayback", err)


if __name__ == "__main__":
    main()
