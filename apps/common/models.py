# -*- coding: utf-8 -*-
"""
文件名: common/models.py
描述: 公共模型。OperationLog 记录全链路留痕（时间 + 动作 + 责任人）；
      Agreement 存放协议、边界说明与隐私政策文本。
"""
from django.db import models


class OperationLog(models.Model):
    """操作留痕。所有关键动作统一记录时间、动作、责任人、对象。"""

    action = models.CharField("动作", max_length=60)
    actor = models.CharField("责任人", max_length=60, blank=True, default="系统")
    target = models.CharField("对象", max_length=80, blank=True, default="")
    detail = models.TextField("详情", blank=True, default="")
    created_at = models.DateTimeField("时间", auto_now_add=True)

    class Meta:
        verbose_name = "操作日志"
        verbose_name_plural = "操作日志"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%m-%d %H:%M} {self.actor} {self.action}"

    @classmethod
    def log(cls, action, actor="系统", target="", detail=""):
        """便捷写入日志。"""
        return cls.objects.create(action=action, actor=actor, target=target, detail=detail)


class Agreement(models.Model):
    """协议与边界说明文本。"""

    code = models.CharField("协议编码", max_length=40, unique=True)
    title = models.CharField("协议标题", max_length=100)
    version = models.CharField("版本", max_length=20, default="V1.0")
    content = models.TextField("正文", blank=True, default="")
    is_boundary = models.BooleanField("是否边界说明", default=False)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "协议"
        verbose_name_plural = "协议"
        ordering = ["code"]

    def __str__(self):
        return f"{self.title} {self.version}"