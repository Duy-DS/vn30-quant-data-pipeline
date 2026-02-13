FROM python:3.11-slim-bookworm

WORKDIR /app

# Cài đặt OpenJDK 17 (Bắt buộc cho Spark 3.5+)
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    openjdk-17-jre-headless \
    procps \
 && rm -rf /var/lib/apt/lists/*

    
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH="$JAVA_HOME/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code vào
COPY . .

RUN mkdir -p data

# Mặc định chạy pipeline chính
CMD ["python", "src/main.py"]