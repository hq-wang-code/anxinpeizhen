# -*- coding: utf-8 -*-
"""
文件名: build_package.py
描述: 生成参赛作品 zip（按提交规范命名：作品名称_队伍名称_版本号_联系方式.zip）。
      含源码、依赖说明、安装包、离线演示站、离线快照、截图、部署套件、说明文档/PPT。
      排除缓存、虚拟环境、构建产物与密钥。输出到 dist/。
用法：
      python scripts/build_package.py
      TEAM_NAME=星河队 CONTACT=13800000000 VERSION=v1.0 python scripts/build_package.py
"""
import os
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "dist")

PROJECT = os.environ.get("PROJECT_NAME", "安心陪诊")
TEAM = os.environ.get("TEAM_NAME", "参赛队")
VERSION = os.environ.get("VERSION", "v1.0")
CONTACT = os.environ.get("CONTACT", "13800000000")
BASE = f"{PROJECT}_{TEAM}_{VERSION}_{CONTACT}"

INCLUDE = [
    "manage.py", "requirements.txt", "README.md", ".env.example",
    "Dockerfile", "docker-compose.yml", "gunicorn.conf.py", ".dockerignore",
    "start.sh", "start.bat",
    "config", "apps", "templates", "static", "scripts", "deploy",
    "offline", "offline_demo", "docs", "db.sqlite3",
]
EXCLUDE_DIRS = {"__pycache__", ".git", ".venv", "venv", "staticfiles", "media",
                "dist", ".libs", ".idea", ".mypy_cache", ".pytest_cache"}
EXCLUDE_FILES = {".env", ".DS_Store"}


def should_skip(name):
    if name in EXCLUDE_DIRS or name in EXCLUDE_FILES:
        return True
    return name.endswith((".pyc", ".pyo", ".zip"))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    stamp = "" if VERSION else "_" + time.strftime("%Y%m%d")
    zip_path = os.path.join(OUT_DIR, f"{BASE}{stamp}.zip")
    count = 0
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for item in INCLUDE:
            src = os.path.join(ROOT, item)
            if not os.path.exists(src):
                continue
            if os.path.isfile(src):
                if not should_skip(os.path.basename(src)):
                    zf.write(src, os.path.join(BASE, item))
                    count += 1
                continue
            for dirpath, dirnames, filenames in os.walk(src):
                dirnames[:] = [d for d in dirnames if not should_skip(d)]
                for fn in filenames:
                    if should_skip(fn):
                        continue
                    abs_path = os.path.join(dirpath, fn)
                    rel = os.path.relpath(abs_path, ROOT)
                    zf.write(abs_path, os.path.join(BASE, rel))
                    count += 1
    size_mb = os.path.getsize(zip_path) / 1024 / 1024
    print(f"参赛作品包已生成：{zip_path}")
    print(f"文件数：{count}，大小：{size_mb:.2f} MB")
    print("提示：如需按真实队伍信息命名，可设置环境变量 TEAM_NAME / CONTACT / VERSION 后重跑。")


if __name__ == "__main__":
    main()