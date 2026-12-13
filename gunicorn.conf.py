# gunicorn 运行配置
import os

# 云托管平台（Render/Koyeb 等）会注入 PORT，本地默认 8000
bind = "0.0.0.0:" + os.environ.get("PORT", "8000")
# 演示规模下建议 2 个 worker，配合 SQLite（写锁等待 20s）更稳
workers = int(os.environ.get("WEB_WORKERS", "3"))
worker_class = "sync"
timeout = 60
graceful_timeout = 30
keepalive = 5
accesslog = "-"
errorlog = "-"
capture_output = True