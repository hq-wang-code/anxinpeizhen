# 安心陪诊 · 生产镜像
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod

WORKDIR /app

# 依赖（含 gunicorn）
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# 代码
COPY . .
RUN chmod +x deploy/entrypoint.sh

EXPOSE 8000

# 启动：迁移 → 空库自动灌演示数据 → 收集静态 → gunicorn
CMD ["sh", "deploy/entrypoint.sh"]