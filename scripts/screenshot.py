# -*- coding: utf-8 -*-
"""
文件名: screenshot.py
描述: 使用本机 Chromium 无头模式截图（无需 Playwright 驱动）。
      · 公开页：直接截取运行中的站点；
      · 登录页：用 Django Client 渲染后写入 offline/ 预览文件，再本地截取；
      · 覆盖 1440px 桌面与 500px 移动视口，并额外截取 /?cozy=1 常驻加载态。
前置：已启动 runserver 127.0.0.1:8000。
用法：python scripts/screenshot.py
"""
import glob
import os
import subprocess
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402

BASE = "http://127.0.0.1:8000"
OUT = "docs/screenshots"


def find_chrome():
    patterns = [
        os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux/chrome"),
        os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-linux/headless_shell"),
    ]
    for pat in patterns:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    return "chromium"


CHROME = find_chrome()


def shot(url, name, width, height):
    out = os.path.join(OUT, f"{name}.png")
    cmd = [
        CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
        f"--window-size={width},{height}", f"--screenshot={out}", url,
    ]
    subprocess.run(cmd, capture_output=True, timeout=60)
    ok = os.path.exists(out)
    print(("OK  " if ok else "MISS") + f" {name}  ({width}x{height})  {url}")
    return ok


def preview(client, path, name):
    """渲染登录态页面到 offline 预览文件（静态资源用相对路径），返回 file:// URL。"""
    html = client.get(path).content.decode("utf-8")
    html = html.replace('href="/static/', 'href="static/').replace('src="/static/', 'src="static/')
    fname = f"_preview_{name}.html"
    fpath = os.path.abspath(os.path.join("offline", fname))
    with open(fpath, "w", encoding="utf-8") as fh:
        fh.write(html)
    return "file://" + fpath


def main():
    os.makedirs(OUT, exist_ok=True)

    public = [("home", "/"), ("services", "/services/"), ("hospitals", "/hospitals/"),
              ("companions", "/companions/"), ("about", "/about/")]
    for name, path in public:
        shot(BASE + path, f"{name}_1440", 1440, 2000)
        shot(BASE + path, f"{name}_500", 500, 2400)

    # 常驻加载态验收
    shot(BASE + "/?cozy=1", "cozy_1440", 1440, 900)

    # 登录态预览
    admin = Client()
    admin.force_login(_user("admin_demo"))
    for name, path in [("ops", "/ops/"), ("dashboard", "/dashboard/"),
                       ("ops_orders", "/ops/orders/"), ("ops_risk", "/ops/risk/")]:
        shot(preview(admin, path, name), f"{name}_1440", 1440, 2000)

    companion = Client()
    companion.force_login(_user("companion_demo"))
    for name, path in [("work_hall", "/work/hall/"), ("work_index", "/work/")]:
        shot(preview(companion, path, name), f"{name}_1440", 1440, 1600)

    user = Client()
    user.force_login(_user("user_demo"))
    for name, path in [("order_list", "/orders/"), ("mine", "/mine/")]:
        shot(preview(user, path, name), f"{name}_1440", 1440, 1600)

    print("截图目录：", os.path.abspath(OUT))


def _user(username):
    from accounts.models import User

    return User.objects.get(username=username)


if __name__ == "__main__":
    main()