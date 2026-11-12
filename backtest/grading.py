"""Review grading rules (backtest reviews only; NOT the model keep rule, which stays error-based).
DEFAULT_RULE='james' (James's rule, Oct 23 2026; corrected Oct 23 5:38 PM ET):
  * every numeric player/team stat line (receptions, rec/rush/pass yds, att, comp, TDs, INTs, rush+rec,
    team points/FGs/sacks/total yards ...): HIT if actual >= projected, MISS if actual < projected. No tolerance.
  * spread/margin and total points: graded against the MODEL's own projected numbers, two ways (both stored):
      hit_dir  (direction, the default): margin - the model's favoured team won by at least the projected margin
               (actual home margin >= projected if home favoured, <= projected if away favoured; projected 0 -> not graded);
               total - actual total >= projected total (same at-or-above rule as other stats).
      hit_tol7 (old tolerance): |projected - actual| <= 7 points.
    GRADE_MT=tol7 makes hit_rule use the tolerance version; default GRADE_MT=direction.
  * yes/no and pick lines (winner, BTTS, OT, D/ST TD, first TD, most yds, quarter/half leaders, HT/FT, anytime TD):
    right/wrong as before.  Blanks: not counted.
  * DROPPED_CATS (longest completion/rush/reception, PPR fantasy points) are no longer published (Oct 23) and are not
    counted: hit_rule=None unless regrade(..., include_dropped=True) (historical reports only).
RULE='tolerance' keeps the old LOG.md / provisional tolerance grading (full_review_w6.TOL).
Select with env GRADE_RULE=tolerance or pass rule=... ."""
import os,re
DEFAULT_RULE='james'
# LOWER PROBABILITY flag (James rule Oct 26 2026): published display lines may end with ' \u25bd floor reached NN%' / ' \u25bd winner right ...'.
# The tag is display only; graders strip it, and a floor / prediction / ceiling line is read back as its floor-form line (graded number = floor).
FLAG_TAG=' \u25bd'
def strip_flag(s):
    """text before the lower-probability tag (no-op on untagged lines)"""
    return s.split(FLAG_TAG)[0] if isinstance(s,str) else s
_TRIP_RE=re.compile(r'^(- )?(.+?): (pass att|completions|pass yds|pass TDs|INTs|rush att|rush yds|receptions|rec yds|rush\+rec yds|team points|team FGs|team sacks|team total yards) floor (\d+) / prediction (\d+) / ceiling (\d+)$')
_SING={'receptions':'reception','team sacks':'team sack','team FGs':'team FG','pass TDs':'pass TD','INTs':'INT'}
def floor_form(s):
    """strip the tag; 'Name: cat floor F / prediction P / ceiling C' -> 'Name F cat' (the graded floor-form line, same singular rule as thresholds.py)"""
    s=strip_flag(s);m=_TRIP_RE.match(s) if isinstance(s,str) else None
    if not m: return s
    f=int(m.group(4));cat=m.group(3)
    return f"{m.group(1) or ''}{m.group(2)} {f} {_SING.get(cat,cat) if f==1 else cat}"
RULE=os.environ.get('GRADE_RULE',DEFAULT_RULE)
MT_MODE=os.environ.get('GRADE_MT','direction')   # 'direction' or 'tol7'
MT_TOL=7
PICK_CATS={'winner','anytime TD','HT/FT leader','both teams score','both score every quarter','overtime','def/ST TD',
           'first TD team','first TD scorer','most rushing yds','most receiving yds'}
MT_CATS={'margin','total'}
DROPPED_CATS={'longest completion','longest rush','longest reception','fantasy points'}
def is_pick(cat): return cat in PICK_CATS or (cat or '').endswith(' leader')
def margin_dir(pred_home_margin,act_home_margin):
    """direction: did the model's favoured team win by at least the projected margin? None if model projects 0."""
    p,a=float(pred_home_margin),float(act_home_margin)
    if p==0: return None
    return int(a>=p) if p>0 else int(a<=p)
def total_dir(pred_total,act_total): return int(float(act_total)>=float(pred_total))
def tol7(pred,act): return int(abs(float(pred)-float(act))<=MT_TOL)
def judge(st,pred,act,rule=None,tol=None):
    """numeric stat line. rule james: act>=pred (margin/total: per MT_MODE, vs model projection). rule tolerance: |pred-act|<=tol[st]."""
    rule=rule or RULE
    if rule=='james':
        if st=='margin': return margin_dir(pred,act) if MT_MODE=='direction' else tol7(pred,act)
        if st=='total': return total_dir(pred,act) if MT_MODE=='direction' else tol7(pred,act)
        return int(act>=pred)
    if tol is None:
        import full_review_w6 as fr; tol=fr.TOL
    return int(abs(pred-act)<=tol[st])
def regrade(rows,rule=None,include_dropped=False):
    """add r['hit_rule'] to scored review rows (full_review_w6 / final_review_w6 row dicts); margin/total rows also get
    r['hit_dir'] and r['hit_tol7']. Blanks / dnp / unscored -> None. margin rows carry pred/act home-signed."""
    rule=rule or RULE
    for r in rows:
        r['hit_rule']=None;r['hit_dir']=None;r['hit_tol7']=None
        if r.get('kind')!='pub' or r.get('hit') is None: continue
        c=r['cat']
        if c in DROPPED_CATS and not include_dropped: continue
        if rule!='james' or is_pick(c): r['hit_rule']=r['hit'];continue
        if r.get('pred') in (None,'') or r.get('act') in (None,''): continue
        if c in MT_CATS:
            r['hit_dir']=margin_dir(r['pred'],r['act']) if c=='margin' else total_dir(r['pred'],r['act'])
            r['hit_tol7']=tol7(r['pred'],r['act'])
            r['hit_rule']=r['hit_dir'] if MT_MODE=='direction' else r['hit_tol7'];continue
        r['hit_rule']=int(float(r['act'])>=float(r['pred']))
    return rows
