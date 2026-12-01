"""Same-personnel head-to-head: weight prior meetings higher when QB, coach, and OL match.

Pre-kickoff only (gkey strictly earlier). Small samples shrink toward 0 with k=4, same
as the unweighted R21 h2h. Inputs are columns already in the pipeline: games.csv
starting QB ids and coach names, plus snap-count top-5 OL overlap (or a precomputed
ol_key). No betting/line/Kalshi data. No look-ahead.
"""
from __future__ import annotations

from collections import defaultdict



def ol_set_for_event(ol_sets, team, gkey):
    """OL identities for a completed historical H2H event: this game's snaps if present."""
    key = (team, int(gkey))
    if key in ol_sets:
        return frozenset(ol_sets[key])
    prev = [kk for (tt, kk) in ol_sets if tt == team and int(kk) < int(gkey)]
    return frozenset(ol_sets[(team, max(prev))]) if prev else frozenset()


def ol_set_for_query(ol_sets, team, gkey, depth_set=None):
    """Pre-kickoff OL for a query row.

    Always uses a pre-kickoff depth-chart set when provided, otherwise the most recent
    *previous* game (gkey < query_gkey). Never this game's own snaps, even if present
    in `ol_sets` (those are post-kickoff).
    """
    if depth_set:
        return frozenset(depth_set)
    prev = [kk for (tt, kk) in ol_sets if tt == team and int(kk) < int(gkey)]
    return frozenset(ol_sets[(team, max(prev))]) if prev else frozenset()


def ol_overlap(a, b):
    """Share of identities in common out of 5. None if either set is empty."""
    sa, sb = set(a or []), set(b or [])
    if not sa or not sb:
        return None
    return len(sa & sb) / 5.0


def meeting_weight(same_qb, same_coach, ol_share, ol_threshold=0.8):
    """Base 1, plus 1 for each matching personnel piece (QB, coach, OL overlap >= 4/5)."""
    w = 1.0
    if same_qb:
        w += 1.0
    if same_coach:
        w += 1.0
    if ol_share is not None and ol_share >= ol_threshold:
        w += 1.0
    return w


def h2h_weighted(events, queries, k=4.0, ol_threshold=0.8):
    """Walk-forward weighted H2H residual for each query row.

    events: iterable of dicts with keys gsis, opp, gkey, r (residual), and optionally
            qb_id, coach, ol_key (hashable set/frozenset/tuple of starter ids).
    queries: iterable of dicts with gsis, opp, gkey, and the same optional keys
             describing *this* game's pre-kickoff personnel.
    Returns a list of floats (same order as queries). Missing history -> 0.0.
    """
    evs = sorted(events, key=lambda e: (e["gsis"], e["opp"], e["gkey"]))
    buckets = defaultdict(list)
    for e in evs:
        buckets[(str(e["gsis"]), str(e["opp"]))].append(e)
    out = []
    for q in queries:
        key = (str(q["gsis"]), str(q["opp"]))
        num = den = 0.0
        q_ol = set(q["ol_key"]) if q.get("ol_key") is not None else None
        for e in buckets.get(key, []):
            if int(e["gkey"]) >= int(q["gkey"]):
                break
            same_qb = bool(q.get("qb_id") and e.get("qb_id") and str(q["qb_id"]) == str(e["qb_id"]))
            same_coach = bool(q.get("coach") and e.get("coach") and str(q["coach"]) == str(e["coach"]))
            ol_share = ol_overlap(q_ol, e.get("ol_key")) if q_ol is not None else None
            w = meeting_weight(same_qb, same_coach, ol_share, ol_threshold=ol_threshold)
            num += w * float(e["r"])
            den += w
        out.append(num / (den + k) if den else 0.0)
    return out
