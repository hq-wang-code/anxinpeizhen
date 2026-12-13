@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d %~dp0
title 安心陪诊 · 一键启动
echo ============================================
echo            安心陪诊 · 一键启动
echo ============================================
echo.

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo [错误] 本机未检测到 Python。
  echo 请先安装 Python 3.10 或更高版本: https://www.python.org/downloads/
  echo 安装时请勾选 Add Python to PATH，装好后重新双击本文件。
  echo.
  start "" https://www.python.org/downloads/
  pause
  exit /b 1
)
echo 使用 Python 命令: %PY%
echo.

echo [1/4] 创建虚拟环境 .venv ...
if not exist ".venv" (
  %PY% -m venv .venv
  if errorlevel 1 goto fail
)
call ".venv\Scripts\activate.bat"

echo [2/4] 安装依赖（首次需要联网，约 1-2 分钟）...
python -m pip install --upgrade pip >nul 2>nul
python -m pip install -r requirements.txt
if errorlevel 1 goto fail

echo [3/4] 初始化数据库与演示数据...
python manage.py migrate --noinput
if errorlevel 1 goto fail
python manage.py shell -c "from accounts.models import User; import sys; sys.exit(0 if User.objects.exists() else 1)"
if errorlevel 1 (
  echo 首次启动，写入演示数据...
  python manage.py seed_demo
)

echo [4/4] 启动服务...
echo 即将打开浏览器: http://127.0.0.1:8000/login/
start "" http://127.0.0.1:8000/login/
python manage.py runserver 127.0.0.1:8000
goto end

:fail
echo.
echo [启动失败] 请把上面的错误信息截图保存，联系技术支持。
pause
exit /b 1

:end
pause