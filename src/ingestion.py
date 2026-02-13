from vnstock import Vnstock
import os
import pandas as pd
from datetime import datetime
import time

# Danh sách VN30
tickers = ["ACB", "BID", "CTG", "FPT", "GAS", "HPG", "MBB", "MSN", "MWG", "TCB", 
           "VCB", "VHM", "VIC", "VNM", "VPB", "VRE", "STB", "HDB", "VIB", "TPB", 
           "SSB", "BCM", "GVR", "PLX", "POW", "SAB", "SHB", "VJC", "PNJ", "DGC"]

def _is_rate_limited(err: Exception) -> bool:
    msg = str(err).lower()
    return ("rate limit" in msg) or ("too many request" in msg) or ("429" in msg)



def download_data(
    start_date: str = "2022-01-01",
    delay_seconds: float = 3.5,
    max_retries: int = 5,
    retry_backoff_seconds: float = 5.0,
    rate_limit_wait_seconds: int = 65,
):
    """
    Downloads historical data for VN30 tickers and saves them to 'data/' folder.
    """
    data_dir = os.path.join(os.getcwd(), 'data')
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        print(f"Created directory: {data_dir}")
    
    start_date = '2022-01-01'
    end_date = datetime.now().strftime('%Y-%m-%d')
    
    print(f"Starting data ingestion [VN30] from {start_date} to {end_date}...")
    
    success_count = 0
    client = Vnstock()
    
    for i, ticker in enumerate(tickers, start=1):
        file_path = os.path.join(data_dir, f"{ticker}.csv")

        # Optional: skip if already downloaded (helps reruns)
        if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
            print(f"[SKIP] Already exists: {ticker}")
            success_count += 1
            continue

        attempt = 0
        while attempt < max_retries:
            attempt += 1
            try:
                df = client.stock(symbol=ticker, source="VCI").quote.history(start=start_date, end=end_date)

                if df is not None and not df.empty:
                    df.to_csv(file_path, index=False)
                    print(f"[OK] Downloaded: {ticker} ({len(df)} rows) [{i}/{len(tickers)}]")
                    success_count += 1
                else:
                    print(f"[WARN] No data found: {ticker} [{i}/{len(tickers)}]")
                break  # success or empty -> stop retry loop

            except Exception as e:
                if _is_rate_limited(e):
                    print(f"[RATE LIMIT] {ticker} attempt {attempt}/{max_retries}. Waiting {rate_limit_wait_seconds}s...")
                    time.sleep(rate_limit_wait_seconds)
                else:
                    wait = retry_backoff_seconds * attempt
                    print(f"[ERROR] {ticker} attempt {attempt}/{max_retries}: {e}. Retrying in {wait:.1f}s...")
                    time.sleep(wait)

        # Delay between tickers to keep request rate under limit
        time.sleep(delay_seconds)

    print(f"Ingestion complete. Successfully downloaded {success_count}/{len(tickers)} tickers.")

if __name__ == "__main__":
    download_data()