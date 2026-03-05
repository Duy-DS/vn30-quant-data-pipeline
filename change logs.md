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
## 2026-03-05 (NguyenThanhDat/ Member 2)

1. Add:
   - Data Cleaning & Validation pipeline implemented in Spark.
   - Schema enforcement for financial dataset: casting date → Timestamp, ticker → String, price/volume → Double to ensure consistent DataFrame types.
   - Missing value imputation:
      - Forward-fill strategy for price using window function partitioned by ticker and ordered by time.
      - Mean imputation for volume to replace remaining null values.
   - Data validation rules:
      - Removal of invalid records containing negative price or volume.
      - Ticker validation ensuring only VN30 tickers are retained in the dataset.
   - Outlier handling module using IQR method:
      - Approximate quantile calculation (Q1, Q3).
      - Price bounds detection using 1.5 × IQR.
      - Winsorization applied to cap extreme price spikes instead of dropping records.
   - Adjustments:
      - Replaced initial placeholder cleaning logic (df.dropna()) with a full cleaning pipeline including imputation, validation, and outlier treatment.
      - Added Spark Window specification for time-series forward filling of stock prices.
      - Integrated ticker whitelist for VN30 to prevent ingestion of invalid or unrelated stock symbols.
   - Intend:
      - Extend validation layer with additional checks (duplicate timestamps, abnormal volume spikes).
      - Log statistics of cleaned vs removed records for pipeline monitoring.
      - Optimize Spark performance for large datasets (avoid expensive .collect() operations where possible).
      - Add optional configuration for different imputation strategies depending on dataset characteristics.
