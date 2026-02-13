# Team Guide & Setup Instructions

## 🚀 How to Run the Project

### Prerequisites
- **Python 3.10+**
- **Docker** (Recommended for full pipeline simulation)
- **Git**

### 1. Environment Setup (Local)
Always work in a virtual environment to keep dependencies clean.

```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Install Dependencies
pip install -r requirements.txt
```

### 2. Running the Pipeline
You can run the pipeline locally for development.

```bash
# Run the main pipeline (Ingestion -> Cleaning -> Aggregation -> Optimization)
python src/main.py
```

*Note: If you encounter Hadoop errors on Windows, ignore them if the "Success" message appears, or use Docker.*

### 3. Running with Docker (Production Simulation)
This is the **Gold Standard** for verification.

```bash
# Build Image
docker build -t bigdata_group4 .

# Run Container (Mounting data folder to persist downloads)
docker run -v %cd%/data:/app/data bigdata_group4
```

---

## 📋 Member Task Assignments

As the **System Architect**, I have established the **Skeleton**, **Environment**, and **Core Optimization Logic**. 
Your goal is to fill in the specific logic for your module without breaking the pipeline.

### 👤 Member 2: Data Cleaning & Validation
**File:** `src/cleaning.py`
**Current State:** Minimal stub removing nulls.
**Your Tasks:**
1.  **Impute Missing Values**: Don't just drop rows; use forward-fill or mean-fill where appropriate.
2.  **Outlier Detection**: Identify and handle extreme price spikes.
3.  **Ticker Validation**: Ensure all data belongs to valid VN30 tickers.
4.  **Schema Enforcement**: Ensure output DataFrame has consistent types.

### 👤 Member 3: Data Aggregation & Pivoting
**File:** `src/aggregation.py`
**Current State:** Basic Pandas pivot (placeholder).
**Your Tasks:**
1.  **Scalable Transformation**: Rewrite the pivot logic using **native PySpark functions** (`groupBy`, `pivot`, `agg`) instead of converting to Pandas (which will crash with Big Data).
2.  **Feature Engineering**: Calculate simple moving averages (SMA) or other features if needed before pivoting.
3.  **Optimization**: Ensure the wide-format output matches exactly what `optimization.py` expects (Index=Date, Columns=Tickers).

### 👤 Member 4: DevOps, QA & HDFS
**File:** `Dockerfile`, `src/utils.py`, `tests/`
**Current State:** Basic Dockerfile, no tests.
**Your Tasks:**
1.  **HDFS Integration**: Modify `config.py` and `main.py` to read/write from HDFS instead of local `data/`.
2.  **Unit Testing**: Create `tests/` folder and write `pytest` cases for Cleaning and Aggregation modules.
3.  **Benchmarking**: Measure system performance (RAM/CPU usage) with larger datasets.
4.  **CI/CD**: Enhance GitHub Actions to run these tests automatically.

---

## 🛑 Rules of Engagement
1.  **Do NOT touch `src/optimization.py`** (Architect's Core Logic).
2.  **Do NOT commit `venv/` or `data/*.csv`**.
3.  **Always pull & install requirements** before starting work.
