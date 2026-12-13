# -*- coding: utf-8 -*-
"""
文件名: ops/views.py
描述: 运营后台：总览、资质审核、全量订单、稽查详情、风险工单、投诉、公益台账、日志、
      数据大屏（纯 SVG）、JSON 指标与 CSV 导出。指标统一取自 ops.metrics.overview。
"""
import csv

from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from catalog.models import Companion
from common.models import OperationLog
from common.permissions import role_required
from ops.metrics import complaint_stats, overview
from ops.models import Partner, RiskTicket
from ops.services import close_ticket
from orders.models import Complaint, Order
from welfare.models import Welfare, WelfareApplication

ADMIN_ROLE = ("admin",)


@role_required("admin")
def ops_index(request):
    """后台总览：核心指标 + 风险提醒 + 待办计数。"""
    metrics = overview()
    risk_open = RiskTicket.objects.exclude(status=RiskTicket.Status.CLOSED).count()
    pending_companions = Companion.objects.filter(status=Companion.Status.PENDING).count()
    complaints_open = Complaint.objects.exclude(status=Complaint.Status.CLOSED).count()
    context = {
        "ops_section": "index",
        "metrics": metrics,
        "risk_open": risk_open,
        "pending_companions": pending_companions,
        "complaints_open": complaints_open,
    }
    return render(request, "ops/ops_index.html", context)


@role_required("admin")
def ops_qualifications(request):
    """资质审核：结论必须可解释，支持补交与驳回原因。"""
    companions = Companion.objects.filter(
        status__in=[Companion.Status.PENDING, Companion.Status.REJECTED]
    ).select_related("user")
    reviewed = Companion.objects.filter(
        status__in=[Companion.Status.APPROVED, Companion.Status.EXPIRED]
    ).select_related("user")[:10]
    context = {"ops_section": "qualifications", "companions": companions, "reviewed": reviewed}
    return render(request, "ops/ops_qualifications.html", context)


@role_required("admin")
def ops_qualify_action(request, pk, action):
    """审核动作：approve 通过 / reject 驳回（记录理由）。"""
    companion = get_object_or_404(Companion, pk=pk)
    if action == "approve":
        companion.status = Companion.Status.APPROVED
        companion.reject_reason = ""
        OperationLog.log("资质审核通过", actor=request.user.display_name, target=companion.real_name)
        messages.success(request, f"已通过 {companion.real_name} 的资质审核。")
    elif action == "reject":
        companion.status = Companion.Status.REJECTED
        companion.reject_reason = request.POST.get("reason") or "材料不齐，需补充"
        OperationLog.log("资质审核驳回", actor=request.user.display_name, target=companion.real_name,
                         detail=companion.reject_reason)
        messages.info(request, f"已驳回 {companion.real_name}，并记录原因。")
    companion.save()
    return redirect("ops_qualifications")


@role_required("admin")
def ops_orders(request):
    """全量订单监控。"""
    status = request.GET.get("status", "")
    keyword = (request.GET.get("q") or "").strip()
    orders = Order.objects.select_related("hospital", "service_type", "customer", "companion")
    if status:
        orders = orders.filter(status=status)
    if keyword:
        orders = orders.filter(order_no__icontains=keyword)
    context = {"ops_section": "orders", "orders": orders[:100], "active_status": status, "keyword": keyword}
    return render(request, "ops/ops_orders.html", context)


@role_required("admin")
def ops_order_detail(request, pk):
    """稽查详情：状态机时间轴、匹配理由、风控与投诉。"""
    order = get_object_or_404(Order, pk=pk)
    context = {
        "ops_section": "orders",
        "order": order,
        "nodes": order.nodes.all(),
        "match_logs": order.match_logs.select_related("companion")[:5],
        "risk_tickets": order.risk_tickets.all(),
        "complaints": order.complaints.all(),
    }
    return render(request, "ops/ops_order_detail.html", context)


@role_required("admin")
def ops_risk(request):
    """风险工单：时间 + 动作 + 责任人。"""
    tickets = RiskTicket.objects.select_related("order").all()
    context = {"ops_section": "risk", "tickets": tickets}
    return render(request, "ops/ops_risk.html", context)


@role_required("admin")
def ops_risk_close(request, pk):
    """闭环风险工单。"""
    ticket = get_object_or_404(RiskTicket, pk=pk)
    if request.method == "POST":
        close_ticket(ticket, request.user.display_name, request.POST.get("conclusion") or "已处置")
        OperationLog.log("风险工单闭环", actor=request.user.display_name, target=ticket.order.order_no)
        messages.success(request, "风险工单已闭环。")
    return redirect("ops_risk")


@role_required("admin")
def ops_complaints(request):
    """投诉处理。"""
    complaints = Complaint.objects.select_related("order").all()
    stats = complaint_stats()
    context = {"ops_section": "complaints", "complaints": complaints, "stats": stats}
    return render(request, "ops/ops_complaints.html", context)


@role_required("admin")
def ops_complaint_close(request, pk):
    """投诉闭环：记录判定结论与处理结果。"""
    complaint = get_object_or_404(Complaint, pk=pk)
    if request.method == "POST":
        complaint.status = Complaint.Status.CLOSED
        complaint.conclusion = request.POST.get("conclusion") or "已核实并处理"
        complaint.result = request.POST.get("result") or "退款/协调完成"
        complaint.handler = request.user.display_name
        complaint.closed_at = timezone.now()
        complaint.save()
        OperationLog.log("投诉闭环", actor=request.user.display_name, target=complaint.order.order_no,
                         detail=complaint.conclusion)
        messages.success(request, "投诉已闭环。")
    return redirect("ops_complaints")


@role_required("admin")
def ops_welfare(request):
    """公益台账：批次与申请记录。"""
    batches = Welfare.objects.select_related("hospital").all()
    applications = WelfareApplication.objects.select_related("welfare", "user", "patient").all()
    context = {"ops_section": "welfare", "batches": batches, "applications": applications}
    return render(request, "ops/ops_welfare.html", context)


@role_required("admin")
def ops_partners(request):
    """合作机构。"""
    partners = Partner.objects.all()
    context = {"ops_section": "partners", "partners": partners}
    return render(request, "ops/ops_partners.html", context)


@role_required("admin")
def ops_logs(request):
    """操作日志（留痕）。"""
    logs = OperationLog.objects.all()[:200]
    context = {"ops_section": "logs", "logs": logs}
    return render(request, "ops/ops_logs.html", context)


@role_required("admin")
def dashboard(request):
    """数据大屏：纯 SVG，指标口径与后台一致。"""
    context = {"metrics": overview()}
    return render(request, "ops/dashboard.html", context)


@role_required("admin")
def metrics_json(request):
    """JSON 指标接口（供外部/大屏轮询，口径同 overview）。"""
    data = overview()
    data.pop("recent_orders", None)
    return JsonResponse(data, json_dumps_params={"ensure_ascii": False})


@role_required("admin")
def reports_export(request):
    """CSV 报表导出。"""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="anxin_orders.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["订单号", "状态", "院区", "服务", "下单用户", "陪诊师", "金额", "支付时间", "创建时间"])
    for order in Order.objects.select_related("hospital", "service_type", "customer", "companion"):
        writer.writerow([
            order.order_no,
            order.status_label,
            order.hospital.full_name,
            order.service_type.name,
            order.customer.display_name,
            order.companion.real_name if order.companion else "待接单",
            f"{order.total_amount}",
            order.paid_at.strftime("%Y-%m-%d %H:%M") if order.paid_at else "",
            order.created_at.strftime("%Y-%m-%d %H:%M"),
        ])
    return response