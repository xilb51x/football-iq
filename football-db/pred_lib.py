#!/usr/bin/env python3
"""Shared helpers for predict.py / grade.py / review.py (Football IQ, football-only; NO betting/line data).
Parses OUR published projections (/workspace/football/weekN/PUBLISHED.json) into game rows and stat lines,
opens football.duckdb with a retry on the single-writer lock, and runs the no-market guard."""
import os,re,sys,json,time,glob,hashlib,datetime,unicodedata
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
DB=os.environ.get('FDB',f'{H}/football.duckdb');F='/workspace/football';LOGD=f'{H}/logs'
BASE_MARGIN_MAE,BASE_TOTAL_MAE=10.62,10.82          # baselines (CEO brief, Oct 29 2026)
P_WIN_SD=13.5                                        # p_win = Normal(pred margin, 13.5) CDF; derived, see SCHEMA notes
def now_et(): return datetime.datetime.now().replace(microsecond=0)   # box clock is America/New_York
def log(msg,name='predict'):
    os.makedirs(LOGD,exist_ok=True);line=f'{now_et():%Y-%m-%d %H:%M:%S} ET {msg}'
    print(line,flush=True);open(f'{LOGD}/{name}_{now_et():%Y%m%d}.log','a').write(line+'\n')
def connect(read_only=False,tries=20,wait=3):
    import duckdb;last=None
    for i in range(tries):
        try: return duckdb.connect(DB,read_only=read_only)
        except Exception as e:
            last=e
            if 'lock' not in str(e).lower(): raise
            time.sleep(wait)
    raise RuntimeError(f'DB busy (lock held by another process) after {tries*wait}s: {last}')
def guard_ok(con):
    from no_market_guard import scan
    bad,_,_=scan(con);return bad
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()[:12]
def flags_version():
    p=f'{F}/model_flags.json'
    return 'live-'+sha(p) if os.path.exists(p) else 'live-noflags'
# ---------------------------------------------------------------- parsing
STATS=[('rush+rec yds',r'rush\+rec yds'),('pass att',r'pass att'),('completions',r'completions?'),('pass yds',r'pass yds'),
 ('pass TD',r'pass TDs?'),('INT',r'INTs?'),('rush att',r'rush att'),('rush yds',r'rush yds'),('receptions',r'receptions?'),
 ('rec yds',r'rec yds'),('team points',r'team points'),('team FGs',r'team FGs?'),('team sacks',r'team sacks?'),('team total yards',r'team total yards')]
SALT='|'.join(f'(?:{p})' for _,p in STATS)
def canon(s):
    for c,p in STATS:
        if re.fullmatch(p,s.strip()): return c
    return None
RE_FLOOR=re.compile(rf'^- (?P<who>.+?) (?P<v>-?\d+(?:\.\d+)?) (?P<stat>{SALT})\s*$')
RE_DISP=re.compile(rf'^- (?P<who>.+?): (?P<stat>{SALT}) floor (?P<f>-?\d+(?:\.\d+)?) / prediction (?P<p>-?\d+(?:\.\d+)?) / ceiling (?P<c>-?\d+(?:\.\d+)?)(?P<rest>.*)$')
RE_TD=re.compile(r'^- (?P<who>.+?) anytime TD \((?P<p>\d+)%\)')
RE_MARGIN=re.compile(r'^- Winning margin: (?:(?P<team>.+?) by (?P<m>\d+(?:\.\d+)?)|even.*)')
RE_TOTAL=re.compile(r'^- Total points: (?P<t>\d+(?:\.\d+)?)')
def strip_tag(s): return s.split(' \u25bd')[0].rstrip()
def norm_name(s):
    s=unicodedata.normalize('NFKD',s or '').encode('ascii','ignore').decode().lower()
    s=re.sub(r"[.'`]",'',s);s=re.sub(r'\b(jr|sr|ii|iii|iv|v)\b','',s);return re.sub(r'[^a-z]+',' ',s).strip()
def kickoff_dt(gameday,gametime):
    return datetime.datetime.strptime(f'{gameday} {gametime}','%Y-%m-%d %H:%M')
def pub_files(week,source=None):
    """Return list of (path, pulled_et datetime|None, window games set|None). Default: football/week{N}/PUBLISHED.json"""
    pats=[source] if source else [f'{F}/week{week}/PUBLISHED.json']
    out=[]
    for pat in pats:
        for p in sorted(glob.glob(pat)):
            d=json.load(open(p));w=d.get('window') or {}
            pulled=None
            if w.get('pulled'):
                try: pulled=datetime.datetime.strptime(w['pulled'],'%Y-%m-%d %H:%M')
                except Exception: pass
            games={f'{a}@{h}' for a,h in w.get('games',[])} if w.get('games') else None
            out.append((p,pulled,games,d))
    return out
def parse_game(d,away,home,team_full=None):
    """Extract one game from a PUBLISHED.json dict. Returns (game dict, list of line dicts) or (None,[])."""
    its=[i for i in d.get('items',[]) if i.get('a')==away and i.get('h')==home]
    if not its: return None,[]
    triplet='triplet' in d
    names={}                                   # team full-name -> abbr
    for i in its:
        if i.get('team') and i.get('name') is None and i.get('full'): names[norm_name(i['full'])]=i['team']
    for k,v in (team_full or {}).items(): names.setdefault(norm_name(k),v)
    g=dict(away_team=away,home_team=home,pred_winner=None,pred_margin=None,pred_home_margin=None,pred_total=None,
           winner_lower_prob_flag=False,game_props=[],line_form='triplet' if triplet else 'median')
    lines=[]
    for i in its:
        disp={}
        for s in i.get('display') or []:
            m=RE_DISP.match(s)
            if m: disp[(norm_name(m['who']),canon(m['stat']))]=(float(m['f']),float(m['p']),float(m['c']),'\u25bd' in s,s)
        if i.get('team') is None:                       # game-level item
            for s,ds in zip(i['lines'],(i.get('display') or i['lines'])):
                m=RE_MARGIN.match(s);t=RE_TOTAL.match(s)
                if m:
                    if m['team']:
                        ab=names.get(norm_name(m['team']))
                        if ab is None:                  # e.g. 'NY Jets' vs item full 'New York Jets'
                            cand=[v for k,v in names.items() if norm_name(m['team']).split()[-1] in k.split()]
                            ab=cand[0] if len(cand)==1 else None
                        g['pred_winner']=ab;g['pred_margin']=float(m['m'])
                        g['pred_home_margin']=(g['pred_margin'] if ab==home else -g['pred_margin']) if ab else None
                    else: g['pred_winner']='TIE';g['pred_margin']=0.0;g['pred_home_margin']=0.0
                    g['winner_lower_prob_flag']='\u25bd' in ds
                elif t: g['pred_total']=float(t['t'])
                else: g['game_props'].append(strip_tag(s).lstrip('- '))
            continue
        team=i['team']
        for s in i.get('lines',[]):
            s0=strip_tag(s);m=RE_FLOOR.match(s0)
            if not m:
                if not re.search(r':\s*blank\b',s0):   # 'blank' = intentionally no projection, nothing to freeze
                    g.setdefault('skipped',[]).append(s0)   # P1 item 5 (Dec 18 2026): a line the freeze cannot read is reported, never dropped silently
                continue
            who=m['who'];st=canon(m['stat']);v=float(m['v'])
            dd=disp.get((norm_name(who),st))
            if dd: fl,pr,ce,lp,txt=dd
            elif triplet: fl,pr,ce,lp,txt=v,None,None,False,s0
            else: fl,pr,ce,lp,txt=None,v,None,False,s0       # pre-triplet weeks published medians
            is_team=i.get('name') is None
            lines.append(dict(team=team,player=None if is_team else who,stat=st,floor=fl,prediction=pr,ceiling=ce,
                              td_prob=None,lower_prob_flag=bool(lp),line_text=txt))
        for s in i.get('td') or []:
            m=RE_TD.match(strip_tag(s))
            if not m and strip_tag(s).strip() and not re.search(r':\s*blank\b',strip_tag(s)): g.setdefault('skipped',[]).append(strip_tag(s))
            if m:
                tdd=[x for x in (i.get('td_display') or []) if x.startswith(f"- {m['who']} anytime")]
                lines.append(dict(team=team,player=m['who'],stat='anytime TD',floor=None,prediction=1.0,ceiling=None,
                                  td_prob=int(m['p'])/100,lower_prob_flag=bool(tdd and '\u25bd' in tdd[0]),line_text=strip_tag(s)))
    # dedupe (same player/stat can appear twice in a window file): keep first
    seen=set();out=[]
    for l in lines:
        k=(l['team'],l['player'],l['stat'])
        if k not in seen: seen.add(k);out.append(l)
    return g,out
DDL="""
create table if not exists predictions_frozen(
 pred_id varchar primary key, game_id varchar not null, season integer, week integer, model_version varchar not null,
 created_at_et timestamp, kickoff_et timestamp, source_file varchar, source_sha varchar, source_asof_et timestamp,
 away_team varchar, home_team varchar, pred_winner varchar, pred_margin double, pred_home_margin double, pred_total double,
 p_win double, winner_lower_prob_flag boolean, line_form varchar, n_lines integer, game_props_json varchar,
 late boolean default false, is_test boolean default false, note varchar, unique(game_id, model_version));
create table if not exists predictions_frozen_lines(
 line_id varchar primary key, pred_id varchar not null, game_id varchar, season integer, week integer, model_version varchar,
 team varchar, player varchar, stat varchar, floor double, prediction double, ceiling double, td_prob double,
 lower_prob_flag boolean, line_text varchar, late boolean, is_test boolean);
create table if not exists predictions_frozen_snapshot(
 pred_id varchar primary key, game_id varchar, created_at_et timestamp, n_published integer, n_td integer, n_why integer,
 n_line_math integer, snapshot_json varchar);
create or replace view predictions as
 select l.line_id, f.pred_id, f.game_id, f.season, f.week, f.model_version, f.created_at_et as frozen_at_et, f.kickoff_et,
  l.team, l.player, l.stat, l.floor, l.prediction, l.ceiling, l.td_prob, f.pred_winner as winner, f.pred_margin as margin,
  f.pred_home_margin as home_margin, f.pred_total as total, f.p_win, l.lower_prob_flag, f.late
 from predictions_frozen f join predictions_frozen_lines l using (pred_id) where not f.is_test;
"""
def ensure(con):
    for s in DDL.split(';'):
        if s.strip(): con.execute(s)

import argparse as _ap
class AP(_ap.ArgumentParser):
    """ArgumentParser whose usage errors exit 1 (CTO contract: 0 ok / 1 any error)."""
    def error(self,message):
        self.print_usage(sys.stderr);print(f'{self.prog}: error: {message}',file=sys.stderr)
        try: log(f'ERROR usage: {message}',os.path.splitext(self.prog)[0])
        except Exception: pass
        sys.exit(1)


def freeze_snapshot(pub_path,d,away,home):
    """P1 item 5 (Dec 18 2026): the complete pre-kickoff line set of one game, as published, with its step-by-step math.
    Every published line of the game (incl. blank lines and the anytime-TD picks), the dashboard's anytime-TD price for every
    player of both teams (US.pkl etd, the same numbers dashboard/full_dist.py shows), and the WHY.json / LINE_MATH.json records
    of the game from the same build folder. Stored next to the freeze so nothing shown later can claim to be pre-kickoff
    unless it is here. Fail-soft: a missing side file only leaves its part empty."""
    import math as _m,pickle as _pk
    its=[i for i in d.get('items',[]) if i.get('a')==away and i.get('h')==home]
    pub=[dict(team=i.get('team'),name=i.get('name'),full=i.get('full'),lines=list(i.get('lines') or []),td=list(i.get('td') or [])) for i in its]
    base=os.path.dirname(os.path.abspath(pub_path)) if pub_path else None
    def _j(fn):
        try: return json.load(open(os.path.join(base,fn)))
        except Exception: return None
    why=[r for r in ((_j('WHY.json') or {}).get('records') or []) if r.get('away')==away and r.get('home')==home]
    hdr={i.get('game') for i in its if i.get('game')}
    lm=[r for r in ((_j('LINE_MATH.json') or {}).get('lines') or []) if r.get('game') in hdr]
    td=[];us_path=None
    try:
        # same places dashboard/full_dist.py reads the anytime-TD prices from: the build folder, then the football root above it
        us_path=next(x for x in (os.path.join(base,'US.pkl'),os.path.join(os.path.dirname(base),'US.pkl')) if os.path.isfile(x))
        us=_pk.load(open(us_path,'rb'))
        for k,e in (us.get('etd') or {}).items():
            if isinstance(k,(list,tuple)) and len(k)>=2 and k[0] in (away,home) and e is not None and _m.isfinite(float(e)) and float(e)>=0:
                td.append(dict(team=k[0],name=k[1],etd=round(float(e),4),td_prob=round(min(0.99,1-_m.exp(-float(e))),4)))
    except Exception: pass
    return dict(schema=1,away=away,home=home,source_file=pub_path,us_pkl=us_path,published=pub,anytime_td_all=sorted(td,key=lambda x:(x['team'],x['name'])),
                why=why,line_math=lm)
