#!/usr/bin/env python3
"""Which games to rebuild, by diffing football inputs against the last published fingerprint.

Modes (kind):
  injury    practice-report rows (name, pos, injury, practice, game status) or the QB the note names
  final     the same, plus the kickoff-hour weather forecast (Saturday designations + weather)
  inactives official inactive names per team (game-day window)

Fingerprints store football inputs only. Betting fields on a row are ignored.
A refresh with no prior fingerprint must not run (the caller keeps the live slate).
An inactives diff with no stored list for that game is a change: the first official list rebuilds it.
"""
import argparse, csv, json, os, sys

INJURY_FIELDS = ('name', 'pos', 'inj', 'practice', 'game_status')
# Never read into a fingerprint. Present only so a polluted row cannot affect the diff.
_DROP = {'spread', 'spread_line', 'total', 'total_line', 'odds', 'moneyline', 'price', 'kalshi'}


def game_key(away, home):
    return f'{away}@{home}'


def _cell(row, field):
    if field in _DROP:
        return ''
    return str(row.get(field) or '').strip()


def injury_by_team(rows, teams):
    """Sorted (name, pos, inj, practice, game_status) per team. Row order does not matter."""
    want = set(teams)
    out = {t: [] for t in teams}
    for row in rows or []:
        team = _cell(row, 'team')
        if team not in want:
            continue
        out[team].append(tuple(_cell(row, f) for f in INJURY_FIELDS))
    return {t: sorted(v) for t, v in out.items()}


def qb_by_team(notes, teams):
    """Starter identity only. The dated source sentence is not compared (it changes every pull)."""
    qb = (notes or {}).get('QB') or {}
    out = {}
    for team in teams:
        ent = qb.get(team)
        if not ent:
            out[team] = None
        else:
            short = str(ent[0]).strip() if len(ent) > 0 and ent[0] else ''
            full = str(ent[1]).strip() if len(ent) > 1 and ent[1] else ''
            out[team] = [short, full]
    return out


def weather_for(wx, away, home):
    """Kickoff-window hourly rows. Pull timestamps and all-day gust lists are not part of the diff."""
    if not wx:
        return None
    val = wx.get(f'{away}_{home}')
    if val is None:
        return None
    if not isinstance(val, list):
        return {'error': str(val)[:180]}
    hours = []
    for row in val:
        if isinstance(row, (list, tuple)) and row and row[0] == 'gusts_mph_that_day':
            continue
        if isinstance(row, (list, tuple)):
            hours.append([row[i] if i < len(row) else None for i in range(6)])
    return hours


def inactives_for(names_by_team, away, home):
    return {away: list(names_by_team.get(away) or []), home: list(names_by_team.get(home) or [])}


def inactive_names(rows, season=None, week=None):
    """team -> sorted inactive names. Rows for another season/week are ignored when those columns are set."""
    by = {}
    for row in rows or []:
        if season is not None and row.get('season') not in (None, ''):
            if int(row['season']) != int(season):
                continue
        if week is not None and row.get('week') not in (None, ''):
            if int(row['week']) != int(week):
                continue
        team = _cell(row, 'team')
        name = _cell(row, 'name')
        if team and name:
            by.setdefault(team, set()).add(name)
    return {t: sorted(v) for t, v in by.items()}


def _pair(key):
    away, home = key.split('@', 1)
    return away, home


def build_fingerprint(games, injury_rows, notes, wx=None, inactive_rows=None, season=None, week=None):
    """games is a list of (away, home) still on the slate. Returns a JSON-ready dict."""
    teams = sorted({t for pair in games for t in pair})
    inj = injury_by_team(injury_rows, teams)
    qb = qb_by_team(notes, teams)
    names = inactive_names(inactive_rows, season, week) if inactive_rows is not None else {}
    out_games = {}
    for away, home in games:
        key = game_key(away, home)
        out_games[key] = {
            'injury': {away: [list(r) for r in inj.get(away, [])], home: [list(r) for r in inj.get(home, [])]},
            'qb': {away: qb.get(away), home: qb.get(home)},
            'weather': weather_for(wx, away, home),
            'inactives': inactives_for(names, away, home) if inactive_rows is not None else None,
        }
    return {'season': season, 'week': week, 'games': out_games}


def _changed(old, new, fields):
    for field in fields:
        if old.get(field) != new.get(field):
            return True
    return False


def diff_games(previous, current, kind):
    """Return sorted AWAY@HOME keys whose inputs changed.

    kind=inactives: a game with no stored inactives entry is a change (first official list).
    kind=injury|final: a game missing from the previous fingerprint is a change.
    previous=None is refused for injury|final (caller must keep the live slate) and means
    every current game changed for inactives.
    """
    if kind not in ('injury', 'final', 'inactives'):
        raise ValueError(f'unknown kind {kind}')
    current_games = (current or {}).get('games') or {}
    if kind == 'inactives' and not previous:
        return sorted(current_games)
    if not previous or 'games' not in (previous or {}):
        raise ValueError('no previous fingerprint')
    prev_games = previous.get('games') or {}
    fields = ('inactives',) if kind == 'inactives' else (('injury', 'qb', 'weather') if kind == 'final' else ('injury', 'qb'))
    changed = []
    for key in sorted(current_games):
        new = current_games[key]
        if key not in prev_games:
            changed.append(key)
            continue
        old = prev_games[key] or {}
        if kind == 'inactives' and not old.get('inactives'):
            changed.append(key)
            continue
        if _changed(old, new, fields):
            changed.append(key)
    return changed


def merge_fingerprint(previous, current, changed_keys, kind):
    """Copy changed fields onto the previous fingerprint. Other games stay as published."""
    fields = ('inactives',) if kind == 'inactives' else (('injury', 'qb', 'weather') if kind == 'final' else ('injury', 'qb'))
    base = json.loads(json.dumps(previous or {'games': {}}))
    base['season'] = (current or {}).get('season', base.get('season'))
    base['week'] = (current or {}).get('week', base.get('week'))
    games = base.setdefault('games', {})
    cur_games = (current or {}).get('games') or {}
    for key in changed_keys:
        if key not in cur_games:
            continue
        row = dict(games.get(key) or {})
        for field in fields:
            row[field] = cur_games[key].get(field)
        games[key] = row
    return base


def select_inactive_changes(fingerprint, names_by_team, games):
    """Split (away, home) games into (changed, unchanged) official-inactive lists."""
    current = {'games': {}}
    for away, home in games:
        current['games'][game_key(away, home)] = {'inactives': inactives_for(names_by_team, away, home)}
    if not fingerprint or not fingerprint.get('games'):
        return list(games), []
    changed_keys = set(diff_games(fingerprint, current, 'inactives'))
    changed, same = [], []
    for pair in games:
        (changed if game_key(*pair) in changed_keys else same).append(pair)
    return changed, same


def drop_started(games, now):
    """games: dicts with away, home, final, kickoff (naive or aware ET). Drop Final and already-kicked."""
    keep = []
    for g in games:
        if g.get('final'):
            continue
        ko = g.get('kickoff')
        if ko is not None and now is not None and ko <= now:
            continue
        keep.append(g)
    return keep


def _read_csv(path):
    if not path or not os.path.exists(path):
        return []
    with open(path, newline='') as f:
        return list(csv.DictReader(f))


def _load_json(path, default):
    if not path or not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


def collect_from_root(root, week=None):
    """Build a fingerprint from the football tree (order.json, nfl_inj.csv, notes, wx.json, inactives)."""
    root = root or '.'
    week_doc = _load_json(os.path.join(root, 'week.json'), {})
    season = week_doc.get('season')
    wk = week if week is not None else week_doc.get('week')
    order = _load_json(os.path.join(root, 'order.json'), {'events': []})
    games = [(e['a'], e['h']) for e in order.get('events') or [] if not e.get('final')]
    notes = _load_json(os.path.join(root, 'notes', f'week{wk}.json'), {})
    wx_path = os.path.join(root, 'wx.json')
    wx = _load_json(wx_path, None) if os.path.exists(wx_path) else None
    inj = _read_csv(os.path.join(root, 'nfl_inj.csv'))
    inact_path = os.path.join(root, 'inactives', 'official_inactives.csv')
    inactive_rows = _read_csv(inact_path) if os.path.exists(inact_path) else None
    return build_fingerprint(games, inj, notes, wx, inactive_rows, season, wk)


def cmd_write(args):
    root = args.root
    fresh = collect_from_root(root, args.week)
    dest = args.out or os.path.join(root, f"week{fresh['week']}", 'input_fingerprint.json')
    prev = _load_json(dest, None)
    if args.inactives_only:
        if not prev:
            raise SystemExit(f'FAIL no fingerprint to update at {dest}')
        last = _load_json(os.path.join(root, 'inactives', 'last_window.json'), {})
        keys = [game_key(a, h) for a, h in last.get('games') or []]
        merged = merge_fingerprint(prev, fresh, keys, 'inactives')
    else:
        # Keep official-inactive baselines for this same week so a later full rebuild
        # does not make every game look inactive-changed.
        if prev and prev.get('season') == fresh.get('season') and prev.get('week') == fresh.get('week'):
            for key, row in fresh['games'].items():
                old = (prev.get('games') or {}).get(key) or {}
                if old.get('inactives'):
                    row['inactives'] = old['inactives']
        merged = fresh
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    json.dump(merged, open(dest, 'w'), indent=1, sort_keys=True)
    print(f'fingerprint wrote {dest} ({len(merged.get("games") or {})} games)')


def cmd_filter_window(args):
    """Rewrite order.json / last_window.json down to games whose official inactives changed.

    Exit 3 when nothing changed (caller must not rebuild, freeze, or push).
    Exit 0 when the window should be rebuilt (order left as-is if every game changed).
    """
    order = _load_json(args.order, {'events': []})
    events = [e for e in order.get('events') or [] if not e.get('final')]
    games = [(e['a'], e['h']) for e in events]
    if not games:
        raise SystemExit('FAIL filter-window: no games in order.json')
    week_doc = {}
    root = os.path.dirname(os.path.abspath(args.order))
    week_path = os.path.join(root, 'week.json')
    if os.path.exists(week_path):
        week_doc = _load_json(week_path, {})
    rows = _read_csv(args.csv)
    names = inactive_names(rows, week_doc.get('season'), week_doc.get('week'))
    fp = _load_json(args.fingerprint, None) if args.fingerprint else None
    changed, same = select_inactive_changes(fp, names, games)
    print(f'inactives diff: rebuild {len(changed)} {changed or "-"}; unchanged {len(same)} {same or "-"}')
    if not changed:
        raise SystemExit(3)
    if len(changed) == len(games):
        return
    keep = set(changed)
    order['events'] = [e for e in order.get('events') or [] if (e.get('a'), e.get('h')) in keep or e.get('final')]
    # Final games were not part of the window cut. Drop them too so the scratch build stays the changed set.
    order['events'] = [e for e in order['events'] if (e.get('a'), e.get('h')) in keep]
    json.dump(order, open(args.order, 'w'), indent=1)
    if args.last_window and os.path.exists(args.last_window):
        last = _load_json(args.last_window, {})
        last['games'] = [list(p) for p in changed]
        teams = sorted({t for pair in changed for t in pair})
        last['teams'] = teams
        src = last.get('sources') or {}
        last['sources'] = {t: src[t] for t in teams if t in src}
        json.dump(last, open(args.last_window, 'w'), indent=1)
    print(f'order.json cut to {len(changed)} changed games')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    w = sub.add_parser('write')
    w.add_argument('--root', default='.')
    w.add_argument('--week', type=int)
    w.add_argument('--out')
    w.add_argument('--inactives-only', action='store_true')
    w.set_defaults(func=cmd_write)
    f = sub.add_parser('filter-window')
    f.add_argument('--order', required=True)
    f.add_argument('--csv', required=True)
    f.add_argument('--last-window')
    f.add_argument('--fingerprint', default='')
    f.set_defaults(func=cmd_filter_window)
    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
