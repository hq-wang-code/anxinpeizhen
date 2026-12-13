# -*- coding: utf-8 -*-
"""
文件名: config/jinja2.py
描述: Jinja2 环境。注入 url()/static() 全局函数与常用过滤器（金额、状态中文）。
      csrf_input / request / messages 由 Django Jinja2 后端在渲染时自动提供。
"""
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from jinja2 import Environment


def _currency(value) -> str:
    try:
        return f"¥{float(value):,.2f}"
    except (TypeError, ValueError):
        return "¥0.00"


def _pct(value) -> str:
    try:
        return f"{float(value) * 100:.0f}%"
    except (TypeError, ValueError):
        return "0%"


def _url(viewname, *args, **kwargs):
    """兼容 Django 模板 {{ url }}：支持位置参数与关键字参数。"""
    return reverse(viewname, args=args or None, kwargs=kwargs or None)


def environment(**options) -> Environment:
    env = Environment(**options)
    env.globals.update({"url": _url, "static": static, "now": timezone.now})
    env.filters.update({"currency": _currency, "pct": _pct})
    return env