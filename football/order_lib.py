"""Kickoff-order helper (user format rule, Oct 18 2026). order.py pulls the ESPN scoreboard once per run -> order.json; every user-facing
generator calls games(keys) to get the games in kickoff order (ESPN 'date' field), ties by order_override.json (if listed) then ESPN list order, Final games skipped, with
full team names (away first) and the ET kickoff time used in headers: '## 1:00 PM ET | Carolina Panthers at Philadelphia Eagles'."""
import json,os
E2N={'LAR':'LA','WSH':'WAS'}
def load():
    j=json.load(open('order.json'))
    return j
def games(keys):
    """keys: iterable of (away,home) in model order. Returns list of dicts (a,h,away,home,ko,header,final,idx) in kickoff order, Final skipped.
    Fails loudly if a model game is missing from the scoreboard (never silently drop or reorder)."""
    j=load();ev={(e['a'],e['h']):e for e in j['events']}
    miss=[k for k in keys if tuple(k) not in ev]
    if miss: raise SystemExit(f'ORDER FAIL: games not on ESPN scoreboard: {miss}')
    out=[dict(ev[tuple(k)]) for k in keys]
    out.sort(key=lambda e:(e['date'],e.get('rank',e['idx'])))  # same kickoff: order_override.json rank first, then ESPN list order
    d0=min(e['day'] for e in out if e['date']==min(x['date'] for x in out)) if out else ''
    for e in out: e['header']=f"## {'' if (e['day']==d0 and d0.startswith('Sun')) else e['day'].split()[0]+' '}{e['ko']} | {e['away']} at {e['home']}"
    return [e for e in out if not e['final']]
def team_full(abbr):
    j=load()
    for e in j['events']:
        if e['a']==abbr: return e['away']
        if e['h']==abbr: return e['home']
    return abbr
