# -*- coding: utf-8 -*-
"""服务目录路由。"""
from django.urls import path

from catalog import views

urlpatterns = [
    path("services/", views.services, name="services"),
    path("hospitals/", views.hospital_list, name="hospital_list"),
    path("hospitals/<int:pk>/", views.hospital_detail, name="hospital_detail"),
    path("companions/", views.companion_list, name="companion_list"),
    path("companions/<int:pk>/", views.companion_detail, name="companion_detail"),
]