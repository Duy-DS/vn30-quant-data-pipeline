# Sử dụng ảnh Bitnami Spark có sẵn môi trường Spark chuyên nghiệp
FROM bitnami/spark:3.5.0

USER root
WORKDIR /app

# Cài đặt thư viện Python cần thiết
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ mã nguồn
COPY . .

# Đảm bảo folder data tồn tại
RUN mkdir -p data

# Chạy pipeline
CMD ["python", "src/main.py"]