# -*- coding: utf-8 -*-
"""生产环境配置：关闭调试，强制读取 SECRET_KEY 与 ALLOWED_HOSTS。"""
import os

from .base import *  # noqa: F401,F403

DEBUG = False
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1").split(",")