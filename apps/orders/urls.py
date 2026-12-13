# -*- coding: utf-8 -*-
"""用户端订单流程路由。"""
from django.urls import path

from orders import views

urlpatterns = [
    path("orders/", views.order_list, name="order_list"),
    path("booking/slot/<int:hospital_id>/", views.slot_select, name="slot_select"),
    path("booking/slot/", views.slot_select, name="slot_select_query"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/pay-result/<int:pk>/", views.pay_result, name="pay_result"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("orders/<int:pk>/cancel/", views.order_cancel, name="order_cancel"),
    path("orders/<int:pk>/confirm/", views.order_confirm, name="order_confirm"),
    path("orders/<int:pk>/review/", views.order_review, name="order_review"),
]