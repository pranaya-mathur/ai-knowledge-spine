# Optional corpus text (not for default dev DB ingest)

These files are **sample document text** for experimenting with chunking.
They are **not** the 10K-row eval pack in `output/*.csv` (those are test questions).

**Do not** run `scripts/run_ingest_pipeline.py` against this manifest on your
local Postgres dev database unless you pass `--force-fixtures`. That manifest
targets the same `*-RET-*` / `*-TEST-*` source IDs used by integration tests
and will replace stable chunk IDs (`chk-ret-lbl-1`, etc.).

To reset the database after a mistaken ingest:

```bash
python3 scripts/restore_postgres_fixtures.py
```

For bulk corpus work, use a **new manifest** with **new source IDs** aligned to
`generate_nsclc_eval_pack.py` (`LBL-NSCLC-DRUGA-EMA-2024`, etc.) after those
sources are registered in `sources` / `source_versions`.
