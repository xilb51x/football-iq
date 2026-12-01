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

    def __init__(self, dry=False, missing=(), secret="SUPER-SECRET-NCB-KEY-VALUE"):
        self.dry = dry
        self.key = secret
        self.instance = "778050_footballdb"
        self.calls = 0
        self.missing = set(missing)
        self.tables = {t: {} for t in list(S.STAGE2_TABLES) + ["load_log"]}  # id -> record
        self.ops = []
        self._next_id = 1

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

if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
