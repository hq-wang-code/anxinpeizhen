# -*- coding: utf-8 -*-
"""公益专区路由。"""
from django.urls import path

from welfare import views

urlpatterns = [
    path("welfare/", views.welfare_index, name="welfare_index"),
]