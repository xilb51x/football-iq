"""Game-day QB re-confirm and automatic starter swap, run before stale_qb_check in each post-inactives window.

For the window's not-final teams, pull the ESPN game roster (the same sports.core.api.espn.com roster used by
inactives_fetch.py; this is how the Nov 16 Fagnano starter change was caught). Per team:

  * ESPN starter flag names the QB the projection already uses            -> OK, refresh the note's sources/stamp.
  * ESPN starter flag names a DIFFERENT QB (not listed inactive)           -> AUTO SWAP to him.
  * no starter flag, projected QB is on the official inactive list         -> AUTO SWAP to the next QB on the ESPN depth
    chart who is not inactive (and is on the game roster); Questionable stays eligible, Out/Doubtful/IR do not.
  * no starter flag, projected QB not inactive                             -> no change (inactives_fetch and the
    stale-QB check still apply).
  * FAIL LOUDLY (build blocked, alert fires) only when the sources genuinely conflict: ESPN names a starter who is
    listed inactive, ESPN flags more than one starter, or no healthy QB can be resolved (or the depth chart cannot be
    fetched when it is needed).

An auto swap never touches the hand-written notes/week<N>.json. It writes notes/week<N>_auto.json (entry, per-team
QB_CHECKED stamp, and a QB_AUTO record with the sources and time); notes_lib.load_notes() lays it over the hand file
(newer stamp wins). gen.py, stale_qb_check.py and changed_games.py read the merged notes, so the whole game is rebuilt
with the new QB through the existing 4.4 backup/new-starter logic, and the write-ups say the starter changed and why.

A missing game roster or missing starter flag is not a failure. Does not commit to git; only the working copy used by
this window run is updated. Never --force-late; already-kicked games are not in the window cut of order.json.

CLI: python qb_reconfirm.py --window early|1pm|late|snf|mnf|tnf|thu_early|thu_late|fri|sat [--file inactives.csv]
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


def espn_qb_room(event_id, team_id, roster_names, opener=None):
    """Every QB on the ESPN game roster: [{full, short, player_id, starter, didNotPlay, event_id}].

    None when the roster is not posted (404/error/empty); the inactive list and starter flag post together.
    """
    url = (f'https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/'
           f'events/{event_id}/competitions/{event_id}/competitors/{team_id}/roster?limit=200')
    data = http_json(url, opener=opener)
    if data.get('_404') or data.get('_error') or not data.get('entries'):
        return None
    qbs = []
    for e in data['entries']:
        pid = str(e.get('playerId') or '')
        info = roster_names.get(pid) or {}
        pref = ((e.get('position') or {}).get('$ref') or '')
        if not (info.get('pos') == 'QB' or QB_POS_ID in pref):
            continue
        full = info.get('name') or e.get('displayName')
        if not full:
            continue
        qbs.append(dict(full=full, short=short_name(full), player_id=pid, starter=bool(e.get('starter')),
                        didNotPlay=bool(e.get('didNotPlay')), event_id=str(event_id)))
    return qbs


def file_inactives(path):
    """{team: [names]} from an inactives CSV (team,name,pos,...). Only QB rows when a pos column is present."""
    out = {}
    if not path or not os.path.exists(path):
        return out
    import csv
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            team, name = (row.get('team') or '').strip(), (row.get('name') or '').strip()
            pos = (row.get('pos') or '').strip().upper()
            if team and name and (not pos or pos == 'QB'):
                out.setdefault(team, []).append(name)
    return out


def _is_inactive(name, inactive_names):
    return any(same_qb(name, n) for n in inactive_names)


def decide_team(team, proj, room, extra_inactive, depth_fn, league_fn):
    """Pure decision for one team. Returns a dict with status:

      OK        starter flag matches the projection        (starter)
      SWAP      change the starter                          (starter, reason, skipped, inactive_qbs)
      NO_STARTER nothing to act on
      FAIL      sources conflict / nobody healthy           (message)

    room: QBs from espn_qb_room (None when the roster is not posted). extra_inactive: names from a --file list.
    depth_fn() -> ESPN depth-chart QBs (qb_notes_auto.parse_depth_qbs rows) or None. league_fn() -> {team: rows} or None.
    """
    room = room or []
    dnp = [q['full'] for q in room if q.get('didNotPlay')] + list(extra_inactive or [])
    proj_names = [n for n in ((proj or {}).get('full'), (proj or {}).get('abbr')) if n]

    def proj_inactive():
        return any(_is_inactive(n, dnp) for n in proj_names)

    starters = [q for q in room if q.get('starter')]
    if len(starters) > 1:
        return dict(status='FAIL', message=f"{team}: ESPN game roster has multiple QB starters ({', '.join(x['full'] for x in starters)})")
    if len(starters) == 1:
        st = starters[0]
        if st.get('didNotPlay') or _is_inactive(st['full'], dnp):
            return dict(status='FAIL', message=(
                f"{team}: SOURCES CONFLICT - ESPN game-roster starter flag names {st['full']} (event {st.get('event_id')}) "
                f"but the official inactive list also has him inactive. Nothing was rebuilt or frozen."))
        if not proj or any(same_qb(st['full'], n) for n in proj_names):
            return dict(status='OK', starter=st)  # no prior note: record the ESPN starter; matches: confirm
        return dict(status='SWAP', starter=st, reason='flag', skipped=[],
                    inactive_qbs=[q['full'] for q in room if q.get('didNotPlay')],
                    proj_inactive=proj_inactive())
    if proj and proj_inactive() and not any(_is_inactive(n, list(extra_inactive or [])) for n in proj_names):
        # Dec 20 2026 (Week 15 JAX): with no ESPN starter flag for the team, ESPN's game-roster didNotPlay alone named
        # Quinn Ewers inactive at 11:32 ET, but he was active and started (official inactives: Lawrence, McLeod, Regis,
        # Thomas Jr., Merriweather, Huskey, C.J. Williams). The swap to Carter Bradley then failed the stale-QB check and
        # stopped the 1pm window. Without a starter flag, didNotPlay alone no longer swaps the starter: it must be backed
        # by the ESPN injury report (Out/Doubtful/IR) or the manual --file list.
        import qb_notes_auto as NA
        lg = league_fn() or {}
        if not NA.qb_block_status(dict(full=proj.get('full'), short=proj.get('abbr') or proj.get('full'), injuries=[]), lg.get(team)):
            return dict(status='NO_STARTER', note=(f"{team}: ESPN game roster lists {proj['full']} didNotPlay with no starter "
                                                  f"flag and no Out/Doubtful/IR on the injury report; projection kept"))
    if proj and proj_inactive():
        qbs = depth_fn()
        if qbs is None:
            return dict(status='FAIL', message=(
                f"{team}: projected QB {proj['full']} is on the official inactive list but the ESPN depth chart could not "
                f"be fetched, so the next QB cannot be resolved. Nothing was rebuilt or frozen."))
        league = league_fn() or {}
        import qb_notes_auto as NA
        skipped = []
        chosen = None
        for qb in qbs:
            # no starter flag here: ESPN didNotPlay alone is not trusted (Dec 20 2026, JAX Ewers); the injury report check
            # below still skips Out/Doubtful/IR, and the manual --file list still counts
            if _is_inactive(qb['full'], list(extra_inactive or [])):
                skipped.append((qb['full'], 'inactive'))
                continue
            if room and not any(same_qb(qb['full'], r['full']) for r in room):
                skipped.append((qb['full'], 'not on the game roster'))
                continue
            blocked = NA.qb_block_status(qb, league.get(team))
            if blocked:
                skipped.append((qb['full'], blocked))
                continue
            chosen = qb
            break
        if not chosen:
            who = ', '.join(f'{n} ({w})' for n, w in skipped) or 'none listed'
            return dict(status='FAIL', message=(
                f"{team}: projected QB {proj['full']} is inactive and no healthy QB could be resolved from the ESPN depth "
                f"chart ({who}). Nothing was rebuilt or frozen."))
        hit = next((r for r in room if same_qb(chosen['full'], r['full'])), None)
        st = dict(full=chosen['full'], short=chosen['short'], player_id=(hit or {}).get('player_id') or chosen.get('id'),
                  starter=False, didNotPlay=False, event_id=(room[0].get('event_id') if room else None))
        return dict(status='SWAP', starter=st, reason='inactive', skipped=skipped,
                    inactive_qbs=[q['full'] for q in room if q.get('didNotPlay')] or [n for n in extra_inactive or []],
                    proj_inactive=True, depth_rank=chosen.get('rank'))
    return dict(status='NO_STARTER')


def swap_entry(team, proj, dec, now, eid, attempts):
    """(entry, QB_AUTO record) for an auto swap. Returning starter (season-most passer) is not treated as a backup."""
    st = dec['starter']
    when = now.strftime('%a %b %d %Y %-I:%M %p') + ' ET'
    old = (proj or {}).get('full') or (proj or {}).get('abbr') or 'unknown'
    if dec['reason'] == 'flag':
        why = (f"the ESPN game-roster starter flag names {st['full']} as the starter (event {eid})"
               + (f", and {old} is also on the official inactive list" if dec.get('proj_inactive') else f", not {old}"))
        srcs = ['ESPN game-roster starter flag (sports.core.api.espn.com)']
        if dec.get('proj_inactive'):
            srcs.append('official inactive list (ESPN game roster didNotPlay)')
    else:
        sk = '; '.join(f'{n} ({w})' for n, w in dec.get('skipped') or [])
        why = (f"{old} is on the official inactive list (ESPN game roster didNotPlay), so the next QB on the ESPN depth "
               f"chart who is not inactive, {st['full']}, starts" + (f"; skipped {sk}" if sk else ''))
        srcs = ['official inactive list (ESPN game roster didNotPlay)', 'ESPN team depth chart', 'ESPN injury report']
    text = (f"STARTER CHANGED from {old} to {st['full']} (automatic, qb_reconfirm {when}): {why}. "
            f"Pulled {now.strftime('%b %d %Y')} ({now.date().isoformat()}). The whole game was rebuilt with {st['full']} "
            f"as the starter. Sources: {'; '.join(srcs)}.")
    top = (attempts or {}).get(team)
    returning = bool(top) and same_qb(st['full'], top)
    entry = [st['short'], st['full'], text, not returning]
    if returning:
        entry.append('returning')
    rec = dict(team=team, from_qb=old, to_qb=st['full'], reason=dec['reason'], why=why, sources=srcs, event_id=str(eid),
               at=now.isoformat(timespec='seconds'), inactive_qbs=dec.get('inactive_qbs') or [],
               skipped=[f'{n} ({w})' for n, w in dec.get('skipped') or []], returning=returning)
    return entry, rec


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
        notes_path=None, inactives_file=None):
    import notes_lib as NL
    now = now or dt.datetime.now(ET)
    if week is None or season is None:
        wj = json.load(open('week.json'))
        week, season = wj['week'], wj['season']
    if events is None:
        events = json.load(open('order.json'))['events']
    notes_path = notes_path or f'notes/week{week}.json'
    hand = notes if notes is not None else (json.load(open(notes_path)) if os.path.exists(notes_path) else {})
    notes = NL.merge_notes(hand, NL._read(NL.auto_path(notes_path)))  # hand notes with any in-force auto swap
    src_of = notes.get('_QB_SRC') or {}
    if attempts is None:
        attempts = season_attempts()
    games, teams = window_teams(events, window, now=now)
    if not teams:
        return dict(ok=True, teams={}, message=f'QB RECONFIRM: no not-final {window} teams to check')
    extra = file_inactives(inactives_file)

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

    import qb_notes_auto as NA
    _league = {}

    def league_fn():
        if 'v' not in _league:
            ids, names = NA.parse_teams(http_json(NA.TEAMS_URL, opener=opener))
            _league['v'] = NA.parse_league_injuries(http_json(NA.INJ_URL, opener=opener), names) if ids else None
        return _league['v']

    results = {}
    fails = []
    hand_dirty = False
    auto_writes = []   # (team, entry, rec)
    auto_refresh = []  # teams whose in-force auto entry ESPN re-confirmed
    iso = now.isoformat(timespec='seconds')
    for e in games:
        for t, side in ((e.get('a'), 'a'), (e.get('h'), 'h')):
            if t not in teams or t in results:
                continue
            eid = e.get('eid') or e.get('event_id') or e.get('id')
            tid = (team_ids or {}).get(t)
            room = espn_qb_room(eid, tid, roster_names or {}, opener=opener) if (eid and tid) else None
            proj = projected_qb(t, notes, attempts)

            def depth_fn(tid=tid):
                return NA.parse_depth_qbs(http_json(NA.DEPTH_URL.format(id=tid), opener=opener)) if tid else None

            dec = decide_team(t, proj, room, extra.get(t), depth_fn, league_fn)
            rec = dict(team=t, event_id=eid, starter=dec.get('starter'), projected=proj, status=dec['status'])
            if dec['status'] == 'FAIL':
                fails.append(dec['message'])
            elif dec['status'] == 'OK':
                st = dec['starter']
                confirmed = st['full']
                srcline = (
                    f"{confirmed} starts (ESPN game-roster starter flag true, event {eid}, "
                    f"pulled {now.strftime('%a %b %d %Y %-I:%M %p')} ET). "
                    f"{'Matches projection ' + (proj['full'] if proj else '') + '.' if proj else 'No prior note; recorded from ESPN starter flag.'}"
                )
                if src_of.get(t) == 'auto':
                    auto_refresh.append(t)
                else:
                    notes = refresh_note(notes, t, st, now, srcline)
                    hand = refresh_note(hand, t, st, now, srcline)
                    hand_dirty = True
            elif dec['status'] == 'SWAP':
                entry, arec = swap_entry(t, proj, dec, now, eid, attempts)
                auto_writes.append((t, entry, arec))
                rec['swap'] = arec
            results[t] = rec

    if fails:
        msg = 'QB RECONFIRM FAIL: ' + ' | '.join(fails)
        return dict(ok=False, teams=results, notes=notes, message=msg, fails=fails)

    if write:
        if hand_dirty:
            NL.save_json(notes_path, hand)
        for t, entry, arec in auto_writes:
            NL.record_auto(notes_path, t, entry, iso, arec, week=week)
        for t in auto_refresh:
            NL.refresh_auto_stamp(notes_path, t, iso)
    merged = NL.merge_notes(hand, NL._read(NL.auto_path(notes_path))) if write else notes

    ok_n = sum(1 for v in results.values() if v.get('status') == 'OK')
    miss = [t for t, v in results.items() if v.get('status') == 'NO_STARTER']
    msg = f'QB RECONFIRM OK window {window}: refreshed {ok_n}' + (f'; no ESPN starter yet for {", ".join(miss)}' if miss else '')
    for t, entry, arec in auto_writes:
        msg += f"; STARTER CHANGED {t}: {arec['from_qb']} -> {arec['to_qb']} ({arec['why']})"
    return dict(ok=True, teams=results, notes=merged, message=msg,
                swaps={t: a for t, _, a in auto_writes})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--window', required=True, choices=WINDOWS)
    ap.add_argument('--notes', default=None, help='notes/week<N>.json path (default notes/week{week}.json)')
    ap.add_argument('--file', default=None, help='manual inactives CSV (team,name,pos,...), same file given to inactives_fetch.py')
    A = ap.parse_args(argv)
    R = run(A.window, notes_path=A.notes, write=True, inactives_file=A.file)
    print(R['message'])
    sys.exit(0 if R['ok'] else 1)


if __name__ == '__main__':
    main()
