# -*- coding: utf-8 -*-
"""
文件名: common/views.py
描述: 公共门户页：首页与关于我们。首页信息密度优先，突出「做什么、多少钱、怎么查进度」。
"""
from django.shortcuts import render
from django.utils import timezone

from catalog.models import Companion, Hospital, ServiceType
from common.models import Agreement
from ops.metrics import overview
from orders.models import Review


def home(request):
    """首页：数据卡 + 服务宫格 + 服务价格表 + 院区表 + 陪诊师表 + 流程 + FAQ + 侧栏。"""
    metrics = overview()
    hospitals = Hospital.objects.all()[:5]
    services = list(ServiceType.objects.filter(is_active=True).order_by("sort_order"))
    paid_services = [s for s in services if not s.is_welfare][:4]
    welfare_service = next((s for s in services if s.is_welfare), None)
    companions = list(Companion.objects.filter(status=Companion.Status.APPROVED)[:4])
    reviews = list(Review.objects.filter(order__status="completed").select_related("order")[:3])
    hour = timezone.localtime().hour
    greeting = "上午好" if hour < 12 else ("下午好" if hour < 18 else "晚上好")
    user_orders = list(request.user.orders.all()[:3]) if request.user.is_authenticated else []
    context = {
        "current_section": "home",
        "metrics": metrics,
        "hospitals": hospitals,
        "services": services,
        "paid_services": paid_services,
        "welfare_service": welfare_service,
        "companions": companions,
        "reviews": reviews,
        "greeting": greeting,
        "user_orders": user_orders,
        "today": timezone.localdate(),
    }
    return render(request, "home.html", context)


def about(request):
    """关于我们：平台定位、服务边界、合规声明、联系方式。"""
    agreements = Agreement.objects.all()
    context = {
        "current_section": "about",
        "agreements": agreements,
    }
    return render(request, "about.html", context)