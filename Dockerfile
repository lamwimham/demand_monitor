# Dockerfile for Demand Monitor

FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建数据和日志目录
RUN mkdir -p data logs

# 暴露 API 端口
EXPOSE 8000

# 默认命令：运行 API 服务
CMD ["python", "src/main.py", "--dashboard"]
