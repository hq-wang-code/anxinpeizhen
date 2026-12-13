#!/usr/bin/env bash
# 本地一键启动（Linux / macOS）。首次运行会建虚拟环境、装依赖、迁移并灌演示数据。
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip >/dev/null
python -m pip install -r requirements.txt

python manage.py migrate

# 空库才灌演示数据，避免覆盖已有数据
if ! python manage.py shell -c "from accounts.models import User; import sys; sys.exit(0 if User.objects.exists() else 1)"; then
  echo "首次启动：写入演示数据 ..."
  python manage.py seed_demo
fi

echo "启动： http://127.0.0.1:8000"
python manage.py runserver 127.0.0.1:8000