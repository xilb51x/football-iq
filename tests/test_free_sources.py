"""Stage 3 free football sources (football/free_sources.py). Offline only: mocked HTTP / HTML / parquet, no network, no secrets.

Covers: URL allowlist + polite fetch, strict schema validation, walk-forward (no look-ahead) for every feature family,
sparse-feature gate, fail-soft on missing / malformed feeds, last-good fallback, the no-market guard, and the R21 wiring."""
from __future__ import annotations

import gzip
import io
import json
import re
import sys
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "football"))

import free_sources as FS  # noqa: E402
import metric_layer as ML  # noqa: E402

TEAMS = sorted(FS.NFL_TEAMS)
NAME_OF = {v: k for k, v in FS.TEAM_NAME_TO_ABBR.items()}


# ---------------------------------------------------------------------------------------------------------------- builders
def make_tg(seasons=(2025, 2026), weeks=range(1, 9), teams=("KC", "LA", "BUF", "MIA", "SF", "SEA", "DAL", "PHI"), pts_before=None):
    """Two rows per game; teams paired (0-1, 2-3, ...) each week. pts NaN from `pts_before` onwards (upcoming)."""
    rows = []
    for s in seasons:
        for w in weeks:
            for i in range(0, len(teams), 2):
                a, b = teams[i], teams[i + 1]
                gid = f"{s}_{w:02d}_{a}_{b}"
                for t, o, home in ((a, b, 0), (b, a, 1)):
                    rows.append(dict(game_id=gid, season=s, week=w, team=t, opp=o, home=home, gkey=s * 100 + w,
                                     gameday=f"{s}-{9 + (w // 4) + 1:02d}-{(w % 28) + 1:02d}", gametime="13:00",
                                     pts=21.0 if (pts_before is None or s * 100 + w < pts_before) else np.nan))
    return pd.DataFrame(rows).sort_values(["gkey", "game_id", "home"], kind="stable").reset_index(drop=True)


def espn_html(week=12, season=2026, mutate=None, drop_table=False, stamp=True, rank_dup=False, teams=None):
    rng = np.random.default_rng(7)
    names = teams or [NAME_OF[t] for t in TEAMS]
    base = dict(PRWR=0.50, RSWR=0.30, PBWR=0.55, RBWR=0.72)
    cols = {}
    for k, v in base.items():
        vals = np.clip(v + rng.normal(0, 0.05, len(names)), 0.05, 0.95)
        order = np.argsort(-vals)
        rank = np.empty(len(names), int)
        rank[order] = np.arange(1, len(names) + 1)
        cols[k] = (vals, rank)
    if rank_dup:
        cols["PBWR"][1][0] = cols["PBWR"][1][1]
    rows = ""
    for i, n in enumerate(names):
        cells = "".join(f"<td>{round(cols[k][0][i] * 100)}% ({cols[k][1][i]})</td>" for k in ("PRWR", "RSWR", "PBWR", "RBWR"))
        rows += f"<tr><td>{n}</td>{cells}</tr>"
    table = f"<table><thead><tr><th>Team</th><th>PRWR</th><th>RSWR</th><th>PBWR</th><th>RBWR</th></tr></thead><tbody>{rows}</tbody></table>"
    decoy = "<table><thead><tr><th>Rank</th><th>Name</th><th>Team</th><th>Wins</th><th>Plays</th><th>PRWR</th><th>DT%</th></tr></thead><tbody><tr><td>1</td><td>A Player</td><td>MIA</td><td>46</td><td>147</td><td>31%</td><td>35%</td></tr></tbody></table>"
    html = (f"<html><head><title>{season} NFL pass rush, run stop, blocking win rate rankings - ESPN</title><script>var x='Last updated: Through Week 99 games'</script></head><body>"
            f"<h1>{season} NFL pass rush, run stop, blocking win rate rankings</h1>"
            + (f"<p><em>Last updated: Through Week {week} games, Dec. 1 at 10 a.m. ET</em></p>" if stamp else "")
            + decoy + ("" if drop_table else table) + "</body></html>")
    return mutate(html) if mutate else html


def fake_snap(week, ol_pbwr_by_team=None):
    teams = {t: dict(ol_pbwr=0.5, ol_rbwr=0.7, dl_prwr=0.5, dl_rswr=0.3) for t in TEAMS}
    for t, v in (ol_pbwr_by_team or {}).items():
        teams[t]["ol_pbwr"] = v
    return dict(season=2026, asof_week=week, teams=teams)


def gz_csv(df):
    return gzip.compress(df.to_csv(index=False).encode())


def parquet_bytes(df):
    b = io.BytesIO()
    df.to_parquet(b)
    return b.getvalue()


def ngs_df(kind, n_weeks=6, season=2026, players=("00-0000001", "00-0000002"), seed=1, agg_row=True, extra=None):
    rng = np.random.default_rng(seed)
    rows = []
    for p in players:
        for w in range(1, n_weeks + 1):
            if kind == "rush":
                rows.append(dict(season=season, season_type="REG", week=w, player_gsis_id=p, team_abbr="KC", rush_attempts=10 + w,
                                 rush_yards_over_expected_per_att=float(rng.normal(0, 1)), percent_attempts_gte_eight_defenders=float(rng.uniform(5, 40)),
                                 avg_time_to_los=float(rng.uniform(2.3, 3.2))))
            else:
                rows.append(dict(season=season, season_type="REG", week=w, player_gsis_id=p, team_abbr="KC", targets=5 + w, receptions=3 + w,
                                 avg_separation=float(rng.uniform(2, 4)), avg_cushion=float(rng.uniform(4, 8)),
                                 avg_yac_above_expectation=float(rng.normal(0, 1)), percent_share_of_intended_air_yards=float(rng.uniform(5, 35))))
        if agg_row:
            r = dict(rows[-1]); r["week"] = 0; r["season_type"] = "REG"
            rows.append(r)
    df = pd.DataFrame(rows)
    return df if extra is None else extra(df)


def participation_df(season=2025, per_team=120, seed=3):
    rng = np.random.default_rng(seed)
    pers = ["1 C, 2 G, 1 QB, 1 RB, 2 T, 1 TE, 3 WR", "1 C, 2 G, 1 QB, 1 RB, 2 T, 2 TE, 2 WR", "1 C, 1 FB, 2 G, 1 QB, 1 RB, 2 T, 1 TE, 2 WR",
            "1 C, 2 G, 1 QB, 2 RB, 2 T, 1 TE, 2 WR"]
    rows = []
    for gi in range(0, len(TEAMS) - 1, 2):
        a, b = TEAMS[gi], TEAMS[gi + 1]
        for wk in range(1, 3):
            gid = f"{season}_{wk:02d}_{a}_{b}"
            for off in (a, b):
                for _ in range(per_team // 2):
                    cov = rng.choice(["COVER_3", "COVER_4", "COVER_1", "COVER_2", None], p=[.3, .15, .2, .15, .2])
                    rows.append(dict(nflverse_game_id=gid, possession_team=off, offense_personnel=rng.choice(pers, p=[.6, .25, .05, .1]),
                                     number_of_pass_rushers=float(rng.choice([3, 4, 5, 6])) if cov else 0.0, defense_coverage_type=cov,
                                     defense_man_zone_type=("MAN_COVERAGE" if cov in ("COVER_1",) else "ZONE_COVERAGE") if cov else ""))
    return pd.DataFrame(rows)


def sleeper_players(n=600, with_market=True):
    obj = {}
    for i in range(n):
        p = dict(player_id=str(i), sport="nfl", team="KC" if i % 3 else "LAR", position=["QB", "RB", "WR", "TE", "LB"][i % 5], status="Active",
                 full_name=f"Player {i}", gsis_id=(f" 00-{i:07d}" if i % 4 == 0 else None), espn_id=1000 + i,
                 injury_status="Questionable" if i % 50 == 0 else None, injury_body_part="Hamstring" if i % 50 == 0 else None,
                 injury_notes="free text", search_rank=5, hashtag="#x", birth_date="1999-01-01")
        if with_market:
            p.update(kalshi_id=f"K{i}", oddsjam_id=f"O{i}")
        obj[str(i)] = p
    return obj


def sleeper_proj(players):
    out = []
    for i in (0, 1, 2, 3, 10):
        out.append(dict(player_id=str(i), team="KC", week=13, season="2026", company="rotowire", game_id="x",
                        stats=dict(gp=1.0, rec_tgt=6.1, rec=4.2, rec_yd=51.0, pts_ppr=12.0, adp_dd_ppr=30.0, pos_adp_dd_ppr=5.0, fgm=0.0)))
    out.append(dict(player_id="11", team="KC", stats=dict(gp=1.0)))
    return out


class Opener:
    """Fake HTTP: serves bytes by URL substring, records every call."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, url, timeout):
        self.calls.append(url)
        for k, v in self.routes.items():
            if k in url:
                if isinstance(v, Exception):
                    raise v
                return v() if callable(v) else v
        raise FS.FetchError(f"HTTP 404 {url}")


def fetcher(routes, **kw):
    return FS.Fetcher(opener=Opener(routes), sleep=lambda s: None, clock=lambda: 1e6, **kw)


# ------------------------------------------------------------------------------------------------------------ URL + fetch
def test_url_allowlist_accepts_only_football_assets():
    ok = [FS.ngs_url("rush"), FS.ngs_url("rec"), FS.ESPN_TRENCH_URL, FS.SHARP_PERSONNEL_URL, FS.SHARP_COVERAGE_URL,
          FS.SLEEPER_PLAYERS_URL, FS.SLEEPER_PROJ_URL.format(season=2026, week=13),
          FS.participation_url(2025)] + [FS.sdv_url(k, 2026) for k in FS.SDV_ASSETS]
    for u in ok:
        assert FS.check_url(u) == u
    bad = ["http://github.com/nflverse/nflverse-data/releases/download/x/y.csv",
           "https://api.github.com/repos/sportsdataverse/sportsdataverse-data/releases",   # unauthenticated listing is never used
           "https://github.com/someone/else/releases/download/a/b.csv",
           "https://www.espn.com/nfl/odds", "https://api.sleeper.app/v1/user/abc",
           "https://www.sharpfootballanalysis.com/stats-nfl/nfl-odds/",
           "https://www.sharpfootballanalysis.com/betting/",
           "https://evil.example.com/x", "https://github.com/nflverse/nflverse-data/releases/download/betting_odds/spread_lines.csv"]
    for u in bad:
        with pytest.raises(FS.FetchError):
            FS.check_url(u)


def test_sdv_urls_are_direct_assets():
    assert FS.sdv_url("depthcharts", 2026) == "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nfl_depthcharts/depthcharts_2026.parquet"
    assert FS.sdv_url("pass_rushers", 2025).endswith("/nfl_ngs_gamecenter_pass_rushers/ngs_gamecenter_pass_rushers_2025.parquet")
    assert "api.github.com" not in " ".join(FS.sdv_url(k, 2026) for k in FS.SDV_ASSETS)


def test_fetcher_polite_interval_retry_and_no_retry_on_404():
    t = {"now": 100.0}
    slept = []

    def clock():
        return t["now"]

    def sleep(s):
        slept.append(s)
        t["now"] += s

    n = {"c": 0}

    def flaky(url, timeout):
        n["c"] += 1
        if n["c"] < 3:
            raise OSError("boom")
        return b"ok"

    f = FS.Fetcher(opener=flaky, sleep=sleep, clock=clock, min_interval=1.0, retries=2)
    assert f.get(FS.SLEEPER_PLAYERS_URL) == b"ok" and n["c"] == 3 and slept
    slept.clear()
    f2 = FS.Fetcher(opener=lambda u, to: b"x", sleep=sleep, clock=clock, min_interval=1.0)
    f2.get(FS.ngs_url("rush"))
    f2.get(FS.ngs_url("rec"))
    assert sum(slept) >= 1.0 - 1e-9  # second request to the same host waited
    calls = {"n": 0}

    def gone(url, timeout):
        calls["n"] += 1
        raise FS.FetchError("HTTP 404")

    with pytest.raises(FS.FetchError):
        FS.Fetcher(opener=gone, sleep=sleep, clock=clock).get(FS.ngs_url("rush"))
    assert calls["n"] == 1
    with pytest.raises(FS.FetchError):
        FS.Fetcher(opener=lambda u, to: b"x" * 50, max_bytes=10, sleep=sleep, clock=clock).get(FS.ngs_url("rush"))
    with pytest.raises(FS.FetchError):
        FS.Fetcher(opener=lambda u, to: b"", sleep=sleep, clock=clock).get(FS.ngs_url("rush"))
    with pytest.raises(FS.FetchError):  # exhausted retries
        FS.Fetcher(opener=lambda u, to: (_ for _ in ()).throw(OSError("net")), sleep=sleep, clock=clock, retries=1).get(FS.ngs_url("rush"))


def test_sleeper_players_fetched_at_most_once_per_run():
    body = json.dumps(sleeper_players()).encode()
    op = Opener({"/v1/players/nfl": body, "/projections/nfl/2026/13": json.dumps(sleeper_proj(None)).encode()})
    f = FS.Fetcher(opener=op, sleep=lambda s: None, clock=lambda: 1e6)
    st = FS.Status()
    for _ in range(4):
        FS.fetch_sleeper_players(f, st)
    FS.sleeper_context(f, 2026, 13, st)
    FS.sleeper_context(f, 2026, 14, st)
    assert sum(1 for c in op.calls if c.endswith("/v1/players/nfl")) == 1


# ----------------------------------------------------------------------------------------------------- no-market guard
def test_market_key_detection_and_our_names_are_clean():
    for k in ("kalshi_id", "oddsjam_id", "spread_line", "total_line", "over_odds", "moneyline", "vegas_wp", "implied_total", "pickcenter",
              "draftkings_line", "bets_pct", "handle_pct", "sportsbook"):
        assert FS.is_market_key(k), k
    names = (FS.ALL_FEATS + list(FS.SLEEPER_PLAYER_KEEP) + list(FS.SLEEPER_PROJ_KEEP) + [c for v in FS.NGS_RUSH_MAP.values() for c in v]
             + [c for v in FS.NGS_REC_MAP.values() for c in v] + list(FS.TRENCH_MAP.values()) + list(FS.TRENCH_MAP))
    assert [n for n in names if FS.is_market_key(n)] == []
    with pytest.raises(ValueError):
        FS.assert_no_market(pd.DataFrame({"home_spread": [1]}))
    assert not FS.is_market_key("avg_time_to_los")


def test_every_loader_rejects_a_market_column():
    df = ngs_df("rush")
    df["spread_line"] = 3.5
    out = FS.load_ngs_extra(gz_csv(df), "rush")  # not selected, so it never enters the frame
    assert "spread_line" not in out.columns
    d = pd.DataFrame(dict(def_pos_team=["Kansas City Chiefs"], season=[2026], week=[1], season_type=[2], havoc_total_rate=[0.1]))
    assert "odds" not in FS.load_sdv_adv_defensive(parquet_bytes(d.assign(odds=1))).columns


def test_free_sources_module_has_no_hit_rate_gate_and_no_market_urls():
    text = (ROOT / "football" / "free_sources.py").read_text().lower()
    assert not re.search(r"hit[ _-]?rate|target_rate|hit_gate", text)
    urls = re.findall(r"https?://[^\s\"')]+", text)
    assert urls and all(not re.search(r"odds|spread|kalshi|betting|sportsbook|pickcenter", u) for u in urls)


# ----------------------------------------------------------------------------------------------------- ESPN trench parser
def test_parse_espn_trench_ok():
    r = FS.parse_espn_trench(espn_html(week=12), expect_season=2026)
    assert r["season"] == 2026 and r["asof_week"] == 12 and len(r["teams"]) == 32
    t = r["teams"]["LA"]
    assert set(t) == {"ol_pbwr", "ol_rbwr", "dl_prwr", "dl_rswr"} and all(0 < v < 1 for v in t.values())
    assert "WAS" in r["teams"] and "LV" in r["teams"] and "LAC" in r["teams"]


@pytest.mark.parametrize("label,kw,mut", [
    ("no table", dict(drop_table=True), None),
    ("no stamp", dict(stamp=False), None),
    ("wrong season", dict(season=2025), None),
    ("dup rank", dict(rank_dup=True), None),
    ("31 teams", dict(teams=[NAME_OF[t] for t in TEAMS[:31]]), None),
    ("unknown team", dict(teams=["Springfield Isotopes"] + [NAME_OF[t] for t in TEAMS[1:]]), None),
    ("bad cell", {}, lambda h: re.sub(r"(<tr><td>Arizona Cardinals</td><td>)\d+%", r"\1ab%", h)),
    ("implausible", {}, lambda h: re.sub(r"<td>\d+% \((\d+)\)</td>", lambda m: f"<td>3% ({m.group(1)})</td>", h)),
    ("ragged", {}, lambda h: h.replace("<tr><td>Kansas City Chiefs</td>", "<tr><td>Kansas City Chiefs</td><td>x</td>", 1)),
    ("not html", {}, lambda h: "<html>Access Denied</html>"),
])
def test_parse_espn_trench_rejects_drift(label, kw, mut):
    html = espn_html(**kw, mutate=mut) if mut else espn_html(**kw)
    with pytest.raises(FS.SchemaError):
        FS.parse_espn_trench(html, expect_season=2026)


def test_espn_script_text_is_not_parsed_as_the_stamp():
    # the decoy <script> says "Through Week 99"; the real stamp is week 12
    assert FS.parse_espn_trench(espn_html(week=12), 2026)["asof_week"] == 12


def test_seed_snapshot_is_valid_and_football_only():
    seed = json.load(open(ROOT / "football" / "data" / "espn_trench_2026.json"))
    h = FS.history_merge(seed)
    assert "12" in h["2026"] and len(h["2026"]["12"]["teams"]) == 32
    FS._scan_keys(seed)


def test_trench_should_fetch_only_when_stale():
    h = FS.history_add({}, fake_snap(12))
    assert FS.trench_should_fetch({}, 2026, 13)
    assert not FS.trench_should_fetch(h, 2026, 13)      # have through week 12 for week 13
    assert FS.trench_should_fetch(h, 2026, 14)
    assert FS.trench_should_fetch(h, 2027, 1)


def test_history_merge_drops_invalid_and_later_wins():
    a = FS.history_add({}, fake_snap(10))
    b = {"2026": {"10": {"teams": {"KC": {}}}, "11": FS.history_add({}, fake_snap(11))["2026"]["11"]}}
    m = FS.history_merge(a, b)
    assert sorted(m["2026"]) == ["10", "11"] and len(m["2026"]["10"]["teams"]) == 32
    assert FS.history_merge(None, {}) == {}


def test_trench_features_walk_forward_strictly_earlier_snapshot():
    TG = make_tg(seasons=(2026,), weeks=range(10, 15))
    h = FS.history_merge(FS.history_add({}, fake_snap(11, {"KC": 0.80})), FS.history_add({}, fake_snap(13, {"KC": 0.30})))
    out = FS.trench_features(TG, h)
    kc = TG.team == "KC"

    def val(week):
        return out.loc[kc & (TG.week == week), "ol_pbwr"].iloc[0]
    assert np.isnan(val(10)) and np.isnan(val(11))        # no snapshot through an earlier week; the week-11 snapshot is not used for week 11
    assert val(12) > 0.2 and val(13) > 0.2                  # snapshot through week 11 (KC 0.80 vs mean ~0.51)
    assert val(14) < -0.1                                   # week-13 snapshot only from week 14
    # the opponent-front features come from the opponent row
    la = TG[(TG.team == "LA") & (TG.week == 12)].index[0]
    assert abs(out.loc[la, "opp_dl_prwr"]) < 1e-9 and out.loc[la, "ol_pbwr"] == pytest.approx(0.5 - np.mean([0.5] * 31 + [0.80]))


def test_trench_features_ignore_snapshot_from_other_season_and_empty_history():
    TG = make_tg(seasons=(2027,), weeks=range(1, 4))
    out = FS.trench_features(TG, FS.history_add({}, fake_snap(12)))
    assert out.isna().all().all()
    assert FS.trench_features(TG, None).isna().all().all()


# ---------------------------------------------------------------------------------------------------------------- NGS
def test_load_ngs_extra_filters_week0_postseason_and_validates():
    for kind in ("rush", "rec"):
        df = ngs_df(kind)
        df.loc[0, "season_type"] = "POST"
        out = FS.load_ngs_extra(gz_csv(df), kind)
        assert (out.week >= 1).all() and len(out) == 2 * 6 - 1      # week-0 aggregates and the POST row are gone
        assert out.gkey.min() == 2026 * 100 + 1 and "season_type" not in out.columns
        assert FS.load_ngs_extra(parquet_bytes(ngs_df(kind)), kind).shape[0] == FS.load_ngs_extra(gz_csv(ngs_df(kind)), kind).shape[0]
    bad = ngs_df("rush").drop(columns=["avg_time_to_los"])
    with pytest.raises(FS.SchemaError):
        FS.load_ngs_extra(gz_csv(bad), "rush")
    with pytest.raises(FS.SchemaError):
        FS.load_ngs_extra(gz_csv(ngs_df("rush", n_weeks=1, extra=lambda d: d[d.week == 0])), "rush")
    wild = ngs_df("rec", extra=lambda d: d.assign(percent_share_of_intended_air_yards=250.0))
    out = FS.load_ngs_extra(gz_csv(wild), "rec")
    assert out.percent_share_of_intended_air_yards.isna().all()      # out-of-range percentages become missing, not trusted


def test_load_ngs_week0_aggregate_rows_never_reach_features():
    df = ngs_df("rush", agg_row=True)
    out = FS.load_ngs_extra(gz_csv(df), "rush")
    assert out.week.min() == 1
    assert len(out) == 2 * 6


# ----------------------------------------------------------------------------------------------------- walk-forward core
def _events():
    return pd.DataFrame(dict(pid=["a", "a", "a", "b", "b"], gkey=[202601, 202602, 202604, 202601, 202603], v=[1.0, 3.0, 9.0, -2.0, 4.0], n=[10.0, 10.0, 10.0, 10.0, 10.0]))


def test_walkforward_dev_formula_and_first_week_is_zero():
    q = pd.DataFrame(dict(pid=["a", "a", "a", "a", "b", "c"], gkey=[202601, 202602, 202603, 202605, 202604, 202604]))
    out = FS.walkforward_dev(_events(), "pid", "v", "n", q, "pid", k=10.0)
    assert out.iloc[0] == 0.0                                              # nothing strictly earlier than the first event
    # week 2 for a: only gkey 202601 is earlier. League of earlier events (< 202602): a(1.0), b(-2.0) -> mean -0.5
    assert out.iloc[1] == pytest.approx((1.0 * 10 + 10 * -0.5) / 20 - -0.5)
    # week 3 for a: events 202601 and 202602 (mean 2.0); league earlier than 202603 = a1,a3,b-2 -> (1+3-2)/3
    lg = (1 + 3 - 2) / 3
    assert out.iloc[2] == pytest.approx(((1 * 10 + 3 * 10) + 10 * lg) / (20 + 10) - lg)
    assert out.iloc[5] == 0.0                                              # unknown key -> neutral 0


def test_walkforward_dev_has_no_lookahead():
    ev = _events()
    q = pd.DataFrame(dict(pid=["a", "b", "a"], gkey=[202603, 202603, 202604]))
    base = FS.walkforward_dev(ev, "pid", "v", "n", q, "pid", k=10.0)
    mutated = ev.copy()
    mutated.loc[mutated.gkey >= 202604, "v"] = 1e6          # events at/after the later query
    mutated.loc[len(mutated)] = ["a", 202605, 1e9, 10.0]    # a brand-new future event
    again = FS.walkforward_dev(mutated, "pid", "v", "n", q, "pid", k=10.0)
    assert again.iloc[0] == base.iloc[0] and again.iloc[1] == base.iloc[1]   # queries at 202603 cannot see 202604+
    same = ev.copy()
    same.loc[same.gkey == 202603, "v"] = 1e6                  # an event in the SAME gkey as the query is excluded too
    assert FS.walkforward_dev(same, "pid", "v", "n", q.iloc[[1]], "pid", k=10.0).iloc[0] == FS.walkforward_dev(ev, "pid", "v", "n", q.iloc[[1]], "pid", k=10.0).iloc[0]


def test_walkforward_dev_empty_and_zero_weight():
    q = pd.DataFrame(dict(pid=["a"], gkey=[202610]))
    assert FS.walkforward_dev(_events().iloc[0:0], "pid", "v", "n", q, "pid").iloc[0] == 0.0
    z = _events().assign(n=0.0)
    assert FS.walkforward_dev(z, "pid", "v", "n", q, "pid").iloc[0] == 0.0
    assert len(FS.walkforward_dev(_events(), "pid", "v", "n", q.iloc[0:0], "pid")) == 0


def test_prior_dev_team_matches_formula_and_has_no_lookahead():
    TG = make_tg(seasons=(2026,), weeks=range(1, 7))
    rng = np.random.default_rng(0)
    TG["_v"] = rng.normal(0.4, 0.1, len(TG))
    d1 = FS.prior_dev_team(TG, "_v", k=3.0)
    assert d1[TG.week == 1].isna().all()                      # week 1: no earlier data -> NaN (gated to 0 later), never the full-sample mean
    t2 = TG[(TG.team == "KC") & (TG.week == 2)].index[0]
    prev = TG[(TG.team == "KC") & (TG.week == 1)]["_v"].iloc[0]
    lg = TG[TG.week == 1]["_v"].mean()
    assert d1[t2] == pytest.approx((prev + 3 * lg) / (1 + 3) - lg)
    TG2 = TG.copy()
    TG2.loc[TG2.week >= 5, "_v"] = 99.0
    d2 = FS.prior_dev_team(TG2, "_v", k=3.0)
    assert d1[TG.week <= 5].fillna(-9).equals(d2[TG.week <= 5].fillna(-9))         # rows through week 5 cannot see week-5+ values (week 5 sees only <= 4)


def test_prior_dev_team_handles_missing_games():
    TG = make_tg(seasons=(2026,), weeks=range(1, 5))
    TG["_v"] = np.nan
    assert FS.prior_dev_team(TG, "_v").isna().all()


# --------------------------------------------------------------------------------------------------------- player features
def test_player_features_eligibility_and_walk_forward():
    data = {"ngs_rush": FS.load_ngs_extra(gz_csv(ngs_df("rush")), "rush"), "ngs_rec": FS.load_ngs_extra(gz_csv(ngs_df("rec")), "rec")}
    A = pd.DataFrame(dict(gsis=["00-0000001"] * 3 + ["00-0000002"] + ["00-0000003"], position=["RB", "RB", "RB", "WR", "QB"],
                          gkey=[202603, 202607, 202601, 202604, 202604]))
    out, el = FS.player_features(A, data)
    assert out.loc[[0, 1, 2], "ngs_ryoe"].notna().all() and out.loc[3:, "ngs_ryoe"].isna().all()      # rushing feats: RB only (WR/QB stay NaN)
    assert out.loc[3, "ngs_sep"] != 0 and np.isnan(out.loc[4, "ngs_sep"])                           # receiving: WR yes, QB no
    assert out.loc[2, "ngs_ryoe"] == 0.0                                                             # first NGS week: nothing earlier -> neutral
    assert not el["ngs_ryoe"][3] and el["ngs_sep"][3]
    # perturb the future (weeks >= 3 of the rushing file): the week-3 row must not change
    d2 = {k: v.copy() for k, v in data.items()}
    d2["ngs_rush"].loc[d2["ngs_rush"].gkey >= 202603, "rush_yards_over_expected_per_att"] = 77.0
    out2, _ = FS.player_features(A, d2)
    assert out2.loc[0, "ngs_ryoe"] == out.loc[0, "ngs_ryoe"] and out2.loc[2, "ngs_ryoe"] == out.loc[2, "ngs_ryoe"]
    assert out2.loc[1, "ngs_ryoe"] != out.loc[1, "ngs_ryoe"]                                         # week 7 legitimately sees weeks 3-6


def test_player_features_missing_feeds_are_nan_not_errors():
    A = pd.DataFrame(dict(gsis=["x"], position=["WR"], gkey=[202605]))
    out, el = FS.player_features(A, {})
    assert out.isna().all().all() and set(out.columns) == set(FS.PLAYER_FEATS)


def test_player_usage_features_use_id_map_and_earlier_weeks():
    pu = pd.DataFrame(dict(player_id=["11"] * 4 + ["12"] * 4, season=2026, week=[1, 2, 3, 4] * 2, third_down_opportunities=[4.0] * 8,
                           third_down_over_expected=[1.0, 1.0, 5.0, 5.0] + [-3.0] * 4, rz_touches=[2.0] * 8,
                           rz_touchdowns=[1.0, 0.0, 2.0, 2.0] + [0.0] * 4))
    pu["gkey"] = (pu.season * 100 + pu.week).astype("int64")
    A = pd.DataFrame(dict(gsis=["00-1"] * 3, position=["WR"] * 3, gkey=[202603, 202605, 202601]))
    out, _ = FS.player_features(A, {"adv_player_usage": pu}, id_map={"11": "00-1", "12": "00-2"})
    assert out.loc[2, "pu_3d_oe"] == 0.0 and out.loc[0, "pu_3d_oe"] != 0
    out2, _ = FS.player_features(A, {"adv_player_usage": pu.assign(third_down_over_expected=lambda d: np.where(d.week >= 3, 99.0, d.third_down_over_expected))}, id_map={"11": "00-1", "12": "00-2"})
    assert out2.loc[0, "pu_3d_oe"] == out.loc[0, "pu_3d_oe"]
    assert FS.player_features(A, {"adv_player_usage": pu}, id_map=None)[0]["pu_3d_oe"].isna().all()   # no ESPN->gsis map: stays missing


# ------------------------------------------------------------------------------------------------------------ coverage gate
def test_coverage_gate_zeroes_sparse_features_everywhere_and_fills_dense_ones():
    df = pd.DataFrame(dict(a=[np.nan] * 8 + [0.3, -0.2], b=[0.1, np.nan, 0.2, 0.3, np.nan, 0.1, 0.4, 0.5, 0.6, 0.2]))
    done = np.array([True] * 9 + [False])
    rep = FS.coverage_gate(df, ["a", "b", "c"], done, min_cov=0.5, min_rows=1)
    assert not rep["a"]["active"] and (df["a"] == 0).all()                  # 1/9 non-NaN -> inert on every row (no spurious z-scores)
    assert rep["b"]["active"] and df["b"].notna().all() and df.loc[1, "b"] == 0.0
    assert not rep["c"]["active"] and (df["c"] == 0).all()                  # absent feature is created as neutral 0
    assert rep["a"]["coverage"] == pytest.approx(1 / 9, abs=1e-3)


def test_coverage_gate_respects_eligibility_masks():
    df = pd.DataFrame(dict(f=[0.5, 0.4, np.nan, np.nan]))
    elig = {"f": np.array([True, True, False, False])}
    rep = FS.coverage_gate(df, ["f"], np.ones(4, bool), eligible=elig, min_rows=1)
    assert rep["f"]["active"] and rep["f"]["rows"] == 2 and list(df.f) == [0.5, 0.4, 0.0, 0.0]


# ---------------------------------------------------------------------------------------------------------- SDV loaders
def adv_def_df(weeks=range(1, 7), season=2026):
    rows = [dict(def_pos_team=NAME_OF[t], season=season, week=w, season_type=2, havoc_total_rate=0.10 + 0.01 * i + 0.001 * w)
            for i, t in enumerate(["KC", "LA", "BUF", "MIA", "SF", "SEA", "DAL", "PHI"]) for w in weeks]
    return pd.DataFrame(rows)


def test_sdv_loaders_validate_schema_and_normalize_teams():
    d = FS.load_sdv_adv_defensive(parquet_bytes(adv_def_df()))
    assert set(d.team) == {"KC", "LA", "BUF", "MIA", "SF", "SEA", "DAL", "PHI"} and (d.week >= 1).all()
    pre = adv_def_df().assign(season_type=1)
    assert FS.load_sdv_adv_defensive(parquet_bytes(pd.concat([adv_def_df(), pre]))).shape[0] == len(adv_def_df())   # preseason dropped
    with pytest.raises(FS.SchemaError):
        FS.load_sdv_adv_defensive(parquet_bytes(adv_def_df().drop(columns=["havoc_total_rate"])))
    with pytest.raises(FS.SchemaError):
        FS.load_sdv_adv_defensive(parquet_bytes(adv_def_df().assign(def_pos_team="Not A Team")))
    sit = pd.DataFrame(dict(pos_team=[NAME_OF["KC"]], season=2026, week=1, season_type=2, EPA_success_rate_third=1.5, EPA_success_rate_rz=0.4))
    assert FS.load_sdv_adv_situational(parquet_bytes(sit)).EPA_success_rate_third.iloc[0] == 1.0     # clipped to a valid rate


def test_pass_rusher_loader_maps_side_to_defending_team():
    df = pd.DataFrame(dict(season=2026, season_type=["REG", "REG", "PRE"], week=[1, 1, 0], home_team_abbr="SEA", visitor_team_abbr="NE",
                           side=["home", "visitor", "home"], blitz_count=[10, 4, 99], avg_separation_to_qb=[5.0, 4.0, 9.0],
                           league_average_separation_to_qb=4.5))
    g = FS.load_sdv_pass_rushers(parquet_bytes(df))
    r = g.set_index("team")
    assert r.loc["SEA", "blitz_sum"] == 10 and r.loc["NE", "blitz_sum"] == 4 and r.loc["SEA", "qbsep"] == pytest.approx(0.5)
    with pytest.raises(FS.SchemaError):
        FS.load_sdv_pass_rushers(parquet_bytes(df.drop(columns=["side"])))


def test_depthchart_loader_and_front_is_pre_kickoff():
    TG = make_tg(seasons=(2026,), weeks=[5, 6])
    # kickoff is 13:00 ET = 18:00Z (EST) or 17:00Z (EDT); use snapshots at 04:00Z same day (before) and the next morning (after)
    gd = TG.loc[(TG.team == "KC") & (TG.week == 5), "gameday"].iloc[0]
    day = pd.Timestamp(gd, tz="UTC")
    rows = []
    for ts, g in ((day - pd.Timedelta(hours=20), "Base 4-3 D"), (day + pd.Timedelta(hours=1), "Base 4-3 D"), (day + pd.Timedelta(hours=22), "Base 3-4 D")):
        rows.append(dict(as_of_date=str(ts.date()), season=2026, team_abbreviation="KC", group_name=g, espn_timestamp=ts.strftime("%Y-%m-%dT%H:%M:%SZ")))
        rows.append(dict(as_of_date=str(ts.date()), season=2026, team_abbreviation="KC", group_name="Nickel D", espn_timestamp=ts.strftime("%Y-%m-%dT%H:%M:%SZ")))
        rows.append(dict(as_of_date=str(ts.date()), season=2026, team_abbreviation="LA", group_name="Base 3-4 D", espn_timestamp=ts.strftime("%Y-%m-%dT%H:%M:%SZ")))
    dc = FS.load_sdv_depthcharts(parquet_bytes(pd.DataFrame(rows)))
    fr = FS.front_series(dc, TG)
    kc5 = fr[(TG.team == "KC") & (TG.week == 5)].iloc[0]
    assert kc5 == 0.0                                            # the 3-4 snapshot (day + 22h) is AFTER kickoff and must not be used
    la5 = fr[(TG.team == "LA") & (TG.week == 5)].iloc[0]
    assert la5 == 1.0
    assert np.isnan(fr[(TG.team == "BUF")]).all()                 # no depth chart for the team -> NaN
    # without an espn_timestamp the snapshot is treated as end-of-day (conservative)
    rows2 = [dict(as_of_date=str(day.date()), season=2026, team_abbreviation="KC", group_name="Base 3-4 D")]
    dc2 = FS.load_sdv_depthcharts(parquet_bytes(pd.DataFrame(rows2)))
    assert np.isnan(FS.front_series(dc2, TG)[(TG.team == "KC") & (TG.week == 5)].iloc[0])
    with pytest.raises(FS.SchemaError):
        FS.load_sdv_depthcharts(parquet_bytes(pd.DataFrame(dict(as_of_date=["2026-01-01"], season=2026, team_abbreviation=["ZZZ"], group_name=["x"]))))


def test_sdv_team_features_walk_forward_and_opponent_mapping():
    TG = make_tg(seasons=(2026,), weeks=range(1, 7))
    data = {"adv_defensive": FS.load_sdv_adv_defensive(parquet_bytes(adv_def_df()))}
    out = FS.sdv_team_features(TG, data)
    assert out.loc[TG.week == 1, "opp_havoc"].isna().all()
    assert out["opp_blitz_ngs"].isna().all() and out["sit_third"].isna().all()            # absent feeds stay NaN (gated to 0 later)
    # KC's opponent is LA; KC's opp_havoc must be LA's own defensive deviation
    row = TG[(TG.team == "KC") & (TG.week == 4)].index[0]
    la = TG[(TG.team == "LA") & (TG.week == 4)].index[0]
    own = FS.prior_dev_team(TG.assign(_v=FS.attach_team_game(TG, data["adv_defensive"], ["havoc_total_rate"])["havoc_total_rate"].values), "_v", k=3.0)
    assert out.loc[row, "opp_havoc"] == pytest.approx(own[la])
    d2 = data["adv_defensive"].copy()
    d2.loc[d2.week >= 5, "havoc_total_rate"] = 0.9
    out2 = FS.sdv_team_features(TG, {"adv_defensive": d2})
    assert out.loc[TG.week <= 5, "opp_havoc"].fillna(-9).equals(out2.loc[TG.week <= 5, "opp_havoc"].fillna(-9))


# --------------------------------------------------------------------------------------------------- participation priors
def test_parse_personnel_and_labels():
    assert FS.parse_personnel("1 C, 2 G, 1 QB, 1 RB, 2 T, 1 TE, 3 WR") == (1, 1, 3)
    assert FS.parse_personnel("1 C, 1 FB, 2 G, 1 QB, 1 RB, 2 T, 1 TE, 2 WR") == (2, 1, 2)    # FB counts as a back
    assert FS.parse_personnel(None) is None and FS.parse_personnel("garbage") is None and FS.parse_personnel("1 QB, 2 WR") is None
    assert FS.personnel_label(1, 1, 3) == "11" and FS.personnel_label(1, 2, 2) == "12" and FS.personnel_label(2, 1, 2) == "21"
    assert FS.personnel_label(0, 0, 5) == "other"


def test_build_participation_priors_rates_and_shrinkage():
    df = participation_df()
    p = FS.build_participation_priors(FS.load_participation(parquet_bytes(df)), 2025)
    assert p["season"] == 2025 and set(p["teams"]) == FS.NFL_TEAMS
    lg = p["league"]
    assert sum(lg[f"p{k}"] for k in FS.PERS_LABELS) == pytest.approx(1.0)
    assert 0.4 < lg["p11"] < 0.75 and 0.0 < lg["man"] < 1.0
    t = p["teams"]["KC"]
    raw = (df[df.possession_team == "KC"].offense_personnel == "1 C, 2 G, 1 QB, 1 RB, 2 T, 1 TE, 3 WR").mean()
    n = t["n_off"]
    assert t["p11"] == pytest.approx((raw * n + lg["p11"] * 150.0) / (n + 150.0), abs=0.02)      # shrunk toward the league
    assert abs(t["p11"] - lg["p11"]) <= abs(raw - lg["p11"]) + 1e-9
    with pytest.raises(FS.SchemaError):
        FS.build_participation_priors(FS.load_participation(parquet_bytes(df.iloc[:50])), 2025)
    with pytest.raises(FS.SchemaError):
        FS.load_participation(parquet_bytes(df.drop(columns=["defense_coverage_type"])))


def _priors(season, p11=0.6, cov3=0.3, man=0.3, teams=None, spread=0.1):
    t = {}
    for i, tm in enumerate(TEAMS):
        f = (i - 15.5) / 31.0 * spread
        t[tm] = dict(p11=p11 + f, p12=0.2 - f / 2, p21=0.06, wr_avg=2.5 + 5 * f, te_avg=1.3 - 3 * f, rb_avg=1.1, cov3=cov3 + f, cov4=0.1, man=man + f, rush5=0.27,
                     n_off=500, n_def=500)
    return dict(season=season, league=dict(p11=p11, p12=0.2, p21=0.06, wr_avg=2.5, te_avg=1.3, rb_avg=1.1, cov3=cov3, cov4=0.1, man=man, rush5=0.27), teams=t)


def _snap_counts(TG, wr=3.0):
    rows = []
    for _, r in TG.drop_duplicates(["team", "season", "week"]).iterrows():
        rows += [dict(team=r.team, season=r.season, week=r.week, position="WR", offense_pct=wr / 3)] * 3
        rows += [dict(team=r.team, season=r.season, week=r.week, position="TE", offense_pct=0.5)] * 2
        rows += [dict(team=r.team, season=r.season, week=r.week, position="RB", offense_pct=0.8)]
    return pd.DataFrame(rows)


def test_prior_features_use_previous_season_and_decay_to_league():
    TG = make_tg(seasons=(2026,), weeks=range(1, 9))
    pri = {2025: _priors(2025)}
    out = FS.prior_features(TG, pri, snap=None)
    kc1 = TG[(TG.team == "KC") & (TG.week == 1)].index[0]
    kc_prior = pri[2025]["teams"]["KC"]["p11"] - pri[2025]["league"]["p11"]
    assert out.loc[kc1, "pers11"] == pytest.approx(kc_prior)                 # week 1 = pure prior
    # defense: KC faces LA; opp_man = LA's prior decayed by n earlier games (LA's), with no live proxy
    kc = TG[(TG.team == "KC")].sort_values("gkey")
    m1 = out.loc[kc.index[0], "opp_man"]
    la_prior = pri[2025]["teams"]["LA"]["man"] - pri[2025]["league"]["man"]
    assert m1 == pytest.approx(la_prior)
    vals = out.loc[kc.index, "opp_man"].abs().values
    assert vals[-1] < vals[0] * 0.5                                           # decays toward the league as games accumulate
    assert out.loc[kc.index[-1], "opp_man"] == pytest.approx(6.0 * la_prior / (6.0 + 7))
    assert FS.prior_features(TG, {2023: _priors(2023)}).isna().all().all()    # only season - 1 is ever read
    assert FS.prior_features(TG, None).isna().all().all()


def test_prior_features_blend_live_proxy_and_never_read_the_future():
    TG = make_tg(seasons=(2026,), weeks=range(1, 9))
    pri = {2025: _priors(2025)}
    sn = _snap_counts(TG, wr=3.0)
    base = FS.prior_features(TG, pri, snap=sn)
    sn2 = sn.copy()
    sn2.loc[sn2.week >= 5, "offense_pct"] = 0.99          # rewrite live snap counts from week 5 on
    again = FS.prior_features(TG, pri, snap=sn2)
    early = TG.week <= 5
    assert np.allclose(base.loc[early].fillna(-9).values, again.loc[early].fillna(-9).values)   # week-5 row sees only weeks <= 4
    assert not np.allclose(base.loc[TG.week == 8, "pers11"].values, again.loc[TG.week == 8, "pers11"].values)
    # changing the CURRENT season's priors entry (key 2026) or a later one has no effect
    alt = FS.prior_features(TG, {**pri, 2026: _priors(2026, p11=0.9)}, snap=sn)
    assert np.allclose(alt.fillna(-9).values, base.fillna(-9).values)


def test_prior_features_live_proxy_math_for_one_row():
    TG = make_tg(seasons=(2026,), weeks=range(1, 4))
    pri = {2025: _priors(2025)}
    sn = _snap_counts(TG, wr=3.0)
    out = FS.prior_features(TG, pri, snap=sn)
    fit = FS.fit_proxy(pri[2025], "wr_avg", "p11")
    live = float(np.clip(fit[0] + fit[1] * 3.0, 0, 1))                        # snap-count WR on field is 3.0 each game
    i3 = TG[(TG.team == "KC") & (TG.week == 3)].index[0]
    pk = pri[2025]["teams"]["KC"]["p11"]
    assert out.loc[i3, "pers11"] == pytest.approx((6.0 * pk + 2 * live) / (6.0 + 2) - pri[2025]["league"]["p11"])


def test_fit_proxy_degenerate_returns_none():
    p = _priors(2025)
    for t in p["teams"].values():
        t["wr_avg"] = 2.5
    assert FS.fit_proxy(p, "wr_avg", "p11") is None


def test_team_features_is_fail_soft_and_complete():
    TG = make_tg(seasons=(2025, 2026), weeks=range(1, 5))
    out = FS.team_features(TG, {})
    assert list(out.columns) == FS.TEAM_FEATS and len(out) == len(TG) and out.isna().all().all()
    rep = FS.coverage_gate(out.copy(), FS.TEAM_FEATS, TG.pts.notna().values)
    assert all(not r["active"] for r in rep.values())
    full = FS.team_features(TG, dict(trench_history=FS.history_add({}, fake_snap(2)), priors={2025: _priors(2025)},
                                     adv_defensive=FS.load_sdv_adv_defensive(parquet_bytes(adv_def_df(season=2026)))), snap=_snap_counts(TG))
    assert list(full.columns) == FS.TEAM_FEATS and full["pers11"].notna().any() and full["opp_havoc"].notna().any()
    assert full.loc[TG.season == 2025, "pers11"].isna().all()               # no 2024 priors -> neutral for the 2025 rows


# --------------------------------------------------------------------------------------------- Sharp Football team tables
FIX_SHARP = ROOT / "tests" / "fixtures" / "sharp"


def _sharp_hist(kind, asof, **overrides):
    """32-team snapshot. overrides[team] updates that team's rates."""
    if kind == "personnel":
        base = dict(p11=0.50, p12=0.22, p13=0.10, p21=0.08, p22=0.04, p2te=0.34, p2rb=0.12, p3wr=0.52, plays=640)
        fields = FS.SHARP_PERS_FIELDS
    else:
        base = dict(man=0.18, zone=0.75, middle_closed=0.48, middle_open=0.48)
        fields = FS.SHARP_COV_FIELDS
    teams = {t: dict(base) for t in FS.NFL_TEAMS}
    for t, rec in overrides.items():
        teams[t].update(rec)
    league = {}
    for k in fields:
        if k == "plays":
            continue
        if kind == "personnel":
            w = sum(teams[t]["plays"] for t in teams)
            league[k] = sum(teams[t][k] * teams[t]["plays"] for t in teams) / w
        else:
            league[k] = sum(teams[t][k] for t in teams) / 32.0
    snap = dict(season=2026, asof_week=asof, updated="2026-12-01T12:15:48", teams=teams, league=league)
    return FS.history_add({}, snap)


def test_sharp_fixtures_match_the_dec_1_2026_team_tables():
    pers = FS.parse_sharp_personnel((FIX_SHARP / "offensive_personnel_2026.html").read_text(), expect_season=2026)
    cov = FS.parse_sharp_coverage((FIX_SHARP / "coverage_schemes_2026.html").read_text(), expect_season=2026)
    assert pers["updated"].startswith("2026-12-01") and cov["updated"].startswith("2026-12-01")
    assert set(pers["teams"]) == FS.NFL_TEAMS and set(cov["teams"]) == FS.NFL_TEAMS
    assert pers["teams"]["PHI"]["p11"] == pytest.approx(0.79)
    assert pers["teams"]["PHI"]["plays"] == 641
    assert pers["teams"]["KC"]["p12"] == pytest.approx(0.35) and pers["teams"]["LV"]["p2te"] == pytest.approx(0.61)
    assert pers["teams"]["LA"]["p13"] == pytest.approx(0.41)          # LAR Los Angeles Rams -> LA
    assert pers["teams"]["LAC"]["p21"] == pytest.approx(0.25)
    assert cov["teams"]["CLE"]["man"] == pytest.approx(0.427)
    assert cov["teams"]["MIN"]["zone"] == pytest.approx(0.861)
    assert cov["teams"]["KC"]["middle_closed"] == pytest.approx(0.400)
    assert cov["teams"]["KC"]["middle_open"] == pytest.approx(0.567)
    blob = json.dumps({"personnel": pers, "coverage": cov}).lower()
    for bad in ("odds", "spread", "moneyline", "betting", "sportsbook", "futures", "kalshi"):
        assert bad not in blob
    assert FS._filter_sharp_history(FS.history_add({}, FS.stamp_sharp_week(pers, 13)), "personnel")["2026"]["13"]["teams"]["PHI"]["plays"] == 641


def test_sharp_parser_strips_market_columns_and_rejects_drift():
    html = (FIX_SHARP / "offensive_personnel_2026.html").read_text()
    base = FS.parse_sharp_personnel(html, expect_season=2026)
    head = "<tr><th>#</th><th>Offense</th><th>11</th><th>12</th><th>13</th><th>21</th><th>22</th><th>2+ TE</th><th>2+ RB</th><th>3+ WR</th><th>Plays</th><th>Betting Odds</th><th>Opening Line</th></tr>"
    body = []
    names = {v: k for k, v in FS.TEAM_NAME_TO_ABBR.items()}
    for i, (ab, rec) in enumerate(sorted(base["teams"].items()), start=1):
        cells = [f"{rec['p11']*100:.0f}%", f"{rec['p12']*100:.0f}%", f"{rec['p13']*100:.0f}%", f"{rec['p21']*100:.0f}%",
                 f"{rec['p22']*100:.0f}%", f"{rec['p2te']*100:.0f}%", f"{rec['p2rb']*100:.0f}%", f"{rec['p3wr']*100:.0f}%", str(rec["plays"])]
        body.append("<tr><td>{}</td><td>{} {}</td>{}<td>-110</td><td>-3.5</td></tr>".format(i, ab, names[ab], "".join(f"<td>{c}</td>" for c in cells)))
    page = ("<html><body><h1>NFL Offensive Personnel Usage</h1><p>2026-12-01T12:15:48-05:00</p><p>2026 personnel grouping</p>"
            f"<table>{head}{''.join(body)}</table><p>This paragraph mentions betting and odds and must not be stored.</p></body></html>")
    parsed = FS.parse_sharp_personnel(page, expect_season=2026)
    assert parsed["teams"]["PHI"]["p11"] == pytest.approx(base["teams"]["PHI"]["p11"])
    stored = json.dumps(parsed).lower()
    assert "odds" not in stored and "line" not in stored and "-3.5" not in stored and "-110" not in stored
    with pytest.raises(FS.SchemaError):
        FS.parse_sharp_personnel(html, expect_season=2025)
    broken = html.replace("PHI Philadelphia Eagles", "NOT_A_TEAM Nowhere")
    with pytest.raises(FS.SchemaError):
        FS.parse_sharp_personnel(broken, expect_season=2026)
    with pytest.raises(FS.SchemaError):
        FS.parse_sharp_personnel("<html><p>no table</p></html>", expect_season=2026)
    cov = (FIX_SHARP / "coverage_schemes_2026.html").read_text().replace("2026-12-01T12:45:03-05:00", "")
    with pytest.raises(FS.SchemaError):
        FS.parse_sharp_coverage(cov, expect_season=2026)


def test_sharp_rates_apply_only_after_the_snapshot_and_never_to_earlier_seasons():
    TG = make_tg(seasons=(2025, 2026), weeks=range(1, 9))
    pri = {2025: _priors(2025)}
    base = FS.prior_features(TG, pri, snap=None)
    early = _sharp_hist("personnel", 3, KC=dict(p11=0.40, plays=640))
    late = _sharp_hist("personnel", 7, KC=dict(p11=0.90, plays=700))
    pers = FS.history_merge(early, late)
    cov = FS.history_merge(_sharp_hist("coverage", 3, LA=dict(man=0.70)), _sharp_hist("coverage", 7, LA=dict(man=0.05)))
    out = FS.apply_sharp_rates(base, TG, pri, {"personnel": pers, "coverage": cov})
    kc = TG.team == "KC"
    # week == asof is not readable; week 3 still the pure 2025 prior. Week 4 reads asof 3, not asof 7.
    assert out.loc[kc & (TG.season == 2026) & (TG.week == 3), "pers11"].iloc[0] == pytest.approx(base.loc[kc & (TG.season == 2026) & (TG.week == 3), "pers11"].iloc[0])
    week4 = out.loc[kc & (TG.season == 2026) & (TG.week == 4), "pers11"].iloc[0]
    week8 = out.loc[kc & (TG.season == 2026) & (TG.week == 8), "pers11"].iloc[0]
    snap4 = pers["2026"]["3"]
    snap8 = pers["2026"]["7"]
    lg4 = sum(t["p11"] * t["plays"] for t in snap4["teams"].values()) / sum(t["plays"] for t in snap4["teams"].values())
    lg8 = sum(t["p11"] * t["plays"] for t in snap8["teams"].values()) / sum(t["plays"] for t in snap8["teams"].values())
    pk, plg = pri[2025]["teams"]["KC"]["p11"], pri[2025]["league"]["p11"]
    assert week4 == pytest.approx(FS.sharp_deviation(0.40, 640, lg4, pk, plg))
    assert week8 == pytest.approx(FS.sharp_deviation(0.90, 700, lg8, pk, plg))
    assert week4 != pytest.approx(week8)
    # 2025 rows ignore the 2026 table entirely (no 2024 prior -> still missing)
    assert out.loc[TG.season == 2025, "pers11"].isna().all()
    assert out.loc[TG.season == 2025, "pers13"].isna().all()
    assert out.loc[(TG.season == 2026) & (TG.week <= 3), "pers13"].isna().all()
    assert out.loc[(TG.season == 2026) & (TG.week == 4), "pers13"].notna().all()
    # coverage is the opponent's rate: KC faces LA
    man4 = out.loc[kc & (TG.season == 2026) & (TG.week == 4), "opp_man"].iloc[0]
    la_man = cov["2026"]["3"]["teams"]["LA"]["man"]
    la_lg = sum(t["man"] for t in cov["2026"]["3"]["teams"].values()) / 32.0
    la_prior, man_lg = pri[2025]["teams"]["LA"]["man"], pri[2025]["league"]["man"]
    assert man4 == pytest.approx(FS.sharp_deviation(la_man, 640, la_lg, la_prior, man_lg))
    # Cover 3 stays on the participation prior even when Sharp is present
    assert out.loc[kc & (TG.season == 2026) & (TG.week == 8), "opp_cov3"].iloc[0] == pytest.approx(
        base.loc[kc & (TG.season == 2026) & (TG.week == 8), "opp_cov3"].iloc[0])
    bare = FS.apply_sharp_rates(base, TG, pri, None)
    assert np.allclose(bare[FS.PRIOR_FEATS].fillna(-9), base.fillna(-9)) and bare["pers13"].isna().all()


def test_sharp_blend_puts_the_live_rate_ahead_of_the_prior():
    # 640 plays vs k0=6: the Sharp deviation is almost the whole feature
    dev = FS.sharp_deviation(0.79, 640, 0.57, 0.40, 0.55)
    sharp_only = 0.79 - 0.57
    prior_only = 0.40 - 0.55
    assert dev == pytest.approx((640 * sharp_only + 6 * prior_only) / 646)
    assert abs(dev - sharp_only) < abs(dev - prior_only)


def test_collect_sharp_is_polite_and_falls_back_to_last_good(tmp_path):
    hist_p = _sharp_hist("personnel", 12)
    hist_c = _sharp_hist("coverage", 12)
    lg = tmp_path / "lg"
    lg.mkdir()
    (lg / "free_sources_snapshot.json").write_text(json.dumps(dict(sharp_personnel=hist_p, sharp_coverage=hist_c)))
    f = fetcher(full_routes())
    d = FS.collect([2026], (2026, 13), fetcher=f, last_good_dir=str(lg), seed_path=None)
    assert not any("sharpfootballanalysis.com" in c for c in f.opener.calls)
    assert d["status"].get("sharp_personnel_live")["skipped"]
    assert "12" in d["sharp"]["personnel"]["2026"] and "12" in d["sharp"]["coverage"]["2026"]
    # a failed live fetch keeps the older snapshot and does not raise
    (lg / "free_sources_snapshot.json").write_text(json.dumps(dict(sharp_personnel=_sharp_hist("personnel", 10), sharp_coverage=_sharp_hist("coverage", 10))))
    routes = full_routes()
    routes["sharpfootballanalysis.com/stats-nfl/nfl-offensive-personnel"] = b"<html><p>captcha</p></html>"
    routes["sharpfootballanalysis.com/stats-nfl/nfl-coverage-schemes"] = b"<html><p>captcha</p></html>"
    d2 = FS.collect([2026], (2026, 13), fetcher=fetcher(routes), last_good_dir=str(lg), seed_path=None)
    assert d2["sharp"]["personnel"]["2026"].keys() == {"10"}
    assert d2["status"].get("sharp_personnel_live")["ok"] and d2["status"].get("sharp_personnel_live").get("fallback")
    bad = {"2026": {"10": {"teams": {"KC": {"p11": 0.5}}}}}
    (lg / "free_sources_snapshot.json").write_text(json.dumps(dict(sharp_personnel=bad, sharp_coverage=bad)))
    d3 = FS.collect([2026], (2026, 13), fetcher=fetcher(routes), last_good_dir=str(lg), seed_path=None)
    assert d3["sharp"]["personnel"] == {}                                     # invalid last-good is ignored, not trusted


# ------------------------------------------------------------------------------------------------------------------ Sleeper
def test_sleeper_players_whitelist_drops_market_ids_and_free_text():
    pl, rej = FS.parse_sleeper_players(json.dumps(sleeper_players()).encode())
    assert rej == ["kalshi_id", "oddsjam_id"]
    allowed = set(FS.SLEEPER_PLAYER_KEEP)
    assert all(set(rec) <= allowed for rec in pl.values())
    flat = json.dumps(pl)
    assert "kalshi" not in flat.lower() and "oddsjam" not in flat.lower() and "free text" not in flat
    assert pl["0"]["gsis_id"] == "00-0000000"                                   # whitespace stripped
    assert pl["50"]["injury_body_part"] == "Hamstring" and pl["50"]["injury_status"] == "Questionable"


def test_sleeper_players_rejects_bad_payloads_and_bad_body_part():
    with pytest.raises(FS.SchemaError):
        FS.parse_sleeper_players(b'{"a": {}}')
    with pytest.raises(FS.SchemaError):
        FS.parse_sleeper_players(b"[1,2,3]")
    with pytest.raises(ValueError):
        FS.parse_sleeper_players(b"not json")
    obj = sleeper_players()
    obj["0"]["injury_body_part"] = "<script>x</script>"
    obj["0"]["injury_status"] = "Totally Made Up"
    pl, _ = FS.parse_sleeper_players(json.dumps(obj).encode())
    assert pl["0"]["injury_body_part"] is None and pl["0"]["injury_status"] is None


def test_sleeper_projections_keep_only_football_volume():
    pl, _ = FS.parse_sleeper_players(json.dumps(sleeper_players()).encode())
    proj, rej = FS.parse_sleeper_projections(json.dumps(sleeper_proj(pl)).encode(), pl)
    assert "00-0000000" in proj and "espn:1001" in proj                         # gsis when known, else the ESPN id
    for rec in proj.values():
        assert set(rec["stats"]) <= set(FS.SLEEPER_PROJ_KEEP)
    flat = json.dumps(proj)
    for bad in ("pts_ppr", "adp", "fgm", "company", "rotowire"):
        assert bad not in flat
    assert all(r["stats"] != {"gp": 1.0} for r in proj.values())               # gp-only records carry no volume and are dropped
    mk = sleeper_proj(pl)
    mk[0]["stats"]["spread_line"] = 3.0
    proj2, rej2 = FS.parse_sleeper_projections(json.dumps(mk).encode(), pl)
    assert rej2 == ["spread_line"] and "spread" not in json.dumps(proj2)
    with pytest.raises(FS.SchemaError):
        FS.parse_sleeper_projections(b"{}", pl)


def test_sleeper_context_fail_soft_on_projection_404():
    f = fetcher({"/v1/players/nfl": json.dumps(sleeper_players()).encode()})
    st = FS.Status()
    ctx = FS.sleeper_context(f, 2026, 13, st)
    assert ctx["projections"] == {} and ctx["injuries"] and st.get("sleeper_projections")["ok"] is False
    assert all(v["position"] in ("QB", "RB", "WR", "TE", "FB") for v in ctx["injuries"].values())
    f2 = fetcher({})
    st2 = FS.Status()
    assert FS.sleeper_context(f2, 2026, 13, st2) is None and st2.get("sleeper_players")["ok"] is False


# --------------------------------------------------------------------------------------------------- collect (orchestration)
def full_routes(year=2026, week_html=12, years=(2025, 2026)):
    r = {"/nextgen_stats/ngs_rushing.csv.gz": gz_csv(ngs_df("rush")), "/nextgen_stats/ngs_receiving.csv.gz": gz_csv(ngs_df("rec")),
         "/espn_nfl_depthcharts/": parquet_bytes(pd.DataFrame(dict(as_of_date=["2026-09-08"], season=2026, team_abbreviation=["KC"], group_name=["Base 4-3 D"],
                                                                   espn_timestamp=["2026-09-08T17:00:00Z"]))),
         "/espn_nfl_team_tendencies/": parquet_bytes(pd.DataFrame({f"c{i}": range(32) for i in range(8)})),
         "/espn_nfl_adv_defensive/": parquet_bytes(adv_def_df()),
         "/espn_nfl_adv_situational/": parquet_bytes(pd.DataFrame(dict(pos_team=[NAME_OF["KC"]], season=2026, week=1, season_type=2, EPA_success_rate_third=0.4, EPA_success_rate_rz=0.5))),
         "/nfl_ngs_gamecenter_pass_rushers/": parquet_bytes(pd.DataFrame(dict(season=2026, season_type="REG", week=[1], home_team_abbr="SEA", visitor_team_abbr="NE", side="home",
                                                                              blitz_count=[3], avg_separation_to_qb=[4.0], league_average_separation_to_qb=4.5))),
         "/espn_nfl_adv_player_usage/": parquet_bytes(pd.DataFrame(dict(player_id=[11], season=2026, week=1, season_type=2, third_down_opportunities=3.0, third_down_over_expected=0.5,
                                                                        rz_touches=1.0, rz_touchdowns=0.0))),
         "/pbp_participation/": parquet_bytes(participation_df()),
         "espn.com/nfl/story": espn_html(week=week_html).encode(),
         "sharpfootballanalysis.com/stats-nfl/nfl-offensive-personnel": (ROOT / "tests/fixtures/sharp/offensive_personnel_2026.html").read_bytes(),
         "sharpfootballanalysis.com/stats-nfl/nfl-coverage-schemes": (ROOT / "tests/fixtures/sharp/coverage_schemes_2026.html").read_bytes(),
         "/v1/players/nfl": json.dumps(sleeper_players()).encode(),
         "/projections/nfl/2026/13": json.dumps(sleeper_proj(None)).encode()}
    return r


def test_collect_happy_path_records_every_source_and_never_calls_listing_api():
    f = fetcher(full_routes())
    d = FS.collect([2025, 2026], (2026, 13), fetcher=f, seed_path=None)
    st = d["status"]
    names = {i["name"]: i for i in st.as_list()}
    assert names["nflverse_ngs_rush"]["ok"] and names["nflverse_ngs_rec"]["ok"] and names["sdv_depthcharts_2026"]["ok"]
    assert names["espn_trench_live"]["ok"] and 12 in names["espn_trench_history"]["seasons"]["2026"]
    assert names["sharp_personnel_live"]["ok"] and names["sharp_coverage_live"]["ok"]
    assert set(d["sharp"]["personnel"]["2026"]) == {"12"} and set(d["sharp"]["coverage"]["2026"]) == {"12"}
    assert d["sharp"]["personnel"]["2026"]["12"]["teams"]["PHI"]["p11"] == pytest.approx(0.79)
    assert set(d["priors"]) == {2024, 2025}
    assert d["sleeper"]["projections"] and d["trench_history"]["2026"]["12"]["teams"]
    assert not any("api.github.com" in c for c in f.opener.calls)
    assert sum(1 for c in f.opener.calls if c.endswith("/v1/players/nfl")) == 1
    snap = FS.build_snapshot(d, built="t", coverage={})
    json.dumps(snap)


def test_collect_everything_down_is_fail_soft():
    d = FS.collect([2025, 2026], (2026, 13), fetcher=fetcher({}), seed_path=None)
    assert all(d.get(k) is None for k in ("ngs_rush", "ngs_rec", "adv_defensive", "pass_rushers", "adv_player_usage", "depthcharts"))
    assert d["priors"] == {} and d["trench_history"] == {} and d["sleeper"] is None
    assert not any(i["ok"] for i in d["status"].as_list() if i["name"] in ("nflverse_ngs_rush", "espn_trench_history"))
    TG = make_tg(seasons=(2026,), weeks=range(1, 4))
    out = FS.team_features(TG, d)
    assert out.isna().all().all()
    FS.coverage_gate(out, FS.TEAM_FEATS, TG.pts.notna().values)
    assert (out == 0).all().all()                                          # every feature neutral 0.0


def test_collect_malformed_feeds_are_recorded_not_raised():
    r = full_routes()
    r["/nextgen_stats/ngs_rushing.csv.gz"] = b"this,is,not\nthe,right,columns\n1,2,3\n"
    r["/espn_nfl_adv_defensive/"] = b"\x00\x01garbage"
    r["espn.com/nfl/story"] = b"<html>Access Denied</html>"
    r["/v1/players/nfl"] = b"<<<not json>>>"
    d = FS.collect([2026], (2026, 13), fetcher=fetcher(r), seed_path=None)
    s = {i["name"]: i for i in d["status"].as_list()}
    assert d["ngs_rush"] is None and not s["nflverse_ngs_rush"]["ok"]
    assert d["adv_defensive"] is None and d["sleeper"] is None
    assert not s["espn_trench_live"]["ok"] and d["trench_history"] == {}
    assert d["ngs_rec"] is not None                                          # one bad feed never takes the others down


def test_collect_trench_keeps_seed_and_last_good_when_live_fetch_is_bad(tmp_path):
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps(FS.history_add({}, fake_snap(11))))
    lg = tmp_path / "lg"
    lg.mkdir()
    (lg / "free_sources_snapshot.json").write_text(json.dumps(dict(espn_trench=FS.history_add({}, fake_snap(10)))))
    r = full_routes()
    r["espn.com/nfl/story"] = b"<html>captcha</html>"
    d = FS.collect([2026], (2026, 13), fetcher=fetcher(r), last_good_dir=str(lg), seed_path=str(seed))
    assert sorted(d["trench_history"]["2026"]) == ["10", "11"]               # seed + last-good survive a failed live fetch
    assert d["status"].get("espn_trench_live")["ok"] is False


def test_collect_skips_espn_when_history_is_current(tmp_path):
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps(FS.history_add({}, fake_snap(12))))
    f = fetcher(full_routes())
    d = FS.collect([2026], (2026, 13), fetcher=f, seed_path=str(seed))
    assert not any("espn.com" in c for c in f.opener.calls)                  # polite: no page fetch when we already have week 12
    assert d["status"].get("espn_trench_live")["ok"]
    # an older/stale page cannot overwrite newer last-good data
    f2 = fetcher(full_routes(week_html=3))
    d2 = FS.collect([2026], (2026, 14), fetcher=f2, seed_path=str(seed))
    assert "12" in d2["trench_history"]["2026"] and "3" in d2["trench_history"]["2026"]


def test_collect_priors_fall_back_to_last_good_snapshot(tmp_path):
    lg = tmp_path / "lg"
    lg.mkdir()
    (lg / "free_sources_snapshot.json").write_text(json.dumps(dict(participation_priors={"2025": _priors(2025)})))
    r = {k: v for k, v in full_routes().items() if "pbp_participation" not in k}
    d = FS.collect([2025, 2026], (2026, 13), fetcher=fetcher(r), last_good_dir=str(lg))
    assert 2025 in d["priors"] and d["status"].get("nflverse_participation_2025")["ok"]
    (lg / "free_sources_snapshot.json").write_text(json.dumps(dict(participation_priors={"2025": {"teams": {}}})))
    d2 = FS.collect([2025, 2026], (2026, 13), fetcher=fetcher(r), last_good_dir=str(lg))
    assert 2025 not in d2["priors"]                                          # an invalid last-good is ignored


def test_collect_with_no_upcoming_week_skips_live_trench_and_sleeper():
    f = fetcher(full_routes())
    d = FS.collect([2026], None, fetcher=f, seed_path=None)
    assert d.get("sleeper") is None and not any("sleeper" in c or "espn.com" in c or "sharpfootballanalysis.com" in c for c in f.opener.calls)


def test_load_last_good_missing_or_corrupt(tmp_path):
    assert FS.load_last_good(None) == {} and FS.load_last_good(str(tmp_path)) == {}
    (tmp_path / "free_sources_snapshot.json").write_text("{nope")
    assert FS.load_last_good(str(tmp_path)) == {}


# ---------------------------------------------------------------------------------------------------------- snapshot + guard
def test_build_snapshot_is_football_only_and_scan_rejects_market_keys():
    d = dict(status=FS.Status(), trench_history=FS.history_add({}, fake_snap(12)), priors={2025: _priors(2025)}, sleeper=dict(week=13, injuries={}, projections={}, rejected_fields=["kalshi_id"]))
    snap = FS.build_snapshot(d, built="x", coverage={"a": {"coverage": 1.0}})
    assert set(FS.split_snapshot(snap)) == {"espn_trench", "participation_priors", "sharp_personnel", "sharp_coverage", "sleeper"}
    assert "Football data only" in snap["rule"]
    with pytest.raises(ValueError):
        FS._scan_keys({"ok": {"home_spread": 1}})
    with pytest.raises(ValueError):
        FS.build_snapshot(dict(status=FS.Status(), sleeper={"kalshi_id": "x"}))


# ------------------------------------------------------------------------------------------------------------- R21 wiring
def test_metric_registry_contains_every_free_feature_once_and_is_football_only():
    assert len(ML.FEATS) == len(set(ML.FEATS))
    for f in FS.ALL_FEATS:
        assert f in ML.FEATS, f
    ids = [m["id"] for m in ML.METRICS]
    assert len(ids) == len(set(ids))
    new = [m for m in ML.METRICS if m["audit"].startswith("Free source:")]
    assert {m["id"] for m in new} == {"ngs_rush_rec", "espn_trench_win_rates", "sdv_defense_situational", "participation_priors", "sleeper_context"}
    assert next(m for m in new if m["id"] == "sleeper_context")["feats"] == []        # Sleeper is context only, never fitted
    for m in new:
        assert m["status"] == "partial-data" and not ML.BAN.search(" ".join([m["id"], m["label"]] + m["feats"]))
        assert not re.search(r"hit[ _-]?rate", json.dumps(m).lower())
    assert [f for f in FS.ALL_FEATS if ML.OVERLAP.get(f) or ML.TEAM_OVERLAP.get(f)] == []


def test_r21_script_wires_free_sources_fail_soft_and_keeps_the_ban_assertions():
    t = (ROOT / "backtest" / "r21" / "r21_bt.py").read_text()
    for needle in ("import free_sources as FS", "FS.collect(", "--last-good", "FS.team_features(", "FS.player_features(", "FS.coverage_gate(",
                   "free_sources_snapshot.json", "'free_sources'", "espn_id", "BAN.search"):
        assert needle in t, needle
    assert "except Exception" in t.split("FS.collect(")[1][:400] or "except Exception" in t.split("FS.collect(")[0][-200:]
    new_lines = [ln for ln in t.splitlines() if "FS." in ln or "free_sources" in ln or "FSD" in ln]
    assert new_lines and not [ln for ln in new_lines if re.search(r"hit[ _-]?rate|target[ _]rate", ln.lower())]
    # every SOURCES value must be a dict (the report loop calls .get on each; a list here crashed the first CI run)
    assert "SOURCES['free_sources'] =" not in t and 'SOURCES[f"free:{_i[\'name\']}"] = dict(' in t
    assert "assert not [c for c in fr.columns if BAN.search(str(c))]" in t


def test_workflow_and_ncb_sync_are_wired_without_new_secrets_or_tables():
    wf = (ROOT / ".github" / "workflows" / "football-metrics-r21.yml").read_text()
    assert "tests/test_free_sources.py" in wf
    assert "ref: football-metrics" in wf and "path: _lastgood" in wf and "persist-credentials: false" in wf
    assert "--last-good _lastgood" in wf
    assert "free_sources_snapshot.json" in wf and "--free-sources-snapshot /tmp/r21/free_sources_snapshot.json" in wf
    assert not re.search(r"schedule:\s*\n\s*- cron", wf.split("name: football-metrics-r21")[0])
    assert "push:" not in wf                                                  # still schedule + workflow_dispatch only
    assert "secrets." in wf and wf.count("secrets.NCB_FOOTBALL") == 2         # unchanged secret set
    tables = json.load(open(ROOT / "ncb" / "tables.json"))
    assert "free_sources" not in json.dumps(tables)                           # no new NCB table
    # the refit job (which fetches the free feeds) has no write token and no secrets
    refit = wf.split("  refit:")[1].split("  publish:")[0]
    assert "contents: read" in refit and "secrets." not in refit
    publish = wf.split("  publish:")[1].split("  ncb_sync:")[0]
    assert "wayback_backfill.py" in refit and "--wayback" in refit
    assert "wayback_backfill.py" not in publish and "python" not in publish
    script = (ROOT / "football" / "wayback_backfill.py").read_text()
    assert "--compressed" in script and "asof_week_from_updated" in script


def test_explain_text_is_honest_about_participation_and_lists_the_new_groups():
    import explain as EX
    gaps = {g["metric"]: g["reason"] for g in EX.GENUINE_GAPS}
    r = gaps["true personnel groupings and coverage shells (2026 participation)"]
    assert "not published until after the season" in r and "2025" in r and "proxies" in r
    assert "ESPN" in gaps["PFF unit grades"] and "stand-in" in gaps["PFF unit grades"]
    labels = {g["label"]: g for g in EX.ACTIVE_METRIC_GROUPS}
    assert any("ESPN trench win rates" in k and "line-grade" in k for k in labels)
    assert any("2025 participation priors" in k for k in labels)
    assert any("Sharp Football" in k for k in labels)
    assert "Sharp Football" in r and "falls back" in r.lower()
    assert next(g for k, g in labels.items() if k.startswith("Sleeper"))["role"] == "context"
    txt = EX.render_active_metrics()
    assert "ESPN trench win rates" in txt and "Context only (shown, never applied)" in txt and "NGS rushing and receiving" in txt
    assert "hit rate" not in txt.lower()
    assert "NGS rushing and receiving" in EX.WIRED_R21


def test_end_to_end_offline_feature_block_matches_r21_usage():
    """Mimic the r21_bt block: team + player features, coverage gate, no NaNs, no look-ahead from the upcoming week."""
    TG = make_tg(seasons=(2025, 2026), weeks=range(1, 9), pts_before=202608)
    data = dict(trench_history=FS.history_merge(*[FS.history_add({}, fake_snap(w)) for w in range(1, 8)]), priors={2025: _priors(2025)},
                adv_defensive=FS.load_sdv_adv_defensive(parquet_bytes(pd.concat([adv_def_df(season=2025), adv_def_df(season=2026)]))),
                ngs_rush=FS.load_ngs_extra(gz_csv(ngs_df("rush", season=2026)), "rush"), ngs_rec=FS.load_ngs_extra(gz_csv(ngs_df("rec", season=2026)), "rec"))
    F = pd.DataFrame(index=TG.index)
    team = FS.team_features(TG, data, snap=_snap_counts(TG))
    for c in FS.TEAM_FEATS:
        F[c] = team[c]
    done = TG.pts.notna().values
    F0 = F.copy()
    rep0 = FS.coverage_gate(F0, FS.TEAM_FEATS, done, gkeys=TG.gkey.values)              # default min_rows=200: this toy frame is far too small
    assert not any(r["active"] for r in rep0.values()) and (F0 == 0).all().all()
    rep = FS.coverage_gate(F, FS.TEAM_FEATS, done, gkeys=TG.gkey.values, min_rows=10)
    assert F.notna().all().all() and rep["opp_havoc"]["active"]
    assert rep["ol_pbwr"]["active"] and rep["ol_pbwr"]["window_start"] == 202602         # 2026-only feed judged inside its own window
    A = pd.DataFrame(dict(gsis=["00-0000001", "00-0000002"] * 2, position=["RB", "WR"] * 2, gkey=[202605, 202605, 202608, 202608]))
    pf, el = FS.player_features(A, data)
    rep2 = FS.coverage_gate(pf, FS.PLAYER_FEATS, np.array([True, True, False, False]), eligible=el)
    assert pf.notna().all().all() and (pf.loc[1, ["ngs_ryoe", "ngs_box8", "ngs_ttlos"]] == 0).all()    # WR rows hold 0.0 for rushing features
    for r in list(rep.values()) + list(rep2.values()):
        assert set(r) == {"coverage", "active", "rows", "with_data", "window_start", "min_rows"}
    assert not [c for c in F.columns if ML.BAN.search(c)] and not [c for c in pf.columns if ML.BAN.search(c)]


# ====================================================================================================================
# CTO polish (PR #67 review): active-window coverage gate, honest player coverage, fetcher outage fast-fail, small hardening
# ====================================================================================================================
def _league_tg(weeks=12, seasons=(2025, 2026), done_through=None):
    TG = make_tg(seasons=seasons, weeks=range(1, weeks + 1), teams=tuple(TEAMS),
                 pts_before=None if done_through is None else done_through)
    return TG


def _trench_frame(TG, snap_weeks):
    h = FS.history_merge(*[FS.history_add({}, fake_snap(w)) for w in snap_weeks])
    # give the snapshots real variation so the deviation is non-trivial
    for w in h["2026"]:
        for i, t in enumerate(sorted(h["2026"][w]["teams"])):
            h["2026"][w]["teams"][t]["ol_pbwr"] = 0.4 + 0.005 * i
    return FS.trench_features(TG, h)


def test_gate_2026_only_feed_self_enables_inside_its_active_window():
    TG = _league_tg(12)
    F = _trench_frame(TG, range(1, 12))                       # snapshots through week 11 -> data on 2026 weeks 2..12
    done = TG.pts.notna().values
    assert (F.notna().sum() == 11 * 32).all()
    # the old whole-fit-set measure would be 352 / 768 = 46% and stay off all season
    assert F["ol_pbwr"].notna().sum() / len(TG) < 0.5
    G = F.copy()
    rep = FS.coverage_gate(G, FS.TRENCH_FEATS, done, gkeys=TG.gkey.values, min_rows=FS.TEAM_MIN_ROWS)
    for c in FS.TRENCH_FEATS:
        assert rep[c]["active"] and rep[c]["coverage"] == 1.0 and rep[c]["with_data"] == 352 and rep[c]["window_start"] == 202602
        assert rep[c]["rows"] == 352                                           # 2025 rows and 2026 week 1 are outside the window
    assert G.notna().all().all() and G["ol_pbwr"].abs().sum() > 0
    legacy = FS.coverage_gate(F.copy(), FS.TRENCH_FEATS, done, min_rows=1)    # no gkeys: whole fit set, coverage 46% < 50%
    assert not legacy["ol_pbwr"]["active"] and legacy["ol_pbwr"]["coverage"] == pytest.approx(352 / 768, abs=1e-3)


def test_gate_self_enables_as_weeks_accumulate_not_before():
    TG = _league_tg(12)
    F0 = _trench_frame(TG, [1])                                               # one snapshot is carried forward to every later week
    states = []
    for wk in range(2, 10):                                                   # 2026 weeks completed so far
        done = (TG.gkey.values <= 202600 + wk)
        F = F0.copy()
        rep = FS.coverage_gate(F, ["ol_pbwr"], done, gkeys=TG.gkey.values, min_rows=FS.TEAM_MIN_ROWS)
        states.append((wk, rep["ol_pbwr"]["with_data"], rep["ol_pbwr"]["active"]))
        if not rep["ol_pbwr"]["active"]:
            assert (F["ol_pbwr"] == 0).all()                                   # inert everywhere while below min_rows
        else:
            assert (F["ol_pbwr"] != 0).any()
    assert [n for _, n, _ in states] == [32 * k for k in range(1, 9)]          # rows with data = completed weeks since the feed began
    assert [a for _, _, a in states] == [False, False, False, False, True, True, True, True]   # 160 rows (5 weeks) enables, 128 does not


def test_gate_min_rows_boundary_and_only_completed_rows_count():
    df = pd.DataFrame(dict(f=np.r_[np.full(10, np.nan), np.linspace(-1, 1, 20)]))
    gk = np.r_[np.full(10, 202501), np.full(20, 202601)]
    done = np.r_[np.ones(25, bool), np.zeros(5, bool)]                        # last 5 are upcoming rows with data
    rep = FS.coverage_gate(df.copy(), ["f"], done, gkeys=gk, min_rows=15)
    assert rep["f"]["with_data"] == 15 and rep["f"]["active"]                 # upcoming rows are not evidence
    assert not FS.coverage_gate(df.copy(), ["f"], done, gkeys=gk, min_rows=16)["f"]["active"]


def test_gate_still_rejects_a_feed_that_stops_covering_its_own_window():
    # data for 2026 weeks 1-3, then nothing for 6 more weeks: coverage inside the window is 33%
    n = 9 * 32
    df = pd.DataFrame(dict(f=np.r_[np.random.default_rng(0).normal(size=3 * 32), np.full(6 * 32, np.nan)]))
    gk = np.repeat(202601 + np.arange(9), 32)
    rep = FS.coverage_gate(df, ["f"], np.ones(n, bool), gkeys=gk, min_rows=50)
    assert rep["f"]["with_data"] == 96 and rep["f"]["coverage"] == pytest.approx(1 / 3, abs=1e-3) and not rep["f"]["active"]
    assert (df["f"] == 0).all()


def test_gate_feed_with_no_data_has_no_window_and_is_inert():
    df = pd.DataFrame(dict(f=[np.nan] * 400))
    rep = FS.coverage_gate(df, ["f"], np.ones(400, bool), gkeys=np.full(400, 202601), min_rows=1)
    assert rep["f"]["window_start"] is None and rep["f"]["with_data"] == 0 and not rep["f"]["active"] and (df["f"] == 0).all()


def test_r21_script_passes_gkeys_and_team_min_rows_to_the_gate():
    t = (ROOT / "backtest" / "r21" / "r21_bt.py").read_text()
    assert "gkeys=TG.gkey.values, min_rows=FS.TEAM_MIN_ROWS" in t
    assert "gkeys=A.gkey.values, history=_fsh, min_cov=0.0" in t and "with_history=True" in t
    assert FS.TEAM_MIN_ROWS == 160 and FS.MIN_ROWS == 200
    md = t.split("## Stage 3 free sources")[1][:900]
    assert "active window" in md and "rows with data" in md


# ---- 2. player coverage counts real history ---------------------------------------------------------------------------
def test_walkforward_dev_return_history_flags_zero_fills():
    q = pd.DataFrame(dict(pid=["a", "a", "b", "zz"], gkey=[202601, 202603, 202603, 202603]))
    dev, hist = FS.walkforward_dev(_events(), "pid", "v", "n", q, "pid", k=10.0, return_history=True)
    assert list(hist) == [False, True, True, False]                             # first week and unknown player are zero-fills
    assert dev.iloc[0] == 0.0 and dev.iloc[3] == 0.0 and dev.iloc[1] != 0.0
    assert isinstance(FS.walkforward_dev(_events(), "pid", "v", "n", q, "pid"), pd.Series)       # default return type unchanged
    d2, h2 = FS.walkforward_dev(_events().iloc[0:0], "pid", "v", "n", q, "pid", return_history=True)
    assert not h2.any() and (d2 == 0).all()


def test_player_features_with_history_matches_two_tuple_and_reports_real_history():
    data = {"ngs_rush": FS.load_ngs_extra(gz_csv(ngs_df("rush", players=("00-0000001",))), "rush")}
    A = pd.DataFrame(dict(gsis=["00-0000001", "00-0000001", "00-9999999", "00-0000001"], position=["RB", "RB", "RB", "WR"],
                          gkey=[202601, 202604, 202604, 202604]))
    out2, el2 = FS.player_features(A, data)
    out3, el3, hist = FS.player_features(A, data, with_history=True)
    assert out2.equals(out3) and set(hist) == set(FS.PLAYER_FEATS)
    assert list(hist["ngs_ryoe"]) == [False, True, False, False]               # wk1 nothing earlier; unknown RB; WR not eligible
    assert out3.loc[2, "ngs_ryoe"] == 0.0 and not hist["ngs_ryoe"][2]          # the 0.0 is a zero-fill and is not counted
    assert not hist["pu_3d_oe"].any()                                           # feed absent -> no history at all


def test_player_gate_reports_actual_history_not_100_percent():
    rng = np.random.default_rng(1)
    n_hist, n_new = 150, 450                                                   # a rookie-heavy week: only 25% have a real earlier row
    A = pd.DataFrame(dict(gsis=[f"h{i}" for i in range(n_hist)] + [f"n{i}" for i in range(n_new)], position="RB", gkey=202607))
    pf = pd.DataFrame(0.0, index=A.index, columns=FS.PLAYER_FEATS)
    pf.loc[:n_hist - 1, "ngs_ryoe"] = rng.normal(size=n_hist)                  # walkforward_dev zero-fills the other 450
    hist = {"ngs_ryoe": np.r_[np.ones(n_hist, bool), np.zeros(n_new, bool)]}
    el = {"ngs_ryoe": np.ones(len(A), bool)}
    naive = FS.coverage_gate(pf.copy(), ["ngs_ryoe"], np.ones(len(A), bool), eligible=el, gkeys=A.gkey.values, min_cov=0.0)
    assert naive["ngs_ryoe"]["coverage"] == 1.0                                # the bug being fixed: notna() sees 0.0 everywhere
    real = FS.coverage_gate(pf.copy(), ["ngs_ryoe"], np.ones(len(A), bool), eligible=el, gkeys=A.gkey.values, history=hist, min_cov=0.0)
    r = real["ngs_ryoe"]
    assert r["coverage"] == pytest.approx(0.25) and r["with_data"] == n_hist and r["rows"] == len(A)
    assert not r["active"]                                                      # 150 real-history rows < MIN_ROWS (200)
    more = FS.coverage_gate(pf.copy(), ["ngs_ryoe"], np.ones(len(A), bool), eligible=el, gkeys=A.gkey.values, history=hist, min_cov=0.0, min_rows=100)
    assert more["ngs_ryoe"]["active"] and more["ngs_ryoe"]["coverage"] == pytest.approx(0.25)    # low coverage alone does not gate players


def test_player_gate_with_empty_history_is_inert_even_when_values_exist():
    df = pd.DataFrame(dict(x=np.linspace(0, 1, 300)))
    rep = FS.coverage_gate(df, ["x"], np.ones(300, bool), history={"x": np.zeros(300, bool)}, min_cov=0.0)
    assert rep["x"]["with_data"] == 0 and not rep["x"]["active"] and (df["x"] == 0).all()


# ---- 3. fetcher outage fast-fail --------------------------------------------------------------------------------------
class Clock:
    def __init__(self):
        self.t = 1000.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s


def test_fetcher_run_deadline_stops_all_requests_and_caps_attempt_timeouts():
    c = Clock()
    seen = []

    def slow_fail(url, timeout):
        seen.append(timeout)
        c.t += timeout                                                          # every attempt burns its whole timeout
        raise OSError("upstream hung")

    f = FS.Fetcher(opener=slow_fail, sleep=c.sleep, clock=c.now, timeout=90, retries=2, min_interval=0.0, deadline_s=200.0, host_fail_limit=99)
    urls = [FS.ngs_url("rush"), FS.ngs_url("rec"), FS.sdv_url("depthcharts", 2026), FS.sdv_url("adv_defensive", 2026)]
    msgs = []
    for u in urls:
        with pytest.raises(FS.FetchError) as e:
            f.get(u)
        msgs.append(str(e.value))
    assert max(seen) <= 90 and sum(seen) <= 200.0 + 1e-6 + 6 * 1.0 + 1e-6      # never ran past the budget (plus 1 s attempt floor)
    n_calls = len(f.calls)
    assert any("deadline" in m for m in msgs)
    with pytest.raises(FS.FetchError, match="deadline"):
        f.get(FS.ngs_url("rush"))
    assert len(f.calls) == n_calls                                              # after the deadline no request is even attempted
    assert c.t - 1000.0 <= 200.0 + 3 * 90                                       # worst overshoot is one capped attempt, not retries * timeout


def test_fetcher_default_deadline_is_ten_minutes_and_host_limit_three():
    f = FS.Fetcher()
    assert f.deadline_s == 600.0 and f.host_fail_limit == 3


def test_fetcher_trips_a_host_after_consecutive_failures_and_isolates_hosts():
    c = Clock()
    log = []

    def op(url, timeout):
        log.append(url)
        if "github.com" in url:
            raise OSError("503")
        return b"ok"

    f = FS.Fetcher(opener=op, sleep=c.sleep, clock=c.now, retries=0, min_interval=0.0, host_fail_limit=3)
    for k in (FS.ngs_url("rush"), FS.ngs_url("rec"), FS.sdv_url("depthcharts", 2026)):
        with pytest.raises(FS.FetchError):
            f.get(k)
    assert "github.com" in f.tripped and len(log) == 3
    with pytest.raises(FS.FetchError, match="tripped"):
        f.get(FS.sdv_url("adv_defensive", 2026))
    assert len(log) == 3                                                         # fail fast: no network call
    assert f.get(FS.SLEEPER_PLAYERS_URL) == b"ok"                                # another host is unaffected


def test_fetcher_host_trip_resets_on_success_and_ignores_404s():
    c = Clock()
    mode = {"m": "fail"}

    def op(url, timeout):
        if mode["m"] == "404":
            raise FS.FetchError("HTTP 404")
        if mode["m"] == "fail":
            raise OSError("boom")
        if mode["m"] == "empty":
            return b""
        return b"ok"

    f = FS.Fetcher(opener=op, sleep=c.sleep, clock=c.now, retries=0, min_interval=0.0, host_fail_limit=3)
    u = [FS.sdv_url("adv_defensive", y) for y in range(2020, 2030)]
    mode["m"] = "404"
    for k in u[:6]:                                                              # absent files are normal and never trip the host
        with pytest.raises(FS.FetchError):
            f.get(k)
    assert not f.tripped
    mode["m"] = "fail"
    for k in u[:2]:
        with pytest.raises(FS.FetchError):
            f.get(k)
    mode["m"] = "ok"
    assert f.get(u[2]) == b"ok" and f._fails["github.com"] == 0                  # success resets the consecutive count
    mode["m"] = "fail"
    for k in u[3:5]:
        with pytest.raises(FS.FetchError):
            f.get(k)
    assert not f.tripped                                                         # 2 + success + 2 never reached 3 in a row
    mode["m"] = "empty"
    with pytest.raises(FS.FetchError):
        f.get(u[5])
    assert "github.com" in f.tripped                                             # an empty body counts as a hard failure (3rd in a row)


def test_collect_total_outage_fails_fast_with_few_requests_and_neutral_features():
    c = Clock()
    calls = []

    def down(url, timeout):
        calls.append(url)
        raise OSError("connection reset")

    f = FS.Fetcher(opener=down, sleep=c.sleep, clock=c.now, retries=2, min_interval=1.0)
    d = FS.collect([2021, 2022, 2023, 2024, 2025, 2026], (2026, 13), fetcher=f, seed_path=None)
    gh = [u for u in calls if "github.com" in u]
    assert len(gh) <= 3 * (2 + 1)                                               # github.com tripped after 3 failed requests, not ~40 feeds
    # github.com trips after 3 gets. ESPN, Sleeper players, and the two Sharp pages are separate gets (3 attempts each).
    assert len(calls) <= 3 * 3 + 3 + 3 + 3 * 2
    assert c.t - 1000.0 < 600.0                                                 # whole outage run stays inside the deadline
    assert all(d.get(k) is None for k in ("ngs_rush", "ngs_rec", "adv_defensive", "pass_rushers", "depthcharts")) and d["priors"] == {}
    st = d["status"].as_list()
    assert st and not any(i["ok"] for i in st if i["name"].startswith(("nflverse", "sdv")))
    assert any("tripped" in i.get("reason", "") for i in st)
    TG = make_tg(seasons=(2026,), weeks=range(1, 4))
    out = FS.team_features(TG, d)
    FS.coverage_gate(out, FS.TEAM_FEATS, TG.pts.notna().values)
    assert (out == 0).all().all()


def test_collect_falls_back_to_last_good_during_an_outage(tmp_path):
    c = Clock()
    lg = tmp_path / "lg"
    lg.mkdir()
    (lg / "free_sources_snapshot.json").write_text(json.dumps(dict(participation_priors={"2025": _priors(2025)}, espn_trench=FS.history_add({}, fake_snap(12)))))

    def down(url, timeout):
        raise OSError("down")

    d = FS.collect([2025, 2026], (2026, 13), fetcher=FS.Fetcher(opener=down, sleep=c.sleep, clock=c.now, retries=0, min_interval=0.0), last_good_dir=str(lg))
    assert 2025 in d["priors"] and "12" in d["trench_history"]["2026"]


# ---- 4. hardening -----------------------------------------------------------------------------------------------------
class _Resp:
    def __init__(self, chunks):
        self.chunks, self.reads, self.bytes = chunks, 0, 0

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        self.reads += 1
        try:
            b = next(self.chunks)
        except StopIteration:
            return b""
        b = b[:n] if n and n > 0 else b
        self.bytes += len(b)
        return b


def test_urllib_open_never_buffers_past_max_bytes(monkeypatch):
    import itertools
    resp = _Resp(itertools.repeat(b"x" * 4096))                                  # an endless body
    monkeypatch.setattr(FS.urllib.request, "urlopen", lambda req, timeout=None: resp)
    with pytest.raises(FS.FetchError, match="too large"):
        FS._urllib_open(FS.ngs_url("rush"), 5, max_bytes=10_000)
    assert resp.bytes <= 10_000 + 4096 and resp.reads <= 5                       # stopped right after the cap, did not read on forever
    small = _Resp(iter([b"abc", b"def"]))
    monkeypatch.setattr(FS.urllib.request, "urlopen", lambda req, timeout=None: small)
    assert FS._urllib_open(FS.ngs_url("rush"), 5, max_bytes=100) == b"abcdef"
    exact = _Resp(iter([b"x" * 100]))
    monkeypatch.setattr(FS.urllib.request, "urlopen", lambda req, timeout=None: exact)
    assert len(FS._urllib_open(FS.ngs_url("rush"), 5, max_bytes=100)) == 100      # exactly the cap is allowed


def test_urllib_open_http_errors_and_default_fetcher_passes_its_cap(monkeypatch):
    import urllib.error

    def boom(code):
        def f(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, code, "x", {}, None)
        return f
    monkeypatch.setattr(FS.urllib.request, "urlopen", boom(404))
    with pytest.raises(FS.FetchError):
        FS._urllib_open(FS.ngs_url("rush"), 5)
    monkeypatch.setattr(FS.urllib.request, "urlopen", boom(503))
    with pytest.raises(OSError):
        FS._urllib_open(FS.ngs_url("rush"), 5)
    monkeypatch.setattr(FS.urllib.request, "urlopen", lambda req, timeout=None: _Resp(iter([b"y" * 50])))
    f = FS.Fetcher(max_bytes=20, sleep=lambda s: None, clock=lambda: 1e6)       # default opener closes over max_bytes
    with pytest.raises(FS.FetchError, match="too large"):
        f.get(FS.ngs_url("rush"))


def _sync_module():
    import importlib.util
    sys.path.insert(0, str(ROOT / "ncb"))
    sys.path.insert(0, str(ROOT / "football-db"))
    spec = importlib.util.spec_from_file_location("sync_stage2_for_fs", ROOT / "ncb" / "sync_stage2_metrics.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_kalshi_key_check_blocks_betting_keys_but_not_ordinary_words():
    S = _sync_module()
    blocked = ["kalshi_id", "Kalshi", "sportsbook", "sportsbook_line", "bookmaker", "bookmaker_id", "book", "book_odds", "dk_book", "odds_book", "BOOK_id"]
    for k in blocked:
        assert S.kalshi_keys_in({k: 1}) == [k], k
    ok = ["facebook", "facebook_url", "bookkeeping", "bookkeeping_notes", "notebook", "ebook_reader", "handbook", "full_name", "injury_body_part"]
    for k in ok:
        assert S.kalshi_keys_in({k: 1}) == [], k
    nested = {"a": [{"x": 1, "facebook": 2}, {"oddsjam_id": 3, "kalshi_id": 4}], "b": {"notebook": 1, "sportsbook": 2}}
    assert sorted(S.kalshi_keys_in(nested)) == ["a[1].kalshi_id", "b.sportsbook"]     # oddsjam_id is the repo no_market_guard's job
    assert S.banned_keys_in({"oddsjam_id": 1, "draftkings_x": 2, "home_spread": 3}) != []    # the existing guard is untouched
    # every key our own snapshots use passes both checks
    teams = {t: dict(ol_pbwr=0.5, ol_rbwr=0.7, dl_prwr=0.5, dl_rswr=0.3) for t in TEAMS}
    snap = FS.build_snapshot(dict(status=FS.Status(), trench_history={"2026": {"12": {"teams": teams}}}, priors={}, sleeper=dict(week=13, injuries={}, projections={}, rejected_fields=["kalshi_id"])), built="x")
    for part in FS.split_snapshot(snap).values():
        assert S.kalshi_keys_in(part) == [] and S.banned_keys_in(part) == []


def test_sharp_asof_week_comes_from_the_updated_date_not_an_archive_date():
    assert FS.asof_week_from_updated("2026-09-18T15:00:00", 2026) == 1
    assert FS.asof_week_from_updated("2026-09-23T11:00:00", 2026) == 2
    assert FS.asof_week_from_updated("2026-10-19T23:00:00", 2026) == 5   # Monday of week 6 is not complete
    assert FS.asof_week_from_updated("2026-10-20T08:00:00", 2026) == 6
    assert FS.asof_week_from_updated("2026-12-01T12:15:48", 2026) == 12
    assert FS.asof_week_from_updated("2026-12-02T18:04:00-05:00", 2026) == 12
    with pytest.raises(FS.SchemaError):
        FS.asof_week_from_updated("2026-09-14T20:00:00", 2026)            # Monday of week 1 has not finished
    assert FS.snapshot_rows_after([12], 12) == 0
    assert FS.snapshot_rows_after([1, 4, 12], 12) == 11 * 32
    assert FS.snapshot_rows_after([7], 12) == 160
    assert FS.snapshot_rows_after([8], 12) == 128
    assert FS.snapshot_rows_after([7], 12) >= FS.TEAM_MIN_ROWS
    assert FS.snapshot_rows_after([8], 12) < FS.TEAM_MIN_ROWS


def test_wayback_allowlist_is_the_two_football_pages_and_gzip_is_unwrapped():
    FS.check_url("https://web.archive.org/web/20260921120000id_/" + FS.ESPN_TRENCH_URL)
    FS.check_url("https://web.archive.org/web/20260918120000id_/" + FS.SHARP_PERSONNEL_URL)
    FS.check_url("https://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(FS.ESPN_TRENCH_URL, safe="") + "&from=20260915&to=20261203")
    with pytest.raises(FS.FetchError):
        FS.check_url("https://web.archive.org/web/20260921120000id_/https://example.com/odds")
    with pytest.raises(FS.FetchError):
        FS.check_url("https://web.archive.org/cdx/search/cdx?url=https://example.com/betting")
    raw = gzip.compress(b"<html>through week</html>")
    assert FS.decode_body(raw) == b"<html>through week</html>"
    assert FS.decode_body(b"plain") == b"plain"


def test_wayback_backfill_stamps_weeks_and_reports_the_gate(tmp_path):
    import wayback_backfill as WB
    espn = espn_html(week=1).encode()
    sharp = (FIX_SHARP / "offensive_personnel_2026.html").read_bytes()
    cov = (FIX_SHARP / "coverage_schemes_2026.html").read_bytes()

    def fetch(url):
        if url.startswith("https://web.archive.org/cdx/"):
            if "espn.com" in urllib.parse.unquote(url):
                return json.dumps([["timestamp", "original", "statuscode", "digest"],
                                    ["20260921120000", FS.ESPN_TRENCH_URL, "200", "aaa"]]).encode()
            return json.dumps([["timestamp", "original", "statuscode", "digest"]]).encode()
        if "20260921120000" in url and "espn.com" in url:
            return gzip.compress(espn)
        raise FS.FetchError(f"unexpected {url}")

    out = WB.backfill(fetch, personnel_html=str(FIX_SHARP / "offensive_personnel_2026.html"),
                      coverage_html=str(FIX_SHARP / "coverage_schemes_2026.html"), completed_through=12)
    assert out["espn_trench"]["2026"]["1"]["teams"]["KC"]["ol_pbwr"]
    assert out["sharp_personnel"]["2026"]["12"]["updated"].startswith("2026-12-01")
    assert out["sharp_coverage"]["2026"]["12"]["teams"]["KC"]["middle_closed"]
    rep = out["report"]
    assert rep["espn_asof_weeks"] == [1] and rep["espn_rows"] == 11 * 32 and rep["espn_gate_160"] is True
    assert rep["personnel_asof_weeks"] == [12] and rep["personnel_gate_160"] is False
    assert rep["turns_on"]["ol_pbwr"] is True and rep["turns_on"]["pers13"] is False
    assert rep["turns_on"]["opp_zone"] is False
    # a later capture of the same Through Week replaces the earlier one; an older one does not
    newer = espn_html(week=1, mutate=lambda h: h)  # same week
    hist = FS.history_put_newer(out["espn_trench"], dict(FS.parse_espn_trench(newer), updated="20260901000000"))
    assert hist["2026"]["1"]["updated"] == "20260921120000"
    blob = json.dumps(out)
    for bad in ("kalshi", "spread", "odds", "moneyline"):
        assert bad not in blob.lower()
    assert sharp and cov  # fixtures were the saved copies, parsed above


def test_collect_merges_a_wayback_file_ahead_of_the_live_page(tmp_path):
    hist = FS.history_add({}, fake_snap(4))
    path = tmp_path / "wayback.json"
    path.write_text(json.dumps({"espn_trench": hist, "sharp_personnel": {}, "sharp_coverage": {}}))
    routes = full_routes()
    # live page says Through Week 12; the archive week 4 must remain
    d = FS.collect([2026], (2026, 13), fetcher=fetcher(routes), seed_path=None, wayback_path=str(path))
    assert set(d["trench_history"]["2026"]) >= {"4", "12"}
    assert d["status"].get("wayback_espn_trench")["gate_160"] is True


def test_ftn_rush5_is_walk_forward_shrunk_and_does_not_touch_other_seasons():
    TG = make_tg(seasons=(2025, 2026), weeks=range(1, 4))
    pri = {2024: _priors(2024), 2025: _priors(2025)}
    base = FS.prior_features(TG, pri, snap=None)
    # LA week 1 rushes 5; BUF week 1 does not. Week 2 LA is a different rate, visible only from week 3.
    counts = pd.DataFrame([
        dict(season=2026, week=1, team="LA", n=40, k=40, gkey=202601),
        dict(season=2026, week=1, team="BUF", n=40, k=0, gkey=202601),
        dict(season=2026, week=2, team="LA", n=40, k=0, gkey=202602),
        dict(season=2026, week=2, team="BUF", n=40, k=0, gkey=202602),
    ])
    out = FS.apply_ftn_rush5(base["opp_rush5"], TG, counts, pri)
    la = (TG.opp == "LA") & (TG.season == 2026)
    # week 1 has no earlier 2026 charting, so the participation prior stays
    assert out.loc[la & (TG.week == 1)].iloc[0] == pytest.approx(base.loc[la & (TG.week == 1), "opp_rush5"].iloc[0])
    w2 = float(out.loc[la & (TG.week == 2)].iloc[0])
    w3 = float(out.loc[la & (TG.week == 3)].iloc[0])
    assert w2 != pytest.approx(float(base.loc[la & (TG.week == 2), "opp_rush5"].iloc[0]))
    assert w3 != pytest.approx(w2)  # week 3 sees the week-2 drop; week 2 does not
    assert w2 > 0  # LA's earlier rate is above the two-team league
    # 2025 rows never see 2026 charting
    old = (TG.opp == "LA") & (TG.season == 2025)
    assert out.loc[old].tolist() == pytest.approx(base.loc[old, "opp_rush5"].tolist())
    assert FS.COVER34_PROXY_ENABLED is False
    one, two = FS.cover34_proxy(0.70, 0.30, 0.50, 0.50)
    assert one == pytest.approx(0.20) and two == pytest.approx(-0.20)
    sharp = {"personnel": _sharp_hist("personnel", 2), "coverage": _sharp_hist("coverage", 2, LA=dict(middle_closed=0.80, middle_open=0.20))}
    applied = FS.apply_sharp_rates(base, TG, pri, sharp)
    # Cover 3 is untouched on a week that is allowed to read the snapshot
    row = la & (TG.week == 3)
    assert applied.loc[row, "opp_cov3"].iloc[0] == pytest.approx(base.loc[row, "opp_cov3"].iloc[0])


def test_injury_report_uses_out_and_doubtful_and_a_suspension_before_inactives():
    import injury_report as IR
    players = pd.DataFrame([
        {"gsis_id": "00-0000001", "display_name": "Lane Johnson"},
        {"gsis_id": "00-0000002", "display_name": "Lane Johnson"},  # duplicate name is not used
        {"gsis_id": "00-0000003", "display_name": "Trent Williams"},
    ])
    # duplicate Lane Johnson drops out of the index; Trent Williams stays
    names = IR.name_index(players)
    assert "lane johnson" not in names and names["trent williams"] == "00-0000003"
    rows = [
        {"team": "PHI", "name": "Trent Williams", "status": "Out"},
        {"team": "SF", "name": "Trent Williams", "status": "Questionable"},
        {"team": "SF", "name": "Trent Williams", "status": "Doubtful"},
    ]
    # Questionable is not an out. Out and Doubtful are.
    got = IR.rows_to_gsis(rows, {"trent williams": "00-0000003"})
    assert got["PHI"] == {"00-0000003"} and got["SF"] == {"00-0000003"}
    html = "<html><title>NFL Injuries - Week 12</title></html>"
    assert IR.parse_nfl_injury_html(html, expect_week=13) == []
    tx = {"transactions": [{"team": {"abbreviation": "SF"}, "description": "The 49ers suspended Trent Williams.", "date": "2026-12-03"}]}
    merged = IR.merge_suspensions({}, tx, {"trent williams": "00-0000003"})
    assert merged["SF"] == {"00-0000003"}
    # a betting sentence is not an injury source
    import transaction_picture as TP
    pic = TP.picture({"transactions": [
        {"team": {"abbreviation": "SF"}, "date": "2026-12-03", "description": "The 49ers suspended Trent Williams."},
        {"team": {"abbreviation": "DAL"}, "date": "2026-12-03", "description": "Odds moved on the spread."},
        {"team": {"abbreviation": "DAL"}, "date": "2026-12-03", "description": "Placed Zack Martin on injured reserve."},
    ]})
    assert any("suspension" in x for x in pic["SF"])
    assert "DAL" in pic and "odds" not in json.dumps(pic).lower() and "spread" not in json.dumps(pic).lower()
