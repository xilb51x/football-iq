"""Parsers for PUBLISHED.json (structured copy of THRESHOLDS.md). Shared by published_sync.py and verify.py."""
import json,re
from triplet_lib import strip as _lps  # LOWER PROBABILITY flag Oct 26 2026: strip any display-only ' ▽' tag before parsing (no-op on floor-form lines)
STAT={'pass att':'Pass att','completions':'Comp','pass yds':'Pass yds','pass TD':'Pass TD','pass TDs':'Pass TD','INT':'INT','INTs':'INT','rush att':'Rush att','rush yds':'Rush yds',
      'longest rush':'Long rush','receptions':'Rec','reception':'Rec','rec yds':'Rec yds','longest reception':'Long rec','rush+rec yds':'Rush+rec yds','fantasy points (PPR)':'PPR pts','fantasy points':'PPR pts'}
ALL=['Pass att','Comp','Pass yds','Pass TD','INT','Rush att','Rush yds','Long rush','Rec','Rec yds','Long rec','Rush+rec yds','PPR pts']
import os as _os
LONG_PPR=json.load(open('output_flags.json')).get('publish_longest_ppr',True) if _os.path.exists('output_flags.json') else True  # DROP Oct 23 (James): longest + PPR lines off unless output_flags.json says true
DROPPED_COLS={'Long rush','Long rec','PPR pts'}
if not LONG_PPR: ALL=[c for c in ALL if c not in DROPPED_COLS]
def parse_player(it):
    """-> (values{col:str}, blanks{col:reason}, whole_blank_reason or None)"""
    val,bl,whole={},{},None;p=f"- {it['full']}"
    for l in it['lines']:
        l=_lps(l)
        if not l.startswith(p): continue
        r=l[len(p):]
        m=re.match(r'^: blank, (.+)$',r)
        if m: whole=m.group(1);continue
        m=re.match(r'^ (.+?): blank, (.+)$',r)
        if m:
            for s in m.group(1).split(' / '):
                if s.strip() in STAT: bl[STAT[s.strip()]]=m.group(2)
            continue
        m=re.match(r'^ ([\d.]+) (.+)$',r)
        if m and m.group(2) in STAT: val[STAT[m.group(2)]]=m.group(1)
    return val,bl,whole
def load(OUT):
    J=json.load(open(f'{OUT}/PUBLISHED.json'));PL={};TEAM={};GAME={}
    for it in J['items']:
        if it['team'] is None: GAME[(it['a'],it['h'])]=[_lps(x) for x in it['lines']]
        elif it['name'] is None: TEAM[it['team']]=[_lps(x) for x in it['lines']]
        else: PL[(it['team'],it['name'])]=parse_player(it)+(it['full'],)
    return J,PL,TEAM,GAME

def week_label():
    """WEEK SETUP Oct 20: ('Week N', 'Thu Oct 22 – Mon Oct 26') from week.json + order.json (not-final games)."""
    import json as _j
    W=_j.load(open('week.json'))['week'];ev=[e for e in _j.load(open('order.json'))['events'] if not e.get('final')] or _j.load(open('order.json'))['events']
    ev=sorted(ev,key=lambda e:e['date']);d0,d1=ev[0]['day'],ev[-1]['day']
    return f'Week {W}',(d0 if d0==d1 else f'{d0} – {d1}')
