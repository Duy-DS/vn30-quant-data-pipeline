FROM python:3.9-slim

# Cài đặt OpenJDK 17 (Bắt buộc cho Spark 3.5+)
RUN apt-get update && \
    apt-get install -y openjdk-17-jre-headless && \
    apt-get clean;

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy source code vào
COPY src/ ./src/

# Mặc định chạy pipeline chính
CMD ["python", "src/main.py"]