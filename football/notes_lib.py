"""Weekly QB notes: the hand-written file plus the auto-generated starter override.

  notes/week<N>.json        hand-written (or qb_notes_auto.py filled) notes. Never rewritten by the override logic.
  notes/week<N>_auto.json   written by qb_reconfirm.py when the official inactives or the ESPN game-roster starter
                            flag change who starts. Holds the swapped QB entry, a per-team QB_CHECKED stamp, and a
                            QB_AUTO record (who it was, who it is now, the sources, the time).

load_notes() returns the two files merged. Per team the NEWER stamp wins (per-team QB_CHECKED, else the file's
checked_iso), so a hand edit made after an auto swap wins and an auto swap made after the hand note wins.
Football roster and inactive data only. No betting data, no secrets.
"""
import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

ET = ZoneInfo('America/New_York')


def auto_path(path):
    """notes/week13.json -> notes/week13_auto.json"""
    root, ext = os.path.splitext(path)
    return f'{root}_auto{ext or ".json"}'


def _read(path):
    if path and os.path.exists(path):
        try:
            with open(path) as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _stamp(ts):
    try:
        d = dt.datetime.fromisoformat(str(ts))
    except Exception:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=ET)
    return d


def _team_stamp(team, notes):
    """Per-team QB_CHECKED if present, else the file-level checked_iso (same rule as stale_qb_check)."""
    qbc = (notes or {}).get('QB_CHECKED') or {}
    if qbc.get(team):
        return _stamp(qbc[team])
    return _stamp((notes or {}).get('checked_iso'))


def merge_notes(hand, auto):
    """Hand notes with the auto starter overrides laid over them (newest per-team stamp wins).

    Adds two keys to the returned copy only: '_QB_SRC' {team: 'auto'|'hand'} and 'QB_AUTO' {team: record} for the
    teams whose auto entry is in force. The inputs are not changed.
    """
    merged = json.loads(json.dumps(hand or {}))
    src = {t: 'hand' for t in (merged.get('QB') or {})}
    live = {}
    a_qb = (auto or {}).get('QB') or {}
    for team, entry in a_qb.items():
        a_ts = _team_stamp(team, auto)
        h_ts = _team_stamp(team, hand) if team in ((hand or {}).get('QB') or {}) else None
        if h_ts is not None and a_ts is not None and h_ts > a_ts:
            continue
        merged.setdefault('QB', {})[team] = entry
        merged.setdefault('QB_CHECKED', {})
        if ((auto or {}).get('QB_CHECKED') or {}).get(team):
            merged['QB_CHECKED'][team] = auto['QB_CHECKED'][team]
        src[team] = 'auto'
        rec = ((auto or {}).get('QB_AUTO') or {}).get(team)
        if rec:
            live[team] = rec
    merged['_QB_SRC'] = src
    merged['QB_AUTO'] = live
    return merged


def load_notes_path(path):
    """Merged notes for a hand-file path (the _auto sibling is read when it exists)."""
    return merge_notes(_read(path), _read(auto_path(path)))


def load_notes(week, base='notes'):
    return load_notes_path(os.path.join(base, f'week{week}.json'))


def save_json(path, obj):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, 'w') as f:
        json.dump(obj, f, indent=1)
        f.write('\n')


def record_auto(path, team, entry, iso, record, week=None):
    """Write one team's swapped starter into the _auto file next to `path` (the hand file). Returns the auto path."""
    ap = auto_path(path)
    cur = _read(ap)
    cur.setdefault('_note', (
        'AUTO-GENERATED starter overrides written by qb_reconfirm.py on game day when the official inactives or the '
        'ESPN game-roster starter flag changed the starting QB. Never hand-edit; edit notes/week<N>.json instead '
        '(the newer per-team stamp wins).'))
    if week is not None:
        cur['week'] = week
    cur.setdefault('QB', {})[team] = entry
    cur.setdefault('QB_CHECKED', {})[team] = iso
    cur.setdefault('QB_AUTO', {})[team] = record
    save_json(ap, cur)
    return ap


def refresh_auto_stamp(path, team, iso):
    """Keep an in-force auto entry fresh when ESPN re-confirms it."""
    ap = auto_path(path)
    cur = _read(ap)
    if team not in (cur.get('QB') or {}):
        return None
    cur.setdefault('QB_CHECKED', {})[team] = iso
    save_json(ap, cur)
    return ap
