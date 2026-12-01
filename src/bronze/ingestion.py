import os
import time
import random
import argparse
import pandas as pd
from vnstock import Quote
from concurrent.futures import ThreadPoolExecutor, as_completed

VN30_TICKERS = [
    'ACB', 'BCM', 'BID', 'BVH', 'CTG', 'FPT', 'GAS', 'GVR', 'HDB', 'HPG',
    'MBB', 'MSN', 'MWG', 'PLX', 'POW', 'SAB', 'SHB', 'SSB', 'SSI', 'STB',
    'TCB', 'TPB', 'VCB', 'VHM', 'VIB', 'VIC', 'VJC', 'VNM', 'VPB', 'VRE'
]


def fetch_data(symbol, start_date, end_date):
    try:
        delay = random.uniform(3.5, 5.5)
        time.sleep(delay)

        quote = Quote(symbol=symbol, source="VCI")
        data = quote.history(start=start_date, end=end_date)
        if data is not None and not data.empty:
            data["symbol"] = symbol
            return data
    except Exception as e:
        print(f"Error for {symbol}: {e}")
    return None


def run_ingestion(start_date, end_date):
    print("--- Bắt đầu lấy dữ liệu Ingestion cho rổ VN30 ---")
    print(f"Mục tiêu: Từ {start_date} đến {end_date}")

    # 1. ĐỊNH NGHĨA TRƯỚC ĐƯỜNG DẪN VÀ TÊN FILE CỐ ĐỊNH
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    bronze_dir = os.path.join(project_root, 'data', 'bronze')
    os.makedirs(bronze_dir, exist_ok=True)

    # Tên file đã được sửa thành cố định theo ý bạn
    file_name = "vn30_stock_data.csv"
    output_path = os.path.join(bronze_dir, file_name)

    # 2. KIỂM TRA FILE ĐÃ TỒN TẠI CHƯA
    if os.path.exists(output_path):
        print(f"⚡ Nhanh gọn: File {file_name} đã có sẵn trong kho Bronze.")
        print("⏭️ Bỏ qua bước gọi API để tiết kiệm thời gian!")
        # Vẫn trả về tên file để processing.py phía sau biết đường đi tìm
        return file_name

    # 3. NẾU CHƯA CÓ THÌ MỚI BẮT ĐẦU GỌI API KÉO DỮ LIỆU
    print("⏳ Không tìm thấy file cũ, bắt đầu gọi API...")
    all_data = []
    with ThreadPoolExecutor(max_workers=1) as executor:
        futures = {executor.submit(fetch_data, sym, start_date, end_date): sym for sym in VN30_TICKERS}
        for future in as_completed(futures):
            res = future.result()
            if res is not None:
                all_data.append(res)
                print(f"Tải xong {res['symbol'].iloc[0]}")

    # 4. TỔNG HỢP VÀ LƯU FILE
    if all_data:
        vn30_data = pd.concat(all_data, ignore_index=True)
        vn30_data["time"] = pd.to_datetime(vn30_data["time"])
        vn30_data_filtered = vn30_data[
            (vn30_data["time"] >= start_date) & (vn30_data["time"] <= end_date)
        ].copy()

        print(f"Tổng số dòng sau lọc: {len(vn30_data_filtered)}")
        vn30_data_filtered.to_csv(output_path, index=False, encoding="utf-8-sig")
        print(f"✅ Đã lưu file thô mới vào: {output_path}")

        return file_name

    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=str, default="2020-01-01", help="Ngày bắt đầu (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, default="2025-11-30", help="Ngày kết thúc (YYYY-MM-DD)")
    args = parser.parse_args()

    run_ingestion(args.start, args.end)
