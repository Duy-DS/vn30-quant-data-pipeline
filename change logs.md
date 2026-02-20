# CHANGELOGS
## Followed by rule
### : date
1. Add: for new features, new logic,...
2. Adjustments: for adjust existing files, include codes and implements
3. Intend: for what's to do next

## 2026-02-20 (Duy-DS / Member 3)

1. Add:
   - Dockerized pipeline execution (container build/run).
   - VN30 ingestion using `vnstock` with retry/backoff + rate-limit handling; auto-saves per-ticker CSV into `data/`.
   - Aggregation module: long-format Spark DF (`time`, `ticker`, `close`) → wide-format matrix (date × tickers), with forward-fill/backfill for missing values.
   - Markowitz optimization run from wide matrix; outputs allocation weights + Sharpe ratio + operational metrics.

2. Adjustments:
   - Fixed pipeline entry execution to run as module (`python -m src.main`) to avoid `ModuleNotFoundError: No module named 'src'`.
   - Updated pipeline to load real VN30 CSVs from `/app/data` (Docker volume mount) instead of placeholder sample data (`user_id`, `date`, `amount`).
   - Ensured ticker extraction from input filename and validated detected tickers count (VN30 = 30).

3. Intend:
   - Pin/confirm compatible versions for `vnstock`, Python, and Java in Docker for reproducible builds across machines.
   - Add minimal data validation (schema check + empty data handling) and write wide matrix output to file for later reuse.
   - Improve documentation in README: required volume mount, expected `data/*.csv` format, and common troubleshooting steps.