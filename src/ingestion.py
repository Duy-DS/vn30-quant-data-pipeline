from vnstock import Vnstock
import os
import pandas as pd
from datetime import datetime

# Danh sách VN30
tickers = ["ACB", "BID", "CTG", "FPT", "GAS", "HPG", "MBB", "MSN", "MWG", "TCB", 
           "VCB", "VHM", "VIC", "VNM", "VPB", "VRE", "STB", "HDB", "VIB", "TPB", 
           "SSB", "BCM", "GVR", "PLX", "POW", "SAB", "SHB", "VJC", "PNJ", "DGC"]

def download_data():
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
    
    for ticker in tickers:
        try:
            # Using stock().quote.history() from vnstock 3.x
            # Source 'VCI' is reliable for this version
            df = client.stock(symbol=ticker, source='VCI').quote.history(start=start_date, end=end_date)
            
            if df is not None and not df.empty:
                file_path = os.path.join(data_dir, f"{ticker}.csv")
                df.to_csv(file_path, index=False)
                print(f"[OK] Downloaded: {ticker} ({len(df)} rows)")
                success_count += 1
            else:
                print(f"[WARN] No data found: {ticker}")
                
        except Exception as e:
            print(f"[ERROR] Error downloading {ticker}: {str(e)}")
            
    print(f"Ingestion complete. Successfully downloaded {success_count}/{len(tickers)} tickers.")

if __name__ == "__main__":
    download_data()