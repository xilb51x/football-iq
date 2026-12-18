"""gate_audit.py v1.0 (Dec 18 2026, P1 item 4): read-only audit of the roster & injury gate.

Run from the football build dir (where gate.json, nfl_inj.csv, espn_inj_all.csv and all.pkl live):
    python3 tools/gate_audit.py --dir /workspace/football --published /workspace/football/week7_build/PUBLISHED.json
Prints:
  1. how many players the gate removed, grouped by reason;
  2. removed players who were starters (>= --min-use targets + carries + pass attempts per game in the team's
     last 2 games played), with the exact reason;
  3. published players (and anytime-TD picks) whose NFL.com or ESPN injury status is Out / Doubtful / IR,
     with names matched loosely (case, punctuation, Jr/Sr/II/III suffixes).
Exit code 1 with --strict when section 3 is not empty. Football data only; prints names and statuses, never secrets.
"""
import argparse, json, os, re, sys

VERSION = "1.0"
_SFX = re.compile(r"\s+(?:jr|sr|ii|iii|iv|v)\.?$", re.I)
BLOCK = ("Out", "Doubtful", "Injured Reserve", "IR")


def norm(name):
    s = _SFX.sub("", str(name or "").strip())
    return re.sub(r"[^a-z]", "", s.lower())


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "football"))
from gate_reasons import category  # noqa: E402


def usage(pkl):
    """{(team, norm name): per-game usage over the team's last 2 games} from the play-by-play pickle."""
    try:
        import pandas as pd
        P = pd.read_pickle(pkl)
    except Exception as e:  # fail-soft: the audit still prints sections 1 and 3
        print(f"  (no usage table: {type(e).__name__})")
        return {}
    out = {}
    if "posteam" not in P.columns or "game_id" not in P.columns:
        return out
    for t, x in P.groupby("posteam"):
        games = list(dict.fromkeys(x.sort_values("game_id").game_id))[-2:]
        y = x[x.game_id.isin(games)]
        cnt = {}
        for c in ("passer_player_name", "rusher_player_name", "receiver_player_name"):
            if c in y.columns:
                for n, k in y[c].dropna().value_counts().items():
                    cnt[n] = cnt.get(n, 0) + int(k)
        for n, k in cnt.items():
            out[(t, n)] = k / max(len(games), 1)
    return out


def abbr(full):
    p = str(full).split()
    return f"{p[0][0]}.{p[-1]}" if len(p) >= 2 else str(full)


def injuries(d):
    import pandas as pd
    st = {}
    for f, col, src in (("nfl_inj.csv", "game_status", "NFL.com"), ("espn_inj_all.csv", "status", "ESPN")):
        p = os.path.join(d, f)
        if not os.path.exists(p):
            continue
        df = pd.read_csv(p)
        if col not in df.columns:
            continue
        for r in df.itertuples():
            v = getattr(r, col)
            if isinstance(v, str) and v in BLOCK:
                t = {"LAR": "LA", "WSH": "WAS"}.get(r.team, r.team)
                st.setdefault((t, norm(r.name)), []).append(f"{src} {v}")
    return st


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    ap.add_argument("--published", default=None)
    ap.add_argument("--min-use", type=float, default=4.0)
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    print(f"gate_audit v{VERSION}")
    G = json.load(open(os.path.join(a.dir, "gate.json")))
    use = usage(os.path.join(a.dir, "all.pkl"))
    by, rows = {}, []
    for t, v in sorted(G["teams"].items()):
        for gid, (nm, why) in v.get("removed", {}).items():
            c = category(why)
            by[c] = by.get(c, 0) + 1
            u = max([k for (tt, n), k in use.items() if tt == t and (n == abbr(nm) or norm(n) == norm(nm))] or [0])
            rows.append((t, nm, c, why, u))
    tot = sum(v.get("n_checked", 0) for v in G["teams"].values())
    print(f"GATE AUDIT: {len(rows)} of {tot} players removed")
    for c, k in sorted(by.items(), key=lambda x: -x[1]):
        print(f"  {k:4d}  {c}")
    st = [r for r in rows if r[4] >= a.min_use]
    print(f"GATE AUDIT: {len(st)} removed players had >= {a.min_use:g} touches + targets + pass attempts per game in the team's last 2 games")
    for t, nm, c, why, u in sorted(st, key=lambda r: -r[4]):
        print(f"  {t} {nm} ({u:.1f}/g) [{c}] {why[:220]}")
    bad = []
    if a.published and os.path.exists(a.published):
        inj = injuries(a.dir)
        J = json.load(open(a.published))
        for it in J.get("items", []):
            if it.get("team") and it.get("full") and it.get("name"):
                s = inj.get((it["team"], norm(it["full"])))
                if s:
                    bad.append((it["team"], it["full"], "player lines", s))
            for x in it.get("td", []) or []:
                m = re.match(r"^- (.+?) anytime TD", x)
                if m and it.get("team"):
                    s = inj.get((it["team"], norm(m.group(1))))
                    if s:
                        bad.append((it["team"], m.group(1), "anytime TD", s))
        print(f"GATE AUDIT: {len(bad)} published lines for players listed Out/Doubtful/IR")
        for t, n, kind, s in bad:
            print(f"  {t} {n} [{kind}] {', '.join(sorted(set(s)))}")
    return 1 if (a.strict and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
