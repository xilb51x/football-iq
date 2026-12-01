"""
Football IQ game-day reports + failure alerts — Notte function (James Nov 22 2026 2:25 PM ET: "Yes, but run it on Notte").

Runs every 15 min on game days. Reads only; never builds or freezes anything (the model + DuckDB cannot run in Notte; the
window rebuild is requested by football-publish-dispatch -> GitHub Actions, and published by the box job this parity week).
Each run decides, from the published slate (Netlify Blobs football/slate.json on football-iq-dash-james) + ESPN kickoffs:
  1. POST-INACTIVES REPORT (the only report; James Nov 22 2:48 PM: no 3-hours-before report) as soon as every game of a
     window shows a same-day *_post_inactives freeze (~60-75 min before kickoff): kickoff order, away first: projected
     score, winner + margin, total, confidence, then floor / prediction / ceiling for every non-blank player line.
  2. ALERTS  (a) a window is not post-inactives frozen 40 min before its first kickoff; (b) any football-publish GitHub
     Actions run that failed in the last 4 h: failing step, the FAIL lines, and the fix needed; (c) slate unreadable / wrong
     week / games missing at report time.
Delivery: Pushover (James Nov 22 2:47 PM: "Send game-day reports and failure alerts by Pushover"): a compact summary
(game lines + strongest floors, or the alert's step / FAIL line / fix) linking to the full GitHub issue, which is kept as the
backup log (title prefix "Football IQ report" / "FOOTBALL ALERT"). Every send is deduped by an NCB
load_log row (tbl report:gameday, note.request_key) so a retry never doubles. Modes: auto (send + log), dry (decide +
render only), smoke (no NCB). kind=auto|test (test = one [TEST] report for the next window today, delivery check).
Football metrics only: this function never reads or writes betting/market data (James's Oct 27 2026 rule).

This job does NOT run the projection pipeline (no wx.py, gen.py, or postinactives.py). Weather freshness is
enforced on the box/GitHub rebuild (wx.py + the wx_fresh gate). A failed or stale weather pull fails that
gate, so the window is not post-inactives frozen and existing alert (a) fires.
"""

VERSION = "football-gameday-report v1.2 2026-11-30"

#@@HELPERS@@

GH_API = "https://api.github.com"
NETLIFY_API = "https://api.netlify.com/api/v1"
SITE_ID = "fd0a87e5-6bc5-4a22-8b14-43ff11b347e7"     # football-iq-dash-james (not a secret)
JOB = "report:gameday"
DEADLINE_MIN = 40              # post-inactives freeze must exist 40 min before the window's first kickoff
FAIL_LOOKBACK_H = 4

TEAM = {"ARI": "Arizona Cardinals", "ATL": "Atlanta Falcons", "BAL": "Baltimore Ravens", "BUF": "Buffalo Bills",
        "CAR": "Carolina Panthers", "CHI": "Chicago Bears", "CIN": "Cincinnati Bengals", "CLE": "Cleveland Browns",
        "DAL": "Dallas Cowboys", "DEN": "Denver Broncos", "DET": "Detroit Lions", "GB": "Green Bay Packers",
        "HOU": "Houston Texans", "IND": "Indianapolis Colts", "JAX": "Jacksonville Jaguars", "KC": "Kansas City Chiefs",
        "LA": "Los Angeles Rams", "LAR": "Los Angeles Rams", "LAC": "Los Angeles Chargers", "LV": "Las Vegas Raiders",
        "MIA": "Miami Dolphins", "MIN": "Minnesota Vikings", "NE": "New England Patriots", "NO": "New Orleans Saints",
        "NYG": "New York Giants", "NYJ": "New York Jets", "PHI": "Philadelphia Eagles", "PIT": "Pittsburgh Steelers",
        "SEA": "Seattle Seahawks", "SF": "San Francisco 49ers", "TB": "Tampa Bay Buccaneers", "TEN": "Tennessee Titans",
        "WAS": "Washington Commanders", "WSH": "Washington Commanders"}
STAT_ORDER = ["pass yds", "pass TD", "completions", "pass att", "INT", "rush att", "rush yds", "receptions", "rec yds",
              "rush+rec yds", "anytime TD"]

# failing line -> fix needed (first match wins). Never --force-late, never a retro-freeze.
FIXES = [
    ("GATE FAIL: ", "not confirmed by roster gate", "Confirm that team's starting QB from an official source (team site / NFL.com inactives) "
     "and add it to football/notes/week{week}.json, refresh the inputs bundle (box/build_inputs_bundle.sh --upload), then re-run "
     "postinactives.py --window {win}. Never --force-late."),
    ("GATE FAIL: ", "", "Roster gate blocked a player: fix the roster/QB note from an official source, then re-run postinactives.py --window {win}."),
    ("INACTIVES", "not", "Official inactives not posted for every team yet: the run retries every 4 min to about T-65; if still missing, "
     "enter them by hand (inactives/manual_{win}.csv) and re-run postinactives.py --window {win} --file inactives/manual_{win}.csv."),
    ("STALE-QB", "FAIL", "A QB status in the notes is stale: re-confirm it from an official source in football/notes/week{week}.json, then re-run."),
    ("INJURY FRESHNESS", "FAIL", "Injury report is stale: refresh injuries (update.py) and re-run the window."),
    ("NO-MARKET", "FAIL", "Market-data guard tripped: remove the betting field from the inputs before any re-run (James's Oct 27 rule)."),
    ("Restore model inputs", "", "The inputs bundle (release asset football-inputs-latest) is missing or stale: re-run box/build_inputs_bundle.sh --upload."),
]


def window_of(k: datetime) -> str:
    d, h = k.strftime("%a"), k.hour
    if d == "Thu":
        return "thu_early" if h < 16 else ("thu_late" if h < 19 else "tnf")
    if d == "Fri":
        return "fri"
    if d == "Sat":
        return "sat"
    if d == "Mon":
        return "mnf"
    if d == "Sun":
        if h < 12:
            return "early"
        if h < 16:
            return "1pm"
        if h < 19:
            return "late"
        return "snf"
    return "other"


def parse_et(s):
    if not s:
        return None
    d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return d.replace(tzinfo=ET) if d.tzinfo is None else d.astimezone(ET)


def conf_label(margin) -> str:
    m = abs(float(margin or 0))          # same cut points as football/gen.py
    return "low" if m < 7 else ("medium" if m < 10 else "high")


def team_points(g: dict):
    tot, m = float(g.get("total_pts") or 0), float(g.get("margin") or 0)
    win_pts, lose_pts = (tot + m) / 2, (tot - m) / 2
    if g.get("winner") == g.get("home"):
        return lose_pts, win_pts
    return win_pts, lose_pts           # (away, home)


def fmt_num(v) -> str:
    if v is None:
        return "-"
    f = float(v)
    return str(int(f)) if f == int(f) else f"{f:.1f}"


def state_of(g: dict) -> str:
    mv = str(g.get("model_version") or "")
    if mv.endswith("_post_inactives"):
        return "post-inactives freeze " + (parse_et(g.get("frozen_at_et")).strftime("%-I:%M %p ET") if g.get("frozen_at_et") else "")
    if g.get("frozen"):
        return "pre-inactives freeze " + (parse_et(g.get("frozen_at_et")).strftime("%-I:%M %p ET") if g.get("frozen_at_et") else "")
    return "published build, not frozen yet"


def stat_rank(line: dict):
    s = line.get("stat")
    return STAT_ORDER.index(s) if s in STAT_ORDER else 99


def player_key(mine: list, team: str):
    best = {}
    for x in mine:
        if x.get("team") == team:
            best[x.get("player")] = min(best.get(x.get("player"), 99), stat_rank(x))
    def key(p):
        return (best.get(p, 99), str(p))
    return key


def game_block(g: dict, lines: list) -> list:
    k = parse_et(g["kickoff_et"])
    ap, hp = team_points(g)
    out = [f"### {k.strftime('%a %-I:%M %p ET')} | {TEAM.get(g['away'], g['away'])} at {TEAM.get(g['home'], g['home'])}",
           f"**Score:** {g['away']} {ap:.1f}, {g['home']} {hp:.1f} · **Winner:** {g['winner']} by {fmt_num(g.get('margin'))} · "
           f"**Total:** {fmt_num(g.get('total_pts'))} · **Confidence:** {conf_label(g.get('margin'))}  ",
           f"_{state_of(g)}_", ""]
    mine = [x for x in lines if x.get("game_id") == g["game_id"] and x.get("prediction") is not None]
    for team in (g["away"], g["home"]):
        players = []
        for x in mine:
            if x.get("team") == team and x.get("player") not in players:
                players.append(x.get("player"))
        if not players:
            continue
        players = sorted(players, key=player_key(mine, team))
        out.append(f"**{TEAM.get(team, team)}** (floor / prediction / ceiling)")
        for p in players:
            pl = sorted([x for x in mine if x.get("team") == team and x.get("player") == p], key=stat_rank)
            parts = []
            for x in pl:
                if x.get("stat") == "anytime TD":
                    tp = x.get("td_prob")
                    parts.append("anytime TD " + (f"{round(100 * float(tp))}%" if tp is not None else fmt_num(x.get("prediction"))))
                else:
                    parts.append(f"{x['stat']} {fmt_num(x.get('floor'))} / {fmt_num(x.get('prediction'))} / {fmt_num(x.get('ceiling'))}")
            out.append(f"- {p}: " + ", ".join(parts))
        out.append("")
    return out


def render(slate: dict, games: list, title: str) -> str:
    body = [f"## {title}", "",
            "Floor = the number we expect the player to reach most of the time; ceiling = he should stay at or under it about 85% of "
            "the time. Football metrics only. Lines the model blanks (high variance) are left out.", ""]
    for g in sorted(games, key=game_sort):
        body.extend(game_block(g, slate.get("lines") or []))
    body.append(f"_Source: published slate generated {gen_et(slate.get('generated_at'))} (week {slate.get('week')}). {VERSION}._")
    return "\n".join(body)


def gen_et(s) -> str:
    try:
        return parse_et(s).strftime("%a %b %-d %-I:%M %p ET")
    except Exception:
        return str(s)


def game_sort(g):
    return (g.get("kickoff_et") or "", g.get("away") or "")


def todays_games(slate: dict, now: datetime) -> list:
    out = []
    for g in slate.get("games") or []:
        k = parse_et(g.get("kickoff_et"))
        if k and k.date() == now.date():
            out.append(g)
    return out


def plan(now: datetime, slate: dict, kind: str) -> list:
    """Pure decision (unit-tested). Returns tasks: {type, key, title, games|win}. Dedupe happens outside."""
    tasks = []
    today = todays_games(slate, now)
    day = now.strftime("%Y%m%d")
    wk = slate.get("week")
    wins = []
    for g in today:
        w = window_of(parse_et(g["kickoff_et"]))
        if w not in wins:
            wins.append(w)
    for w in wins:
        wg = [g for g in today if window_of(parse_et(g["kickoff_et"])) == w]
        ko = min([parse_et(g["kickoff_et"]) for g in wg])
        if now >= ko:
            continue
        if kind == "test" and not tasks:
            tasks.append({"type": "post", "key": f"test:{day}:{now.strftime('%H%M')}", "win": w, "games": wg,
                          "title": f"[TEST] Football IQ report: Week {wk} {w} window ({ko.strftime('%a %-I:%M %p ET')} kickoff), delivery test"})
            continue
        if kind == "test":
            continue
        done = all(str(g.get("model_version") or "").endswith("_post_inactives") and g.get("frozen_at_et")
                   and parse_et(g["frozen_at_et"]).date() == now.date() and parse_et(g["frozen_at_et"]) <= now for g in wg)
        if done:
            tasks.append({"type": "post", "key": f"post:{day}:{w}", "win": w, "games": wg,
                          "title": f"Football IQ report: Week {wk} {w} window, after inactives ({ko.strftime('%a %-I:%M %p ET')} kickoff)"})
        elif now >= ko - timedelta(minutes=DEADLINE_MIN):
            tasks.append({"type": "missing", "key": f"alert:{day}:{w}:missing", "win": w, "games": wg,
                          "title": f"FOOTBALL ALERT: Week {wk} {w} post-inactives rebuild missing ({ko.strftime('%-I:%M %p ET')} kickoff)"})
    return tasks


def fix_for(fail_lines: list, week, win) -> str:
    joined = "\n".join(fail_lines)
    for a, b, fix in FIXES:
        for ln in fail_lines + [joined]:
            if a in ln and (not b or b in ln):
                return fix.format(week=week, win=win or "<window>")
    return "Open the run log, fix the failing step, then re-run that window (never --force-late, never a retro-freeze)."


# ---------------- outside world ----------------
def gh(method: str, path: str, token: str, body=None, params=None):
    r = requests.request(method, GH_API + path, json=body, params=params, timeout=30,
                         headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                  "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "football-gameday-report"})
    if r.status_code >= 400:
        raise RuntimeError(f"github {method} {path} {r.status_code}: {r.text[:200]}")
    return r


def load_slate(netlify_token: str) -> dict:
    r = requests.get(f"{NETLIFY_API}/blobs/{SITE_ID}/site:football/slate.json", timeout=30,
                     headers={"Authorization": f"Bearer {netlify_token}", "Accept": "application/json;type=signed-url"})
    if r.status_code >= 400:
        raise RuntimeError(f"slate blob {r.status_code}")
    r2 = requests.get(r.json()["url"], timeout=60)
    if r2.status_code >= 400:
        raise RuntimeError(f"slate download {r2.status_code}")
    return r2.json()


def failed_runs(token: str, repo: str, now: datetime) -> list:
    """football-publish runs that failed in the last FAIL_LOOKBACK_H hours: failing step + FAIL lines from the job log."""
    r = gh("GET", f"/repos/{repo}/actions/workflows/football-publish.yml/runs", token, params={"per_page": 20})
    out = []
    for run in r.json().get("workflow_runs", []):
        t = parse_et(run.get("created_at"))
        if not t or now - t > timedelta(hours=FAIL_LOOKBACK_H) or run.get("conclusion") != "failure":
            continue
        item = {"run_id": run["id"], "url": run.get("html_url"), "created_et": t.strftime("%a %-I:%M %p ET"),
                "step": "", "fail_lines": [], "win": ""}
        try:
            jobs = gh("GET", f"/repos/{repo}/actions/runs/{run['id']}/jobs", token).json().get("jobs", [])
            for j in jobs:
                for s in j.get("steps", []):
                    if s.get("conclusion") == "failure" and not item["step"]:
                        item["step"] = s.get("name")
                lg = requests.get(f"{GH_API}/repos/{repo}/actions/jobs/{j['id']}/logs", timeout=60,
                                  headers={"Authorization": f"Bearer {token}", "User-Agent": "football-gameday-report"})
                seen = []
                for ln in lg.text.splitlines():
                    txt = ln.split("Z ", 1)[1] if "Z " in ln[:40] else ln
                    if ("FAIL" in txt or "WAIT" in txt) and "##[" not in txt and txt not in seen:
                        seen.append(txt.strip())
                    if "postinactives.py --window" in txt and not item["win"]:
                        item["win"] = txt.split("--window", 1)[1].split()[0]
                item["fail_lines"] = seen[-4:]
        except Exception as exc:
            _err(f"run {run['id']} details", exc)
        out.append(item)
    return out


def strongest_floors(slate: dict, games: list, n: int = 5) -> list:
    """Lines whose model floor keeps the largest share of the prediction (floor / prediction; floor = the model's own 10th
    percentile), floor > 0, top n. James t236u Nov 30 2026: ranked by the model's own range, never by past hit rates."""
    ids = [g["game_id"] for g in games]
    pool = []
    for x in slate.get("lines") or []:
        if x.get("game_id") in ids and x.get("prediction") is not None and x.get("stat") != "anytime TD" and float(x.get("floor") or 0) > 0:
            pr = float(x.get("prediction") or 0)
            pf = float(x.get("floor") or 0) / pr if pr > 0 else 0.0
            pool.append((pf, float(x.get("floor") or 0), x))
    pick, per = [], {}
    for item in sorted(pool, key=floor_key, reverse=True):
        st = item[2].get("stat")
        if per.get(st, 0) < 2 and len(pick) < n:     # at most 2 per stat type so the list is not all one stat
            pick.append(item)
            per[st] = per.get(st, 0) + 1
    pool = pick
    return [f"{x['player']} {x['stat']} {fmt_num(x['floor'])}+ (model floor, prediction {fmt_num(x['prediction'])})" for pf, fl, x in pool]


def floor_key(t):
    return (t[0], t[1])


def push_text(t: dict, slate: dict, body: str) -> str:
    if t["type"] in ("slate", "post"):
        out = []
        for g in sorted(t["games"], key=game_sort):
            ap, hp = team_points(g)
            frz = "post-inact" if str(g.get("model_version") or "").endswith("_post_inactives") else "pre-inact"
            out.append(f"{g['away']} {ap:.0f} @ {g['home']} {hp:.0f}: {g['winner']} by {fmt_num(g.get('margin'))}, "
                       f"total {fmt_num(g.get('total_pts'))}, {conf_label(g.get('margin'))} ({frz})")
        fl = strongest_floors(slate, t["games"])
        if fl:
            out.append("Strongest floors:")
            out.extend(["- " + f for f in fl])
        out.append("Full floor / prediction / ceiling list: tap the link.")
        txt = "\n".join(out)
    else:
        keep = [ln for ln in body.splitlines() if ln.strip() and not ln.startswith("```") and not ln.startswith("_football-gameday")]
        txt = "\n".join(keep[1:])
    return txt[:1000]


def send(task_title: str, body: str, gh_token: str, repo: str, labels: list, push: dict, ptxt: str = "") -> dict:
    res = {}
    r = gh("POST", f"/repos/{repo}/issues", gh_token, body={"title": task_title[:250], "body": body[:65000], "labels": labels})
    res["issue"] = r.json().get("html_url")
    if push.get("user") and push.get("token"):
        try:
            alert = task_title.startswith("FOOTBALL ALERT")
            pr = requests.post("https://api.pushover.net/1/messages.json", timeout=30,
                               data={"token": push["token"], "user": push["user"], "title": task_title[:250],
                                     "message": (ptxt or body)[:1024], "url": res["issue"], "url_title": "Full report on GitHub",
                                     "priority": 1 if alert else 0})
            res["pushover"] = pr.status_code
            if pr.status_code >= 400:
                _err("pushover", RuntimeError(f"status {pr.status_code}: {pr.text[:120]}"))
        except Exception as exc:
            _err("pushover", exc)
    return res


def run(gh_token: str = "", ncb_api_key: str = "", ncb_instance: str = "", netlify_token: str = "", mode: str = "dry",
        kind: str = "auto", repo: str = "xilb51x/football-iq", pushover_user: str = "", pushover_token: str = "",
        now_override: str = "", time_budget_s: int = 120):
    KEYS.update({"ncb": ncb_api_key.strip(), "ncb_instance": ncb_instance.strip()})
    out = {"version": VERSION, "mode": mode, "kind": kind, "sent": [], "skipped": [], "planned": []}
    push = {"user": pushover_user.strip(), "token": pushover_token.strip()}
    use_ncb = mode != "smoke" and bool(KEYS.get("ncb") and KEYS.get("ncb_instance"))
    try:
        if ncb_instance.strip() and "football" not in ncb_instance.strip().lower():
            raise RuntimeError("ncb_instance must be the football instance (football metrics only)")
        now = datetime.fromisoformat(now_override).astimezone(ET) if now_override else now_et()
        out["now_et"] = iso_et(now)
        tasks = []
        try:
            slate = load_slate(netlify_token.strip())
            out["slate"] = {"week": slate.get("week"), "generated_at": slate.get("generated_at"), "games": len(slate.get("games") or [])}
            tasks = plan(now, slate, kind)
        except Exception as exc:
            slate = {}
            tasks.append({"type": "slate_error", "key": f"alert:{now.strftime('%Y%m%d%H')}:slate", "games": [],
                          "title": "FOOTBALL ALERT: published slate unreadable", "err": str(exc)[:300]})
        if gh_token.strip() and kind != "test":
            try:
                for f in failed_runs(gh_token.strip(), repo, now):
                    tasks.append({"type": "run_failed", "key": f"alert:run:{f['run_id']}", "run": f, "games": [],
                                  "title": f"FOOTBALL ALERT: {f['win'] or 'publish'} rebuild failed at {f['step'] or 'unknown step'} ({f['created_et']})"})
            except Exception as exc:
                _err("failed_runs", exc)
        for t in tasks:
            out["planned"].append(t["key"])
            if use_ncb and _load_log_existing(JOB, t["key"]):
                out["skipped"].append(t["key"])
                continue
            body = body_for(t, slate)
            if mode != "auto":
                out.setdefault("preview", {})[t["key"]] = body[:1500]
                out.setdefault("push_preview", {})[t["key"]] = push_text(t, slate, body)
                continue
            if not gh_token.strip():
                raise RuntimeError("gh_token run input is empty")
            labels = ["football-alert"] if t["title"].startswith("FOOTBALL ALERT") else ["football-report"]
            res = send(t["title"], body, gh_token.strip(), repo, labels, push, push_text(t, slate, body))
            out["sent"].append({"key": t["key"], "title": t["title"], "issue": res.get("issue"), "pushover": res.get("pushover")})
            if use_ncb:
                log_row(JOB, mode, len(t.get("games") or []), {"request_key": t["key"], "title": t["title"], "issue": res.get("issue")},
                        False, t["key"])
    except Exception as exc:
        _err("run", exc)
        out["ok"] = False
    out["errors"] = ERRORS
    out["stats"] = STATS
    out.setdefault("ok", not ERRORS)
    return out


def body_for(t: dict, slate: dict) -> str:
    wk = slate.get("week")
    if t["type"] in ("slate", "post"):
        return render(slate, t["games"], t["title"].replace("Football IQ report: ", ""))
    if t["type"] == "missing":
        names = ", ".join([f"{g['away']}@{g['home']} ({state_of(g)})" for g in t["games"]])
        return "\n".join([f"**{t['title']}**", "",
                          f"Failing step: post-inactives rebuild + freeze for window `{t['win']}` (postinactives.py --window {t['win']}).",
                          f"Games: {names}.", "",
                          "Fix needed: check the latest football-publish run and the box job football_postinact_refresh for the FAIL line; "
                          "a separate alert lists it if a GitHub run failed. Fix it from official sources and re-run the window before "
                          "kickoff. Never --force-late, never a retro-freeze. Until then the dashboard keeps the last published (pre-inactives) numbers.",
                          "", f"_{VERSION}_"])
    if t["type"] == "run_failed":
        f = t["run"]
        return "\n".join([f"**{t['title']}**", "",
                          f"Run: {f['url']} (started {f['created_et']})", f"Failing step: {f['step'] or 'unknown'}",
                          "FAIL lines:", "```", *(f["fail_lines"] or ["(none captured; open the run log)"]), "```",
                          f"Fix needed: {fix_for(f['fail_lines'], wk, f['win'])}", "",
                          "Note: this parity week the GitHub Actions build is the shadow copy; the box job publishes the slate. "
                          "Both run the same postinactives.py on the same inputs, so a gate failure here means the same fix is needed.",
                          "", f"_{VERSION}_"])
    return "\n".join([f"**{t['title']}**", "", f"Error: {t.get('err')}",
                      "Fix needed: check that the box slate push (football_slate_push) ran and the Netlify token is valid.", "",
                      f"_{VERSION}_"])
