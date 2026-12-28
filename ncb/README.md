# ncb/ — NoCodeBackend layer (football instance)

- `tables.json` — table definitions (names match DuckDB; types per CTO rules; upsert keys; sync scope). Create these tables in
  the NCB dashboard of the **dedicated football instance** (CTO), then confirm the column type names it accepts.
  NCB has no auto-create API. Stage 2 adds `coaches`, `referee_history`, and `source_snapshots` (see `docs/NCB-SCHEMA.md`);
  they are not in the dashboard until created there.
- `client.py` — box-side / Actions client. Reads `NOCODEBACKEND_API_KEY` and `NCB_INSTANCE` from the environment only; never prints them.
  Not for Notte (Notte blocks `os`; Notte functions take `ncb_api_key` / `ncb_instance` as run inputs).
- Sync (operational DuckDB tables): `box/sync_duckdb_to_ncb.py` (dry run by default).
- Sync (Stage 2 coaches / referee history / metric_state / WHY / METRICS_APPLIED): `ncb/sync_stage2_metrics.py` (dry run by default; `--apply` on GitHub Actions only).
- `../tools/ncb_backfill.py` (Dec 28 2026) — backs up every rebuilt projection line with its result into `backfill_lines` (`football-backfill.yml`, weekly). `client.py` `bulk_create()` sends 500 rows per call.
- `mark_publish_done.py` — writes one `load_log` row after a publish (`tbl=gh:publish-done`).
- Schema + rules: `docs/NCB-SCHEMA.md`.
No NCB call was made while staging this repo, and no key is stored anywhere in it.
