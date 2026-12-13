#!/bin/sh
# 容器启动脚本：迁移 → 空库自动灌演示数据 → 收集静态 → 启动 gunicorn
set -e
cd /app

python manage.py migrate --noinput

# 仅当库为空（无账号）时写入演示数据，避免覆盖真实数据
if ! python manage.py shell -c "from accounts.models import User; import sys; sys.exit(0 if User.objects.exists() else 1)"; then
    echo "[entrypoint] 空库，写入演示数据 seed_demo ..."
    python manage.py seed_demo
fi

python manage.py collectstatic --noinput

exec gunicorn config.wsgi:application -c gunicorn.conf.py