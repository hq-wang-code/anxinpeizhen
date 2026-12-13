# -*- coding: utf-8 -*-
"""
文件名: orders/views.py
描述: 用户端订单流程：订单列表、档期选择、确认页、支付结果、订单详情、评价与投诉、取消。
      所有状态变更统一调用 orders.services.apply_transition，视图不直接改状态。
"""
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import Patient
from catalog.models import Companion, Hospital, ServiceType
from common.models import OperationLog
from ops.services import assess_order_risk
from orders.models import Order, Review
from orders.services import TransitionError, apply_transition, generate_order_no, score_companions

INSURANCE_FEE = Decimal("15.00")


def _own_order(request, pk):
    order = get_object_or_404(Order, pk=pk)
    user = request.user
    allowed = user.is_superuser or order.customer_id == user.id
    if user.role == "companion" and order.companion and order.companion.user_id == user.id:
        allowed = True
    if not allowed:
        raise Http404("订单不存在或无权查看。")
    return order


@login_required
def order_list(request):
    """我的订单列表，可按状态过滤。"""
    status = request.GET.get("status", "")
    orders = Order.objects.filter(customer=request.user).select_related(
        "hospital", "service_type", "companion", "patient"
    )
    if status:
        orders = orders.filter(status=status)
    context = {"current_section": "orders", "orders": orders, "active_status": status}
    return render(request, "orders/order_list.html", context)


@login_required
def slot_select(request, hospital_id=None):
    """档期选择：展示可预约时段与陪诊师。支持路径参数或 ?hospital= 查询。"""
    if hospital_id is None:
        hospital_id = request.GET.get("hospital")
    hospital = get_object_or_404(Hospital, pk=hospital_id)
    today = timezone.localdate()
    slots = hospital.slots.filter(date__gte=today).order_by("date", "period")[:14]
    service_id = request.GET.get("service")
    services = ServiceType.objects.filter(is_active=True).order_by("sort_order")
    service = services.filter(pk=service_id).first() if service_id else services.filter(is_welfare=False).first()
    companions = list(hospital.familiar_companions.filter(status=Companion.Status.APPROVED)[:4])
    if not companions:
        companions = list(Companion.objects.filter(status=Companion.Status.APPROVED)[:4])
    date_param = request.GET.get("date", "")
    context = {
        "current_section": "hospitals",
        "hospital": hospital,
        "slots": slots,
        "services": services,
        "service": service,
        "companions": companions,
        "date_param": date_param,
        "today": today,
    }
    return render(request, "orders/slot_select.html", context)


@login_required
def checkout(request):
    """确认下单：逐项列出服务费、可选意外险、院内代缴预算；确认提交后才支付。"""
    if request.method == "POST":
        return _create_order(request)

    hospital = get_object_or_404(Hospital, pk=request.GET.get("hospital"))
    service = get_object_or_404(ServiceType, pk=request.GET.get("service"))
    service_date = request.GET.get("date") or timezone.localdate().isoformat()
    period = request.GET.get("period") or "am"
    companion = None
    if request.GET.get("companion"):
        companion = Companion.objects.filter(pk=request.GET.get("companion")).first()
    patients = request.user.patients.all()
    context = {
        "current_section": "hospitals",
        "hospital": hospital,
        "service": service,
        "service_date": service_date,
        "period": period,
        "period_label": "上午" if period == "am" else "下午",
        "companion": companion,
        "patients": patients,
        "insurance_fee": INSURANCE_FEE,
    }
    return render(request, "orders/checkout.html", context)


def _create_order(request):
    """处理确认下单的 POST：创建订单并模拟支付进入托管。"""
    hospital = get_object_or_404(Hospital, pk=request.POST.get("hospital"))
    service = get_object_or_404(ServiceType, pk=request.POST.get("service"))
    service_date = request.POST.get("service_date") or timezone.localdate().isoformat()
    period = request.POST.get("period") or "am"

    patient = None
    patient_id = request.POST.get("patient_id")
    if patient_id:
        patient = request.user.patients.filter(pk=patient_id).first()
    if patient is None:
        new_name = (request.POST.get("patient_name") or "").strip()
        if new_name:
            patient = Patient.objects.create(
                user=request.user, name=new_name, special_notes=request.POST.get("special_notes", "")
            )
    if patient is None:
        patient = request.user.patients.first()
    if patient is None:
        patient = Patient.objects.create(user=request.user, name=request.user.display_name)

    insurance = INSURANCE_FEE if request.POST.get("insurance") else Decimal("0.00")
    agency = Decimal("0.00")
    fee = service.base_price
    total = fee + insurance + agency

    order = Order.objects.create(
        order_no=generate_order_no(),
        customer=request.user,
        patient=patient,
        hospital=hospital,
        service_type=service,
        companion=None,
        service_date=service_date,
        period=period,
        status=Order.Status.PENDING,
        escrow_status=Order.Escrow.HELD,
        service_fee=fee,
        insurance_fee=insurance,
        agency_fee=agency,
        total_amount=total,
        special_notes=request.POST.get("special_notes", ""),
        price_snapshot={
            "service_name": service.name,
            "hospital": hospital.full_name,
            "service_fee": str(fee),
            "insurance_fee": str(insurance),
            "agency_fee": str(agency),
            "total": str(total),
        },
    )
    apply_transition(order, "pay", actor=request.user.display_name)
    assess_order_risk(order)
    # 为该单生成候选匹配理由，供接单大厅展示
    for item in score_companions(order)[:4]:
        order.match_logs.create(
            companion=item["companion"],
            total_score=item["total_score"],
            factors=item["factors"],
            reason=item["reason"],
        )
    messages.success(request, "下单成功，费用已进入平台托管。")
    return redirect("pay_result", pk=order.pk)


@login_required
def pay_result(request, pk):
    """支付结果页。"""
    order = _own_order(request, pk)
    context = {"current_section": "orders", "order": order}
    return render(request, "orders/pay_result.html", context)


@login_required
def order_detail(request, pk):
    """订单详情：状态机时间轴、打卡记录、凭证与交接清单。"""
    order = _own_order(request, pk)
    nodes = order.nodes.all()
    context = {"current_section": "orders", "order": order, "nodes": nodes}
    return render(request, "orders/order_detail.html", context)


@login_required
def order_cancel(request, pk):
    """取消订单（待接单 / 已接单）。"""
    order = _own_order(request, pk)
    if request.method == "POST":
        try:
            apply_transition(order, "cancel", actor=request.user.display_name,
                             reason=request.POST.get("reason") or "用户取消")
            messages.success(request, "订单已取消，托管费用按规则退回。")
        except TransitionError as exc:
            messages.error(request, str(exc))
    return redirect("order_detail", pk=order.pk)


@login_required
def order_confirm(request, pk):
    """用户确认履约：待确认 → 已完成，生成结算。"""
    order = _own_order(request, pk)
    if request.method == "POST":
        try:
            apply_transition(order, "confirm", actor=request.user.display_name)
            messages.success(request, "已确认履约，平台将按约定结算给陪诊师。")
        except TransitionError as exc:
            messages.error(request, str(exc))
    return redirect("order_detail", pk=order.pk)


@login_required
def order_review(request, pk):
    """评价与投诉页。"""
    order = _own_order(request, pk)
    if request.method == "POST":
        if order.status == Order.Status.COMPLETED and not hasattr(order, "review"):
            tags = request.POST.getlist("tags")
            Review.objects.create(
                order=order,
                score=int(request.POST.get("score") or 5),
                tags=tags,
                content=request.POST.get("content", ""),
            )
            OperationLog.log("提交评价", actor=request.user.display_name, target=order.order_no)
            messages.success(request, "评价已提交，感谢反馈。")
        complaint_type = request.POST.get("complaint_type")
        if complaint_type:
            try:
                apply_transition(order, "complain", actor=request.user.display_name,
                                 complaint_type=complaint_type,
                                 evidence=request.POST.get("complaint_evidence", ""))
                messages.info(request, "投诉已提交，平台将介入处理。")
            except TransitionError as exc:
                messages.error(request, str(exc))
        return redirect("order_detail", pk=order.pk)
    context = {"current_section": "orders", "order": order}
    return render(request, "orders/order_review.html", context)