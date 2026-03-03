# CHANGELOGS
## Followed by rule
### : date
1. Add: for new features, new logic,...
2. Adjustments: for adjust existing files, include codes and implements
3. Intend: for what's to do next


### : 06/02/2026
1. Add: Configured GitHub Watcher webhook in .github/workflows/ci-cd.yml for Discord notifications on push/PR events.
2. Adjustments: Refactored module imports in src/main.py and src/utils.py. Enhanced Discord notification message in CI/CD workflow.
3. Intend: Verify webhook delivery and pipeline execution.
4. Feature: Upgraded Discord notifications to use Rich Embeds with detailed runtime metrics (Rows Processed, Execution Time, Spark Version) in src/utils.py and src/main.py.
5. Config: Separated webhook configuration: GitHub Watcher for CI/CD events and Pipeline Monitor for Spark application logs.
6. Refactor: Merged `test_webhook.py` logic into `src/config.py`. Implemented `send_github_webhook` with dynamic branch resolution and CI/CD status reporting.
7. CI/CD: Updated `.github/workflows/ci-cd.yml` to use `src/config.py` for notifications, enabling rich embed reports for build status.

### : 07/02/2026
1. Add: Implemented Core Markowitz Portfolio Optimization logic in `src/optimization.py` (calculating optimal weights, expected return, Sharpe ratio).
2. Adjustments:
   - `requirements.txt`: Cleaned dependencies, added `scipy` and pinned `vnstock>=3.0.0` for stability.
   - `src/ingestion.py`: Fixed data download logic to align with `vnstock` 3.x API. Removed emojis for Windows compatibility.
   - `src/main.py`: Orchestrated full pipeline: Ingestion -> Cleaning -> Aggregation -> Optimization.
   - `src/aggregation.py`: Updated `aggregate_data` to transform Spark DataFrame to Wide-Format Pandas DataFrame.
3. Intend: Member 2 and Member 3 to implement comprehensive Cleaning and Aggregation logic respectively.

### : 3/3/2026
1. Add: 
2. Adjustments: 
   - `ci-cd.yml`: Update logic from only notify main branch into all branches
3. Intend: 

