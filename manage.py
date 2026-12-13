#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""安心陪诊 · Django 管理入口。

常用命令：
    python manage.py migrate            # 初始化数据库
    python manage.py seed_demo          # 写入演示数据
    python manage.py runserver          # 启动本地服务（127.0.0.1:8000）
"""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "无法导入 Django，请先执行： python -m pip install -r requirements.txt"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()