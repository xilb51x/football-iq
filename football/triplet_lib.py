"""TRIPLET FORMAT Oct 26 2026 (James 8:40 AM ET; backtest/TRIPLET_FORMAT_20261026.md): show every numeric stat line as
floor / prediction / ceiling. floor = the existing conservative published number (graded: hit = actual >= floor, unchanged);
prediction = model median (calibrated, before the conservative factor); ceiling = prediction + z_c x sqrt(prediction x s) (family 'sqrt', s 10 yards / 1 counts; alt family 'mult' = R(k_c x prediction)),
z_c / k_c walk-forward 2026 fits (smallest value whose prior-week coverage actual <= ceiling reaches tau .85; counts at least prediction+1); INT / pass TD / team FG
ceiling = Poisson tau-quantile (poisson_tau .80) of the model rate.
Switch: model_flags.json publish_triplet.enabled (default false). Which categories: output_flags.json include_stats (list; missing = all).
PUBLISHED.json 'lines' always stay in floor form (grading, USER_STATS, SLATE, tracking unchanged); the triplet text goes to item['display']."""
import json,os,re
CATS=['pass att','completions','pass yds','pass TDs','INTs','rush att','rush yds','receptions','rec yds','rush+rec yds','team points','team FGs','team sacks','team total yards']
YD={'pass yds','rush yds','rec yds','rush+rec yds','team total yards'}
POIS={'pass TDs','INTs','team FGs'}
_MF=json.load(open('model_flags.json')) if os.path.exists('model_flags.json') else {}
_OF=json.load(open('output_flags.json')) if os.path.exists('output_flags.json') else {}
CFG=_MF.get('publish_triplet') or {}
ON=bool(CFG.get('enabled'))
_inc=_OF.get('include_stats')
_AL={'pass attempts':'pass att','attempts':'pass att','comp':'completions','completion':'completions','pass yards':'pass yds','passing yards':'pass yds','pass td':'pass TDs','pass tds':'pass TDs','passing tds':'pass TDs','int':'INTs','ints':'INTs','interceptions':'INTs',
     'rush attempts':'rush att','carries':'rush att','rush yards':'rush yds','rushing yards':'rush yds','reception':'receptions','catches':'receptions','rec yards':'rec yds','receiving yards':'rec yds',
     'rush+rec yards':'rush+rec yds','rush + rec yds':'rush+rec yds','scrimmage yards':'rush+rec yds','points':'team points','team point':'team points','team fg':'team FGs','team fgs':'team FGs','field goals':'team FGs','fgs':'team FGs',
     'team sack':'team sacks','sacks':'team sacks','total yards':'team total yards','team yards':'team total yards'}
def _norm(x):
    x=' '.join(str(x).strip().split());lc=x.lower()
    for c in CATS:
        if lc==c.lower(): return c
    return _AL.get(lc,x)
INCLUDE=set(CATS if _inc is None else [_norm(x) for x in _inc])
_bad=INCLUDE-set(CATS)
if ON and _bad: raise SystemExit(f'TRIPLET CONFIG FAIL: output_flags.json include_stats has unknown categories {sorted(_bad)}; allowed: {CATS}')
K={k:float(v) for k,v in (CFG.get('k') or {}).items()}
PT=float(CFG.get('poisson_tau') or 0.80);PLUS1=bool(CFG.get('count_plus1',True))
FAM=CFG.get('family','mult');Z={k:float(v) for k,v in (CFG.get('z') or {}).items()}
def r5(x): return int(5*round(x/5))
def ceiling(cat,med,lam=None,raw=None):
    if cat in POIS:
        from scipy.stats import poisson
        return max(int(med),int(poisson.ppf(PT,lam)))
    if FAM=='sqrt' and cat in Z:  # ceiling = prediction + z x sqrt(prediction x s), s = 10 for yards, 1 for counts
        base=med if med>0 or raw is None else raw
        v=base+Z[cat]*(max(base,0)*(10.0 if cat in YD else 1.0))**0.5
        c=r5(v) if cat in YD else int(round(v))
        if cat in YD and med==0 and raw is not None: c=max(5,c)
        if cat not in YD and PLUS1: c=max(c,int(med)+1)
        return max(c,int(med))
    k=max(1.0,K.get(cat,1.0))
    if cat in YD:
        base=med if med>0 or raw is None else raw
        c=r5(k*base)
        if med==0 and raw is not None: c=max(5,c)
        return max(c,int(med))
    c=int(round(k*med))
    if PLUS1: c=max(c,int(med)+1)
    return max(c,int(med))
def line(name,cat,floor,med,ceil): return f"- {name}: {cat} floor {floor} / prediction {med} / ceiling {ceil}"
TRE=re.compile(r'^- (.+?): (pass att|completions|pass yds|pass TDs|INTs|rush att|rush yds|receptions|rec yds|rush\+rec yds|team points|team FGs|team sacks|team total yards) floor (\d+) / prediction (\d+) / ceiling (\d+)$')
def note(tau=None):
    """THREE NUMBERS note. MODEL RANGE (James t236u, Nov 30 2026): floor / ceiling = the model's own 10th / 90th percentiles
    (football/model_range.py); the old walk-forward k / z / tau fits (hit-rate and coverage targets) are not used."""
    import model_range as _MR
    return (f"THREE NUMBERS PER STAT LINE: floor / prediction / ceiling. Prediction = model median (most likely value). "
            f"Floor = the model's own {_MR.FLOOR_Q:.0%} point for this line and ceiling = its {_MR.CEIL_Q:.0%} point, so the model puts about "
            f"{1-_MR.FLOOR_Q-(1-_MR.CEIL_Q):.0%} of outcomes between them. These are fixed points of the model's predictive range, not numbers tuned to a past hit rate. "
            "Yards round to 5s, counts to whole numbers; a player's rush+rec yds ceiling is never below his rush yds or rec yds ceiling. "
            +("Shown for: "+', '.join(c for c in CATS if c in INCLUDE)+"; other stat lines show the floor only." if INCLUDE!=set(CATS) else "Shown for every numeric stat line."))
def _note_old(tau):
    if FAM=='sqrt': ks='prediction + z x square root of (prediction x 10 for yards, x 1 for counts), z = '+', '.join(f"{c} {Z[c]:.2f}" for c in CATS if c in Z and c in INCLUDE)
    else: ks='prediction x '+', '.join(f"{c} {K[c]:.2f}" for c in CATS if c in K and c in INCLUDE)
    return (f"THREE NUMBERS PER STAT LINE (Oct 26 2026): floor / prediction / ceiling. Floor = the conservative published number above (graded: hit = actual >= floor, unchanged). "
            f"Prediction = model median (most likely value). Ceiling = a high number the actual should stay at or under about {tau:.0%} of the time "
            f"(walk-forward 2026 fit: ceiling = {ks}; counts at least prediction + 1; a player's rush+rec yds ceiling is never below his rush yds or rec yds ceiling"
            +(f"; INTs, pass TDs and team FGs = Poisson {PT:.0%} quantile" if INCLUDE&POIS else "")+"). "
            +("Shown for: "+', '.join(c for c in CATS if c in INCLUDE)+"; other stat lines show the floor only." if INCLUDE!=set(CATS) else "Shown for every numeric stat line."))
# ---- LOWER PROBABILITY flag (James rule Oct 26 2026; backtest/round8_prepared/FLAG_DRAFT.md). DISPLAY ONLY.
# Metrics still under 90% after ~100 hypotheses keep their best rule and their display lines get ' ▽ floor reached NN%'
# (rates in model_flags.json lower_probability, refit with each backtest). The graded floor-form 'lines' never carry it;
# every parser strips it with strip() (text before ' ▽').
LP=_MF.get('lower_probability') or {}
LP_ON=bool(LP.get('enabled'))
TAG=LP.get('tag',' \u25bd')
LP_RATE={}  # MODEL RANGE (James t236u, Nov 30 2026): no per-stat 'floor reached NN%' tags; those rates measured the retired hit-rate-fit floors
LP_APPROX={_norm(x) for x in (LP.get('approx') or [])}
LP_CUT=float(LP.get('cut') or 0.90)
def strip(s):
    """remove a lower-probability tag (and anything after it) from a published line; no-op on untagged text"""
    return s.split(TAG)[0] if isinstance(s,str) and TAG in s else s
def lp_tag(cat,lam=None):
    """tag text for a stat display line ('' if not flagged). team sacks: only when Poisson P(X>=1) < cut under the live λ."""
    if not LP_ON or cat not in LP_RATE: return ''
    if cat=='team sacks':
        import math
        if lam is None or 1-math.exp(-float(lam))>=LP_CUT: return ''
    return f"{TAG} floor reached {'~' if cat in LP_APPROX else ''}{LP_RATE[cat]:.0%}"
def lp_winner():
    """winner tag; uses the with-Elo-blend backtest record when model_flags winner_elo_blend is live (round 8), else the model-only record"""
    w=LP.get('winner') or {}
    if not LP_ON or not w: return ''
    if not _MF.get('winner_elo_blend') and w.get('model_only'): w={**w,**w['model_only']}
    return f"{TAG} winner right {w['right']/w['n']:.0%} of the time ({w['right']} of {w['n']})"
def lp_legend():
    if not LP_ON: return ''
    return ("LABELS: text after \u25bd is display-only information (the winner pick's past record, the anytime-TD model's probability). "
            "It never changes or removes a line, and no stat line carries a hit-rate tag.")
# ---- ROUND 13 display labels (Oct 27 2026; backtest/improve_round11_20261026 + WEEK7_MNF_SELF_ANALYSIS.md). DISPLAY ONLY, numbers unchanged.
# model_flags.json display_r13: enabled + per-item enabled switches; needs lower_probability on (every label sits after ' ▽', so strip() removes it).
R13=_MF.get('display_r13') or {}
R13_ON=LP_ON and bool(R13.get('enabled'))
def _r13(k):
    d=R13.get(k) or {}
    return d if (R13_ON and d.get('enabled')) else None
TDM=_r13('anytime_td_model');QTG=None;WST=_r13('winner_star')  # questionable_tag ('lines hit 72%') retired Nov 30 2026: a hit-rate claim; forced off in code (the runner's bundle model_flags.json may be stale)
STAR='\u2605'
def td_pct(p): return '70%+' if p>=float((TDM or {}).get('show_max',.70)) else f"{p:.0%}"
def td_tag(p):
    """anytime-TD display tag: the Round 11 model probability next to a published anytime-TD pick"""
    if not TDM or p is None: return ''
    return f"{TAG} TD model {td_pct(p)}"
def td_model_line(picks):
    """non-bullet, not graded: players at model p >= cut (Round 11 publish cut)"""
    if not TDM or not picks: return ''
    return f"TD model picks (display only, not graded; model p {float(TDM.get('cut',.5)):.0%}+): "+', '.join(f"{n} {td_pct(p)}" for p,n in picks)+f"{TAG} {TDM['text']}"
def q_tag():
    return f"{TAG} {QTG['text']}" if QTG else ''
def star_tag(prob,base):
    """winner star when the Elo win probability of the published winner >= cut; base = the line with its winner tag"""
    if not WST or prob is None or prob<float(WST.get('cut',.75)): return ''
    return ('' if TAG in base else TAG)+f" {STAR} {WST['text']}"

# ---- QA Nov 26 2026 (Week 12 projection-input audit): a graded "at least 0" line is an automatic hit that carries no football information and
# inflates the measured hit rate (rulebook R-30 survivorship/grading honesty). Such lines are published as a blank with the reason instead.
# INTs are left alone (their floor is 0 for most QBs; the line exists for the ceiling). Off switch: model_flags publish_conservative.drop_zero_floor=false.
ZERO_RE=re.compile(r'^- (.+?) 0 (pass att|completions|pass yds|pass TDs?|rush att|rush yds|receptions?|rec yds|rush\+rec yds|team points|team FGs?|team sacks?|team total yards)$')
DROP_ZERO=False  # MODEL RANGE (James t236u, Nov 30 2026): forced off in code (the runner's bundle model_flags.json may still say true). A 0 floor is the model's own 10th percentile; the line is published, not blanked to protect a hit rate
def zero_floor_blank(ln,enabled=None):
    """blank text for a graded floor-form line whose number is 0, else None"""
    if not (DROP_ZERO if enabled is None else enabled): return None
    m=ZERO_RE.match(ln) if isinstance(ln,str) else None
    if not m: return None
    return f"- {m.group(1)} {m.group(2)}: blank, floor rounds to 0 (an automatic hit, no information)"
def pct_text(p):
    """display percentage that never reads 0% or 100% (rulebook R-15: simulated probabilities are never certain)"""
    p=float(p)
    if p>0.99: return '>99%'
    if p<0.01: return '<1%'   # QA Nov 26 (CTO nit): 0.005 used to print 0%
    return f"{p:.0%}"

def pct_num(p):
    """numeric percent for lines other code parses with \\d+% (first/anytime TD, leaders): clamped to 1%..99% so it never reads 0% or 100%"""
    return f"{min(max(float(p),0.01),0.99):.0%}"

def player_floor(log,v,q,min_games=3,max_games=16):
    """R20 per-player rec-yds floor: round5(v x Q_q(last max_games active-game values) / their mean), never above v; None if fewer than min_games games.
    Same arithmetic as backtest/r20/r20_bt.py (A2 own game-log quantile, floor_fix)."""
    import numpy as np
    if log is None or len(log)<min_games: return None
    x=np.array(log[-max_games:],float);r=float(np.quantile(x,q))/max(float(x.mean()),.5)
    return int(min(5*round(max(v*r,0)/5),v))
