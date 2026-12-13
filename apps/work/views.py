# -*- coding: utf-8 -*-
"""
文件名: work/views.py
描述: 陪诊师端：工作台、接单大厅（匹配理由 + 高风险标记）、我的订单、
      服务打卡、服务小结、收入结算、培训档案。状态流转统一走 apply_transition。
"""
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.db.models import Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from catalog.models import Companion
from common.permissions import role_required
from orders.models import Order, Settlement
from orders.services import TransitionError, apply_transition, score_companions


def _my_companion(request):
    comp = Companion.objects.filter(user=request.user).first()
    if comp is None:
        raise Http404("未找到陪诊师档案。")
    return comp


@role_required("companion")
def work_index(request):
    """工作台：待服务/进行中订单、今日收入预估、资质到期提醒。"""
    comp = _my_companion(request)
    active = comp.orders.exclude(
        status__in=[Order.Status.COMPLETED, Order.Status.CANCELLED, Order.Status.COMPLAINING]
    ).select_related("hospital", "service_type", "patient")
    today = timezone.localdate()
    today_income = (
        Settlement.objects.filter(companion=comp, created_at__date=today).aggregate(total=Sum("net_amount"))["total"]
        or Decimal("0")
    )
    hall_count = Order.objects.filter(status=Order.Status.PENDING).count()
    expired = any(item["status"] == "已过期" for item in comp.cert_labels)
    context = {
        "current_role_section": "work",
        "companion": comp,
        "active_orders": active,
        "today_income": today_income,
        "hall_count": hall_count,
        "cert_expired": expired,
    }
    return render(request, "work/work_index.html", context)


@role_required("companion")
def hall_index(request):
    """接单大厅：最小信息卡片 + 匹配理由 + 高风险标记。接单后才解锁就诊人信息。"""
    comp = _my_companion(request)
    pending = Order.objects.filter(status=Order.Status.PENDING).select_related(
        "hospital", "service_type", "patient"
    )
    cards = []
    for order in pending:
        logs = order.match_logs.all()
        mine = next((log for log in logs if log.companion_id == comp.id), None)
        if mine is None:
            scored = score_companions(order)
            best = next((s for s in scored if s["companion"].id == comp.id), None)
            reason = best["reason"] if best else "暂无匹配评分"
            score = best["total_score"] if best else 0
        else:
            reason = mine.reason
            score = mine.total_score
        cards.append({"order": order, "reason": reason, "score": score})
    cards.sort(key=lambda c: c["score"], reverse=True)
    context = {"current_role_section": "work", "companion": comp, "cards": cards}
    return render(request, "work/hall_index.html", context)


@role_required("companion")
def hall_accept(request, pk):
    """抢单。"""
    comp = _my_companion(request)
    order = get_object_or_404(Order, pk=pk)
    try:
        apply_transition(order, "accept", actor=comp.real_name, companion=comp)
        messages.success(request, f"已接单：{order.order_no}")
    except TransitionError as exc:
        messages.error(request, str(exc))
    return redirect("hall_index")


@role_required("companion")
def work_orders(request):
    """我的订单：待服务/服务中/待结算。"""
    comp = _my_companion(request)
    status = request.GET.get("status", "")
    orders = comp.orders.select_related("hospital", "service_type", "patient")
    if status:
        orders = orders.filter(status=status)
    context = {"current_role_section": "work", "companion": comp, "orders": orders, "active_status": status}
    return render(request, "work/work_orders.html", context)


@role_required("companion")
def work_checkin(request, pk):
    """服务打卡：到院定位打卡 + 逐项节点打卡。"""
    comp = _my_companion(request)
    order = get_object_or_404(Order, pk=pk, companion=comp)
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "arrive":
                apply_transition(order, "arrive", actor=comp.real_name,
                                 location=request.POST.get("location") or order.hospital.campus)
                messages.success(request, "到院打卡成功。")
            elif action == "node":
                apply_transition(
                    order, "node", actor=comp.real_name,
                    node_type=request.POST.get("node_type", "exam"),
                    title=request.POST.get("title", "节点打卡"),
                    location=request.POST.get("location", ""),
                    evidence=request.POST.get("evidence", ""),
                )
                messages.success(request, "节点已打卡。")
        except TransitionError as exc:
            messages.error(request, str(exc))
        return redirect("work_checkin", pk=order.pk)
    context = {"current_role_section": "work", "companion": comp, "order": order, "nodes": order.nodes.all()}
    return render(request, "work/work_checkin.html", context)


@role_required("companion")
def work_summary(request, pk):
    """服务小结与交接清单提交。"""
    comp = _my_companion(request)
    order = get_object_or_404(Order, pk=pk, companion=comp)
    if request.method == "POST":
        try:
            apply_transition(
                order, "summary", actor=comp.real_name,
                summary=request.POST.get("summary", ""),
                handover=request.POST.get("handover", ""),
            )
            messages.success(request, "服务小结已提交，等待用户确认。")
            return redirect("work_orders")
        except TransitionError as exc:
            messages.error(request, str(exc))
    context = {"current_role_section": "work", "companion": comp, "order": order}
    return render(request, "work/work_summary.html", context)


@role_required("companion")
def work_income(request):
    """收入结算明细。"""
    comp = _my_companion(request)
    settlements = comp.settlements.select_related("order").all()
    total = settlements.aggregate(total=Sum("net_amount"))["total"] or Decimal("0")
    context = {"current_role_section": "work", "companion": comp, "settlements": settlements, "total": total}
    return render(request, "work/work_income.html", context)


@role_required("companion")
def work_profile(request):
    """培训与档案：课程、考核成绩、资质材料、承诺书。"""
    comp = _my_companion(request)
    courses = [
        {"name": "服务边界与合规", "score": "考核通过"},
        {"name": "医院流程实务", "score": "流程排序题通过"},
        {"name": "沟通与转述", "score": "情景评分合格"},
        {"name": "隐私与数据", "score": "条款测试通过"},
        {"name": "安全与应急", "score": "案例处置合格"},
    ]
    context = {"current_role_section": "work", "companion": comp, "courses": courses}
    return render(request, "work/work_profile.html", context)