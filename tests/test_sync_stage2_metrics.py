"""Offline tests for ncb/sync_stage2_metrics.py. No real NCB network; secrets are never printed."""
import importlib.util
import io
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ncb"))
sys.path.insert(0, str(ROOT / "football-db"))

SPEC = importlib.util.spec_from_file_location("sync_stage2", ROOT / "ncb" / "sync_stage2_metrics.py")
S = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(S)


class FakeNCB:
    """In-memory NCB stand-in. Records creates/updates/deletes; can pretend a table is missing."""

    def __init__(self, dry=False, missing=(), secret="SUPER-SECRET-NCB-KEY-VALUE",
                 upsert_errors=None):
        self.dry = dry
        self.key = secret
        self.instance = "778050_footballdb"
        self.calls = 0
        self.missing = set(missing)
        self.tables = {t: {} for t in list(S.STAGE2_TABLES) + ["load_log"]}  # id -> record
        self.ops = []
        self._next_id = 1
        # Per-upsert plan: Exception instances are raised; None / missing means succeed.
        self._upsert_errors = list(upsert_errors or [])
        self.upsert_attempts = 0

    def _check(self, table):
        self.calls += 1
        if table in self.missing:
            raise RuntimeError(f"ncb GET /read/{table} 404: table not found")

    def read_all(self, table, filters=None, max_pages=200):
        self._check(table)
        rows = list(self.tables.setdefault(table, {}).values())
        filters = filters or {}
        return [r for r in rows if all(str(r.get(k)) == str(v) for k, v in filters.items())]

    def index(self, table, key):
        return {str(r.get(key)): r.get("id") for r in self.read_all(table) if r.get(key) is not None}

    def upsert(self, table, key, record, idx=None):
        if self.dry:
            return "dry"
        self.upsert_attempts += 1
        if self._upsert_errors:
            err = self._upsert_errors.pop(0)
            if err is not None:
                self.calls += 1
                raise err
        self._check(table)
        rid = (idx or {}).get(str(record[key])) if idx is not None else None
        if rid is None and idx is None:
            found = self.read_all(table, {key: record[key]}, max_pages=2)
            rid = found[-1].get("id") if found else None
        if rid is not None and rid in self.tables.setdefault(table, {}):
            rec = dict(record, id=rid)
            self.tables[table][rid] = rec
            self.ops.append(("updated", table, rec))
            return "updated"
        # If idx mapped to a non-existent id, treat as create (do not PUT a fake path).
        rid = self._next_id
        self._next_id += 1
        rec = dict(record, id=rid)
        self.tables.setdefault(table, {})[rid] = rec
        self.ops.append(("created", table, rec))
        return "created"

    def _req(self, method, path, params=None, body=None):
        self.calls += 1
        # path like /create/load_log or /update/load_log/3 or /delete/source_snapshots/9
        parts = [p for p in path.split("/") if p]
        kind, table = parts[0], parts[1]
        if table in self.missing:
            raise RuntimeError(f"ncb {method} {path} 404: table not found")
        if kind == "create":
            rid = self._next_id
            self._next_id += 1
            rec = dict(body or {}, id=rid)
            self.tables.setdefault(table, {})[rid] = rec
            self.ops.append(("created", table, rec))
            return {"id": rid}
        if kind == "update":
            rid = int(parts[2])
            rec = dict(body or {}, id=rid)
            self.tables.setdefault(table, {})[rid] = rec
            self.ops.append(("updated", table, rec))
            return {"id": rid}
        if kind == "delete":
            rid = int(parts[2])
            self.tables.setdefault(table, {}).pop(rid, None)
            self.ops.append(("deleted", table, rid))
            return {}
        raise RuntimeError(f"unknown {method} {path}")


def _args(**kw):
    # Defaults match the parser but disable auto repo CSV paths unless a test asks for them.
    ns = S.build_parser().parse_args([])
    ns.apply = False
    ns.dry_run = True
    ns.coaches = ""
    ns.referee_history = ""
    ns.metric_state = ""
    ns.why = ""
    ns.metrics_applied = ""
    ns.referee_assignments = ""
    ns.football_root = ""
    ns.instance = "778050_footballdb"
    for k, v in kw.items():
        setattr(ns, k, v)
    return ns


def _run(args, ncb, cap=True):
    buf = io.StringIO()
    if cap:
        with redirect_stdout(buf):
            rc = S.run(args, ncb=ncb)
    else:
        rc = S.run(args, ncb=ncb)
    out = buf.getvalue()
    return rc, out


def test_dry_run_default_no_network_and_no_secrets(tmp_path):
    coaches = ROOT / "football/data/coaches_2026.csv"
    refs = ROOT / "football/data/referee_history.csv"
    assert coaches.is_file() and refs.is_file()
    ncb = FakeNCB(dry=True, secret="SUPER-SECRET-NCB-KEY-VALUE")
    rc, out = _run(_args(coaches=str(coaches), referee_history=str(refs), dry_run=True, apply=False), ncb)
    assert rc == 0
    summary = json.loads(out.strip().splitlines()[-1])
    assert summary["mode"] == "DRY"
    assert summary["tables"]["coaches"]["skipped"] == 34
    assert summary["tables"]["referee_history"]["skipped"] == 609
    assert ncb.ops == []
    assert ncb.tables["coaches"] == {}
    assert "SUPER-SECRET-NCB-KEY-VALUE" not in out
    assert "NOCODEBACKEND_API_KEY" not in out or "SUPER-SECRET" not in out


def test_idempotent_upsert_updates_not_duplicates(tmp_path):
    csv_path = tmp_path / "coaches.csv"
    csv_path.write_text(
        "team,season,week_from,week_to,hc,hc_since,oc,oc_since,dc,dc_since,"
        "off_play_caller,off_play_caller_role,off_pc_since,def_play_caller,"
        "def_play_caller_role,def_pc_since,notes,sources\n"
        "CAR,2026,1,8,Dave Canales,2024,Brad Idzik,2024,Ejiro Evero,2023,"
        "Brad Idzik,OC,2024,Ejiro Evero,DC,2023,first,src\n"
        "CAR,2026,9,22,Dave Canales,2024,Brad Idzik,2024,Todd Wash,2026,"
        "Brad Idzik,OC,2024,Todd Wash,DC,2026,interim,src\n"
    )
    ncb = FakeNCB(secret="SUPER-SECRET-NCB-KEY-VALUE")
    args = _args(apply=True, dry_run=False, coaches=str(csv_path), season=2026, week=13)
    rc1, out1 = _run(args, ncb)
    assert rc1 == 0
    assert len(ncb.tables["coaches"]) == 2
    assert [op[0] for op in ncb.ops if op[1] == "coaches"] == ["created", "created"]
    keys = {r["row_key"] for r in ncb.tables["coaches"].values()}
    assert keys == {"2026|CAR|1", "2026|CAR|9"}
    # Second run must UPDATE the same two rows, not create two more.
    ncb.ops.clear()
    rc2, out2 = _run(args, ncb)
    assert rc2 == 0
    assert len(ncb.tables["coaches"]) == 2
    coach_ops = [op[0] for op in ncb.ops if op[1] == "coaches"]
    assert coach_ops == ["updated", "updated"], coach_ops
    # load_log is upserted with a stable row_key (not appended)
    logs = [r for r in ncb.tables["load_log"].values() if r.get("tbl") == "gh:stage2-sync"]
    assert len(logs) == 1
    assert logs[0]["row_key"] == "gh:stage2-sync|2026|13|refit"
    assert "SUPER-SECRET-NCB-KEY-VALUE" not in out1 + out2


def test_fail_soft_missing_table(tmp_path):
    csv_path = tmp_path / "coaches.csv"
    csv_path.write_text(
        "team,season,week_from,week_to,hc,hc_since,oc,oc_since,dc,dc_since,"
        "off_play_caller,off_play_caller_role,off_pc_since,def_play_caller,"
        "def_play_caller_role,def_pc_since,notes,sources\n"
        "TB,2026,1,22,Todd Bowles,2022,Zac Robinson,2026,Todd Bowles,2019,"
        "Zac Robinson,OC,2026,Todd Bowles,HC,2019,,src\n"
    )
    ncb = FakeNCB(missing=("coaches",), secret="SUPER-SECRET-NCB-KEY-VALUE")
    rc, out = _run(_args(apply=True, dry_run=False, coaches=str(csv_path), season=2026, week=13), ncb)
    assert rc == 0  # fail-soft: does not fail the caller
    assert "not created yet" in out
    assert "docs/NCB-SCHEMA.md" in out
    assert ncb.tables["coaches"] == {}
    assert "SUPER-SECRET-NCB-KEY-VALUE" not in out
    # Other tables (load_log) can still be written.
    summary = json.loads(out.strip().splitlines()[-1])
    assert "coaches" in summary["missing_tables"]


def test_snapshot_chunks_and_idempotent_skip(tmp_path):
    # Payload larger than CHUNK so we exercise multi-chunk rows.
    payload = {"version": 1, "season": 2026, "week": 13, "feats": ["ol_out", "h2h"],
               "rule": "Football metrics only. No betting, line, odds or Kalshi data.",
               "weights": {"pass att": {"beta": [0.123456789] * 8000, "n": 10}},
               "rows": {f"PIT|00-000{i:04d}": {"team": "PIT", "name": f"Player {i}", "x_by_stat": {"pass att": {"ol_out": 0.1}}}
                        for i in range(200)}}
    path = tmp_path / "metric_state.json"
    path.write_text(json.dumps(payload))
    raw_len = len(json.dumps(payload, sort_keys=True, default=str))
    assert raw_len > S.CHUNK
    ncb = FakeNCB(secret="SUPER-SECRET-NCB-KEY-VALUE")
    args = _args(apply=True, dry_run=False, metric_state=str(path), season=2026, week=13)
    rc1, out1 = _run(args, ncb)
    assert rc1 == 0
    snaps = [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "metric_state"]
    assert len(snaps) >= 2
    assert {r["chunk_i"] for r in snaps} == set(range(snaps[0]["chunk_n"]))
    assert all(len(r["content_json"]) <= S.TEXT_MAX for r in snaps)
    sha = snaps[0]["sha1"]
    assert all(r["sha1"] == sha for r in snaps)
    created = sum(1 for op in ncb.ops if op[0] == "created" and op[1] == "source_snapshots")
    # Second run with the same file must skip unchanged chunks (no new rows, no updates).
    ncb.ops.clear()
    rc2, out2 = _run(args, ncb)
    assert rc2 == 0
    snaps2 = [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "metric_state"]
    assert len(snaps2) == len(snaps)
    assert not any(op[0] in ("created", "updated") and op[1] == "source_snapshots" and op[2].get("dataset") == "metric_state"
                   for op in ncb.ops)
    assert "SUPER-SECRET-NCB-KEY-VALUE" not in out1 + out2
    # Shrinking the document drops leftover higher-index chunks.
    small = {"version": 1, "season": 2026, "week": 13, "feats": ["ol_out"], "weights": {}, "rows": {}}
    path.write_text(json.dumps(small))
    ncb.ops.clear()
    rc3, out3 = _run(args, ncb)
    assert rc3 == 0
    snaps3 = [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "metric_state"]
    assert len(snaps3) == 1
    assert snaps3[0]["chunk_n"] == 1
    assert any(op[0] == "deleted" for op in ncb.ops)


def test_why_and_metrics_applied_discover(tmp_path):
    root = tmp_path / "football"
    win = root / "week13" / "post_inactives" / "mnf"
    win.mkdir(parents=True)
    why = {"asof": "Dec 1, 2026 7:00 AM ET", "rule": "Football metrics only.",
           "records": [{"kind": "player", "away": "PIT", "home": "HOU", "team": "PIT",
                        "player": "Aaron Rodgers", "stat": "pass att", "text": "why text"}]}
    applied = {"ok": True, "rule": "Football metrics only.", "built": "2026-12-01",
               "lines": [{"game": "PIT@HOU", "team": "PIT", "name": "Aaron Rodgers",
                          "stat": "pass att", "pred": 32, "metrics": {"ol_out": 0}}]}
    (win / "WHY.json").write_text(json.dumps(why))
    (win / "METRICS_APPLIED.json").write_text(json.dumps(applied))
    ncb = FakeNCB()
    rc, out = _run(_args(apply=True, dry_run=False, football_root=str(root), season=2026, week=13,
                         publish_window="mnf"), ncb)
    assert rc == 0
    datasets = {r["dataset"] for r in ncb.tables["source_snapshots"].values()}
    windows = {r["publish_window"] for r in ncb.tables["source_snapshots"].values()}
    assert datasets == {"why", "metrics_applied"}
    assert windows == {"mnf"}


def test_no_market_guard_skips_banned_keys(tmp_path):
    path = tmp_path / "metric_state.json"
    path.write_text(json.dumps({"season": 2026, "week": 13, "spread_line": 3.5, "feats": []}))
    ncb = FakeNCB()
    rc, out = _run(_args(apply=True, dry_run=False, metric_state=str(path), season=2026, week=13), ncb)
    assert rc == 0
    assert "no-market guard" in out
    assert ncb.tables["source_snapshots"] == {}


def test_column_names_pass_no_market_guard():
    from no_market_guard import banned
    cols = [
        "row_key", "team", "season", "week_from", "week_to", "hc", "hc_since", "oc", "oc_since",
        "dc", "dc_since", "off_play_caller", "off_play_caller_role", "off_pc_since",
        "def_play_caller", "def_play_caller_role", "def_pc_since", "notes", "sources",
        "updated_at_et", "game_key", "week", "referee", "pens", "plays_g",
        "dataset", "publish_window", "source_name", "chunk_i", "chunk_n", "sha1",
        "content_json", "built", "n", "ts_et", "tbl", "mode", "note",
    ]
    bad = [c for c in cols if banned(c)]
    assert bad == [], bad


def test_is_missing_table_and_chunk_keys():
    assert S.is_missing_table(RuntimeError("ncb GET /read/coaches 404: table not found"))
    assert S.is_missing_table(RuntimeError("unknown table coaches"))
    assert not S.is_missing_table(RuntimeError("ncb GET /read/coaches 500: backend down"))
    rows = list(S.snapshot_rows("metric_state", 2026, 13, "refit", "metric_state.json", {"a": 1}, built="t"))
    assert rows[0]["row_key"] == "metric_state|2026|13|refit|metric_state.json|0"
    assert rows[0]["chunk_n"] == 1


def test_refuse_non_football_instance():
    with pytest.raises(SystemExit):
        S.refuse_non_football_instance("778050_tradingdb", apply=True)
    S.refuse_non_football_instance("778050_footballdb", apply=True)


def test_dry_run_does_not_require_env(monkeypatch):
    monkeypatch.delenv("NOCODEBACKEND_API_KEY", raising=False)
    monkeypatch.delenv("NCB_INSTANCE", raising=False)
    ncb = FakeNCB(dry=True)
    rc, out = _run(_args(apply=False, dry_run=True), ncb)
    assert rc == 0
    assert json.loads(out.strip().splitlines()[-1])["mode"] == "DRY"



def test_duckdb_sync_skips_stage2_tables():
    defs = json.loads((ROOT / "ncb" / "tables.json").read_text())["tables"]
    for t in ("coaches", "referee_history", "source_snapshots"):
        assert defs[t].get("sync_from_duckdb") is False
    for t in ("games", "load_log", "predictions_frozen", "inactives"):
        assert defs[t].get("sync_from_duckdb", True) is True
    # Default list used by box/sync_duckdb_to_ncb.py must not include Stage 2 tables.
    want = [n for n, d in defs.items() if d.get("sync_from_duckdb", True)]
    assert "coaches" not in want and "source_snapshots" not in want
    assert "games" in want and "predictions_frozen_lines" in want


def _coaches_csv(path, teams):
    path.write_text(
        "team,season,week_from,week_to,hc,hc_since,oc,oc_since,dc,dc_since,"
        "off_play_caller,off_play_caller_role,off_pc_since,def_play_caller,"
        "def_play_caller_role,def_pc_since,notes,sources\n"
        + "".join(
            f"{tm},2026,1,22,HC,2026,OC,2026,DC,2026,OC,OC,2026,DC,DC,2026,,src\n"
            for tm in teams
        )
    )


def test_circuit_breaker_aborts_after_n_consecutive_failures(tmp_path):
    teams = ["BUF", "MIA", "NE", "NYJ", "BAL", "CIN"]
    csv_path = tmp_path / "coaches.csv"
    _coaches_csv(csv_path, teams)
    boom = RuntimeError("ncb POST /create/coaches 503: backend down")
    ncb = FakeNCB(upsert_errors=[boom, boom, boom, boom, boom, boom], secret="SUPER-SECRET-NCB-KEY-VALUE")
    rc, out = _run(_args(apply=True, dry_run=False, coaches=str(csv_path), season=2026, week=13,
                         max_consecutive_failures=3), ncb)
    assert rc == 1
    assert "CIRCUIT BREAKER" in out
    assert "3 consecutive NCB failures" in out
    # Stopped after 3 attempts; the last 3 teams were never sent.
    assert ncb.upsert_attempts == 3
    assert ncb.tables["coaches"] == {}
    summary = json.loads(out.strip().splitlines()[-1])
    assert summary["totals"]["errors"] == 3
    assert summary["totals"]["circuit_breaker"] == 1
    assert summary["totals"].get("circuit_open") is True
    # Remaining datasets/tables must not have been attempted; load_log skipped.
    assert summary["totals"]["load_log"] == "circuit_open"
    assert len(ncb.tables["load_log"]) == 0
    assert "SUPER-SECRET-NCB-KEY-VALUE" not in out


def test_circuit_breaker_resets_counter_on_success(tmp_path):
    teams = ["BUF", "MIA", "NE", "NYJ", "BAL", "CIN", "CLE"]
    csv_path = tmp_path / "coaches.csv"
    _coaches_csv(csv_path, teams)
    boom = RuntimeError("ncb POST /create/coaches 502: bad gateway")
    # fail, fail, success (reset), fail, fail, fail -> trip; CLE never attempted
    ncb = FakeNCB(upsert_errors=[boom, boom, None, boom, boom, boom], secret="SUPER-SECRET-NCB-KEY-VALUE")
    rc, out = _run(_args(apply=True, dry_run=False, coaches=str(csv_path), season=2026, week=13,
                         max_consecutive_failures=3), ncb)
    assert rc == 1
    assert "CIRCUIT BREAKER" in out
    assert ncb.upsert_attempts == 6
    created = [r["team"] for r in ncb.tables["coaches"].values()]
    assert created == ["NE"]
    summary = json.loads(out.strip().splitlines()[-1])
    assert summary["totals"]["created"] == 1
    assert summary["totals"]["errors"] == 5
    assert summary["totals"]["circuit_breaker"] == 1
    assert "CLE" not in created and "BUF" not in created
    assert "SUPER-SECRET-NCB-KEY-VALUE" not in out


def _plant_stale_chunk(ncb, dataset, season, week, window, source_name, chunk_i, rid):
    rec = {
        "id": rid,
        "row_key": f"{dataset}|{season}|{week}|{window}|{source_name}|{chunk_i}",
        "dataset": dataset, "season": season, "week": week,
        "publish_window": window, "source_name": source_name,
        "chunk_i": chunk_i, "chunk_n": chunk_i + 1, "sha1": "stale-old-sha",
        "content_json": "STALE-CHUNK",
    }
    ncb.tables["source_snapshots"][rid] = rec
    ncb._next_id = max(ncb._next_id, rid + 1)
    return rec["row_key"]


def test_drop_stale_snapshot_chunks_referee_priors(tmp_path):
    ncb = FakeNCB()
    stale = _plant_stale_chunk(ncb, "referee_priors", 2026, 13, "refit", "referee_priors.json", 1, 99)
    state = {
        "version": 1, "season": 2026, "week": 13, "feats": ["ol_out"],
        "rule": "Football metrics only. No betting, line, odds or Kalshi data.",
        "weights": {}, "rows": {},
        "referee_priors": {"Clete Blakeman": {"ref_pen": 1.15, "ref_plays": -0.65, "n": 36}},
    }
    path = tmp_path / "metric_state.json"
    path.write_text(json.dumps(state))
    rc, out = _run(_args(apply=True, dry_run=False, metric_state=str(path), season=2026, week=13), ncb)
    assert rc == 0
    priors = [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "referee_priors"]
    assert len(priors) == 1
    assert priors[0]["chunk_i"] == 0 and priors[0]["chunk_n"] == 1
    assert stale not in {r["row_key"] for r in priors}
    assert any(op[0] == "deleted" and op[2] == 99 for op in ncb.ops)


def test_drop_stale_snapshot_chunks_referee_assignments(tmp_path):
    ncb = FakeNCB()
    stale = _plant_stale_chunk(ncb, "referee_assignments", 2026, 13, "mnf",
                               "referee_assignments.json", 1, 77)
    path = tmp_path / "referee_assignments.json"
    path.write_text(json.dumps({"games": {"2026_13_CAR_TB": {"referee": "Clete Blakeman"}}}))
    rc, out = _run(_args(apply=True, dry_run=False, referee_assignments=str(path),
                         season=2026, week=13, publish_window="mnf"), ncb)
    assert rc == 0
    recs = [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "referee_assignments"]
    assert len(recs) == 1
    assert recs[0]["chunk_i"] == 0 and recs[0]["chunk_n"] == 1
    assert stale not in {r["row_key"] for r in recs}
    assert any(op[0] == "deleted" and op[2] == 77 for op in ncb.ops)

if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))


# ---- Stage 3 free-source last-good backup (same source_snapshots table, same breaker; no new tables) ----------------------
def _free_snapshot(tmp_path, **over):
    snap = {"version": 1, "built": "2026-12-02 11:00 UTC", "rule": "Football data only. No betting, line, odds or Kalshi data.",
            "espn_trench": {"2026": {"12": {"teams": {"KC": {"ol_pbwr": 0.5, "ol_rbwr": 0.7, "dl_prwr": 0.5, "dl_rswr": 0.3}}, "fetched": "x"}}},
            "participation_priors": {"2025": {"league": {"p11": 0.56}, "teams": {"KC": {"p11": 0.57}}}},
            "sleeper": {"week": 13, "injuries": {"00-0000001": {"status": "Questionable", "body_part": "Hamstring"}}, "rejected_fields": ["kalshi_id"]},
            "status": [{"name": "nflverse_ngs_rush", "ok": True}]}
    snap.update(over)
    p = tmp_path / "free_sources_snapshot.json"
    p.write_text(json.dumps(snap))
    return p


def test_free_sources_snapshot_backs_up_parts_idempotently(tmp_path):
    p = _free_snapshot(
        tmp_path,
        sharp_personnel={"2026": {"12": {"teams": {"KC": {"p11": 0.53, "plays": 659}}, "updated": "2026-12-01T12:15:48"}}},
        sharp_coverage={"2026": {"12": {"teams": {"KC": {"man": 0.204, "zone": 0.753, "middle_closed": 0.40, "middle_open": 0.567}}}}},
    )
    ncb = FakeNCB(secret="SUPER-SECRET-NCB-KEY-VALUE")
    args = _args(apply=True, dry_run=False, season=2026, week=13, free_sources_snapshot=str(p))
    rc, out = _run(args, ncb)
    assert rc == 0
    rows = [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "free_sources"]
    assert {r["source_name"] for r in rows} == {
        "espn_trench.json", "participation_priors.json", "sleeper.json", "sharp_personnel.json", "sharp_coverage.json"}
    sharp = next(r for r in rows if r["source_name"] == "sharp_personnel.json")
    assert json.loads(sharp["content_json"])["2026"]["12"]["teams"]["KC"]["p11"] == 0.53
    assert all(r["publish_window"] == "refit" and r["season"] == 2026 and r["week"] == 13 for r in rows)
    trench = next(r for r in rows if r["source_name"] == "espn_trench.json")
    assert json.loads(trench["content_json"])["2026"]["12"]["teams"]["KC"]["ol_pbwr"] == 0.5
    assert set(ncb.tables) == set(list(S.STAGE2_TABLES) + ["load_log"])          # no new NCB table
    ncb.ops.clear()
    rc2, out2 = _run(args, ncb)
    assert rc2 == 0
    assert not any(op[0] in ("created", "updated") and op[1] == "source_snapshots" and op[2].get("dataset") == "free_sources" for op in ncb.ops)
    assert "SUPER-SECRET-NCB-KEY-VALUE" not in out + out2


def test_free_sources_snapshot_dry_run_writes_nothing(tmp_path):
    p = _free_snapshot(tmp_path)
    ncb = FakeNCB(dry=True)
    rc, out = _run(_args(season=2026, week=13, free_sources_snapshot=str(p)), ncb)
    assert rc == 0 and ncb.tables["source_snapshots"] == {}


def test_free_sources_snapshot_skips_market_keys_missing_file_and_empty_parts(tmp_path):
    bad = _free_snapshot(tmp_path, sleeper={"week": 13, "kalshi_id": "K1"}, espn_trench={}, participation_priors={})
    ncb = FakeNCB()
    rc, out = _run(_args(apply=True, dry_run=False, season=2026, week=13, free_sources_snapshot=str(bad)), ncb)
    assert rc == 0 and "no-market guard hit keys" in out and "free_sources.espn_trench: empty" in out
    assert not [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "free_sources"]
    rc2, out2 = _run(_args(apply=True, dry_run=False, free_sources_snapshot=str(tmp_path / "nope.json")), FakeNCB())
    assert rc2 == 0 and "SKIP free_sources" in out2


def test_free_sources_snapshot_shrinks_and_drops_stale_chunks(tmp_path):
    big = {"2026": {str(w): {"teams": {f"T{i}": {"ol_pbwr": 0.123456789} for i in range(2000)}} for w in range(3)}}
    p = _free_snapshot(tmp_path, espn_trench=big, participation_priors={}, sleeper={})
    ncb = FakeNCB()
    args = _args(apply=True, dry_run=False, season=2026, week=13, free_sources_snapshot=str(p))
    _run(args, ncb)
    chunks = [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "free_sources"]
    assert len(chunks) >= 2 and all(len(r["content_json"]) <= S.TEXT_MAX for r in chunks)
    _free_snapshot(tmp_path, espn_trench={"2026": {"12": {"teams": {}}}}, participation_priors={}, sleeper={})
    ncb.ops.clear()
    _run(args, ncb)
    chunks = [r for r in ncb.tables["source_snapshots"].values() if r["dataset"] == "free_sources"]
    assert len(chunks) == 1 and any(op[0] == "deleted" for op in ncb.ops)


def test_free_sources_snapshot_reuses_the_circuit_breaker(tmp_path):
    big = {"2026": {str(w): {"teams": {f"T{i}": {"ol_pbwr": 0.123456789} for i in range(2000)}} for w in range(4)}}
    p = _free_snapshot(tmp_path, espn_trench=big)
    boom = RuntimeError("ncb POST /create/source_snapshots 503: backend down")
    ncb = FakeNCB(upsert_errors=[boom] * 12, secret="SUPER-SECRET-NCB-KEY-VALUE")
    rc, out = _run(_args(apply=True, dry_run=False, season=2026, week=13, free_sources_snapshot=str(p), max_consecutive_failures=3), ncb)
    assert rc == 1 and "CIRCUIT BREAKER" in out
    assert ncb.upsert_attempts == 3                                            # stopped after 3 consecutive failures; later chunks / parts never sent
    assert "SUPER-SECRET-NCB-KEY-VALUE" not in out


def test_free_sources_snapshot_real_module_output_passes_the_guard(tmp_path):
    sys.path.insert(0, str(ROOT / "football"))
    import free_sources as FS
    teams = {t: dict(ol_pbwr=0.5, ol_rbwr=0.7, dl_prwr=0.5, dl_rswr=0.3) for t in sorted(FS.NFL_TEAMS)}
    snap = FS.build_snapshot(dict(status=FS.Status(), trench_history={"2026": {"12": {"teams": teams}}}, priors={},
                                  sleeper=dict(week=13, injuries={}, projections={}, rejected_fields=["kalshi_id", "oddsjam_id"])), built="x")
    for part, payload in FS.split_snapshot(snap).items():
        assert S.banned_keys_in(payload) == [], part
