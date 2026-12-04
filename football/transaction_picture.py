#!/usr/bin/env python3
"""Football transaction picture for the pre-kickoff freeze watch.

A suspension, injured reserve, PUP, reserve, or release changes who is available.
The picture is {team: [sorted labels]} written to transactions.json. The freeze watch
compares it with the last freeze and, before kickoff only, rebuilds that game.

ESPN's NFL transactions list only. No betting, line, odds, or Kalshi text is stored.
A failed fetch writes nothing, so a previous picture is not wiped.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request

TX_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/transactions?limit=200"
_FIX = {"AZ": "ARI", "WSH": "WAS", "LAR": "LA", "JAC": "JAX"}
_NEG = re.compile(r"suspend|injured reserve|\bIR\b|reserve/|non-football|\bPUP\b|releas|waiv|terminat", re.I)
_MARKET = re.compile(r"spread|odds|moneyline|kalshi|sportsbook|betting", re.I)


def norm_team(abbr):
    t = str(abbr or "").strip().upper()
    return _FIX.get(t, t)


def picture(transactions):
    """Availability changes only. Labels are stable (date, team, kind, description) so a reworded pull still matches."""
    items = transactions if isinstance(transactions, list) else (transactions or {}).get("transactions") or []
    out = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        desc = " ".join(str(item.get("description") or "").split())
        if not desc or _MARKET.search(desc) or not _NEG.search(desc):
            continue
        team = norm_team((item.get("team") or {}).get("abbreviation"))
        if not team:
            continue
        kind = "suspension" if re.search(r"suspend", desc, re.I) else "transaction"
        date = str(item.get("date") or "")[:10]
        label = f"{date}|{kind}|{desc[:140]}"
        out.setdefault(team, set()).add(label)
    return {t: sorted(v) for t, v in sorted(out.items())}


def fetch_picture(opener=None):
    fetch = opener or _get
    raw = fetch(TX_URL)
    text = raw.decode("utf-8", "ignore") if isinstance(raw, (bytes, bytearray)) else raw
    return picture(json.loads(text))


def _get(url, timeout=30):
    if not str(url).startswith("https://site.api.espn.com/apis/site/v2/sports/football/nfl/transactions"):
        raise ValueError("not the football transaction list")
    req = urllib.request.Request(url, headers={"User-Agent": "football-iq-transactions/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310
        return r.read()


def main():
    dest = "transactions.json"
    try:
        pic = fetch_picture()
    except Exception as e:  # noqa: BLE001
        print(f"transaction picture unavailable ({type(e).__name__}: {str(e)[:120]}); previous picture kept")
        return 0
    with open(dest, "w") as f:
        json.dump(pic, f, indent=1, sort_keys=True)
    print(f"transaction picture wrote {dest} ({sum(len(v) for v in pic.values())} availability moves)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
