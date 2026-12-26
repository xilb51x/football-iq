"""Fill missing or stale weekly QB notes from live ESPN depth charts.

Runs before stale_qb_check in the weekly publish (run.sh) and in each game-day
window (postinactives.py), and in football-publish.yml action=verify.

For every team the stale-QB gate would FAIL (no notes/week<N>.json entry, an
undated entry, or a checked timestamp older than QB_NOTE_MAX_AGE_H), write the
first available QB on that team's ESPN depth chart. Out, Doubtful, and Injured
Reserve are skipped, using the injury status on the depth chart and the ESPN
league injury report. Questionable stays the listed starter.

A committed note that already has a dated source and a fresh timestamp is a
manual override and is not replaced, even when the depth chart names someone
else. File-level checked_iso is left alone so other teams keep their age.
Each auto team gets its own QB_CHECKED timestamp.

Fails loudly, and writes nothing, when the ESPN team list, the injury report,
or a needed team's depth chart cannot be fetched, or when every listed QB is
unavailable. Does not call those feeds when nothing needs filling.

Game-day qb_reconfirm.py still runs after this and still fails when the ESPN
game-roster starter flag conflicts with the projected QB. No secrets. Football
rosters, depth charts, and injury reports only.

CLI: python qb_notes_auto.py [--notes PATH] [--week N]
"""
import argparse, datetime as dt, json, os, re, sys
from zoneinfo import ZoneInfo

import stale_qb_check as SQ
from qb_reconfirm import E2N, http_json, same_qb, short_name

ET = ZoneInfo('America/New_York')
TEAMS_URL = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams'
DEPTH_URL = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{id}/depthcharts'
VERSION = '1.1'   # 1.1 (Dec 26 2026): practice-squad depth-chart QB1 kept as the starter (gameday elevation)
ROSTER_URL = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{id}/roster'
_ROSTER_OUT = ('injuredReserveOrOut', 'suspended', 'practiceSquad')
INJ_URL = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries'
ABBR = {**E2N, 'JAC': 'JAX'}
# Statuses that mean this QB will not start. Questionable and probable stay.
_BLOCK_EXACT = {'out', 'doubtful', 'injured reserve', 'ir', 'suspended', 'suspension', 'pup', 'nfi'}
_BLOCK_PREFIX = ('out', 'doubtful', 'injured reserve', 'suspended', 'suspension', 'pup', 'nfi')


def note_is_fresh(team, notes, now, max_age_h):
    """True when this team's committed note has a dated source and a young enough timestamp.

    Matches stale_qb_check: per-team QB_CHECKED wins over file checked_iso, and
    age == QB_NOTE_MAX_AGE_H is still fresh (the gate fails only when age is greater).
    """
    ent = (notes.get('QB') or {}).get(team) if notes else None
    if not ent or len(ent) < 3:
        return False
    if not SQ.DATE.search(str(ent[2])):
        return False
    iso = SQ.note_checked_iso(team, notes)
    if not iso:
        return False
    try:
        stamp = dt.datetime.fromisoformat(iso)
    except Exception:
        return False
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=now.tzinfo)
    age_h = (now - stamp).total_seconds() / 3600
    return age_h <= float(max_age_h)


def blocking_status(status):
    """Return the status text when it rules a QB out, else None."""
    s = re.sub(r'\s+', ' ', str(status or '').strip().lower())
    if not s or s in ('active', 'questionable', 'probable'):
        return None
    if s in _BLOCK_EXACT or any(s.startswith(p) for p in _BLOCK_PREFIX):
        return str(status).strip()
    return None


def parse_teams(data):
    """Return ({nfl abbr: espn id}, {display name: nfl abbr}), or (None, None) on a bad payload."""
    if not isinstance(data, dict) or data.get('_error') or data.get('_404'):
        return None, None
    try:
        tlist = data['sports'][0]['leagues'][0]['teams']
    except Exception:
        return None, None
    ids, names = {}, {}
    for row in tlist:
        t = row.get('team') or {}
        raw = t.get('abbreviation')
        if not raw or t.get('id') is None:
            continue
        ab = ABBR.get(raw, raw)
        ids[ab] = str(t['id'])
        if t.get('displayName'):
            names[t['displayName']] = ab
    if len(ids) < 32:
        return None, None
    return ids, names


def parse_depth_qbs(data):
    """QB rows in listed order from the offensive depth chart, or None if the feed failed.

    An empty list means the chart was fetched and has no QB.
    """
    if not isinstance(data, dict) or data.get('_error') or data.get('_404'):
        return None
    if 'depthchart' not in data and 'depthcharts' not in data:
        return None
    charts = data.get('depthchart') or data.get('depthcharts') or []
    best, form = None, None
    for item in charts:
        pos = item.get('positions') or {}
        qb = pos.get('qb') or pos.get('QB')
        aths = (qb or {}).get('athletes') or []
        if len(aths) > len(best or []):
            best, form = aths, item.get('name') or 'depth chart'
    if not best:
        return []
    feed_ts = data.get('timestamp') or ''
    out = []
    for i, raw in enumerate(best, 1):
        node = raw.get('athlete') if isinstance(raw.get('athlete'), dict) and (raw['athlete'].get('displayName') or raw['athlete'].get('fullName')) else raw
        name = node.get('displayName') or node.get('fullName')
        if not name:
            continue
        injuries = raw.get('injuries')
        if injuries is None:
            injuries = node.get('injuries') or []
        rank = raw.get('rank') or i
        out.append(dict(full=name, short=short_name(name), rank=int(rank), id=str(node.get('id') or ''),
                        injuries=injuries or [], formation=form, feed_ts=feed_ts))
    return out


def parse_league_injuries(data, name_to_abbr):
    """{team: [{full, status}, ...]} for QBs, or None if the injury feed failed."""
    if not isinstance(data, dict) or data.get('_error') or data.get('_404') or 'injuries' not in data:
        return None
    out = {}
    for tm in data.get('injuries') or []:
        raw = ((tm.get('team') or {}).get('abbreviation'))
        ab = ABBR.get(raw, raw) if raw else None
        if not ab:
            ab = (name_to_abbr or {}).get(tm.get('displayName'))
        if not ab:
            continue
        rows = []
        for i in tm.get('injuries') or []:
            ath = i.get('athlete') or {}
            pos = (ath.get('position') or {}).get('abbreviation')
            if pos and pos != 'QB':
                continue
            name = ath.get('displayName') or ath.get('fullName')
            if not name:
                continue
            rows.append(dict(full=name, status=i.get('status') or ''))
        out[ab] = rows
    return out


def qb_block_status(qb, league_rows):
    """First blocking status from the depth-chart injury list or the league injury report."""
    for inj in qb.get('injuries') or []:
        blocked = blocking_status(inj.get('status') if isinstance(inj, dict) else inj)
        if blocked:
            return blocked
    for row in league_rows or []:
        if row.get('full') and (same_qb(qb['full'], row['full']) or same_qb(qb['short'], row['full'])):
            blocked = blocking_status(row.get('status'))
            if blocked:
                return blocked
    return None


def roster_out_names(data):
    """Names in the ESPN team roster's IR/out, suspended and practice-squad groups (the roster gate's Source A).
    Dec 20 2026: Malik Willis (MIA, IR since Dec 11) stayed QB1 on ESPN's depth chart and off the weekly injury report,
    so qb_notes_auto wrote him and the roster gate then stopped the build. An unreadable roster returns an empty set."""
    out = set()
    if not isinstance(data, dict) or data.get('_error') or data.get('_404'):
        return out
    for g in data.get('athletes') or []:
        if isinstance(g, dict) and g.get('position') in _ROSTER_OUT:
            for x in g.get('items') or []:
                if isinstance(x, dict) and x.get('fullName'):
                    out.add(x['fullName'])
    return out


def roster_ps_names(data):
    """Names in the ESPN team roster's practice-squad group (v1.1, Dec 26 2026)."""
    out = set()
    if not isinstance(data, dict) or data.get('_error') or data.get('_404'):
        return out
    for g in data.get('athletes') or []:
        if isinstance(g, dict) and g.get('position') == 'practiceSquad':
            for x in g.get('items') or []:
                if isinstance(x, dict) and x.get('fullName'):
                    out.add(x['fullName'])
    return out


def ps_qb1(qbs, ps_names):
    """v1.1 (Dec 26 2026): the depth-chart QB1 when he is on the practice squad = a starter the team named who gets a
    gameday elevation (Week 16 ATL Daniel Jones, named starter Dec 22 while still on the practice squad). Only QB1 counts:
    a practice-squad QB2/QB3 stays skipped. Returns his full name or None."""
    if not qbs or not ps_names:
        return None
    q = qbs[0].get('full')
    return q if q and any(same_qb(q, n) for n in ps_names) else None


def nflverse_reserve_names(team, week, path='gate_src/rw.csv'):
    """QBs on `team` whose nflverse weekly-roster status this week is reserve/suspended (RES, SUS): the roster gate's
    Source B, which is what removed MIA Malik Willis on Dec 19-20 2026. Missing file or week = empty set."""
    try:
        import pandas as pd
        rw = pd.read_csv(path, low_memory=False, usecols=['week', 'team', 'status', 'full_name', 'position'])
    except Exception:
        return set()
    rw = rw[(rw.week == week) & (rw.team == team) & (rw.position == 'QB') & rw.status.isin(['RES', 'SUS'])]
    return set(rw.full_name.dropna().astype(str))


def choose_starter(qbs, league_rows=None):
    """(starter, [(qb, status), ...skipped]) or (None, skipped) when nobody is available."""
    skipped = []
    for qb in qbs or []:
        blocked = qb_block_status(qb, league_rows)
        if blocked:
            skipped.append((qb, blocked))
            continue
        return qb, skipped
    return None, skipped


def source_line(team, starter, skipped, now):
    """Dated sentence. The month-day and the ISO date both satisfy stale_qb_check.DATE."""
    when = now.strftime('%b %d %Y %H:%M ET')
    iso = now.date().isoformat()
    feed = f" ESPN chart timestamp {starter['feed_ts']}." if starter.get('feed_ts') else ''
    skip = ''
    if skipped:
        bits = [f"{q['full']} ({why})" for q, why in skipped]
        skip = ' Skipped unavailable ' + '; '.join(bits) + '.'
    return (
        f"{starter['full']} is the starting QB for {team} on the ESPN depth chart "
        f"({starter.get('formation') or 'depth chart'}, listed #{starter['rank']}), "
        f"pulled {when} ({iso}) from site.api.espn.com football/nfl team depth charts.{feed} "
        f"Questionable QBs stay listed. Out, Doubtful, and Injured Reserve are skipped.{skip}"
    )


def entry_for(team, starter, skipped, now, l2_name):
    """[short, full, dated source, is_new_starter] plus 'returning' when he led the last two games."""
    text = source_line(team, starter, skipped, now)
    same = bool(l2_name) and (same_qb(starter['full'], l2_name) or same_qb(starter['short'], l2_name))
    entry = [starter['short'], starter['full'], text, not same]
    if same:
        entry.append('returning')
    return entry


def apply_auto(notes, rows, now, week):
    """Insert auto entries. Does not change fresh teammates or file-level checked_iso."""
    notes = json.loads(json.dumps(notes or {}))
    if not notes.get('_note'):
        notes['_note'] = (
            f"Week {week} QB notes. A fresh dated manual entry is kept. "
            "Missing, undated, or stale entries are filled from the ESPN depth chart by qb_notes_auto.py."
        )
    if not notes.get('checked_by'):
        notes['checked_by'] = 'qb_notes_auto.py from ESPN NFL depth charts and the ESPN injury report. Football-only sources.'
    notes.setdefault('ROOF', {})
    qb = notes.setdefault('QB', {})
    checked = dict(notes.get('QB_CHECKED') or {})
    iso = now.isoformat(timespec='seconds')
    wrote = []
    for team, entry in rows:
        qb[team] = entry
        checked[team] = iso
        wrote.append(team)
    notes['QB'] = qb
    notes['QB_CHECKED'] = checked
    if not notes.get('checked_iso'):
        notes['checked_iso'] = iso
    return notes, wrote


def _fail(msg, notes):
    return dict(ok=False, notes=notes, wrote=[], kept=[], message='QB NOTES AUTO FAIL: ' + msg, fails=[msg])


def _save(path, notes):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, 'w') as f:
        json.dump(notes, f, indent=1)
        f.write('\n')


def injured_projected_teams(checked, league):
    """Teams with no QB note whose projected QB is Out, Doubtful or on IR on the ESPN injury report (v2.0, Dec 18 2026).

    Week 15: JAX projected T.Lawrence (ESPN Out, did not practice Wed/Thu). The roster gate held him, gen.py then had no
    confirmed QB for JAX and stopped the whole full publish. These teams get the first available ESPN depth-chart QB,
    like depth_mismatch_teams; game-day qb_reconfirm.py still swaps back if the game-roster starter flag says otherwise.
    """
    out = []
    for t, v in sorted((checked.get('teams') or {}).items()):
        if t in checked.get('fails', []) or v.get('note'):
            continue
        proj = str(v.get('projected') or '')
        if proj and qb_block_status(dict(full=proj, short=proj, injuries=[]), (league or {}).get(t)):
            out.append(t)
    return out


def depth_mismatch_teams(checked):
    """Teams with no QB note whose depth-chart QB1 is not the QB gen.py would project.

    stale_qb_check only FAILs on STALE/DRIFT. A benched or injured starter who still leads the last two games
    (Week 14: CLE projected D.Watson, depth chart and schedule Shedeur Sanders) is only a FLAG there, so gen.py
    projected him and the roster gate stopped the whole publish. Filling these from the ESPN depth chart fixes that.
    """
    out = []
    for t, v in sorted((checked.get('teams') or {}).items()):
        if t in checked.get('fails', []) or v.get('note'):
            continue
        q1 = v.get('depth_qb1')
        if not q1 or q1 == 'NOT FOUND':
            continue
        if not same_qb(str(v.get('projected') or ''), str(q1)):
            out.append(t)
    return out


def run(now=None, opener=None, get=None, notes=None, notes_path=None, week=None,
        teams=None, l2_passers=None, write=True, max_age_h=None):
    """Fill notes for `teams` that are missing or stale. Default teams are stale_qb_check fails.

    Pass `teams` to skip the on-disk gate (tests, and any caller that already knows who failed).
    Pass `get(url) -> dict` to replace HTTP. `opener` is the qb_reconfirm http_json hook.
    """
    now = now or dt.datetime.now(ET)
    if now.tzinfo is None:
        now = now.replace(tzinfo=ET)
    checked = None
    if max_age_h is None:
        max_age_h = float(os.environ.get('QB_NOTE_MAX_AGE_H', 48))
    else:
        max_age_h = float(max_age_h)
    if week is None and os.path.exists('week.json'):
        week = json.load(open('week.json'))['week']
    if notes_path is None and week is not None:
        notes_path = f'notes/week{week}.json'
    if notes is None:
        notes = json.load(open(notes_path)) if notes_path and os.path.exists(notes_path) else {}
    else:
        notes = json.loads(json.dumps(notes))
    if teams is None:
        if week is None:
            return _fail('week.json is missing; cannot tell which week to fill', notes)
        try:
            checked = SQ.run(write=False, espn=False)
        except Exception as e:
            return _fail(f'stale_qb_check could not read the slate ({e})', notes)
        teams = list(checked['fails']) + depth_mismatch_teams(checked)
        if l2_passers is None:
            l2_passers = {t: v.get('l2_qb') for t, v in checked['teams'].items()}
    l2_passers = l2_passers or {}
    needed = [t for t in teams if not note_is_fresh(t, notes, now, max_age_h)]
    kept = [t for t in teams if t not in needed]
    if not needed and checked is None:
        return dict(ok=True, notes=notes, wrote=[], kept=kept,
                    message=f'QB NOTES AUTO: no missing or stale notes to fill ({len(kept)} fresh manual entries left as-is)')

    fetch = get or (lambda url: http_json(url, opener))
    ids, names = parse_teams(fetch(TEAMS_URL))
    if not ids:
        if not needed:   # gate mode, nothing else to fill: say so loudly but do not stop the publish here
            return dict(ok=True, notes=notes, wrote=[], kept=kept,
                        message='QB NOTES AUTO WARN: ESPN team list could not be fetched, so injured projected QBs were not checked')
        return _fail('ESPN team list could not be fetched', notes)
    league = parse_league_injuries(fetch(INJ_URL), names)
    if league is None:
        if not needed:
            return dict(ok=True, notes=notes, wrote=[], kept=kept,
                        message='QB NOTES AUTO WARN: ESPN injury report could not be fetched, so injured projected QBs were not checked')
        return _fail('ESPN injury report could not be fetched', notes)
    hurt = []
    if checked is not None:
        hurt = [t for t in injured_projected_teams(checked, league) if t not in needed]
        needed += hurt
    if not needed:
        return dict(ok=True, notes=notes, wrote=[], kept=kept,
                    message=f'QB NOTES AUTO: no missing or stale notes to fill ({len(kept)} fresh manual entries left as-is)')

    rows, errors = [], []
    for t in needed:
        tid = ids.get(t)
        if not tid:
            errors.append(f'{t}: not on the ESPN team list')
            continue
        qbs = parse_depth_qbs(fetch(DEPTH_URL.format(id=tid)))
        if qbs is None:
            errors.append(f'{t}: ESPN depth chart could not be fetched')
            continue
        if not qbs:
            errors.append(f'{t}: ESPN depth chart has no QB')
            continue
        try:
            _roster = fetch(ROSTER_URL.format(id=tid))
            out_names = roster_out_names(_roster)
            _ps1 = ps_qb1(qbs, roster_ps_names(_roster))
            if _ps1:   # v1.1: named starter on the practice squad (elevated on gameday) is not 'out'
                out_names = {n for n in out_names if not same_qb(_ps1, n)}
        except Exception:
            out_names = set()   # roster unreadable: same behavior as before (depth chart + injury report only)
        if week is not None:
            out_names |= nflverse_reserve_names(t, week)
        off = [q for q in qbs if any(same_qb(q['full'], n) for n in out_names)]
        starter, skipped = choose_starter([q for q in qbs if q not in off], league.get(t))
        skipped = [(q, 'ESPN roster injured reserve/out or nflverse status RES/SUS') for q in off] + list(skipped)
        if not starter:
            who = ', '.join(q['full'] for q, _ in skipped) or 'none listed'
            errors.append(f'{t}: every depth-chart QB is unavailable ({who})')
            continue
        rows.append((t, entry_for(t, starter, skipped, now, l2_passers.get(t))))
    if errors:
        return _fail('; '.join(errors), notes)

    notes, wrote = apply_auto(notes, rows, now, week if week is not None else '?')
    if write and notes_path:
        _save(notes_path, notes)
    msg = f"QB NOTES AUTO: wrote {len(wrote)} starter{'s' if len(wrote) != 1 else ''} ({', '.join(wrote)}) from ESPN depth charts"
    if hurt:
        msg += f" (projected QB listed Out/Doubtful/IR on the ESPN injury report: {', '.join(hurt)})"
    if kept:
        msg += f"; left {len(kept)} fresh manual entries ({', '.join(kept)})"
    return dict(ok=True, notes=notes, wrote=wrote, kept=kept, message=msg)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--notes', default=None, help='notes/week<N>.json path (default notes/week{week}.json)')
    ap.add_argument('--week', type=int, default=None)
    A = ap.parse_args(argv)
    R = run(notes_path=A.notes, week=A.week, write=True)
    print(R['message'])
    return 0 if R['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
