# ncb/ — NoCodeBackend layer (football instance)

- `tables.json` — table definitions (names match DuckDB; types per CTO rules; upsert keys; sync scope). Create these tables in
  the NCB dashboard of the **dedicated football instance** (CTO), then confirm the column type names it accepts.
- `client.py` — box-side client. Reads `NOCODEBACKEND_API_KEY` and `NCB_INSTANCE` from the environment only; never prints them.
  Not for Notte (Notte blocks `os`; Notte functions take `ncb_api_key` / `ncb_instance` as run inputs).
- Sync: `box/sync_duckdb_to_ncb.py` (dry run by default). Schema + rules: `docs/NCB-SCHEMA.md`.
No NCB call was made while staging this repo, and no key is stored anywhere in it.
