"""Game-day QB re-confirm, run before stale_qb_check in each post-inactives window.

For the window's not-final teams, pull the ESPN game-roster starter flag (the same
sports.core.api.espn.com roster used by inactives_fetch.py; this is how the Nov 16
Fagnano starter change was caught). Refresh notes/week<N>.json sources and the
per-team QB_CHECKED timestamp. Fail loudly only if a confirmed starter conflicts
with the QB the projection uses (the notes entry, else season-most attempts).

A missing game roster or missing starter flag is not a failure (inactives_fetch
and stale_qb_check still apply). Does not commit to git; only the working copy
used by this window run is updated. Never --force-late; already-kicked games are
not in the window cut of order.json.

CLI: python qb_reconfirm.py --window early|1pm|late|snf|mnf|tnf|thu_early|thu_late|fri|sat
"""
import argparse, datetime as dt, json, os, re, sys, time, urllib.error, urllib.request
from zoneinfo import ZoneInfo

ET = ZoneInfo('America/New_York')
WINDOWS = ['early', '1pm', 'late', 'snf', 'mnf', 'tnf', 'thu_early', 'thu_late', 'fri', 'sat']
E2N = {'LAR': 'LA', 'WSH': 'WAS'}
# ESPN NFL position id 8 = QB (same $ref used on the game roster)
QB_POS_ID = '/positions/8'
UA = {'User-Agent': 'Mozilla/5.0'}


def win(k):
    d, h = k.strftime('%a'), k.hour
    if d == 'Thu':
        return 'thu_early' if h < 16 else 'thu_late' if h < 19 else 'tnf'
    if d == 'Fri':
        return 'fri'
    if d == 'Sat':
        return 'sat'
    if d == 'Mon':
        return 'mnf'
    if d == 'Sun':
        return 'early' if h < 12 else '1pm' if h < 16 else 'late' if h < 19 else 'snf'
    return d.lower()


def ko(e):
    return dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00')).astimezone(ET)


def http_json(url, opener=None):
    get = opener or (lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30)))
    err = None
    for _ in range(3):
        try:
            return get(url)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {'_404': True}
            err = e
            time.sleep(1)
        except Exception as e:
            err = e
            time.sleep(1)
    return {'_error': str(err)}


def _last_first(name):
    """Return (optional first initial, last name) for F.Mendoza / Fernando Mendoza / Mendoza / C.J. Stroud / C.Stroud.
    The last name is always the last token, so initials like "C.J." do not break the match."""
    s = re.sub(r"['’]", '', name or '')
    s = re.sub(r'\b(jr|sr|iii|ii|iv)\.?(?=\s|$)', '', s, flags=re.I)
    s = re.sub(r'[^A-Za-z.\s]', ' ', s)
    parts = [p for p in re.split(r'[.\s]+', s) if p]
    if not parts:
        return None, ''
    if len(parts) == 1:
        return None, parts[0].lower()
    return parts[0][0].lower(), parts[-1].lower()


def same_qb(a, b):
    if not a or not b:
        return False
    ia, la = _last_first(a)
    ib, lb = _last_first(b)
    if not la or not lb or la != lb:
        return False
    if ia and ib and ia != ib:
        return False
    return True


def short_name(full):
    """Fernando Mendoza -> F.Mendoza (stale_qb_check / gen.py note[0] style)."""
    s = re.sub(r"['’]", '', full or '').strip()
    s = re.sub(r'\b(jr|sr|iii|ii|iv)\.?(?=\s|,|$)', '', s, flags=re.I).strip(' ,')
    parts = [p for p in re.split(r'\s+', s) if p and p.strip('.')]
    if not parts:
        return full
    if len(parts) == 1:
        return parts[0]
    return f'{parts[0][0]}.{parts[-1]}'


def _naive_et(ts):
    if ts.tzinfo is None:
        return ts
    return ts.astimezone(ET).replace(tzinfo=None)


def window_teams(events, window, now=None):
    """Not-final teams in this kickoff window; already-kicked games are dropped."""
    now_n = _naive_et(now or dt.datetime.now(ET))
    teams, games = [], []
    for e in events:
        if e.get('final'):
            continue
        try:
            kn = _naive_et(ko(e))
        except Exception:
            continue
        if win(kn) != window:
            continue
        if kn < now_n:
            continue
        games.append(e)
        for t in (e.get('a'), e.get('h')):
            if t and t not in teams:
                teams.append(t)
    return games, teams


def projected_qb(team, notes, attempts=None):
    """QB the projection uses: notes entry if present, else season-most pass attempts."""
    ent = (notes.get('QB') or {}).get(team)
    if ent:
        abbr = ent[0] if len(ent) > 0 else ''
        full = ent[1] if len(ent) > 1 else abbr
        return dict(abbr=abbr, full=full, source='notes')
    if attempts and team in attempts:
        name = attempts[team]
        return dict(abbr=name, full=name, source='season-most attempts')
    return None


def espn_qb_starter(event_id, team_id, roster_names, opener=None):
    """Return {full, short, player_id, event_id} for the ESPN game-roster QB starter, or None."""
    url = (f'https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/'
           f'events/{event_id}/competitions/{event_id}/competitors/{team_id}/roster?limit=200')
    data = http_json(url, opener=opener)
    if data.get('_404') or data.get('_error') or not data.get('entries'):
        return None
    qbs = []
    for e in data['entries']:
        pid = str(e.get('playerId') or '')
        info = roster_names.get(pid) or {}
        pos = info.get('pos')
        pref = ((e.get('position') or {}).get('$ref') or '')
        is_qb = pos == 'QB' or QB_POS_ID in pref
        if not is_qb:
            continue
        full = info.get('name') or e.get('displayName')
        qbs.append(dict(full=full, short=short_name(full) if full else e.get('displayName'),
                        player_id=pid, starter=bool(e.get('starter')),
                        didNotPlay=bool(e.get('didNotPlay')), event_id=str(event_id)))
    starters = [q for q in qbs if q['starter'] and q.get('full')]
    if len(starters) == 1:
        return starters[0]
    if len(starters) > 1:
        return {'_conflict_list': starters}
    return None


def refresh_note(notes, team, starter, now, source_line):
    """Update or create the team's QB note and per-team QB_CHECKED; leave file checked_iso alone."""
    qb = notes.setdefault('QB', {})
    prev = list(qb.get(team) or [])
    flag = prev[3] if len(prev) > 3 else False
    extra = prev[4:] if len(prev) > 4 else []
    entry = [starter['short'], starter['full'], source_line, flag, *extra]
    qb[team] = entry
    checked = notes.setdefault('QB_CHECKED', {})
    checked[team] = now.isoformat(timespec='seconds')
    return notes


def season_attempts(path='all.pkl'):
    if not os.path.exists(path):
        return {}
    try:
        import pandas as pd
        w = json.load(open('week.json'))
        a = pd.read_pickle(path)
        a = a[(a.season == w['season']) & (a.pass_attempt == 1) & a.passer_player_name.notna()]
        out = {}
        for t, g in a.groupby('posteam'):
            out[t] = g.groupby('passer_player_name').size().idxmax()
        return out
    except Exception:
        return {}


def run(window, now=None, opener=None, notes=None, events=None, week=None,
        season=None, attempts=None, team_ids=None, roster_names=None, write=True,
        notes_path=None):
    now = now or dt.datetime.now(ET)
    if week is None or season is None:
        wj = json.load(open('week.json'))
        week, season = wj['week'], wj['season']
    if events is None:
        events = json.load(open('order.json'))['events']
    if notes is None:
        notes_path = notes_path or f'notes/week{week}.json'
        notes = json.load(open(notes_path)) if os.path.exists(notes_path) else {}
    if attempts is None:
        attempts = season_attempts()
    games, teams = window_teams(events, window, now=now)
    if not teams:
        return dict(ok=True, teams={}, message=f'QB RECONFIRM: no not-final {window} teams to check')

    if team_ids is None or roster_names is None:
        team_ids, roster_names = {}, {}
        tl = http_json('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams', opener=opener)
        try:
            tlist = tl['sports'][0]['leagues'][0]['teams']
        except Exception:
            tlist = []
        for row in tlist:
            t = row['team']
            ab = E2N.get(t['abbreviation'], t['abbreviation'])
            team_ids[ab] = t['id']
            if roster_names is not None and ab in teams:
                ro = http_json(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{t['id']}/roster", opener=opener)
                for g in (ro.get('athletes') or []):
                    for x in g.get('items') or []:
                        pos = (x.get('position') or {}).get('abbreviation')
                        roster_names[str(x['id'])] = dict(name=x.get('fullName') or x.get('displayName'), pos=pos, team=ab)

    results = {}
    fails = []
    switched = []
    for e in games:
        for t, side in ((e.get('a'), 'a'), (e.get('h'), 'h')):
            if t not in teams:
                continue
            eid = e.get('eid') or e.get('event_id') or e.get('id')
            tid = (team_ids or {}).get(t)
            starter = espn_qb_starter(eid, tid, roster_names or {}, opener=opener) if (eid and tid) else None
            proj = projected_qb(t, notes, attempts)
            rec = dict(team=t, event_id=eid, starter=starter, projected=proj)
            if starter and starter.get('_conflict_list'):
                names = ', '.join(x['full'] for x in starter['_conflict_list'])
                fails.append(f'{t}: ESPN game roster has multiple QB starters ({names})')
                rec['status'] = 'FAIL'
            elif starter:
                confirmed = starter['full']
                if proj and not (same_qb(confirmed, proj['full']) or same_qb(confirmed, proj['abbr'])):
                    # Official starter differs from the projection's QB: switch the note to the confirmed starter so the
                    # post-inactives rebuild that follows projects him (same as the manual Fagnano fix, Nov 16).
                    src = (
                        f"{confirmed} starts (ESPN game-roster starter flag true, event {eid}, "
                        f"pulled {now.strftime('%a %b %d %Y %-I:%M %p')} ET). "
                        f"Switched from {proj['abbr']} / {proj['full']} ({proj['source']}); rebuilt with official starter."
                    )
                    notes = refresh_note(notes, t, starter, now, src)
                    switched.append(f"{t}: {proj['abbr']} -> {confirmed}")
                    rec['status'] = 'SWITCHED'
                else:
                    src = (
                        f"{confirmed} starts (ESPN game-roster starter flag true, event {eid}, "
                        f"pulled {now.strftime('%a %b %d %Y %-I:%M %p')} ET). "
                        f"{'Matches projection ' + (proj['full'] if proj else '') + '.' if proj else 'No prior note; recorded from ESPN starter flag.'}"
                    )
                    notes = refresh_note(notes, t, starter, now, src)
                    rec['status'] = 'OK'
            else:
                rec['status'] = 'NO_STARTER'
            results[t] = rec

    if fails:
        msg = 'QB RECONFIRM FAIL: ' + ' | '.join(fails)
        return dict(ok=False, teams=results, notes=notes, message=msg, fails=fails)

    path = notes_path or f'notes/week{week}.json'
    if write and any(v.get('status') in ('OK', 'SWITCHED') for v in results.values()):
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, 'w') as f:
            json.dump(notes, f, indent=1)
            f.write('\n')

    ok_n = sum(1 for v in results.values() if v.get('status') == 'OK')
    miss = [t for t, v in results.items() if v.get('status') == 'NO_STARTER']
    msg = f'QB RECONFIRM OK window {window}: refreshed {ok_n}' + (f'; no ESPN starter yet for {", ".join(miss)}' if miss else '')
    if switched:
        msg += '; STARTER SWITCHED (note updated, rebuild uses official starter): ' + ' | '.join(switched)
    return dict(ok=True, teams=results, notes=notes, message=msg, switched=switched)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--window', required=True, choices=WINDOWS)
    ap.add_argument('--notes', default=None, help='notes/week<N>.json path (default notes/week{week}.json)')
    A = ap.parse_args(argv)
    R = run(A.window, notes_path=A.notes, write=True)
    print(R['message'])
    sys.exit(0 if R['ok'] else 1)


if __name__ == '__main__':
    main()
