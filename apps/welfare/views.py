# -*- coding: utf-8 -*-
"""
文件名: welfare/views.py
描述: 公益专区：名额批次台账、凭证申请与进度。公益订单与服务同标准流程。
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from welfare.models import Welfare, WelfareApplication


@login_required
def welfare_index(request):
    """公益名额台账与申请。"""
    if request.method == "POST":
        welfare = get_object_or_404(Welfare, pk=request.POST.get("welfare_id"))
        if welfare.status != Welfare.Status.OPEN:
            messages.error(request, "该批次名额已结束，无法申请。")
        elif welfare.issued_quota >= welfare.total_quota:
            messages.error(request, "该批次名额已发完。")
        else:
            patient = request.user.patients.filter(pk=request.POST.get("patient_id")).first()
            WelfareApplication.objects.create(
                welfare=welfare,
                user=request.user,
                patient=patient,
                credential_no=(request.POST.get("credential_no") or "").strip(),
                verify_status=WelfareApplication.Verify.SUBMITTED,
            )
            welfare.issued_quota += 1
            welfare.save(update_fields=["issued_quota"])
            messages.success(request, "申请已提交，资格由社区/民政线下核验。")
        return redirect("welfare_index")

    batches = Welfare.objects.select_related("hospital").all()
    applications = request.user.welfare_apps.select_related("welfare", "patient")
    context = {
        "current_section": "welfare",
        "batches": batches,
        "applications": applications,
        "patients": request.user.patients.all(),
    }
    return render(request, "welfare/welfare_index.html", context)