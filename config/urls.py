# -*- coding: utf-8 -*-
"""
文件名: config/urls.py
描述: 根路由。业务页面挂载于根，Django 自带 admin 仅保留 /django-admin/。
      开发：staticfiles 自动服务静态；生产容器（SERVE_STATIC=1）由 Django 直接服务 STATIC_ROOT。
"""
import os

from django.conf import settings
from django.contrib import admin
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("common.urls")),
    path("", include("accounts.urls")),
    path("", include("catalog.urls")),
    path("", include("orders.urls")),
    path("", include("welfare.urls")),
    path("", include("work.urls")),
    path("", include("ops.urls")),
]

if settings.DEBUG:
    urlpatterns += staticfiles_urlpatterns()
elif os.environ.get("SERVE_STATIC") == "1":
    # 单容器部署时由 Django 服务已 collectstatic 的静态资源（演示规模足够）。
    urlpatterns += [
        re_path(r"^static/(?P<path>.*)$", serve, {"document_root": settings.STATIC_ROOT}),
    ]