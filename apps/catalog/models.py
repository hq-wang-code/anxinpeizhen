# -*- coding: utf-8 -*-
"""
文件名: catalog/models.py
描述: 服务目录：医院院区、服务类型与定价、可预约时段、陪诊师档案。
      平均等待时长为平台历史订单口径，非医院官方数据。
"""
from decimal import Decimal

from django.db import models


class Hospital(models.Model):
    """医院院区。"""

    name = models.CharField("医院名称", max_length=80)
    campus = models.CharField("院区名称", max_length=80)
    city = models.CharField("城市", max_length=40, default="本市")
    address = models.CharField("院区地址", max_length=200)
    departments = models.JSONField("科室分布", default=list, blank=True)
    avg_wait_minutes = models.PositiveIntegerField("平均等待时长(分钟)", default=40)
    distance_grade = models.CharField("距离分级", max_length=20, default="适中")
    notice = models.TextField("就诊注意事项", blank=True, default="")
    cover_emoji = models.CharField("院区图标", max_length=8, default="🏥")
    sort_order = models.PositiveIntegerField("排序", default=0)

    class Meta:
        verbose_name = "医院院区"
        verbose_name_plural = "医院院区"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.name}{self.campus}"


class ServiceType(models.Model):
    """服务类型与定价框架。价格由后台维护，前端不得写死金额。"""

    code = models.CharField("服务编码", max_length=40, unique=True)
    name = models.CharField("服务名称", max_length=60)
    duration_desc = models.CharField("服务时长", max_length=60)
    base_price = models.DecimalField("参考价格", max_digits=10, decimal_places=2, default=Decimal("0"))
    includes = models.JSONField("包含内容", default=list, blank=True)
    description = models.TextField("服务说明", blank=True, default="")
    is_welfare = models.BooleanField("是否公益", default=False)
    is_active = models.BooleanField("是否上架", default=True)
    sort_order = models.PositiveIntegerField("排序", default=0)

    class Meta:
        verbose_name = "服务类型"
        verbose_name_plural = "服务类型"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.name


class Slot(models.Model):
    """可预约时段与名额。"""

    class Period(models.TextChoices):
        AM = "am", "上午"
        PM = "pm", "下午"

    PERIOD_LABELS = dict(Period.choices)

    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="slots", verbose_name="院区")
    date = models.DateField("日期")
    period = models.CharField("时段", max_length=10, choices=Period.choices, default=Period.AM)
    total_quota = models.PositiveIntegerField("总名额", default=10)
    booked_quota = models.PositiveIntegerField("已预约", default=0)
    urgent = models.BooleanField("加急标识", default=False)

    class Meta:
        verbose_name = "可预约时段"
        verbose_name_plural = "可预约时段"
        ordering = ["date", "period"]
        unique_together = ("hospital", "date", "period")

    def __str__(self):
        return f"{self.hospital.campus} {self.date} {self.period_label}"

    @property
    def period_label(self):
        return dict(self.Period.choices).get(self.period, self.period)

    @property
    def remaining(self):
        return max(self.total_quota - self.booked_quota, 0)


class Companion(models.Model):
    """陪诊师档案。资质、培训成绩、评分、可接单上限与时段偏好。"""

    class Status(models.TextChoices):
        PENDING = "pending", "待审核"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已驳回"
        EXPIRED = "expired", "资质过期"

    user = models.OneToOneField(
        "accounts.User", on_delete=models.CASCADE, related_name="companion_profile", verbose_name="关联账号"
    )
    real_name = models.CharField("真实姓名", max_length=40)
    status = models.CharField("资质状态", max_length=20, choices=Status.choices, default=Status.PENDING)
    avatar_color = models.CharField("头像底色", max_length=16, default="#3b6ea5")
    certifications = models.JSONField("资质证明", default=dict, blank=True)
    train_score = models.PositiveIntegerField("培训成绩", default=0)
    service_rating = models.DecimalField("服务评分", max_digits=3, decimal_places=2, default=Decimal("5.00"))
    completed_orders = models.PositiveIntegerField("完成单量", default=0)
    daily_limit = models.PositiveIntegerField("每日可接上限", default=3)
    current_load = models.PositiveIntegerField("当日已接单量", default=0)
    specialties = models.JSONField("专长标签", default=list, blank=True)
    available_periods = models.JSONField("可服务时段", default=list, blank=True)
    familiar_hospitals = models.ManyToManyField(
        Hospital, blank=True, related_name="familiar_companions", verbose_name="熟悉院区"
    )
    distance_grade = models.CharField("距离分级", max_length=20, default="适中")
    bio = models.TextField("个人简介", blank=True, default="")
    reject_reason = models.CharField("驳回原因", max_length=200, blank=True, default="")
    created_at = models.DateTimeField("入驻时间", auto_now_add=True)

    class Meta:
        verbose_name = "陪诊师档案"
        verbose_name_plural = "陪诊师档案"
        ordering = ["-service_rating", "-completed_orders"]

    def __str__(self):
        return f"{self.real_name}({self.get_status_display()})"

    @property
    def can_accept(self):
        return self.status == self.Status.APPROVED and self.current_load < self.daily_limit

    @property
    def idle_ratio(self):
        if self.daily_limit <= 0:
            return 0.0
        return max(0.0, 1 - self.current_load / self.daily_limit)

    @property
    def cert_labels(self):
        """资质字典转为可展示列表。"""
        label_map = {
            "identity": "实名身份",
            "criminal": "无犯罪记录证明",
            "health": "健康证明",
            "training": "培训考核",
            "promise": "服务承诺书",
        }
        rows = []
        for key, label in label_map.items():
            item = (self.certifications or {}).get(key, {})
            if isinstance(item, dict):
                state = item.get("status", "未提交")
                extra = item.get("extra", "")
            else:
                state = "未提交"
                extra = ""
            rows.append({"name": label, "status": state, "extra": extra})
        return rows