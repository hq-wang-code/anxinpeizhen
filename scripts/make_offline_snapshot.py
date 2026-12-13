# -*- coding: utf-8 -*-
"""
文件名: make_offline_snapshot.py
描述: 生成可 file:// 直接打开的离线快照（首页）。把 /static/ 改为相对 static/，
      并复制静态资源到 offline/，断网双击 offline/index.html 即可查看。
"""
import os
import shutil
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402


def main():
    out_dir = "offline"
    os.makedirs(out_dir, exist_ok=True)
    html = Client().get("/").content.decode("utf-8")
    html = html.replace('href="/static/', 'href="static/').replace('src="/static/', 'src="static/')
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    static_src = str(settings.STATICFILES_DIRS[0])
    static_dst = os.path.join(out_dir, "static")
    if os.path.exists(static_dst):
        shutil.rmtree(static_dst)
    shutil.copytree(static_src, static_dst)
    print("离线快照已生成：", os.path.abspath(os.path.join(out_dir, "index.html")))


if __name__ == "__main__":
    main()