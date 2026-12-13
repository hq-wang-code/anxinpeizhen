# -*- coding: utf-8 -*-
"""
文件名: ops/models.py
描述: 运营端模型。RiskTicket 记录风险工单（时间 + 动作 + 责任人时间线）；
      Partner 记录 B 端合作机构。
"""
from django.db import models


class RiskTicket(models.Model):
    """风险工单。"""

    class Status(models.TextChoices):
        OPEN = "open", "待处置"
        HANDLING = "handling", "处置中"
        CLOSED = "closed", "已闭环"

    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="risk_tickets", verbose_name="订单")
    rule = models.CharField("触发规则", max_length=60)
    level = models.CharField("风险等级", max_length=10, default="mid")
    trigger_reason = models.TextField("触发原因", blank=True, default="")
    status = models.CharField("状态", max_length=20, choices=Status.choices, default=Status.OPEN)
    handler = models.CharField("责任人", max_length=40, blank=True, default="")
    conclusion = models.TextField("处置结论", blank=True, default="")
    timeline = models.JSONField("处置时间线", default=list, blank=True)
    created_at = models.DateTimeField("触发时间", auto_now_add=True)
    closed_at = models.DateTimeField("闭环时间", null=True, blank=True)

    class Meta:
        verbose_name = "风险工单"
        verbose_name_plural = "风险工单"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order.order_no} {self.rule}"


class Partner(models.Model):
    """B 端合作机构。"""

    name = models.CharField("机构名称", max_length=100)
    partner_type = models.CharField("类型", max_length=30, default="养老院")
    cooperation_form = models.CharField("合作形式", max_length=120, blank=True, default="")
    platform_benefit = models.CharField("平台收益", max_length=120, blank=True, default="")
    partner_benefit = models.CharField("对方收益", max_length=120, blank=True, default="")
    status = models.CharField("状态", max_length=20, default="洽谈中")
    contact = models.CharField("联系人", max_length=60, blank=True, default="")
    created_at = models.DateTimeField("建档时间", auto_now_add=True)

    class Meta:
        verbose_name = "合作机构"
        verbose_name_plural = "合作机构"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name