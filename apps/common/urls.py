# -*- coding: utf-8 -*-
"""门户与关于路由。"""
from django.urls import path

from common import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
]