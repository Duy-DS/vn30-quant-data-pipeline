# VN30 Spark + HDFS Pipeline

This repository implements a VN30 data pipeline for the data-processing assignment and extends it with a backend API plus a browser-based analytics dashboard.

## Architecture
- Bronze input: local snapshot `data/bronze/vn30_stock_data.csv`
- Bronze storage for demo: `hdfs://namenode:9000/stock-portfolio/bronze/vn30_stock_data`
- Silver output: `hdfs://namenode:9000/stock-portfolio/silver/vn30_silver_data`
- Gold outputs:
  - `.../gold/vn30_daily_returns`
  - `.../gold/vn30_ticker_monthly_summary`
  - `.../gold/vn30_market_daily_summary`
  - `.../gold/vn30_covariance_matrix`
- API export layer:
  - `data/api/metadata.json`
  - `data/api/overview/market_daily_summary.json`
  - `data/api/tickers/list.json`
  - `data/api/tickers/<ticker>.json`
  - `data/api/covariance/matrix.json`
- Backend API:
  - `/health`
  - `/api/v1/meta`
  - `/api/v1/overview`
  - `/api/v1/tickers`
  - `/api/v1/tickers/{ticker}`
  - `/api/v1/covariance`
- Frontend analytics app:
  - `Overview`
  - `Clustering` (frontend-derived)
  - `Allocation` (frontend-derived)
  - `Covariance`

For this dataset, the assignment dimension "user" is mapped to the business entity `ticker`.

## What the pipeline does
- Bootstraps the local Bronze CSV snapshot to HDFS.
- Cleans and standardizes the Bronze data with PySpark.
- Builds Silver as a full-refresh Parquet layer with typed columns, duplicate removal on `(ticker, time)`, forward fill for `open/high/low/close`, and `volume = 0` for missing trading days.
- Builds Gold outputs with per-ticker daily returns, per-ticker monthly summary, market-level daily summary, and a covariance matrix as an additional output.
- Exports Gold outputs into JSON serving files for the dashboard backend.
- Serves the exported data through a backend API so the frontend never reads `hdfs://...` directly.

## Run the Docker demo
1. Start the stack:

```bash
docker compose -f docker/docker-compose.yml up -d --build
```

2. Run the end-to-end pipeline from the Jupyter container:

```bash
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/scripts/run_pipeline.py
```

If you want Discord notifications for that pipeline run, remember that `scripts/run_pipeline.py` runs inside the `jupyter` container. Setting `PIPELINE_DISCORD_WEBHOOK_URL` only on the Windows host is not enough; you must pass it into the container process, for example in PowerShell:

```powershell
$env:PIPELINE_DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/..."
docker compose -f docker/docker-compose.yml exec -e PIPELINE_DISCORD_WEBHOOK_URL=$env:PIPELINE_DISCORD_WEBHOOK_URL jupyter python /home/jovyan/work/scripts/run_pipeline.py
```

3. Export Gold outputs for the backend API:

```bash
docker compose -f docker/docker-compose.yml exec jupyter bash -lc "export PYTHONPATH=/home/jovyan/work/src && python /home/jovyan/work/scripts/export_gold_for_api.py"
```

4. Run the backend API locally from the repo root:

```bash
python -m pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload
```

5. Optional: run each pipeline stage separately:

```bash
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/bootstrap_hdfs.py
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/processing.py
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/analytics.py
```

6. Optional: run the frontend analytics dashboard locally on a machine with Node.js:

```bash
cd frontend
npm install
npm run dev
```

## Verify outputs
- NameNode UI: `http://localhost:9870`
- Jupyter Lab: `http://localhost:8888`
- Backend API docs: `http://localhost:8000/docs`

Spark writes CSV and Parquet outputs as directories, so each HDFS path above will contain part files plus Spark metadata. The backend serving layer reads JSON files under `data/api`.

## Local development
- Local Windows is treated as a development environment only.
- The graded/demo flow is expected to run inside Docker where Spark (inside Jupyter) can resolve `namenode` and write directly to HDFS.
- The backend API phase reads `data/api`, not HDFS.
- The frontend is now an analytics dashboard rather than a scaffolded page, with `Overview`, `Clustering`, `Allocation`, and `Covariance` sections driven by the existing backend contract.
- If you need a fresh raw snapshot, run `src/ingestion.py` first, then rerun the HDFS bootstrap step.
- If you update Gold outputs, rerun the exporter with `PYTHONPATH=/home/jovyan/work/src` before checking the dashboard.

## Optional runtime environment variables
- Pipeline Discord notifications:
  - `PIPELINE_DISCORD_WEBHOOK_URL`
  - `PIPELINE_DISCORD_REQUEST_TIMEOUT_SECONDS`
- Health monitor runtime:
  - `HEALTH_MONITOR_DISCORD_WEBHOOK_URL`
  - `HEALTH_MONITOR_API_URL` (defaults to `http://localhost:8000/health`)
  - `HEALTH_MONITOR_CHECK_INTERVAL_SECONDS` (defaults to `15`)
- `HEALTH_MONITOR_REQUEST_TIMEOUT_SECONDS`

If the webhook variables are not set, the pipeline and health monitor keep running and simply skip Discord notifications.

Runtime note:
- `PIPELINE_DISCORD_WEBHOOK_URL` must be visible inside the `jupyter` container when the pipeline is started with `docker compose exec jupyter ...`.
- `HEALTH_MONITOR_DISCORD_WEBHOOK_URL` only needs to exist in the same runtime where `scripts/monitor_health.py` is actually executed.

## GitHub Actions Discord notifications
- Create the repository secret `GITHUB_DISCORD_WEBHOOK_URL`.
- Point that secret to the Discord webhook of your `github-notifications` channel.
- The CI workflow in `.github/workflows/ci.yml` sends a Discord message when job `build-and-test` succeeds or fails.
- If the secret is missing or empty, CI still runs and simply skips the notification.

## Tests
Run the focused tests locally with:

```bash
pytest -q tests/test_export_gold_for_api.py tests/test_backend_export_repository.py tests/test_backend_api.py
```
