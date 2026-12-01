# CHANGELOGS
## Followed by rule
### : date
1. Add: for new features, new logic,...
2. Adjustments: for adjust existing files, include codes and implements
3. Intend: for what's to do next

### 07/03/2026
1. Add:
   - `docker-compose.yml` to set up Databricks/Spark/Hadoop environment.
   - Setup project architecture with empty PySpark scripts: `ingestion.py`, `processing.py`, `analytics.py`.
   - Setup Discord Webhook notifications using `utils.py` and combined runner `discord_overall_nofi.py`.
   - Setup CI/CD using GitHub Actions (`ci.yml`) to test across all branches and send notifications.
2. Adjustments:
   - Modified `.gitignore` and added `.gitkeep` files to keep `data/` bronze, silver, and gold layer tracking without large files.
   - Updated `requirements.txt` with required libraries for CI/CD dependencies: pandas, pyspark, vnstock, requests.

### 12/03/2026
1. Add:
   - Robust data ingestion logic in `src/ingestion.py` to loop through and fetch historical data for all 30 VN30 constituents using `vnstock`.
   - Resume and retry mechanism to handle connection drops and rate limits seamlessly.
2. Adjustments:
   - Updated `requirements.txt` to upgrade `vnstock` to version 3.5.0.
   - Refactored `src/ingestion.py` to add random delay (3.5 - 5.5s) and reduce `max_workers=1` to abide by the 20 requests/minute `vnstock` rate limit.
   - Merged `member2_clean` branch containing `src/processing.py` which:
     - Handles missing dates using forward-fill for prices and 0 for volumes.
     - Removes newly-listed `SSB` ticker.
     - Implements data quality EDA checks (missing dates, duplicates).
     - Exports clean data to `Data_cleaned_VN30_data/VN30_stock_data_full_technical_index.csv`.
   - Fixed CI/CD dependency conflict by removing duplicate `pandas` version in `requirements.txt`.
   - Added missing visualization libraries (`plotly`, `seaborn`, `matplotlib`) to `requirements.txt` required by `processing.py`.
   - Fixed pipeline integration in `src/processing.py`:
     - Renamed `run_preprocessing` to `run_processing` to match `discord_overall_nofi.py`.
     - Corrected data paths to read from `data/bronze` and save to `data/silver`.
     - Wrapped execution logic in `if __name__ == "__main__":` to prevent errors during import.
3. Intend:
   - Calculate technical indicators or proceed directly to analytics visualization.

### 13/03/2026
1. Add:
    - PySpark refactoring for `src/processing.py`.
    - Spark Window functions for forward-filling missing stock data.
    - Column name trimming (`strip()`) to handle hidden whitespaces.
    - Robust `ticker` to `symbol` column renaming logic.
2. Adjustments:
    - Updated `src/processing.py` to keep all 30 VN30 tickers (removed SSB filtering).
    - Improved error reporting with current column list in case of missing required columns.
    - Ensured SparkSession is properly stopped after processing.
    - Updated `requirements.txt` with `pyspark==4.1.1`.
3. Intend:
    - Optimize Analytics layer with Spark-based calculations.

### 14/03/2026
1. Add:
   - `src/analytics.py` — Gold layer analytics pipeline with three core functions:
     - `calculate_features(df_silver)`: computes **daily returns** per ticker using PySpark `Window`, then aggregates **monthly summary** stats (`avg_close_price`, `monthly_volatility_range`, `avg_daily_return`).
     - `calculate_covariance_matrix(df_returns)`: pivots daily returns by ticker, assembles feature vectors via `VectorAssembler`, and computes the **covariance matrix** using `RowMatrix`, returning a `pandas.DataFrame` ready to save as CSV.
     - `run_analytics()`: end-to-end entry point that reads from the Silver Parquet layer, runs the feature and covariance pipelines, and writes results (daily returns, monthly summary as Parquet; covariance matrix as CSV) to the Gold layer.
   - Basic `logging` across all analytics steps for progress tracking and runtime error visibility.
   - `src/system_health_check.py` — System health monitoring script:
     - Periodically polls the `/health` endpoint of the backend API.
     - Sends Discord notifications for:
       - System recovery (200 OK).
       - 404 errors (API endpoint missing).
       - Other HTTP errors.
       - Complete connection loss (system down).
     - Tracks the latest data date from the API and notifies when new data is synced.
2. Adjustments:
   - `src/discord_overall_nofi.py` — Expanded the orchestrator pipeline from 2 to 3 stages:
     - Step 3 now calls `run_analytics()` after processing succeeds.
     - Added Windows environment detection (`winutils` / `HADOOP_HOME` / `java` error keywords): sends a split two-message Discord notification (pipeline success + Docker environment advisory) and exits gracefully instead of crashing.
     - CLI arguments (`--start`, `--end`) now default to `2020-01-01` / `2025-11-30` and are forwarded through `start_pipeline()`.
   - `src/ingestion.py` — Hardened the ingestion flow:
     - Output filename is now fixed to `vn30_stock_data.csv` (no date-stamped filenames).
     - Added early-exit cache check: if the Bronze file already exists, ingestion is skipped entirely to avoid redundant API calls.
     - `run_ingestion()` now explicitly returns the filename string so downstream stages know the exact Bronze file path.
   - `src/processing.py` — Hardened the Silver processing pipeline:
     - Accepts `new_file_name` parameter instead of a hard-coded path.
     - Appends new data to the existing Silver Parquet, then immediately deduplicates on `(ticker, time)` and overwrites with a clean, coalesced Parquet file.
     - Validates required columns (`time`, `ticker`, `close`) after normalizing column names and renaming `symbol` → `ticker`.
3. Intend:
   - Containerize the full pipeline in Docker to enable end-to-end Parquet writes on non-Windows environments.

### 16/03/2026
1. Add:
   - Root `.env` file to centralize all Discord Webhook URLs (Data, Health, Actions).
   - Missing `frontend/package.json` and `tsconfig` files, fixing the blank page issue due to missing dependencies.
   - Robust environment variable loading using `python-dotenv` and explicit path lookup in `src/utils.py` and `src/system_health_check.py`.
   - Immediate "Startup" notification in `system_health_check.py` to confirm connectivity.
2. Adjustments:
   - Fixed critical bug in `src/utils.py` where a non-existent variable `WEBHOOK_URL` was used.
   - Fixed logic reversal in `src/system_health_check.py`: the bot now correctly performs `GET` on the API and `POST` to Discord (previously attempted POST to API).
   - Updated `docker/docker-compose.yml` to inject the root `.env` file into the `jupyter` workspace container using `env_file`.
   - Updated `requirements.txt` to include `python-dotenv==1.0.0`.
   - Replaced silent `try/except: pass` blocks with `response.raise_for_status()` and detailed error logging for Discord notifications.
3. Intend:
   - Finalize production deployment steps and verify GitHub Actions secret integration.