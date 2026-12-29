"""Playoff stakes per team per week (v1.0, Dec 28 2026, Claude).

James, Dec 28 2026: "If a team has already clinched a spot they are less likely to play starters ... Wild card teams are
hungry and need to win while teams who are out of playoff runs will also likely slip some or they may try new players".

Football data only: the nflverse schedule with final scores (games.csv). No prices, no lines.

For each team entering week W (games of weeks < W counted), the rest of the regular season is simulated N times with
every remaining game a coin flip, and the 7 seeds per conference are drawn with the NFL's first tiebreakers, simplified:
division winner by win %, then head-to-head win % among the tied teams, then division win %, then conference win %, then
a coin; wild cards by win %, then head-to-head (only when every tied team played each other), then conference win %, then
a coin. Coin-flip games explore every path, so a team at 100% has clinched and a team at 0% is out, apart from rare
paths the simplified tiebreakers miss. Labels:
  locked     in the playoffs in every path and the same seed in 99%+ of paths (nothing left to play for)
  clinched   in the playoffs in every path, seed still moving
  must_win   alive, and winning this week moves its playoff chance 30+ points (p_if_win - p_if_lose >= 0.30)
  alive      anything else still alive
  out        in the playoffs in under 1% of paths (eliminated, or alive only on a handful of exact results)
Each record also has p_playoff, p_if_win, p_if_lose, leverage, p_seed1 and the most likely seed.

CLI: python football/playoff_stakes.py --games games.csv --season 2026 --week 17 [--sims 4000] [--out stakes.json]
"""
import argparse, collections, csv, json, random, sys

VERSION = "1.0"

DIVISIONS = {
    "AFC East": ("BUF", "MIA", "NE", "NYJ"), "AFC North": ("BAL", "CIN", "CLE", "PIT"),
    "AFC South": ("HOU", "IND", "JAX", "TEN"), "AFC West": ("DEN", "KC", "LAC", "LV"),
    "NFC East": ("DAL", "NYG", "PHI", "WAS"), "NFC North": ("CHI", "DET", "GB", "MIN"),
    "NFC South": ("ATL", "CAR", "NO", "TB"), "NFC West": ("ARI", "LA", "SEA", "SF"),
}
DIV = {t: d for d, ts in DIVISIONS.items() for t in ts}
CONF = {t: d.split()[0] for t, d in DIV.items()}
ALIAS = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA", "WSH": "WAS", "JAC": "JAX"}
LEVERAGE_MUST_WIN = 0.30
LOCK_SEED_SHARE = 0.99
OUT_BELOW = 0.01


def team(t):
    return ALIAS.get(t, t)


def load_games(path, season):
    """Regular-season games of one season: [(week, away, home, away_score or None, home_score or None)]."""
    out = []
    for r in csv.DictReader(open(path)):
        if r.get("season") != str(season) or r.get("game_type") != "REG":
            continue
        a, h = r.get("away_score"), r.get("home_score")
        out.append((int(r["week"]), team(r["away_team"]), team(r["home_team"]),
                    float(a) if a not in (None, "", "NA") else None, float(h) if h not in (None, "", "NA") else None))
    return out


def _pct(w, g):
    return w / g if g else 0.0


class _Rec:
    __slots__ = ("w", "g", "dw", "dg", "cw", "cg", "h2h")

    def __init__(self):
        self.w = self.g = self.dw = self.dg = self.cw = self.cg = 0.0
        self.h2h = collections.defaultdict(lambda: [0.0, 0.0])


def _add(recs, a, h, aw):
    """aw = away team's result: 1 win, 0 loss, 0.5 tie."""
    for t, o, r in ((a, h, aw), (h, a, 1 - aw)):
        x = recs[t]; x.w += r; x.g += 1
        if DIV[t] == DIV[o]:
            x.dw += r; x.dg += 1
        if CONF[t] == CONF[o]:
            x.cw += r; x.cg += 1
        hh = x.h2h[o]; hh[0] += r; hh[1] += 1


def _h2h_pct(recs, t, group):
    w = g = 0.0
    for o in group:
        if o != t:
            hh = recs[t].h2h.get(o)
            if hh:
                w += hh[0]; g += hh[1]
    return _pct(w, g), g


def _rank_division(recs, teams, rnd):
    best = max(_pct(recs[t].w, recs[t].g) for t in teams)
    tied = [t for t in teams if abs(_pct(recs[t].w, recs[t].g) - best) < 1e-9]
    if len(tied) == 1:
        return tied[0]
    return max(tied, key=lambda t: (_h2h_pct(recs, t, tied)[0], _pct(recs[t].dw, recs[t].dg), _pct(recs[t].cw, recs[t].cg), rnd.random()))


def _order(recs, teams, rnd, h2h=True):
    """Teams best first by win %, then (when every tied team played each other) head-to-head, conference %, coin."""
    groups = collections.defaultdict(list)
    for t in teams:
        groups[round(_pct(recs[t].w, recs[t].g), 9)].append(t)
    out = []
    for p in sorted(groups, reverse=True):
        g = groups[p]
        if len(g) > 1:
            sweep = h2h and all(o in recs[t].h2h for t in g for o in g if o != t)
            g = sorted(g, key=lambda t: ((_h2h_pct(recs, t, g)[0] if sweep else 0.0), _pct(recs[t].cw, recs[t].cg), rnd.random()), reverse=True)
        out.extend(g)
    return out


def seeds(recs, rnd):
    """{team: seed 1-7} for one finished season."""
    out = {}
    for conf in ("AFC", "NFC"):
        winners = [_rank_division(recs, ts, rnd) for d, ts in DIVISIONS.items() if d.startswith(conf)]
        for i, t in enumerate(_order(recs, winners, rnd)):
            out[t] = i + 1
        rest = [t for t in DIV if CONF[t] == conf and t not in winners]
        for i, t in enumerate(_order(recs, rest, rnd)[:3]):
            out[t] = 5 + i
    return out


def stakes(games, week, sims=4000, seed=17):
    """{team: record} entering `week` (games of earlier weeks with scores are final; this week's, later weeks' and any
    earlier game not played yet are simulated). A season with no games left returns {}."""
    base = collections.defaultdict(_Rec)
    for t in DIV:
        base[t]
    rem = []
    last_scored = max((w for w, a, h, sa, sh in games if sa is not None and sh is not None), default=0)
    for w, a, h, sa, sh in games:
        scored = sa is not None and sh is not None
        if w < week and scored:
            _add(base, a, h, 1.0 if sa > sh else 0.0 if sa < sh else 0.5)
        elif w >= week or w >= last_scored:   # this week on, plus an earlier game not played yet (a cancelled game
            rem.append((w, a, h))             # from a week the season has moved past is left out, e.g. 2022 BUF-CIN)
    if not rem:
        return {}
    this = {}
    for w, a, h in rem:
        if w == week:
            this[a] = this[h] = (a, h)
    rnd = random.Random(seed)
    made = collections.Counter(); seedc = collections.defaultdict(collections.Counter)
    cond = collections.defaultdict(lambda: [0, 0, 0, 0])   # made|won, n won, made|lost, n lost
    for _ in range(sims):
        recs = collections.defaultdict(_Rec)
        for t, x in base.items():
            y = recs[t]; y.w, y.g, y.dw, y.dg, y.cw, y.cg = x.w, x.g, x.dw, x.dg, x.cw, x.cg
            for o, v in x.h2h.items():
                y.h2h[o] = list(v)
        res = {}
        for w, a, h in rem:
            aw = 1.0 if rnd.random() < 0.5 else 0.0
            _add(recs, a, h, aw)
            if w == week:
                res[a] = aw; res[h] = 1 - aw
        sd = seeds(recs, rnd)
        for t in DIV:
            s = sd.get(t)
            if s:
                made[t] += 1
            seedc[t][s or 0] += 1
            if t in res:
                c = cond[t]
                if res[t] == 1.0:
                    c[0] += bool(s); c[1] += 1
                else:
                    c[2] += bool(s); c[3] += 1
    out = {}
    for t in sorted(DIV):
        p = made[t] / sims
        c = cond.get(t)
        pw = c[0] / c[1] if c and c[1] else p
        pl = c[2] / c[3] if c and c[3] else p
        lev = pw - pl
        top_seed, top_n = max(((s, n) for s, n in seedc[t].items() if s), key=lambda x: x[1], default=(None, 0))
        if p >= 1.0:
            status = "locked" if top_n / sims >= LOCK_SEED_SHARE else "clinched"
        elif p < OUT_BELOW:
            status = "out"
        elif lev >= LEVERAGE_MUST_WIN:
            status = "must_win"
        else:
            status = "alive"
        out[t] = {"status": status, "p_playoff": round(p, 4), "p_if_win": round(pw, 4), "p_if_lose": round(pl, 4),
                  "leverage": round(lev, 4), "p_seed1": round(seedc[t][1] / sims, 4), "likely_seed": top_seed,
                  "record": _wl(base, t),
                  "opponent": (lambda g: (g[1] if g[0] == t else g[0]) if g else None)(this.get(t)), "games_left": sum(1 for w, a, h in rem if t in (a, h))}
    return out


def _wl(recs, t):
    """W-L(-T) from the finished games: a tie adds 0.5 to w, so the half tells how many ties (0 or 1 in practice)."""
    x = recs[t]
    tie = int(round((x.w % 1) * 2))
    w = int(x.w - tie * 0.5)
    return f"{w}-{int(x.g - w - tie)}" + (f"-{tie}" if tie else "")


def load_games_db(con, season):
    """Same rows as load_games() from the football.duckdb games table (nflverse schedules, betting columns dropped)."""
    out = []
    for w, a, h, sa, sh in con.execute("""select week, away_team, home_team, away_score, home_score from games
                                           where season = ? and game_type = 'REG'""", [season]).fetchall():
        out.append((int(w), team(a), team(h), None if sa is None else float(sa), None if sh is None else float(sh)))
    return out


KEEP = ("status", "p_playoff", "leverage", "p_seed1", "likely_seed", "record")


def attach_to_games(games, season_games, week, sims=4000):
    """Slate export: g["stakes"] = {"week": week, AWAY: {...}, HOME: {...}} on every game. Returns how many games got it."""
    st = stakes(season_games, week, sims=sims, seed=1000 + week)
    n = 0
    for g in games:
        a, h = team(g.get("away") or ""), team(g.get("home") or "")
        if a in st and h in st:
            g["stakes"] = {"week": week, g["away"]: {k: st[a][k] for k in KEEP}, g["home"]: {k: st[h][k] for k in KEEP}}
            n += 1
    return n


def season_table(games, weeks, sims=4000):
    """{week: stakes(...)} for the given weeks."""
    return {w: stakes(games, w, sims=sims, seed=1000 + w) for w in weeks}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", required=True, help="nflverse schedules games.csv")
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--week", type=int, required=True)
    ap.add_argument("--sims", type=int, default=4000)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    st = stakes(load_games(a.games, a.season), a.week, sims=a.sims)
    doc = {"version": VERSION, "season": a.season, "week": a.week, "sims": a.sims, "teams": st}
    s = json.dumps(doc, indent=1)
    if a.out:
        open(a.out, "w").write(s)
    print(s if not a.out else f"PLAYOFF STAKES v{VERSION}: {a.season} week {a.week}: " +
          ", ".join(f"{k} {v}" for k, v in sorted(collections.Counter(r['status'] for r in st.values()).items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
