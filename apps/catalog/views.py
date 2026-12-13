# -*- coding: utf-8 -*-
"""
文件名: catalog/views.py
描述: 服务目录页面：服务与价格、院区列表/详情、陪诊师列表/档案。
"""
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from catalog.models import Companion, Hospital, ServiceType, Slot
from common.models import Agreement
from orders.models import Review


def services(request):
    """服务与价格：边界、费用公示、红线清单、八节点 SOP。"""
    service_list = ServiceType.objects.filter(is_active=True).order_by("sort_order")
    boundary = Agreement.objects.filter(is_boundary=True).first()
    context = {"current_section": "services", "services": service_list, "boundary": boundary}
    return render(request, "catalog/services.html", context)


def hospital_list(request):
    """院区列表，支持关键词搜索。"""
    keyword = (request.GET.get("q") or "").strip()
    hospitals = Hospital.objects.all()
    if keyword:
        hospitals = hospitals.filter(
            Q(name__icontains=keyword) | Q(campus__icontains=keyword) | Q(address__icontains=keyword)
        )
    context = {"current_section": "hospitals", "hospitals": hospitals, "keyword": keyword}
    return render(request, "catalog/hospital_list.html", context)


def hospital_detail(request, pk):
    """院区详情：科室楼层指引、可预约时段、就诊注意事项。"""
    hospital = get_object_or_404(Hospital, pk=pk)
    today = timezone.localdate()
    slots = hospital.slots.filter(date__gte=today).order_by("date", "period")[:14]
    companions = list(
        Companion.objects.filter(status=Companion.Status.APPROVED, familiar_hospitals=hospital)[:4]
    )
    if not companions:
        companions = list(Companion.objects.filter(status=Companion.Status.APPROVED)[:4])
    service_list = ServiceType.objects.filter(is_active=True).order_by("sort_order")
    context = {
        "current_section": "hospitals",
        "hospital": hospital,
        "slots": slots,
        "companions": companions,
        "services": service_list,
        "today": today,
    }
    return render(request, "catalog/hospital_detail.html", context)


def companion_list(request):
    """陪诊师列表，可按院区过滤。"""
    hospital_id = request.GET.get("hospital")
    companions = Companion.objects.filter(status=Companion.Status.APPROVED).prefetch_related("familiar_hospitals")
    selected_hospital = None
    if hospital_id:
        selected_hospital = Hospital.objects.filter(pk=hospital_id).first()
        if selected_hospital:
            companions = companions.filter(familiar_hospitals=selected_hospital)
    context = {
        "current_section": "companions",
        "companions": companions,
        "selected_hospital": selected_hospital,
    }
    return render(request, "catalog/companion_list.html", context)


def companion_detail(request, pk):
    """陪诊师档案：资质已核验标识、培训记录、近 90 天评价。"""
    companion = get_object_or_404(Companion, pk=pk)
    reviews = (
        Review.objects.filter(order__companion=companion, order__status="completed")
        .select_related("order")
        .order_by("-created_at")[:6]
    )
    familiar = companion.familiar_hospitals.all()
    context = {
        "current_section": "companions",
        "companion": companion,
        "reviews": reviews,
        "familiar": familiar,
    }
    return render(request, "catalog/companion_detail.html", context)