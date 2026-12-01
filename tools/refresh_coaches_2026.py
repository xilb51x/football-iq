#!/usr/bin/env python3
"""Optional audit/refresh of football/data/coaches_2026.csv from Wikipedia 2026 lists.

Fetches the current NFL head-coach, offensive-coordinator, and defensive-coordinator
pages and prints a side-by-side audit against the committed table. By default it does
NOT overwrite the CSV (mid-season week-ranged rows such as CAR's Evero/Wash and
ARI's Rallis/Austin spans are curated by hand and never replaced by --write).

Usage:
  python3 tools/refresh_coaches_2026.py            # audit only
  python3 tools/refresh_coaches_2026.py --write    # rewrite names/since years (keeps play-caller roles)
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "football" / "data" / "coaches_2026.csv"
UA = "football-iq-coaches-refresh/1.0 (read-only audit; +https://github.com/xilb51x/football-iq)"
PAGES = {
    "hc": "https://en.wikipedia.org/wiki/List_of_current_NFL_head_coaches",
    "oc": "https://en.wikipedia.org/wiki/List_of_current_National_Football_League_offensive_coordinators",
    "dc": "https://en.wikipedia.org/wiki/List_of_current_NFL_defensive_coordinators",
}
TEAM = {
    "Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL",
    "Buffalo Bills": "BUF", "Carolina Panthers": "CAR", "Chicago Bears": "CHI",
    "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE", "Dallas Cowboys": "DAL",
    "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB",
    "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX",
    "Kansas City Chiefs": "KC", "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC",
    "Los Angeles Rams": "LA", "Miami Dolphins": "MIA", "Minnesota Vikings": "MIN",
    "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG",
    "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT",
    "San Francisco 49ers": "SF", "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB",
    "Tennessee Titans": "TEN", "Washington Commanders": "WAS",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def strip_tags(s):
    s = re.sub(r"<sup[^>]*>.*?</sup>", "", s, flags=re.I | re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).replace("\xa0", " ").strip()


def parse_coord_tables(html, kind):
    """Pull (team, name, since) from the Wikipedia OC/DC wikitables."""
    out = {}
    # each data row typically: team cell, coordinator, since year
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.I | re.S):
        cells = [strip_tags(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.I | re.S)]
        cells = [c for c in cells if c and c not in {"AFC", "NFC", "AFC East", "AFC North", "AFC South",
                                                      "AFC West", "NFC East", "NFC North", "NFC South", "NFC West"}]
        if len(cells) < 3:
            continue
        team = None
        for i, c in enumerate(cells):
            if c in TEAM or c in TEAM.values():
                team = TEAM.get(c, c)
                rest = cells[i + 1:]
                break
        if not team:
            continue
        name, since = None, None
        for c in rest:
            m = re.search(r"(19|20)\d{2}", c)
            if m and since is None and len(c) <= 12:
                since = int(m.group(0))
            elif name is None and re.search(r"[A-Za-z]", c) and not re.fullmatch(r"\d+", c):
                # first non-year text after the team is the coach name
                name = re.sub(r"\[.*?\]", "", c).strip()
        if team and name:
            out[team] = (name, since)
    return out


def parse_hc_table(html):
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.I | re.S):
        cells = [strip_tags(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.I | re.S)]
        if len(cells) < 3:
            continue
        team = TEAM.get(cells[0]) or (cells[0] if cells[0] in TEAM.values() else None)
        if not team:
            continue
        # team, (image), coach, hired
        name, hired = None, None
        for c in cells[1:]:
            if name is None and re.search(r"[A-Za-z]", c) and not re.fullmatch(r"[\d.,]+", c) and len(c) > 3:
                if c in TEAM or "record" in c.lower():
                    continue
                name = re.sub(r"\[.*?\]", "", c).strip()
                continue
            if name and hired is None:
                m = re.match(r"(19|20)\d{2}$", c)
                if m:
                    hired = int(c)
                    break
        if team and name:
            out[team] = (name, hired)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="rewrite names/since years in the CSV")
    args = ap.parse_args()
    try:
        hc, oc, dc = parse_hc_table(get(PAGES["hc"])), parse_coord_tables(get(PAGES["oc"]), "oc"), parse_coord_tables(get(PAGES["dc"]), "dc")
    except Exception as e:  # noqa: BLE001
        print("refresh failed (Wikipedia unreachable):", e, file=sys.stderr)
        return 1
    print(f"wikipedia rows  hc={len(hc)} oc={len(oc)} dc={len(dc)}")
    rows = list(csv.DictReader(TABLE.open()))

    def _is_current_span(row, rows):
        """Wikipedia lists current staff; do not overwrite earlier mid-season spans."""
        same = [r for r in rows if r.get("team") == row.get("team") and r.get("season") == row.get("season")]
        if len(same) <= 1:
            return True
        def wf(r):
            try:
                return int(r.get("week_from") or 1)
            except ValueError:
                return 1
        return wf(row) == max(wf(r) for r in same)

    diffs = 0
    for row in rows:
        if not _is_current_span(row, rows):
            continue  # keep curated prior-coordinator rows (e.g. CAR Evero weeks 1-8)
        t = row["team"]
        for kind, got, name_k, since_k in (
            ("HC", hc.get(t), "hc", "hc_since"),
            ("OC", oc.get(t), "oc", "oc_since"),
            ("DC", dc.get(t), "dc", "dc_since"),
        ):
            if not got:
                print(f"MISSING {kind} {t}")
                diffs += 1
                continue
            name, since = got
            if name and row.get(name_k) and name.split()[-1].lower() != row[name_k].split()[-1].lower():
                print(f"DIFF {kind} {t}: table={row[name_k]!r} wiki={name!r}")
                diffs += 1
                if args.write:
                    row[name_k] = name
            if since and str(row.get(since_k)) != str(since):
                print(f"DIFF {kind} since {t}: table={row.get(since_k)!r} wiki={since!r}")
                diffs += 1
                if args.write:
                    row[since_k] = since
    if args.write:
        with TABLE.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader(); w.writerows(rows)
        print("wrote", TABLE)
    else:
        print(f"{diffs} difference(s); rerun with --write to update names/since (play-caller roles are kept).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
