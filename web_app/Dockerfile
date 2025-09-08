# Turabian格式校验Web应用 Dockerfile

FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    libxml2-dev \
    libxslt-dev \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY web_app/requirements_web.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements_web.txt

# 复制应用代码
COPY web_app/ .

# 复制父目录的配置和源码
COPY config/ /app/config/
COPY src/ /app/src/

# 创建必要的目录
RUN mkdir -p logs static/uploads

# 设置环境变量
ENV FLASK_ENV=production
ENV PYTHONPATH=/app:/app/src
ENV PORT=8000

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/status || exit 1

# 启动应用
CMD ["gunicorn", "--config", "gunicorn.conf.py", "wsgi:app"]