"""Plain-football wording for the Football IQ "Why these numbers" write-ups (James, Dec 4 2026).

WORDING AND PRESENTATION ONLY. Nothing here changes a projection, a floor, a ceiling or any model rule: every function
takes numbers that the model already produced and says them in football English. No LLM, no I/O, no betting data.

The old engineering write-up (rule codes, variable names, fitted weights, source notes) is still produced by
explain.render_game_tech() / explain.render_player_tech() and is shown only behind a collapsed "Technical details"
control on the dashboard. Everything this module returns is user-facing, so it must never contain a rule code
(4.2, F14.64, R21 ...), a variable name (opp_pass, ftn_box ...), a raw dict, or a data-source engineering note.
find_leaks() is the guard the tests use.
"""
from __future__ import annotations

import re

# ---------------------------------------------------------------------------------------------------------------- teams
TEAMS = {
    "ARI": ("Arizona Cardinals", "Arizona"), "ATL": ("Atlanta Falcons", "Atlanta"), "BAL": ("Baltimore Ravens", "Baltimore"),
    "BUF": ("Buffalo Bills", "Buffalo"), "CAR": ("Carolina Panthers", "Carolina"), "CHI": ("Chicago Bears", "Chicago"),
    "CIN": ("Cincinnati Bengals", "Cincinnati"), "CLE": ("Cleveland Browns", "Cleveland"), "DAL": ("Dallas Cowboys", "Dallas"),
    "DEN": ("Denver Broncos", "Denver"), "DET": ("Detroit Lions", "Detroit"), "GB": ("Green Bay Packers", "Green Bay"),
    "HOU": ("Houston Texans", "Houston"), "IND": ("Indianapolis Colts", "Indianapolis"), "JAX": ("Jacksonville Jaguars", "Jacksonville"),
    "KC": ("Kansas City Chiefs", "Kansas City"), "LV": ("Las Vegas Raiders", "Las Vegas"), "LAC": ("Los Angeles Chargers", "the Chargers"),
    "LAR": ("Los Angeles Rams", "the Rams"), "LA": ("Los Angeles Rams", "the Rams"), "MIA": ("Miami Dolphins", "Miami"),
    "MIN": ("Minnesota Vikings", "Minnesota"), "NE": ("New England Patriots", "New England"), "NO": ("New Orleans Saints", "New Orleans"),
    "NYG": ("New York Giants", "the Giants"), "NYJ": ("New York Jets", "the Jets"), "PHI": ("Philadelphia Eagles", "Philadelphia"),
    "PIT": ("Pittsburgh Steelers", "Pittsburgh"), "SF": ("San Francisco 49ers", "San Francisco"), "SEA": ("Seattle Seahawks", "Seattle"),
    "TB": ("Tampa Bay Buccaneers", "Tampa Bay"), "TEN": ("Tennessee Titans", "Tennessee"), "WAS": ("Washington Commanders", "Washington"),
}


def team_full(t):
    return TEAMS.get(t, (t, t))[0] if t else "the team"


def team_short(t):
    return TEAMS.get(t, (t, t))[1] if t else "the team"


def team_poss(t):
    s = team_short(t)
    return s + ("'" if (s.endswith("s") and s.startswith("the ")) else "'s")


def cap1(s):
    return s[:1].upper() + s[1:] if s else s


# ---------------------------------------------------------------------------------------------------------------- stats
NOUN = {
    "pass att": "pass attempts", "completions": "completions", "pass yds": "passing yards", "pass TD": "passing touchdowns",
    "INT": "interceptions", "rush att": "carries", "rush yds": "rushing yards", "receptions": "catches", "rec yds": "receiving yards",
    "rush+rec yds": "rushing plus receiving yards", "team points": "points", "team total yards": "total yards", "team sacks": "sacks",
}
UNIT = {   # short unit used after a signed change, e.g. "-16.6 yards"
    "pass att": "attempts", "completions": "completions", "pass yds": "yards", "pass TD": "TDs", "INT": "INTs", "rush att": "carries",
    "rush yds": "yards", "receptions": "catches", "rec yds": "yards", "rush+rec yds": "yards", "team points": "points",
    "team total yards": "yards", "team sacks": "sacks",
}
COUNT_STATS = {"pass att", "completions", "pass TD", "INT", "rush att", "receptions", "team sacks"}


def _n(v, stat=None, dec=None):
    if v is None:
        return "n/a"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if dec is not None:
        return f"{f:.{dec}f}"
    return str(int(round(f))) if (f.is_integer() or stat in ("pass yds", "rush yds", "rec yds", "rush+rec yds", "team total yards")) else f"{f:.1f}"


def signed(v, dec=1):
    f = float(v)
    s = f"{abs(f):.{dec}f}"
    return ("+" if f >= 0 else "-") + s


def pct_change(x):
    """x is a multiplier (0.9 -> '-10%')."""
    p = (float(x) - 1.0) * 100
    return f"{'+' if p >= 0 else '-'}{abs(p):.0f}%"


# ---------------------------------------------------------------------------------------------------------------- weather
_PRECIP_WORDS = ("thunderstorm", "snow", "sleet", "freezing rain", "rain", "showers", "drizzle", "flurries")


def _pulled_label(s):
    m = re.search(r"([A-Z][a-z]{2}) 0?(\d{1,2}) (\d{1,2}):(\d{2}) ET", s or "")
    if not m:
        return None
    h = int(m.group(3))
    ap = "AM" if h < 12 else "PM"
    return f"{m.group(1)} {int(m.group(2))}, {(h % 12) or 12}:{m.group(4)} {ap} ET"


def parse_weather(raw, kickoff=""):
    """Structured weather facts from the model's raw one-line forecast. Never returns the raw text."""
    raw = str(raw or "")
    w = {"found": False, "indoors": False, "fired": False}
    ko = str(kickoff or "").lower()
    if (re.search(r"\bdome\b|indoors|closed roof|roof closed", ko) or re.search(r"^(dome|closed)", raw.strip().lower())
            or re.search(r"\bindoors?\b", raw.lower())):
        w["indoors"] = True
    if "NOT FOUND" in raw or "not pulled" in raw.lower():
        em = re.search(r"'temperature':\s*(\d+).*?'gust':\s*(\d+).*?'precipitation':\s*(\d+)", raw)
        if em:
            w.update(espn_temp=int(em.group(1)), espn_gust=int(em.group(2)), espn_pop=int(em.group(3)))
        return w
    m = re.search(r"@kickoff local [\dT:\-]+: (-?\d+)F, wind (\d+) mph\s*([A-Z]{0,3}), PoP (\d+)(?:-(\d+))?%, ([^;]+)", raw)
    if m:
        w.update(found=True, temp=int(m.group(1)), wind=int(m.group(2)), wind_dir=m.group(3) or "",
                 pop_lo=int(m.group(4)), pop_hi=int(m.group(5) or m.group(4)), desc=m.group(6).strip())
    gk = re.search(r"'gust_kick_window':\s*(\d+)", raw)
    sm = re.search(r"'sustained_max':\s*(\d+)", raw)
    if gk:
        w["gust"] = int(gk.group(1))
    if sm:
        w["wind"] = max(w.get("wind", 0), int(sm.group(1)))
    em = re.search(r"ESPN/AccuWeather:\s*(\d+|NA)F,\s*gust\s*(\d+|NA)\s*mph,\s*precip\s*(\d+|NA)%", raw)
    if em:
        if em.group(2) != "NA":
            w["espn_gust"] = int(em.group(2))
        if em.group(3) != "NA":
            w["espn_pop"] = int(em.group(3))
        if em.group(1) != "NA":
            w["espn_temp"] = int(em.group(1))
    pm = re.search(r"pulled ([A-Z][a-z]{2} \d{1,2} \d{1,2}:\d{2} ET)", raw)
    if pm:
        w["pulled"] = _pulled_label(pm.group(1))
    w["fired"] = "WEATHER FLAG" in raw
    if not w["found"] and ("espn_temp" in w or "espn_pop" in w):
        w["found"] = True
        w["temp"] = w.get("espn_temp")
    return w


def _wind_phrase(mph, gust=None):
    top = max(mph or 0, gust or 0)
    if top >= 25:
        return "very windy"
    if (mph or 0) >= 15:
        return "windy"
    if top >= 15:
        return "a light wind with a few gusts"
    if (mph or 0) >= 8:
        return "a steady breeze"
    return "light wind"


def _precip_phrase(w):
    pops = [p for p in (w.get("pop_lo"), w.get("pop_hi"), w.get("espn_pop")) if p is not None]
    if not pops:
        return None
    lo, hi = min(pops), max(pops)
    d = (w.get("desc") or "").lower()
    kind = next((k for k in _PRECIP_WORDS if k in d), None)
    if kind in ("showers", "drizzle"):
        kind = "rain"
    inten = "heavy " if "heavy" in d else ("light " if "light" in d else "")
    if hi <= 5:
        return "almost no chance of precipitation"
    rng = f"{lo}%" if lo == hi else f"{lo}-{hi}%"
    return f"{rng} chance of {inten}{kind or 'precipitation'}"


def weather_sentence(w, fired_note=None):
    """One plain line: conditions plus what it does to the numbers."""
    if w.get("indoors"):
        return "Played indoors, so weather does not matter."
    if not w.get("found"):
        return "No usable game-time forecast was available, so we made no weather adjustment."
    bits = []
    if w.get("temp") is not None:
        bits.append(f"{w['temp']}°F")
    wind = w.get("wind")
    if wind is not None:
        bits.append(_wind_phrase(wind, max(w.get("gust") or 0, w.get("espn_gust") or 0) or None))
    pp = _precip_phrase(w)
    if pp:
        bits.append(pp)
    base = ", ".join(bits) if bits else "Forecast checked"
    if w.get("fired"):
        return f"{base}. That is rough enough that we trimmed passing numbers and each team's score a little."
    return f"{base}. Not bad enough to change our numbers."


def weather_small_print(w):
    if not w.get("found") or w.get("indoors"):
        return None
    src = "weather.gov" if w.get("pop_lo") is not None else "ESPN"
    return f"Forecast from {src}" + (" and ESPN" if w.get("pop_lo") is not None and w.get("espn_pop") is not None else "") + \
           (f", pulled {w['pulled']}." if w.get("pulled") else ".")


# ---------------------------------------------------------------------------------------------------------------- team adjustments
def _travel_phrase(raw):
    parts = []
    s = str(raw)
    if "CIRCADIAN" in s:
        parts.append("a long trip west for a late kickoff, so body clocks are near midnight in the second half")
    if "West Coast team at 1 PM ET" in s:
        parts.append("a West Coast team playing a 1 PM ET kickoff")
    if "East Coast team at late West Coast" in s:
        parts.append("an East Coast team at a late West Coast kickoff")
    m = re.search(r"(\d) time zones on short week", s)
    if m:
        parts.append(f"{m.group(1)} time zones of travel on a short week")
    if "third straight road game" in s:
        parts.append("a third straight road game")
    return "; ".join(parts) or "a tough travel spot"


def plain_team_adjustment(raw, delta, team, opp, qbs=None):
    """(sentence, kind) for one team-points adjustment. kind: 'main' or 'minor'. The sentence never includes the number."""
    qbs = qbs or {}
    r = str(raw)
    me, them = team_short(team), team_short(opp)
    if "QB form" in r:
        qb = qbs.get(team)
        who = qb or f"{me}'s quarterback"
        if delta is not None and delta < 0:
            return f"{who} has cooled off: his last two games are below his season average", "main"
        return f"{who}'s last two games have been better than his season average", "main"
    if "TO diff" in r:
        if delta is not None and delta < 0:
            return (f"{cap1(me)} has been giving the ball away more than it takes it; we count only half of that, "
                    "because turnover luck tends to even out"), "main"
        return (f"{cap1(me)} has been winning the turnover battle; we count only half of that, "
                "because turnover luck tends to even out"), "main"
    m = re.search(r"rest diff (\d+)-(\d+) days", r)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if a > b:
            return f"{cap1(me)} has {a - b} extra days of rest ({a} days since the last game vs {b} for {them})", "main"
        if a < b:
            return f"{cap1(me)} has {b - a} fewer days of rest ({a} days since the last game vs {b} for {them})", "main"
        return "Both teams have the same rest", "main"
    m = re.search(r"short-field edge ([\d.]+) yds", r)
    if m:
        return (f"{cap1(me)} tends to start drives about {float(m.group(1)):.0f} yards closer to the end zone "
                f"than {them} does (better field position)"), "main"
    if "home field" in r:
        if "division game" in r:
            return f"Home-field edge for {me}, trimmed a little because division rivals know each other well", "main"
        return f"Home-field edge for {me}", "main"
    if "Elo total blend" in r:
        return "Small blend with our long-run team ratings", "minor"
    if "travel flags" in r:
        return f"Travel: {me} is dealing with {_travel_phrase(r)}", "main"
    if "8.1 wind" in r:
        return "Strong wind in the forecast, so scoring is trimmed for both teams", "main"
    if "IQ fade" in r and "opponent" in r:
        return f"{cap1(them)}'s offense is showing warning signs (injuries, line trouble or a slumping QB), which helps {me}", "main"
    if "IQ fade" in r:
        return f"{cap1(me)}'s offense is showing warning signs (injuries, line trouble or a slumping QB), so we shave their scoring", "main"
    if "favors offense" in r:
        return f"The warning signs point toward {me}'s offense having a good day", "main"
    if "official inactives" in r:
        who = r.split(":", 1)[1].strip() if ":" in r else ""
        return f"Official inactive list: {who}" if who and not re.search(r"[\d_{}\[\]]", who) else "Official inactive list changes the lineup", "main"
    if "backup" in r or "QB-specific" in r:
        qb = qbs.get(team) or f"{me}'s quarterback"
        return f"{qb} is a backup or newer starter, so we use his own results instead of the team's", "main"
    return "Other game-specific factor", "minor"


def _qb_for(team, published_rows):
    """Starting QB name = the player with the most projected pass attempts for the team in this game's published lines."""
    best = None
    for p in published_rows or []:
        if p.get("team") == team and p.get("stat") == "pass att":
            if best is None or (p.get("prediction") or 0) > (best.get("prediction") or 0):
                best = p
    return (best or {}).get("player") or None


# ---------------------------------------------------------------------------------------------------------------- "how it should play out"
def play_out_sentence(rec):
    """Short verdict + the top reasons, from numbers already in the record."""
    away, home = rec.get("away"), rec.get("home")
    if rec.get("margin") is None or not rec.get("fav"):
        return None
    fav = rec["fav"]
    dog = home if fav == away else away
    m = float(rec["margin"])
    me, them = team_short(fav), team_short(dog)
    if m < 1.5:
        head = f"This looks like a toss-up. {cap1(me)} has only a thin edge."
    elif m < 4:
        head = f"{cap1(me)} has a small edge."
    elif m < 8:
        head = f"{cap1(me)} should be the better team here."
    else:
        head = f"{cap1(me)} should control this one."
    ts = rec.get("team_scores") or {}
    cands = []
    if fav in ts and dog in ts:
        gap = ts[fav]["ppd"] - ts[dog]["ppd"]
        if gap >= 0.15:
            cands.append((gap * ts[fav]["drives"], "their offense scores more per drive"))
        elif gap <= -0.15:
            cands.append((abs(gap) * ts[fav]["drives"] * 0.5, "their offense scores less per drive, but the rest of the picture favors them"))
    qbs = rec.get("qbs") or {}
    for adj_ in rec.get("adjustments") or []:
        nm = str(adj_.get("metric", ""))
        d = adj_.get("delta")
        if d is None:
            continue
        side = nm.split(":", 1)[0]
        if side not in (fav, dog):
            continue
        mine = side == fav
        if "QB form" in nm and abs(d) >= 0.5:
            if mine and d > 0:
                cands.append((abs(d), f"{qbs.get(fav) or 'their QB'} has been playing better lately"))
            elif (not mine) and d < 0:
                cands.append((abs(d), f"{team_poss(dog)} QB has cooled off"))
        elif "rest diff" in nm and abs(d) >= 0.5:
            if (mine and d > 0) or ((not mine) and d < 0):
                cands.append((abs(d), "they have more rest" if mine else f"{them} is on shorter rest"))
        elif "short-field" in nm and mine and d > 0:
            cands.append((abs(d), "they win the field-position battle"))
        elif "home field" in nm and mine and d > 0:
            cands.append((abs(d) * 0.8, "they have home field"))
    cands.sort(key=lambda x: -x[0])
    reasons = []
    for _, text in cands:
        if text not in reasons:
            reasons.append(text)
        if len(reasons) == 2:
            break
    tail = ""
    if reasons:
        tail = " " + cap1(reasons[0]) + (f", and {reasons[1]}" if len(reasons) > 1 else "") + "."
    tot = rec.get("total")
    pace = ""
    if tot is not None:
        pace = " We expect a high-scoring game." if tot >= 49 else (" We expect a low-scoring game." if tot <= 40 else "")
    return head + tail + pace


_CONF = {"high": "We are confident in this read.", "medium": "Medium confidence in this read.", "med": "Medium confidence in this read.",
         "low": "Low confidence: this could go either way."}


def confidence_sentence(conf):
    return _CONF.get(str(conf or "").lower(), None)


# ---------------------------------------------------------------------------------------------------------------- factor (metric) vocabulary
T_MATCH = "Matchup: how the opposing defense plays"
T_LINE = "Offensive line and pass rush"
T_QB = "Quarterback and passing game"
T_COACH = "Coaching and play-calling"
T_TEMPO = "Pace and game flow"
T_REF = "Referee crew"
T_SPOT = "Situational spots and history"
T_WX = "Weather and stadium"
T_ROLE = "Scoring chances and player roles"
T_ST = "Special teams"
T_CTX = "Context only (never moves a number)"
THEME_ORDER = [T_MATCH, T_LINE, T_QB, T_COACH, T_TEMPO, T_REF, T_SPOT, T_WX, T_ROLE, T_ST, T_CTX]

# id -> (theme, name, what it measures, why a control-only factor is not counted twice)
FACTORS = {
    "opp_defense": (T_MATCH, "{Opp} pass and run defense", "how tough that defense has been against the pass and the run over its last 10 games, compared with the league", None),
    "opp_points_allowed": (T_MATCH, "Points allowed by {opp}", "how many points that defense has been giving up", None),
    "unit_matchup": (T_MATCH, "Offense vs. defense efficiency", "how many points per play this offense adds against this defense (EPA)", "Already built into the team-points projection."),
    "explosive": (T_MATCH, "Big-play matchup", "how often each side creates or gives up long gains", "Already built into the team-points projection."),
    "rush_epa_39": (T_MATCH, "Rushing matchup", "how well this team runs the ball against how much that defense lets runners gain", None),
    "blitz_38": (T_MATCH, "Blitz rate", "how often that defense sends extra pass rushers", None),
    "sdv_defense_situational": (T_MATCH, "Disruption, base front and third-down / red-zone defense", "how often that defense wrecks plays, what base front it uses, and how it defends third downs and the red zone", None),
    "depth_chart_ol_out": (T_LINE, "Offensive linemen who are out", "whether any starting offensive linemen are missing from the depth chart", "Already counted by our injury and inactive-list adjustments."),
    "line_health": (T_LINE, "Pass protection", "how many hits and sacks the offensive line has been allowing", "Already counted in our pass-rush check."),
    "ol_continuity": (T_LINE, "Offensive line continuity", "whether the same five linemen have been starting together", None),
    "espn_trench_win_rates": (T_LINE, "Line-of-scrimmage win rates", "how often each side's blockers and pass rushers win their matchups (ESPN team numbers)", None),
    "ngs_pressure_coverage": (T_QB, "QB pressure, coverage and decision speed", "how fast the QB gets rid of the ball, how aggressive and accurate he is, and how much pressure and coverage he sees", None),
    "qb_chemistry": (T_QB, "QB and receiver chemistry", "how long the QB and his receivers have played together", None),
    "ftn_charting": (T_QB, "Play-action, RPOs, screens and risky throws", "how often a team uses play-action, run-pass options and screens, and how often its QB makes throws charters call interception-worthy", None),
    "ngs_rush_rec": (T_ROLE, "Player tracking (rushing and receiving)", "how much more than expected a runner gains and how much separation a receiver gets, from tracking chips", None),
    "play_caller_tenure": (T_COACH, "Play-caller and coordinator experience", "how long the offensive play-caller and the opposing defensive coordinator have been in their jobs", None),
    "personnel": (T_COACH, "Personnel groupings", "how many receivers, tight ends and backs each side puts on the field", None),
    "participation_priors": (T_COACH, "Formation and coverage tendencies", "how often a team uses certain formations, and how often the opposing defense plays man, zone or deep-safety coverage", None),
    "proe": (T_TEMPO, "Pass-happy or run-heavy", "how much more (or less) a team passes than expected for the situation", "Already built into the pass-attempt projection."),
    "seconds_per_play": (T_TEMPO, "Tempo", "how fast each team snaps the ball", "Already built into the play-count projection."),
    "game_state_split": (T_TEMPO, "Leading vs. trailing roles", "how a player's role changes when his team is ahead or behind", "Already built into the game-flow projection."),
    "referee_crew": (T_REF, "Referee crew", "how many penalties this crew calls and how many plays a game runs under them", None),
    "situational": (T_SPOT, "Letdown, look-ahead, revenge and hot-seat spots", "spots like coming off a blowout win, looking ahead to a rival, facing a team that beat you badly last time, or a coach on the hot seat", None),
    "h2h": (T_SPOT, "Head-to-head history", "how these teams played each other when the same QB, coach and line were involved", None),
    "weather_precip": (T_WX, "Rain or snow", "whether precipitation is in the forecast", "Already counted in the weather check."),
    "career_weather_split": (T_WX, "QB in the wind", "how this QB has played in windy games in his career", "Already counted in the weather check."),
    "stadium_kicker": (T_WX, "Stadium kicking conditions", "how kickers have done in this stadium", None),
    "redzone_share": (T_ROLE, "Red-zone role", "how much of the team's near-the-goal-line work goes to this player", None),
    "st_penalties": (T_ST, "Special-teams penalties", "how many penalty yards a team gives up on kicks and returns", None),
    "sleeper_context": (T_CTX, "Injury details", "injury body part and an outside volume projection, shown with the player but never used in a number", None),
}
FACTOR_SKIP = {"player_bands"}   # the floor/ceiling band, explained in the range paragraph instead


def _fmt_tmpl(s, opp=None):
    """Fill {opp}. With no opponent (game-level lists) say 'the opposing defense'."""
    if opp:
        return s.replace("{Opp}", team_poss(opp)).replace("{opp}", team_short(opp))
    return s.replace("{Opp}", "Opposing").replace("{opp}", "the opposing defense")


def factor_text(mid, opp=None):
    """{theme, name, what, elsewhere} for a factor id, worded for this opponent (or generically when opp is None)."""
    f = FACTORS.get(mid)
    if not f:
        return None
    return dict(theme=f[0], name=cap1(_fmt_tmpl(f[1], opp)), what=_fmt_tmpl(f[2], opp), elsewhere=f[3])


# ---------------------------------------------------------------------------------------------------------------- metric-layer rows
def classify_rows(rows):
    """Split metric_rows() output into movers / quiet / elsewhere / nodata (each a list of row dicts)."""
    movers, quiet, elsewhere, nodata = [], [], [], []
    for m in rows:
        if m["metric_id"] in FACTOR_SKIP:
            continue
        feats = m["features"]
        applied_any = any(f.get("applied") is not False for f in feats)
        zero_in = all(f.get("input") in (None, 0, 0.0) for f in feats)
        zero_w = all(abs(float(f.get("weight") or 0)) < 1e-9 for f in feats)
        m = dict(m)
        m["reduced"] = any(f.get("shrink") is not None and float(f["shrink"]) < 1 for f in feats) and applied_any
        if not applied_any:
            elsewhere.append(m)
        elif zero_in and zero_w and abs(m["delta"]) < 0.05:
            nodata.append(m)
        elif abs(m["delta"]) >= 0.05:
            movers.append(m)
        else:
            quiet.append(m)
    movers.sort(key=lambda r: -abs(r["delta"]))
    return movers, quiet, elsewhere, nodata


def by_theme(items, opp=None):
    """items: [(metric_id, extra)] -> [(theme, [(name, what, extra)])] in THEME_ORDER."""
    d = {}
    for mid, extra in items:
        t = factor_text(mid, opp)
        if t:
            d.setdefault(t["theme"], []).append((t["name"], t["what"], extra))
    return [(th, d[th]) for th in THEME_ORDER if th in d]


# ---------------------------------------------------------------------------------------------------------------- player-line adjustments
def plain_volume_adjustment(a, rec):
    """One plain sentence for a volume-model adjustment record {metric, input, delta, note}. Returns (sentence, delta)."""
    name, inp, d = str(a.get("metric", "")), str(a.get("input") or ""), a.get("delta")
    stat = rec.get("stat")
    team, opp = rec.get("team"), (rec.get("home") if rec.get("team") == rec.get("away") else rec.get("away"))
    me, them = team_short(team), team_short(opp)
    unit = UNIT.get(stat, "")
    s = None
    if name == "game script":
        m = re.search(r"([+-][\d.]+)", inp)
        if m and stat == "pass att":
            s = (f"{cap1(me)} is expected to lead, so they will run more and throw less" if float(m.group(1)) < 0
                 else f"{cap1(me)} is expected to trail, so they will throw more")
        elif "LEAD" in inp:
            s = f"{cap1(me)} is expected to lead, so their runs are a little more productive"
        elif "TRAIL" in inp:
            s = f"{cap1(me)} is expected to trail, so rushing is scaled down a little"
        else:
            s = "Expected game flow (who leads and who trails) nudges the run-pass mix"
    elif name.startswith("trailing-team pass boost"):
        s = "Trailing teams throw more late, so a small boost for the passing game"
    elif "backup or new starter" in name:
        s = "Backup or first-time starter at quarterback, so a slightly lower pass rate"
    elif "opponent pace" in name:
        pm = re.search(r"plays ([+-][\d.]+)", inp)
        pr = re.search(r"pass rate faced ([+-][\d.]+)", inp)
        bits = []
        if pr:
            bits.append(f"teams facing {them} have thrown {'a bit more' if float(pr.group(1)) > 0 else 'a bit less'} than usual")
        if pm:
            v = float(pm.group(1))
            bits.append(f"the game is expected to run about {abs(v):.1f} {'more' if v > 0 else 'fewer'} plays")
        s = "Opponent tendencies: " + " and ".join(bits) if bits else "Opponent tendencies"
    elif name == "8.1 weather":
        s = "Windy or wet weather trims the passing game"
    elif name == "expected sacks and scrambles":
        m = re.search(r"sacks ([\d.]+), scrambles ([\d.]+)", inp)
        s = ("Taking out expected sacks and scrambles, which are dropbacks but not pass attempts"
             + (f" ({m.group(1)} sacks, {m.group(2)} scrambles)" if m else ""))
    elif name.startswith("3.3 pressure or IQ fade"):
        s = "Pass-rush pressure trims his completion rate by 2%"
    elif name.startswith("Football IQ fade (score 2+)"):
        s = "Warning signs on this offense (injuries, line trouble or a slumping QB) trim passing yards by 10%"
    elif name.startswith("Football IQ fade"):
        s = "Warning signs on this offense trim rushing yards by 8% when his team is leading"
    elif name.startswith("8.2 circadian"):
        s = "Late kickoff after a long trip west: efficiency trimmed by 7%"
    elif name.startswith("7.3/7.4 official inactives"):
        m = re.search(r"x([\d.]+)", inp)
        s = "The official inactive list changes the matchup" + (f" ({pct_change(float(m.group(1)))} to efficiency)" if m else "")
    elif name.startswith("3.3 pressure trigger (via"):
        m = re.search(r"-(\d+)%", inp)
        s = "Pass-rush mismatch plus a QB who has slipped: passing yards cut" + (f" by {m.group(1)}%" if m else "")
    elif name.startswith("3.3 pressure trigger"):
        s = "Pass-rush mismatch: his passing yards are pulled halfway toward the low end of his range"
    elif name.startswith("IQ + 3.3 stacked-cut cap"):
        m = re.search(r"-(\d+)%", inp)
        s = "Limit on stacking pressure and warning-sign cuts together" + (f" (no more than {m.group(1)}% total)" if m else "")
    elif name == "injury redistribution":
        m = re.search(r"\+(\d+)", inp)
        s = "A teammate is out, so some of his carries go to the active backs" + (f" (+{m.group(1)} points of carry share)" if m else "")
    elif name == "published-number calibration":
        m = re.search(r"x([\d.]+)", inp)
        if m:
            v = float(m.group(1))
            s = (f"Season calibration: our earlier weeks ran high on this stat, so we scale back {abs(round((v - 1) * 100)):.0f}%"
                 if v < 1 else "Season calibration against earlier weeks")
    elif name.startswith("3.7 check-down"):
        s = ("Under pressure, throws get shorter: backs and tight ends catch more" if "RB/TE" in inp
             else "Under pressure, throws get shorter: outside receivers lose yards (-10%)")
    elif "reconciled to the QB" in name:
        m = re.search(r"x([\d.]+)", inp)
        s = ("Scaled to fit his quarterback's projected total" + (f" ({pct_change(float(m.group(1)))})" if m else ""))
    if s is None:
        s = "Other game-specific adjustment"
    return s, d


def plain_baseline(rec, pred_in=None):
    stat = rec.get("stat")
    b = rec.get("baseline") or {}
    who = rec.get("player") or "he"
    team = rec.get("team")
    if stat == "pass att" and b.get("plays") is not None:
        txt = (f"{team_short(team)} is projected for about {b['plays']:.0f} offensive plays, and about {b['pass_rate_base']:.0%} of them are passes "
               "in a normal game situation")
        if b.get("last4_pass_rate") is not None:
            txt += (f" (a blend of the last 4 games at {b['last4_pass_rate']:.0%} and the season at {b['season_pass_rate']:.0%})")
        txt += f". The game situation moves that to {b['pass_rate']:.0%}, or about {b['dropbacks']:.0f} dropbacks. "
        txt += (f"Sacks (about {b['sacks']:.1f}) and scrambles (about {b['scrambles']:.1f}) are dropbacks that are not pass attempts, "
                f"which leaves about {b['value']:.0f}.")
        return txt
    if stat == "completions":
        base = "his projected pass attempts times his completion rate"
        if b.get("catch_rate") is not None:
            base += f" ({b['catch_rate']:.0%}, pulled toward the league average of {b.get('league_rate', 0):.0%})"
        return f"Starting point: {base}."
    if stat == "pass yds":
        ypa = f" ({b['ypa']:.1f}" + ", a blend of his season and last two games, pulled toward the league average)" if b.get("ypa") else ""
        txt = "Starting point: his projected pass attempts times his yards per attempt" + ypa
    elif stat == "rush att":
        txt = ("Starting point: the team's designed non-QB runs"
               + (f" (about {b['team_rushes']:.0f})" if b.get("team_rushes") else "") + " times his share of the carries"
               + (f" ({b['share']:.0%})" if b.get("share") else ""))
    elif stat == "rush yds":
        txt = "Starting point: his projected carries times his yards per carry" + (f" ({b['ypc']:.1f}, pulled toward the league average)" if b.get("ypc") else "")
    elif stat == "receptions":
        txt = ("Starting point: the team's projected targets" + (f" (about {b['team_targets']:.0f})" if b.get("team_targets") else "")
               + " times his share of them" + (f" ({b['share']:.0%})" if b.get("share") else "") + " times his catch rate"
               + (f" ({b['catch_rate']:.0%})" if b.get("catch_rate") else ""))
    elif stat == "rec yds":
        txt = "Starting point: his projected targets times his yards per target" + (f" ({b['yds_per_target']:.1f}, pulled toward players at his position)" if b.get("yds_per_target") else "")
    elif stat == "rush+rec yds":
        txt = "Starting point: his rushing yards plus his receiving yards (never below his rushing number alone)"
    else:
        txt = f"Starting point: our season-long scoring-rate model for {NOUN.get(stat, 'this stat')}"
    start = pred_in if pred_in is not None else rec.get("model_prediction")
    if start is not None:
        txt += f", which comes to about {_n(start, stat)}"
    return txt + "."


# ---------------------------------------------------------------------------------------------------------------- leak guard
_LEAK_PATTERNS = [
    (re.compile(r"\bF\d{1,2}\.\d+"), "rulebook factor code"),
    (re.compile(r"\bR\d{1,2}(?:-\d+)?\b"), "round code"),
    (re.compile(r"§"), "section sign"),
    (re.compile(r"\b(?:rule|trigger|flag|check)\s+\d{1,2}\.\d\b", re.I), "numbered rule"),
    (re.compile(r"\b\d{1,2}\.\d/\d{1,2}\.\d\b"), "numbered rule pair"),
    (re.compile(r"\b(?:BACKTEST|IMPROVE|JUDGMENT|REFINE|UNTESTED|UNVERIFIED)\b"), "internal tag"),
    (re.compile(r"\bW\d{1,2}\b|\bK\d\b"), "week/review code"),
    (re.compile(r"\b[a-z]+_[a-z0-9_]+\b"), "variable name"),
    (re.compile(r"[{}\[\]]|\{'"), "raw dict/list"),
    (re.compile(r"METRICS_APPLIED|WHY\.json|volume\.py|nflverse|pbp_participation|\b404\b|markup", re.I), "engineering note"),
    (re.compile(r"\bPoP\b"), "weather shorthand"),
    (re.compile(r"\bfail-closed\b|\bwalk-forward\b|\bout-of-sample\b|per SD\b|\bshrunk\b", re.I), "model jargon"),
    (re.compile(r"\bR21\b|\bmetric layer\b", re.I), "layer name"),
    (re.compile(r"https?://"), "url"),
]


def find_leaks(text):
    """List of (reason, matched text) for anything engineering-flavored in user-facing text. Empty list = clean."""
    out = []
    for rx, why in _LEAK_PATTERNS:
        for m in rx.finditer(str(text or "")):
            out.append((why, m.group(0)))
    return out
