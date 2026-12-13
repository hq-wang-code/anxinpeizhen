# -*- coding: utf-8 -*-
"""运营后台、稽查、大屏、指标与报表路由。"""
from django.urls import path

from ops import views

urlpatterns = [
    path("ops/", views.ops_index, name="ops_index"),
    path("ops/qualifications/", views.ops_qualifications, name="ops_qualifications"),
    path("ops/qualifications/<int:pk>/<str:action>/", views.ops_qualify_action, name="ops_qualify_action"),
    path("ops/orders/", views.ops_orders, name="ops_orders"),
    path("ops/orders/<int:pk>/", views.ops_order_detail, name="ops_order_detail"),
    path("ops/risk/", views.ops_risk, name="ops_risk"),
    path("ops/risk/<int:pk>/close/", views.ops_risk_close, name="ops_risk_close"),
    path("ops/complaints/", views.ops_complaints, name="ops_complaints"),
    path("ops/complaints/<int:pk>/close/", views.ops_complaint_close, name="ops_complaint_close"),
    path("ops/welfare/", views.ops_welfare, name="ops_welfare"),
    path("ops/partners/", views.ops_partners, name="ops_partners"),
    path("ops/logs/", views.ops_logs, name="ops_logs"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("ops/metrics.json", views.metrics_json, name="metrics_json"),
    path("ops/reports/export.csv", views.reports_export, name="reports_export"),
]