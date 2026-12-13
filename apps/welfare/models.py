# -*- coding: utf-8 -*-
"""
文件名: welfare/models.py
描述: 公益名额台账与申请。资格由社区/民政线下核验，平台只匹配与回传记录。
"""
from django.db import models


class Welfare(models.Model):
    """公益名额批次。"""

    class Status(models.TextChoices):
        OPEN = "open", "开放申请"
        CLOSED = "closed", "已结束"

    batch_name = models.CharField("名额批次", max_length=80)
    hospital = models.ForeignKey("catalog.Hospital", on_delete=models.CASCADE, related_name="welfares", verbose_name="可用院区")
    community = models.CharField("来源社区/民政", max_length=80, blank=True, default="")
    period = models.CharField("所属周期", max_length=20, blank=True, default="")
    total_quota = models.PositiveIntegerField("发放名额", default=0)
    issued_quota = models.PositiveIntegerField("已认领", default=0)
    used_quota = models.PositiveIntegerField("已核销", default=0)
    status = models.CharField("状态", max_length=20, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField("发布时间", auto_now_add=True)

    class Meta:
        verbose_name = "公益名额"
        verbose_name_plural = "公益名额"
        ordering = ["-created_at"]

    def __str__(self):
        return self.batch_name

    @property
    def usage_rate(self):
        if self.total_quota <= 0:
            return 0.0
        return round(self.used_quota / self.total_quota * 100, 1)


class WelfareApplication(models.Model):
    """公益名额申请与核验。"""

    class Verify(models.TextChoices):
        SUBMITTED = "submitted", "待核验"
        VERIFIED = "verified", "核验通过"
        REJECTED = "rejected", "核验未通过"

    welfare = models.ForeignKey(Welfare, on_delete=models.CASCADE, related_name="applications", verbose_name="名额批次")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="welfare_apps", verbose_name="申请人")
    patient = models.ForeignKey("accounts.Patient", on_delete=models.SET_NULL, null=True, blank=True, verbose_name="就诊人")
    credential_no = models.CharField("社区凭证号", max_length=60, blank=True, default="")
    verify_status = models.CharField("核验状态", max_length=20, choices=Verify.choices, default=Verify.SUBMITTED)
    use_status = models.CharField("核销状态", max_length=20, default="未核销")
    note = models.CharField("备注", max_length=200, blank=True, default="")
    created_at = models.DateTimeField("申请时间", auto_now_add=True)
    verified_at = models.DateTimeField("核验时间", null=True, blank=True)

    class Meta:
        verbose_name = "公益申请"
        verbose_name_plural = "公益申请"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.welfare.batch_name}-{self.user.display_name}"