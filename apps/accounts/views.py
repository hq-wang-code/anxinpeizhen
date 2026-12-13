# -*- coding: utf-8 -*-
"""
文件名: accounts/views.py
描述: 登录 / 登出（三类角色共用）与个人中心（就诊人、订单、协议边界）。
"""
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render

from accounts.models import User
from common.models import Agreement
from orders.models import Order


def _home_for(user):
    if user.role == User.Role.COMPANION:
        return "work_index"
    if user.role == User.Role.ADMIN or user.is_superuser:
        return "ops_index"
    return "home"


def login_view(request):
    """登录页，登录后按角色进入对应端。"""
    if request.user.is_authenticated:
        return redirect(_home_for(request.user))
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is None:
            messages.error(request, "账号或密码不正确，请重试。")
        else:
            login(request, user)
            return redirect(_home_for(user))
    return render(request, "login.html", {"current_section": "login"})


def logout_view(request):
    logout(request)
    return redirect("login")


def register_view(request):
    """客户自助注册就诊用户账号，注册后自动登录。"""
    if request.user.is_authenticated:
        return redirect(_home_for(request.user))
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        name = (request.POST.get("name") or "").strip()
        phone = (request.POST.get("phone") or "").strip()
        if not username or not password:
            messages.error(request, "请填写账号与密码。")
        elif len(password) < 6:
            messages.error(request, "密码至少 6 位。")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "该账号已被注册，请更换。")
        else:
            user = User.objects.create_user(
                username=username, password=password, role=User.Role.CUSTOMER,
                first_name=name or username, phone=phone,
            )
            login(request, user)
            messages.success(request, "注册成功，欢迎使用安心陪诊。")
            return redirect("home")
    return render(request, "register.html", {"current_section": "login"})


def mine(request):
    """个人中心：就诊人管理、订单、协议与边界说明。"""
    if not request.user.is_authenticated:
        return redirect("login")
    patients = request.user.patients.all()
    orders = Order.objects.filter(customer=request.user).select_related("hospital", "service_type")[:8]
    agreements = Agreement.objects.all()
    context = {
        "current_section": "mine",
        "patients": patients,
        "orders": orders,
        "agreements": agreements,
    }
    return render(request, "mine.html", context)