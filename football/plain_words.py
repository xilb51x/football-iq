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
    "team FGs": "field goals",   # P2 Dec 18 2026
}
UNIT = {   # short unit used after a signed change, e.g. "-16.6 yards"
    "pass att": "attempts", "completions": "completions", "pass yds": "yards", "pass TD": "TDs", "INT": "INTs", "rush att": "carries",
    "rush yds": "yards", "receptions": "catches", "rec yds": "yards", "rush+rec yds": "yards", "team points": "points",
    "team total yards": "yards", "team sacks": "sacks", "team FGs": "field goals",
}
COUNT_STATS = {"pass att", "completions", "pass TD", "INT", "rush att", "receptions", "team sacks", "team FGs"}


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
        return f"{base}. That is rough enough that we trimmed passing yards and receiving yards 5% (yards per attempt and per target x0.95) and each team's score by 1 point."  # FIX D: numbers stated (volume.py windy x0.95; game model 8.1 wind -1)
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
    "depth_chart_ol_out": (T_LINE, "Offensive linemen who are out", "whether any starting offensive linemen are Out or Doubtful on the current injury report before the official inactive list, or out once that list is released", "Already counted by our injury and inactive-list adjustments."),
    "line_health": (T_LINE, "Pass protection", "how many hits and sacks the offensive line has been allowing", "Already counted in our pass-rush check."),
    "ol_continuity": (T_LINE, "Offensive line continuity", "whether the same five linemen have been starting together", None),
    "espn_trench_win_rates": (T_LINE, "Line-of-scrimmage win rates", "how often each side's blockers and pass rushers win their matchups, using ESPN's team numbers from earlier weeks", None),
    "ngs_pressure_coverage": (T_QB, "QB pressure, coverage and decision speed", "how fast the QB gets rid of the ball, how aggressive and accurate he is, and how much pressure and coverage he sees", None),
    "qb_chemistry": (T_QB, "QB and receiver chemistry", "how long the QB and his receivers have played together", None),
    "ftn_charting": (T_QB, "Play-action, RPOs, screens and risky throws", "how often a team uses play-action, run-pass options and screens, and how often its QB makes throws charting services call interception-worthy", None),
    "ngs_rush_rec": (T_ROLE, "Player tracking (rushing and receiving)", "how much more than expected a runner gains and how much separation a receiver gets, from tracking chips", None),
    "play_caller_tenure": (T_COACH, "Play-caller and coordinator experience", "how long the offensive play-caller and the opposing defensive coordinator have been in their jobs", None),
    "personnel": (T_COACH, "Personnel groupings", "how many receivers, tight ends and backs each side puts on the field", None),
    "participation_priors": (T_COACH, "Formation and coverage tendencies", "how often a team uses certain formations, how often the opposing defense plays man or zone, and how often it rushes five or more. Cover 3 and Cover 4 stay on last season, because a one-high versus two-high split is not the same thing and is not used", None),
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
        s = ("Under pressure, throws get shorter: backs and tight ends catch more (+10% catches)" if "RB/TE" in inp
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



# ---------------------------------------------------------------------------------------------------------------- timestamps and "what's not final yet"
from datetime import datetime, timezone
try:
    from zoneinfo import ZoneInfo
    _ET = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover
    _ET = None

# NFL final injury-report weekday (0=Mon ... 6=Sun) for a game kicked off on this weekday.
# Sunday games: Friday final; Monday: Saturday; Thursday: Wednesday; Saturday: Friday; Friday: Thursday.
_INJ_FINAL_WEEKDAY = {0: 5, 1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 4}
_INJ_FINAL_NAME = {
    0: ("Monday's", "Tuesday games"), 1: ("Tuesday's", "Wednesday games"), 2: ("Wednesday's", "Thursday games"),
    3: ("Thursday's", "Friday games"), 4: ("Friday's", "Sunday or Saturday games"), 5: ("Saturday's", "Monday games"),
    6: ("Sunday's", "this kickoff"),
}


def parse_when(v):
    """Best-effort datetime in America/New_York, or None."""
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        dt = v
        if dt.tzinfo is None:
            return dt.replace(tzinfo=_ET) if _ET else dt
        return dt.astimezone(_ET) if _ET else dt
    s = str(v).strip()
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    # ISO with or without offset, with space or T
    for cand in (s, s.replace(" ", "T", 1)):
        try:
            dt = datetime.fromisoformat(cand)
            if dt.tzinfo is None:
                return dt.replace(tzinfo=_ET) if _ET else dt
            return dt.astimezone(_ET) if _ET else dt
        except ValueError:
            pass
    # "Dec 03 19:19 ET" / "Dec 03, 2026 7:21 PM ET" / "Dec 3, 2026 7:21 PM ET"
    s2 = re.sub(r"\s*\((?:America/New_York|ET|UTC-5)\)\s*$", "", s)
    s2 = re.sub(r"\s+ET$", "", s2).strip().rstrip(".")
    s2 = s2.replace(",", "")
    year = datetime.now().year if _ET is None else datetime.now(_ET).year
    for fmt, add_year in (
        ("%b %d %Y %I:%M %p", False), ("%b %d %Y %H:%M", False),
        ("%b %d %I:%M %p", True), ("%b %d %H:%M", True),
        ("%Y-%m-%d %H:%M", False),
    ):
        try:
            raw = s2 if not add_year else s2 + f" {year}"
            fmt2 = fmt if not add_year else fmt.replace("%d %Y", "%d") + " %Y" if "%Y" not in fmt else fmt
            if add_year:
                fmt2 = fmt + " %Y" if "%Y" not in fmt else fmt
            dt = datetime.strptime(raw, fmt2)
            return dt.replace(tzinfo=_ET) if _ET else dt
        except ValueError:
            continue
    return None


def fmt_when(v):
    """'Dec 3, 7:19 PM ET' (date, no year when it's obvious) or None."""
    dt = parse_when(v)
    if not dt:
        # last-ditch: already pretty
        m = re.search(r"([A-Z][a-z]{2}) 0?(\d{1,2})(?:,? (\d{4}))? (?:at )?0?(\d{1,2}):(\d{2})\s*(AM|PM)?", str(v or ""))
        if not m:
            return None
        h, ap = int(m.group(4)), m.group(6)
        if not ap:
            ap = "AM" if h < 12 else "PM"
            h = (h % 12) or 12
        return f"{m.group(1)} {int(m.group(2))}, {h}:{m.group(5)} {ap} ET"
    h = dt.strftime("%I").lstrip("0") or "12"
    return f"{dt.strftime('%b')} {dt.day}, {h}:{dt.strftime('%M %p')} ET"


def parse_kickoff_dt(rec):
    if rec.get("kickoff_et"):
        return parse_when(rec["kickoff_et"])
    ko = rec.get("kickoff") or ""
    # "Mon Dec 7 2026, 8:15 PM ET, Lumen Field, ..."
    m = re.search(r"([A-Z][a-z]{2} \d{1,2} \d{4}),\s+(\d{1,2}:\d{2}\s*[AP]M)\s*ET", ko)
    if m:
        return parse_when(f"{m.group(1)} {m.group(2)} ET")
    return None


def injury_final_label(kickoff_dt):
    """('Saturday's', 'Monday games') or None."""
    if not kickoff_dt:
        return None
    wd = _INJ_FINAL_WEEKDAY.get(kickoff_dt.weekday())
    if wd is None:
        return None
    # more precise than the Sunday-or-Saturday bucket
    ko_wd = kickoff_dt.weekday()
    usual = {0: "Monday games", 3: "Thursday games", 4: "Friday games", 5: "Saturday games", 6: "Sunday games"}.get(ko_wd)
    name = {0: "Monday's", 1: "Tuesday's", 2: "Wednesday's", 3: "Thursday's", 4: "Friday's", 5: "Saturday's", 6: "Sunday's"}[wd]
    return name, (usual or _INJ_FINAL_NAME[wd][1])


def injury_final_date(kickoff_dt):
    if not kickoff_dt:
        return None
    wd = _INJ_FINAL_WEEKDAY.get(kickoff_dt.weekday())
    if wd is None:
        return None
    # last occurrence of that weekday strictly before kickoff (or the same calendar week)
    days_back = (kickoff_dt.weekday() - wd) % 7
    if days_back == 0:
        days_back = 7
    from datetime import timedelta
    d = (kickoff_dt - timedelta(days=days_back)).date()
    return d


def _checked(*cands):
    for c in cands:
        lab = fmt_when(c)
        if lab:
            return lab, c
    return None, None


def parse_freshness_from_markdown(text, rec=None):
    """Pull freshness clues already written into a game markdown file (gen.py header, weather, QB, gaps)."""
    rec = rec or {}
    text = str(text or "")
    fr = {}
    # inactives
    if re.search(r"90-minute inactives NOT YET AVAILABLE|Official 90-minute inactives not yet released", text):
        fr["inactives"] = {"status": "not_released"}
    else:
        im = re.search(r"Official 90-minute inactives applied \(.*?released ([^;]+?) ET;", text)
        if im:
            parts = [p.strip() for p in im.group(1).split("/") if p.strip()]
            fr["inactives"] = {"status": "released", "released_at": parts[-1] if parts else None,
                               "released_away": parts[0] if parts else None,
                               "released_home": parts[-1] if len(parts) > 1 else None}
    # injury pull from the week header
    jm = re.search(r"injuries NFL\.com injury report \+ ESPN injuries API \(pulled ([^)]+)\)", text)
    if jm:
        fr.setdefault("injury_report", {})["checked_at"] = jm.group(1).strip()
        fr["injury_report"]["source"] = "NFL.com injury report and ESPN"
    # QB lines
    qbs = {}
    for m in re.finditer(r"QB:\s+(.+?) starting for (\w+)(?: per dated QB note| \(([^)]*)\))?", text):
        qbs[m.group(2)] = {"name": m.group(1).strip(), "source": "note"}
    for m in re.finditer(r"\*\*(\w+):\s+([^*]+)\*\*\s+.+?QB identity:\s+([^|\n]+)(?:\|\s*QB note:\s*([^\n]*))?", text):
        team, name, ident, qnote = m.group(1), m.group(2).strip(), m.group(3), m.group(4) or ""
        # P1 item 5 (Dec 18 2026): the confirmation lives in the QB note after the '|' (qb_reconfirm.py writes
        # "ESPN game-roster starter flag true") or in the stale-QB check ("ESPN confirms X (ESPN game-roster starter flag ...)").
        # Reading only the text before '|' left 'Not yet confirmed' on confirmed starters.
        conf = re.search(r"starter flag true|ESPN confirms [^;|]*\(ESPN game-roster starter flag", ident + " | " + qnote, re.I)
        src = "confirmed" if conf else (
            "note" if re.search(r"dated QB note|QB note|depth chart", ident, re.I) or qnote else "unknown")
        qbs.setdefault(team, {"name": name, "source": src})
        if conf:
            qbs[team]["source"] = "confirmed"
    if qbs:
        fr["starting_qb"] = {"teams": qbs}
        if any(v.get("source") == "confirmed" for v in qbs.values()):
            fr["starting_qb"]["status"] = "confirmed"
        elif any(v.get("source") == "note" for v in qbs.values()):
            fr["starting_qb"]["status"] = "projected"
    return fr


def enrich_freshness(rec, slate_game=None):
    """Merge markdown clues, slate timestamps, and model-version signals into rec['freshness']. No I/O."""
    fr = dict(rec.get("freshness") or {})
    g = slate_game or {}
    for k in ("model_version", "frozen", "frozen_at_et", "published_at_et", "kickoff_et", "asof"):
        if g.get(k) is not None and rec.get(k) is None:
            rec[k] = g[k]
    mv = str(rec.get("model_version") or g.get("model_version") or "")
    post = "_post_inactives" in mv
    asof = rec.get("asof") or g.get("published_at_et") or g.get("frozen_at_et")
    frozen_at = rec.get("frozen_at_et") or g.get("frozen_at_et")
    published_at = rec.get("published_at_et") or g.get("published_at_et")
    weather = rec.get("weather") or {}
    ko = parse_kickoff_dt(rec) or parse_kickoff_dt(g)

    # weather
    w = dict(fr.get("weather") or {})
    if weather.get("indoors") or (rec.get("kickoff") and re.search(r"dome|indoors", str(rec.get("kickoff")), re.I)):
        w["status"] = "indoors"
    elif weather.get("found") is False or rec.get("weather_found") is False:
        w["status"] = "missing"
    elif weather.get("found") or rec.get("weather_plain"):
        w["status"] = "game_time" if post or (fr.get("inactives") or {}).get("status") == "released" else "preliminary"
        w["checked_at"] = w.get("checked_at") or weather.get("pulled") or asof
    elif not w.get("status"):
        w["status"] = "unknown"
    if post and w.get("status") == "preliminary":
        w["status"] = "game_time"
    fr["weather"] = w

    # inactives
    ina = dict(fr.get("inactives") or {})
    if post and ina.get("status") != "not_released":
        ina["status"] = ina.get("status") or "released"
        ina["checked_at"] = ina.get("checked_at") or ina.get("released_at") or frozen_at or asof
    elif not ina.get("status"):
        ina["status"] = "unknown"
    if ina.get("status") == "not_released":
        ina["checked_at"] = ina.get("checked_at") or asof or published_at
    fr["inactives"] = ina

    # injury report
    inj = dict(fr.get("injury_report") or {})
    label = injury_final_label(ko)
    final_on = injury_final_date(ko)
    checked = parse_when(inj.get("checked_at") or asof)
    if post or ina.get("status") == "released":
        inj["status"] = "final"
    elif final_on and checked:
        inj["status"] = "final" if checked.date() >= final_on else "not_final"
    elif not inj.get("status"):
        inj["status"] = "unknown"
    if label:
        inj["final_name"], inj["usual_for"] = label
    inj["checked_at"] = inj.get("checked_at") or asof
    fr["injury_report"] = inj

    # starting QB: fill names from rec['qbs'] if missing
    qb = dict(fr.get("starting_qb") or {})
    teams = dict(qb.get("teams") or {})
    for t, name in (rec.get("qbs") or {}).items():
        if name and t not in teams:
            teams[t] = {"name": name, "source": teams.get(t, {}).get("source") or "unknown"}
    if teams:
        qb["teams"] = teams
    if post and qb.get("status") not in ("confirmed", "projected"):
        # the post-inactives window re-confirms from the ESPN game roster, but this write-up may not record the flag
        qb["status"] = qb.get("status") or "unknown"
        qb["window"] = "post_inactives"
    elif not qb.get("status"):
        if any(v.get("source") == "confirmed" for v in teams.values()):
            qb["status"] = "confirmed"
        elif any(v.get("source") == "note" for v in teams.values()):
            qb["status"] = "projected"
        else:
            qb["status"] = "unknown"
    qb["checked_at"] = qb.get("checked_at") or asof
    fr["starting_qb"] = qb

    # late news
    late_at = frozen_at or asof or published_at
    fr["late_news"] = {"checked_at": late_at, "rebuilds": True}
    fr["asof"] = asof
    fr["all_final"] = (
        ina.get("status") == "released"
        and w.get("status") in ("game_time", "indoors")
    )
    rec["freshness"] = fr
    return fr


def _qb_names_sentence(qb, rec):
    teams = (qb or {}).get("teams") or {}
    away, home = rec.get("away"), rec.get("home")
    bits = []
    for t in (away, home):
        info = teams.get(t) or {}
        nm = info.get("name")
        if nm:
            bits.append(f"{nm} ({team_short(t)})")
    if not bits:
        return None
    if len(bits) == 1:
        return bits[0] + " is the projected starter"
    return " and ".join(bits) + " are the projected starters"


def render_freshness(rec):
    """Plain 'What's not final yet' section (list of lines, including the heading)."""
    fr = rec.get("freshness") or enrich_freshness(rec)
    w, ina, inj, qb, late = (fr.get("weather") or {}, fr.get("inactives") or {},
                              fr.get("injury_report") or {}, fr.get("starting_qb") or {},
                              fr.get("late_news") or {})
    lines = ["## What's not final yet"]
    unknown = all(
        (x.get("status") in (None, "unknown") for x in (w, ina, inj, qb))
    )
    if fr.get("all_final"):
        lines.append("All final: inactives and game-time weather are in.")
        lines.append("")
    elif unknown:
        lines.append("We could not tell from this build whether the official inactives, the game-time forecast, or the final injury report are in. Status of each item is below.")
        lines.append("")
    else:
        lines.append("This write-up is preliminary. A few things can still change before kickoff.")
        lines.append("")

    # weather
    w_chk = fmt_when(w.get("checked_at") or (rec.get("weather") or {}).get("pulled"))
    st = w.get("status")
    if st == "indoors":
        bit = "Weather: played indoors, so the forecast does not matter."
    elif st == "game_time":
        bit = "Weather: game-time hourly forecast, pulled at the official-inactives rebuild"
        if w_chk:
            bit += f", {w_chk}"
        bit += "."
    elif st == "preliminary":
        bit = "Weather: preliminary forecast (not the game-time hourly forecast yet)"
        if w_chk:
            bit += f". Last checked {w_chk}"
        bit += ". We'll pull a fresh game-time forecast when the official inactives come out."
    elif st == "missing":
        bit = "Weather: no usable game-time forecast was available in this build."
        if w_chk:
            bit += f" Last checked {w_chk}."
    else:
        bit = "Weather: status unknown in this build."
        if w_chk:
            bit += f" Last checked {w_chk}."
    lines.append(f"- {bit}")

    # inactives
    i_chk = fmt_when(ina.get("checked_at") or ina.get("released_at"))
    if ina.get("status") == "released":
        bit = "Official inactive list: released"
        if i_chk:
            bit += f", applied {i_chk}"
        bit += "."
    elif ina.get("status") == "not_released":
        bit = "Official inactive list: not out yet. Teams usually post this about 90 minutes before kickoff."
        if i_chk:
            bit += f" Last checked {i_chk}."
    else:
        bit = "Official inactive list: status unknown in this build."
        if i_chk:
            bit += f" Last checked {i_chk}."
    lines.append(f"- {bit}")

    # injury report
    inj_chk = fmt_when(inj.get("checked_at"))
    name, usual = inj.get("final_name"), inj.get("usual_for")
    when_final = f"{name} final injury report" + (f" (usual for {usual})" if usual else "")
    if inj.get("status") == "final":
        bit = "Injury report: final designations are in"
        if when_final:
            bit += f" — {when_final}"
        if inj_chk:
            bit += f". Last checked {inj_chk}"
        bit += "."
    elif inj.get("status") == "not_final":
        bit = "Injury report: final designations are not in yet"
        if when_final:
            bit += f" — {when_final} is still ahead"
        if inj_chk:
            bit += f". Last checked {inj_chk}"
        bit += "."
    else:
        bit = "Injury report: status unknown in this build"
        if inj_chk:
            bit += f". Last checked {inj_chk}"
        bit += "."
    lines.append(f"- {bit}")

    # starting QBs
    q_chk = fmt_when(qb.get("checked_at"))
    who = _qb_names_sentence(qb, rec)
    if qb.get("status") == "confirmed":
        bit = "Starting quarterbacks: confirmed from the ESPN game-roster starter flag"
        if who:
            bit += f" ({who.replace(' are the projected starters', '').replace(' is the projected starter', '')})"
        if q_chk:
            bit += f". Last checked {q_chk}"
        bit += "."
    elif qb.get("status") == "projected":
        bit = "Starting quarterbacks: "
        bit += (who + ", from our notes") if who else "projected from our notes, not yet confirmed from the ESPN game-roster starter flag"
        if who:
            bit += ". Not yet confirmed from the ESPN game-roster starter flag (that comes with the official inactives)"
        if q_chk:
            bit += f". Last checked {q_chk}"
        bit += "."
    else:
        bit = "Starting quarterbacks: status unknown in this build"
        if who:
            bit += f". {cap1(who)} in the published lines"
        if qb.get("window") == "post_inactives":
            bit += ". This build is from the official-inactives window, when we re-confirm starters from the ESPN game roster, but this write-up does not record that confirmation"
        if q_chk:
            bit += f". Last checked {q_chk}"
        bit += "."
    lines.append(f"- {bit}")

    # late news
    l_chk = fmt_when(late.get("checked_at") or fr.get("asof"))
    bit = "Late news (a suspension, arrest, illness, or late scratch)"
    if l_chk:
        bit += f": last checked {l_chk}."
    else:
        bit += ": last check time unknown in this build."
    bit += (" This game rebuilds automatically before kickoff if the official inactive list or the weather changes in a material way.")
    lines.append(f"- {bit}")
    return lines


def freshness_player_note(rec):
    """One short line for a player card, or None when we have nothing useful to say."""
    fr = rec.get("freshness") or {}
    if not fr:
        return None
    if fr.get("all_final"):
        return "Inactives and game-time weather are in."
    ina = (fr.get("inactives") or {}).get("status")
    w = (fr.get("weather") or {}).get("status")
    if ina == "not_released" or w == "preliminary":
        return "This is a preliminary write-up: the official inactive list and the game-time forecast are not in yet. The game tab has the full status."
    if ina == "unknown" and w in (None, "unknown"):
        return "We don't have a clear status on official inactives or the game-time forecast in this build. The game tab has what we know."
    return None


def published_margin_lines(rec):
    """Extra lines under the projected score when the board's published margin/total differ from the raw score."""
    out = []
    pm, pt, pw = rec.get("published_margin"), rec.get("published_total"), rec.get("published_winner")
    model_m, model_t = rec.get("margin"), rec.get("total")
    fav = rec.get("fav")
    if pm is None and pt is None:
        return out
    # same favorite?
    same_fav = (not pw) or (not fav) or (pw == fav)
    bits = []
    if pm is not None:
        who = team_short(pw or fav) if (pw or fav) else None
        if who:
            bits.append(f"The published margin on the board is {who} by {float(pm):.1f}")
        else:
            bits.append(f"The published margin on the board is {float(pm):.1f}")
    explain = ""
    if pm is not None and model_m is not None and abs(float(pm) - float(model_m)) >= 0.45:
        if same_fav and float(pm) < float(model_m):
            dog = rec.get("home") if (pw or fav) == rec.get("away") else rec.get("away")
            dog_s = team_short(dog) if dog else "the other team"
            explain = (f"That's tighter than the {float(model_m):.1f}-point score difference because we blend a little of our "
                       f"long-run team ratings into the margin only — those ratings like {dog_s} more than this score does.")
        elif same_fav and float(pm) > float(model_m):
            explain = (f"That's wider than the {float(model_m):.1f}-point score difference because we blend a little of our "
                       f"long-run team ratings into the margin only — those ratings like the favorite more than this score does.")
        elif not same_fav:
            explain = (f"The raw score difference is {team_short(fav)} by {float(model_m):.1f}, but after blending a little of our "
                       f"long-run team ratings into the margin, the published pick is {team_short(pw)} by {float(pm):.1f}. "
                       f"The team scores themselves are not changed by that blend.")
        else:
            explain = (f"The raw score difference is {float(model_m):.1f}. We blend a little of our long-run team ratings into the published margin only.")
    total_note = ""
    if pt is not None and model_t is not None:
        if abs(float(pt) - float(model_t)) < 0.05:
            pass
        elif abs(float(pt) - round(float(model_t))) < 0.05 or abs(float(pt) - float(model_t)) <= 0.51:
            total_note = f"The published total is {float(pt):.0f}, which is {float(model_t):.1f} rounded."
        else:
            total_note = f"The published total is {float(pt):.1f} (the scoring model has {float(model_t):.1f})."
    elif pt is not None:
        total_note = f"The published total is {float(pt):.0f if float(pt).is_integer() else pt}."
    sentence = ""
    if bits:
        sentence = bits[0] + "."
        if explain:
            sentence += " " + explain
        if total_note:
            sentence += " " + total_note
        if explain and "not changed" not in explain:
            sentence += " The team scores and player numbers are not changed by that blend."
    elif total_note:
        sentence = total_note
    if sentence:
        out.append(sentence)
    return out
