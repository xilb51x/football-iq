"""INPUT AUDIT (QA Nov 26 2026, James: "it's not pulling all the data and using that data to come up with ceilings and floors").
Read-only report written after thresholds.py: $OUT/INPUT_AUDIT.md + $OUT/INPUT_AUDIT.json. Never changes a number, never fails the build
(run.sh calls it with '|| echo'). It answers, for this build:
  1. every model input: file, pull time/age, coverage, and whether it moves the numbers, is display-only, or is not used;
  2. weather per game: forecast present?, kickoff-window wind/gust, ESPN gust, heavy precipitation, and whether 8.1 fired (and why);
  3. how the published floors and ceilings were made: share of floors that are a fixed function of the median (k x median or Poisson at the
     median), floor/prediction ratio per stat, identical (templated) triplets, zero floors, and how old the fitted k / ▽ rates are.
Run: OUT=week12 python input_audit.py (inside /workspace/football). No network, no writes outside $OUT."""
import datetime as dt, json, os, re, collections
from zoneinfo import ZoneInfo
ET = ZoneInfo('America/New_York')
OUT = os.environ.get('OUT', 'week7')
NOW = dt.datetime.now(ET)
def _mt(fn):
    return dt.datetime.fromtimestamp(os.path.getmtime(fn), ET) if os.path.exists(fn) else None
def _age(fn):
    m = _mt(fn)
    return None if m is None else round((NOW - m).total_seconds() / 3600, 1)
def _j(fn, d=None):
    try: return json.load(open(fn))
    except Exception: return d
W = _j('week.json', {}) or {}
WEEK = int(W.get('week') or 0)
MF = _j('model_flags.json', {}) or {}
rep = {'built_et': NOW.strftime('%Y-%m-%d %H:%M ET'), 'week': WEEK, 'out': OUT, 'inputs': [], 'weather': [], 'lines': {}, 'stale_fits': [], 'warnings': []}
# ---- 1. inputs (what moves the numbers is from the code trace in the Nov 26 QA; file:line in docs/QA-W12-PROJECTION-INPUTS.md)
def cov_pbp():
    try:
        import pandas as pd
        P = pd.read_pickle('all.pkl'); return f"2026 weeks {int(P.week.min())}-{int(P.week.max())}, {len(P)} plays"
    except Exception as e: return f'NOT READ ({e.__class__.__name__})'
def cov_csv(fn, col):
    try:
        import pandas as pd
        return f"max {col} {pd.read_csv(fn, usecols=[col], low_memory=False)[col].max()}"
    except Exception as e: return f'NOT READ ({e.__class__.__name__})'
INPUTS = [
    ('play-by-play (nflverse)', 'all.pkl', cov_pbp, 'MOVES: team plays, pass rate, QB att/YPA, target/carry shares, catch%, yds/target, YPC, team pts/drive'),
    ('snap counts (nflverse/PFR)', 'snaps.csv', lambda: cov_csv('snaps.csv', 'week'), 'MOVES: which games count as active (8+ off snaps) for each player log'),
    ('depth charts (nflverse/ESPN)', 'depth.csv.gz', lambda: cov_csv('depth.csv.gz', 'dt'), 'MOVES only via the roster gate and OL-starter-out (IQ F1); single source'),
    ('injuries NFL.com', 'nfl_inj.csv', lambda: '', 'MOVES: Out/Doubtful/IR removed, shares redistributed; Questionable blanked'),
    ('injuries ESPN', 'espn_inj_all.csv', lambda: '', 'MOVES: same gate (two sources)'),
    ('official inactives', 'inactives/official_inactives.csv', lambda: '', 'MOVES (window rebuilds only): 7.3/7.4 rescript'),
    ('starting QB notes', f'notes/week{WEEK}.json', lambda: '', 'MOVES: which QB log is used; new starters get the 4.4 backup terms'),
    ('weather.gov / Open-Meteo hourly', 'wx.json', lambda: '', 'MOVES only through the 8.1 flag (pass rate -0.02, pass yds/rec yds -5%, team score -1); otherwise display'),
    ('kickoff-window wind', 'wx_kick.json', lambda: '', 'MOVES via 8.1 window gust/sustained (QA Nov 26)'),
    ('schedule / rest / roof (nflverse)', 'sched.csv', lambda: '', 'MOVES: rest diff, home field, division, travel/circadian flags'),
    ('Elo history (football results only)', 'elo_pick.py', lambda: '', 'MOVES: 25% of game total, 15% of winner/margin'),
]
for name, fn, cov, use in INPUTS:
    rep['inputs'].append({'input': name, 'file': fn, 'pulled_et': _mt(fn).strftime('%b %d %H:%M') if _mt(fn) else 'MISSING', 'age_h': _age(fn), 'coverage': (cov() if os.path.exists(fn) else ''), 'use': use})
NOT_USED = [
    ('opponent pass defense (YPA/EPA allowed, coverage)', 'NOT USED in player or team numbers: removed in backtest R17; R19-03 opponent pass-defense scaling failed the keep rule. Only opponent pace (plays allowed, pass rate faced) enters.'),
    ('opponent run defense (YPC allowed, run gap)', 'NOT USED (R17 dropped the YPC factor and 3.9 notch); R15-07 queued, not built.'),
    ('opponent points allowed / ppd allowed', 'NOT USED in team points (R17); team points = own pts/drive shrunk to league x average drives.'),
    ('heavy rain / snow', 'MOVES via 8.1 when weather_81.precip_trigger is on (default on since Nov 26 2026; effect size untested). Temperature: not used.'),
    ('sec/play, OL continuity, ST penalties, PROE, referee crew', 'DISPLAY ONLY in the game file (PR #27); none moves a number.'),
    ('explosive plays allowed', 'Longest-play lines only (not published when publish_longest_ppr is off).'),
    ('NGS / FTN / participation / PFR advanced, PFF, TWP', 'NOT AVAILABLE (nflverse 404 / paid).'),
    ('OC/DC play-caller, crew tendencies, H2H, situational 8.6 list, second depth source', 'NO SOURCE yet (needs a source or a decision).'),
]
rep['not_used'] = [{'input': a, 'status': b} for a, b in NOT_USED]
# ---- 2. weather per game
try:
    import wx_rule as WR
    wx = _j('wx.json', {}) or {}; wk = (_j('wx_kick.json', {}) or {}).get('games', {})
    order = (_j('order.json', {}) or {}).get('events', [])
    for e in order:
        if e.get('final'): continue
        k = f"{e['a']}_{e['h']}"; rows = wx.get(k)
        esp = (_j(f"espn/{e.get('eid')}.json", {}) or {}).get('gameInfo', {}).get('weather') if e.get('eid') else None
        kick = wk.get(k) if isinstance(wk.get(k), dict) and wk.get(k).get('pulled') else None
        if isinstance(rows, list):
            flag, why = WR.trigger(rows, kick, esp, MF)
            hrs = WR.hour_rows(rows)
            rep['weather'].append({'game': k, 'status': 'forecast', 'pulled': (wx.get('_pulled_games') or {}).get(k) or wx.get('_pulled'), 'kickoff_row': hrs[0] if hrs else None,
                                   'window_sustained_max': max([WR.parse_mph(r[2]) or 0 for r in hrs]) if hrs else None, 'window_gust': (kick or {}).get('gust_kick_window'),
                                   'espn_gust': (esp or {}).get('gust'), 'heavy_precip': WR.heavy_precip(hrs), 'flag_8_1': flag, 'why': why})
        else:
            rep['weather'].append({'game': k, 'status': 'NO FORECAST in wx.json (dome/neutral skip or pull failed)', 'detail': (str(rows)[:120] if rows else 'key missing')})
            if rows is None: rep['warnings'].append(f'{k}: no weather.gov/Open-Meteo entry in wx.json (indoor games are skipped by design; outdoor = wx_fresh gate)')
except Exception as ex:
    rep['warnings'].append(f'weather audit skipped: {ex.__class__.__name__}: {ex}')
# ---- 3. published lines
J = _j(f'{OUT}/PUBLISHED.json')
RX = re.compile(r"^- (.+?): (.+?) floor ([\d.]+) / prediction ([\d.]+) / ceiling ([\d.]+)")
if J:
    trip = []; blanks = collections.Counter(); zero = []
    for it in J.get('items', []):
        for s in it.get('display', []) or it.get('lines', []):
            m = RX.match(s)
            if m: trip.append((it.get('team'), m[1], m[2], float(m[3]), float(m[4]), float(m[5])))
            elif ': blank, ' in s: blanks[re.sub(r'\(.*', '', s.split(': blank, ', 1)[1]).strip()[:60]] += 1
        for s in it.get('lines', []):
            if re.match(r'^- .+? 0 [a-zA-Z+ ]+$', s) and 'INT' not in s: zero.append(s)
    by = collections.defaultdict(list)
    for t in trip: by[t[2]].append(t)
    stats = {}
    for st, v in by.items():
        r = sorted(x[3] / x[4] for x in v if x[4] > 0)
        c = collections.Counter((x[3], x[4], x[5]) for x in v)
        stats[st] = {'n': len(v), 'floor_over_prediction_median': round(r[len(r) // 2], 2) if r else None, 'distinct_triplets': len(c),
                     'most_common': [f"{a:g}/{b:g}/{cc:g} x{n}" for (a, b, cc), n in c.most_common(3)]}
    rep['lines'] = {'triplet_lines': len(trip), 'blank_lines': sum(blanks.values()), 'blank_reasons': blanks.most_common(10), 'zero_floor_lines': zero, 'zero_floor_blanked': sum(n for r_, n in blanks.items() if r_.startswith('floor rounds to 0')), 'by_stat': stats,
                    'how_made': 'MODEL RANGE (Nov 30 2026): floor = the 10th percentile and ceiling = the 90th percentile of the model\'s own range for the line (volume band read as a normal, drive-simulation spread for team points, Poisson at the prediction for pass TDs / INTs / team FGs / team sacks). Fixed quantiles, never tuned to a hit rate; no range -> line blanked.'}
else:
    rep['warnings'].append(f'{OUT}/PUBLISHED.json not found')
for key, sub in (('publish_calibration', 'fit_through_week'),):  # publish_conservative / publish_triplet are retired (model range, Nov 30 2026)
    f = (MF.get(key) or {}).get(sub)
    if f is not None and WEEK and WEEK - int(f) > 3:
        rep['stale_fits'].append(f'{key} fitted through week {f}, now week {WEEK} ({WEEK - int(f)} weeks old)')
lp = MF.get('lower_probability') or {}
if lp.get('enabled') and lp.get('rates'):  # per-stat hit-rate tags are retired (Nov 30 2026); rates stay only for the record
    rep['stale_fits'].append(f"▽ 'floor reached NN%' tags are one fixed rate per stat ({', '.join(f'{k} {v:.0%}' for k, v in (lp.get('rates') or {}).items())}), fit {lp.get('fit_through')}; the same number is shown for every player")
# ---- write
json.dump(rep, open(f'{OUT}/INPUT_AUDIT.json', 'w'), indent=1, default=str)
L = [f"# Input audit, Week {WEEK} ({rep['built_et']})", '', 'Read-only. Changes no number. Source: football/input_audit.py.', '', '## Inputs that feed the build', '',
     '| Input | File | Pulled (ET) | Age h | Coverage | How it is used |', '|---|---|---|---|---|---|']
L += [f"| {x['input']} | {x['file']} | {x['pulled_et']} | {x['age_h']} | {x['coverage']} | {x['use']} |" for x in rep['inputs']]
L += ['', '## Inputs not used in the numbers', ''] + [f"- {x['input']}: {x['status']}" for x in rep['not_used']]
L += ['', '## Weather by game', '']
for w in rep['weather']:
    if w['status'] == 'forecast':
        L.append(f"- {w['game']}: kickoff {w['kickoff_row']}; window sustained max {w['window_sustained_max']} mph, window gust {w['window_gust']}, ESPN gust {w['espn_gust']}, heavy precip {w['heavy_precip'] or 'no'}; 8.1 {'FIRED: ' + '; '.join(w['why']) if w['flag_8_1'] else 'not triggered'} (pulled {w['pulled']})")
    else:
        L.append(f"- {w['game']}: {w['status']} ({w['detail']})")
if rep['lines']:
    l_ = rep['lines']
    L += ['', '## Published floors and ceilings', '', f"- {l_['triplet_lines']} floor/prediction/ceiling lines, {l_['blank_lines']} blanks. {l_['how_made']}", '',
          '| Stat | Lines | Floor / prediction (median) | Distinct triplets | Most common |', '|---|---|---|---|---|']
    L += [f"| {st} | {v['n']} | {v['floor_over_prediction_median']} | {v['distinct_triplets']} | {'; '.join(v['most_common'])} |" for st, v in sorted(l_['by_stat'].items())]
    L += ['', f"- Zero-floor lines published (model 10th percentile is 0; information only): {len(l_['zero_floor_lines'])}; zero-floor lines blanked by drop_zero_floor: {l_.get('zero_floor_blanked', 0)}"] + [f"  - {z}" for z in l_['zero_floor_lines'][:20]]
L += ['', '## Stale fits', ''] + ([f'- {x}' for x in rep['stale_fits']] or ['- none'])
L += ['', '## Warnings', ''] + ([f'- {x}' for x in rep['warnings']] or ['- none'])
open(f'{OUT}/INPUT_AUDIT.md', 'w').write('\n'.join(L) + '\n')
print(f"INPUT AUDIT written: {OUT}/INPUT_AUDIT.md ({len(rep['weather'])} games, {rep['lines'].get('triplet_lines', 0) if rep['lines'] else 0} triplet lines, {len(rep['stale_fits'])} stale fits, {len(rep['warnings'])} warnings)")
