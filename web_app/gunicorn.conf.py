# Gunicorn配置文件
import multiprocessing
import os

# 服务器配置
bind = f"0.0.0.0:{os.environ.get('PORT', 8000)}"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 100
timeout = 120
keepalive = 2

# 安全设置
limit_request_line = 4096
limit_request_fields = 100
limit_request_field_size = 8192

# 日志配置
loglevel = "info"
accesslog = "logs/gunicorn_access.log"
errorlog = "logs/gunicorn_error.log"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# 进程管理
preload_app = True
daemon = False
pidfile = "logs/gunicorn.pid"

# 性能调优
worker_tmp_dir = "/dev/shm"  # Linux系统，使用内存作为临时目录

# 启动和关闭钩子
def on_starting(server):
    server.log.info("Turabian Web应用正在启动...")

def on_ready(server):
    server.log.info("Turabian Web应用已准备就绪")

def worker_int(worker):
    worker.log.info("Worker收到INT信号")

def on_exit(server):
    server.log.info("Turabian Web应用正在关闭...")