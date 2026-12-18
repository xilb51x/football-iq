"""v1.0 (2026-12-18): NCB sync cuts VARCHAR(N) text to N characters before sending (Dec 14 MNF 'Data too long for column note')."""
import importlib.util, json, pathlib, sys
REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "football-db"))
spec = importlib.util.spec_from_file_location("sync_ncb", REPO / "box" / "sync_duckdb_to_ncb.py")
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
DEFS = json.load(open(REPO / "ncb" / "tables.json"))["tables"]


def test_predictions_frozen_note_is_limited_to_255():
    assert S.col_limits(DEFS["predictions_frozen"])["note"] == 255


def test_long_note_is_cut_and_marked():
    logs = []
    r = {"pred_id": "2026_14_PIT_JAX|live-x_r2_post_inactives", "note": "x" * 900, "n_lines": 40}
    S.fit_row(r, S.col_limits(DEFS["predictions_frozen"]), "predictions_frozen k", logs.append)
    assert len(r["note"]) == 255 and r["note"].endswith("...")
    assert r["n_lines"] == 40 and len(logs) == 1 and "900 chars cut to 255" in logs[0]


def test_short_text_and_text_columns_untouched():
    limits = S.col_limits(DEFS["predictions_frozen"])
    assert "game_props_json" not in limits          # TEXT columns keep the 60000 cap only
    r = {"note": "ok", "game_props_json": "y" * 5000}
    S.fit_row(r, limits)
    assert r == {"note": "ok", "game_props_json": "y" * 5000}


def test_every_varchar_column_in_every_table_parses():
    for t, d in DEFS.items():
        for c in d.get("columns") or []:
            if str(c.get("type", "")).upper().startswith("VARCHAR"):
                assert c["name"] in S.col_limits(d), (t, c["name"])


def test_fit_is_stable_so_hash_does_not_churn():
    v = S.fit("z" * 400, 255)
    assert S.fit(v, 255) == v
