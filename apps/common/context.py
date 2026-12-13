# -*- coding: utf-8 -*-
"""
文件名: common/context.py
描述: 站点级上下文处理器。向所有业务模板注入站点名、服务时间、热线、合规声明，
      以及导航与角色信息。
"""
from django.conf import settings

from .constants import COMPLIANCE_LONG, COMPLIANCE_SHORT, HOTLINE, SERVICE_HOURS, STATUS_META

SITE_NAME = "安心陪诊"

NAV_ITEMS = [
    {"section": "home", "label": "首页", "url_name": "home"},
    {"section": "services", "label": "服务与价格", "url_name": "services"},
    {"section": "hospitals", "label": "选择院区", "url_name": "hospital_list"},
    {"section": "companions", "label": "找陪诊师", "url_name": "companion_list"},
    {"section": "orders", "label": "我的订单", "url_name": "order_list"},
    {"section": "welfare", "label": "公益专区", "url_name": "welfare_index"},
    {"section": "about", "label": "关于我们", "url_name": "about"},
]


def site_context(request):
    """公共上下文。"""
    user = getattr(request, "user", None)
    role = ""
    if user is not None and getattr(user, "is_authenticated", False):
        role = getattr(user, "role", "")
    return {
        "site_name": SITE_NAME,
        "service_hours": SERVICE_HOURS,
        "hotline": HOTLINE,
        "compliance_short": COMPLIANCE_SHORT,
        "compliance_long": COMPLIANCE_LONG,
        "nav_items": NAV_ITEMS,
        "current_role": role,
        "commission_rate": settings.COMMISSION_RATE,
        "status_meta": STATUS_META,
    }