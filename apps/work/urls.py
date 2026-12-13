# -*- coding: utf-8 -*-
"""陪诊师端路由。"""
from django.urls import path

from work import views

urlpatterns = [
    path("work/", views.work_index, name="work_index"),
    path("work/hall/", views.hall_index, name="hall_index"),
    path("work/hall/<int:pk>/accept/", views.hall_accept, name="hall_accept"),
    path("work/orders/", views.work_orders, name="work_orders"),
    path("work/checkin/<int:pk>/", views.work_checkin, name="work_checkin"),
    path("work/summary/<int:pk>/", views.work_summary, name="work_summary"),
    path("work/income/", views.work_income, name="work_income"),
    path("work/profile/", views.work_profile, name="work_profile"),
]