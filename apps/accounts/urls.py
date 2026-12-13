# -*- coding: utf-8 -*-
"""账号与个人中心路由。"""
from django.urls import path

from accounts import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("mine/", views.mine, name="mine"),
]