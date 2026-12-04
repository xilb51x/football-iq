"""Current injury report for ol_out before the official inactive list exists.

The weekly refit reads nflverse injuries for completed weeks. The upcoming week is not in that
file yet, so every upcoming row was 0. This module fills that week from the current football
injury report (Out / Doubtful) and from a suspension on the ESPN football transaction list.

Official inactives, once they exist in the nflverse file for that week, stay the source.
No betting, lines, odds, or Kalshi fields are read.
"""
from __future__ import annotations

import json
import re
import urllib.request

OUT_STATUS = {"Out", "Doubtful"}
NFL_INJURY_URL = "https://www.nfl.com/injuries/league/{season}/reg{week}"
ESPN_INJURY_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries"
ESPN_TX_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/transactions?limit=200"
_SUSPEND = re.compile(r"suspend", re.I)
_SUFFIX = re.compile(r"\b(jr|sr|ii|iii|iv)\b", re.I)
_TEAM_FIX = {"AZ": "ARI", "WSH": "WAS", "LAR": "LA", "JAC": "JAX"}


def norm_name(name):
    s = _SUFFIX.sub("", re.sub(r"[.']", "", str(name or "").lower()))
    return " ".join(s.split())


def norm_team(team):
    t = str(team or "").strip().upper()
    return _TEAM_FIX.get(t, t)


def name_index(players):
    """display_name -> gsis_id. A duplicated name maps to None so we do not attach the wrong player."""
    counts, ids = {}, {}
    if players is None:
        return {}
    rows = players[["gsis_id", "display_name"]].itertuples(index=False) if hasattr(players, "itertuples") else players
    for row in rows:
        gsis = row.gsis_id if hasattr(row, "gsis_id") else row[0]
        name = row.display_name if hasattr(row, "display_name") else row[1]
        key = norm_name(name)
        if not key or not gsis:
            continue
        counts[key] = counts.get(key, 0) + 1
        ids[key] = str(gsis)
    return {k: v for k, v in ids.items() if counts[k] == 1}


def rows_to_gsis(rows, names):
    """rows of {team, name, status} with status Out or Doubtful -> {team: set(gsis)}."""
    out = {}
    for row in rows or []:
        if str(row.get("status") or "") not in OUT_STATUS:
            continue
        team = norm_team(row.get("team"))
        gsis = names.get(norm_name(row.get("name")))
        if team and gsis:
            out.setdefault(team, set()).add(gsis)
    return out


def parse_nfl_injury_html(html, expect_week=None):
    """NFL.com injury report rows. A page whose title is a different week is stale and returns []."""
    text = html or ""
    title = re.search(r"<title>[^<]*Week (\d+)", text)
    if expect_week is not None and title and int(title.group(1)) != int(expect_week):
        return []
    if expect_week is not None and not title:
        return []
    rows = []
    for m in re.finditer(r'd3-o-section-sub-title"><span>([^<]+)</span>(?:(?!d3-o-section-sub-title).)*?<tbody>(.*?)</tbody>', text, re.S):
        team_name = m.group(1).strip()
        for tr in re.findall(r"<tr>(.*?)</tr>", m.group(2), re.S):
            td = [re.sub("<[^>]+>", "", x).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
            if len(td) >= 5:
                rows.append({"team_name": team_name, "name": td[0], "pos": td[1], "status": td[4]})
    return rows


def parse_espn_injuries(payload):
    rows = []
    data = payload if isinstance(payload, dict) else {}
    for team in data.get("injuries") or []:
        name = team.get("displayName")
        for inj in team.get("injuries") or []:
            athlete = inj.get("athlete") or {}
            rows.append({
                "team_name": name,
                "name": athlete.get("displayName"),
                "pos": (athlete.get("position") or {}).get("abbreviation"),
                "status": inj.get("status"),
            })
    return rows


def suspended_names(transactions):
    """(team abbr, description) for football suspensions. Other transactions are not an injury."""
    out = []
    items = transactions if isinstance(transactions, list) else (transactions or {}).get("transactions") or []
    for item in items:
        desc = str(item.get("description") or "")
        if not _SUSPEND.search(desc):
            continue
        team = ((item.get("team") or {}).get("abbreviation")) or ""
        out.append((norm_team(team), desc))
    return out


def gsis_in_text(description, names):
    """Match a player's normalized name when it appears in the transaction sentence."""
    text = norm_name(description)
    found = [gsis for name, gsis in names.items() if name and name in text]
    # Prefer the longest name so "josh allen" wins over a shorter overlapping name.
    if not found:
        return None
    ranked = sorted(((n, g) for n, g in names.items() if n and n in text), key=lambda x: len(x[0]), reverse=True)
    return ranked[0][1]


def merge_suspensions(by_team, transactions, names):
    out = {t: set(v) for t, v in (by_team or {}).items()}
    for team, desc in suspended_names(transactions):
        gsis = gsis_in_text(desc, names)
        if team and gsis:
            out.setdefault(team, set()).add(gsis)
    return out


def _get(url, timeout=30):
    if not url.startswith("https://www.nfl.com/injuries/") and not url.startswith("https://site.api.espn.com/apis/site/v2/sports/football/nfl/"):
        raise ValueError("injury source is not a football injury or transaction URL")
    req = urllib.request.Request(url, headers={"User-Agent": "football-iq-injury-report/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310
        return r.read()


def _apply_team_names(rows, full_to_abbr):
    out = []
    for row in rows:
        team = full_to_abbr.get(row.get("team_name"))
        if not team:
            continue
        out.append({"team": team, "name": row.get("name"), "status": row.get("status")})
    return out


def upcoming_ol_out(season, week, players, full_to_abbr, opener=None):
    """{team: set(gsis)} for the upcoming week. Fail-soft: a dead page returns what the other source had.

    `full_to_abbr` maps 'Dallas Cowboys' -> 'DAL'. `opener(url) -> bytes` is injectable in tests.
    """
    fetch = opener or _get
    names = name_index(players)
    rows = []
    try:
        html = fetch(NFL_INJURY_URL.format(season=int(season), week=int(week)))
        text = html.decode("utf-8", "ignore") if isinstance(html, (bytes, bytearray)) else str(html)
        rows = _apply_team_names(parse_nfl_injury_html(text, expect_week=week), full_to_abbr)
    except Exception:  # noqa: BLE001
        rows = []
    if not rows:
        try:
            raw = fetch(ESPN_INJURY_URL)
            payload = json.loads(raw.decode("utf-8", "ignore") if isinstance(raw, (bytes, bytearray)) else raw)
            rows = _apply_team_names(parse_espn_injuries(payload), full_to_abbr)
        except Exception:  # noqa: BLE001
            rows = []
    by_team = rows_to_gsis(rows, names)
    try:
        raw = fetch(ESPN_TX_URL)
        payload = json.loads(raw.decode("utf-8", "ignore") if isinstance(raw, (bytes, bytearray)) else raw)
        by_team = merge_suspensions(by_team, payload, names)
    except Exception:  # noqa: BLE001
        pass
    return by_team
