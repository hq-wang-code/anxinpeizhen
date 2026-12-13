# -*- coding: utf-8 -*-
"""
文件名: orders/models.py
描述: 订单主表与全链路留痕（节点、评价、投诉、结算、匹配打分）。
      金额统一使用 Decimal；订单状态请通过 orders/services.py::apply_transition 变更。
"""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Order(models.Model):
    """订单主表。状态机七态见 Status。"""

    class Status(models.TextChoices):
        PENDING = "pending", "待接单"
        ACCEPTED = "accepted", "已接单"
        IN_SERVICE = "in_service", "服务中"
        PENDING_CONFIRM = "pending_confirm", "待确认"
        COMPLETED = "completed", "已完成"
        CANCELLED = "cancelled", "已取消"
        COMPLAINING = "complaining", "投诉中"

    class Escrow(models.TextChoices):
        HELD = "held", "托管中"
        SETTLED = "settled", "已结算"
        REFUNDED = "refunded", "已退款"

    class Period(models.TextChoices):
        AM = "am", "上午"
        PM = "pm", "下午"

    order_no = models.CharField("订单号", max_length=32, unique=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders", verbose_name="下单用户"
    )
    companion = models.ForeignKey(
        "catalog.Companion", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="orders", verbose_name="陪诊师",
    )
    patient = models.ForeignKey(
        "accounts.Patient", on_delete=models.SET_NULL, null=True, blank=True, verbose_name="就诊人"
    )
    hospital = models.ForeignKey("catalog.Hospital", on_delete=models.PROTECT, related_name="orders", verbose_name="院区")
    service_type = models.ForeignKey("catalog.ServiceType", on_delete=models.PROTECT, verbose_name="服务类型")
    service_date = models.DateField("就诊日期")
    period = models.CharField("时段", max_length=10, choices=Period.choices, default=Period.AM)
    status = models.CharField("订单状态", max_length=20, choices=Status.choices, default=Status.PENDING)
    escrow_status = models.CharField("托管状态", max_length=20, choices=Escrow.choices, default=Escrow.HELD)
    service_fee = models.DecimalField("服务费", max_digits=10, decimal_places=2, default=Decimal("0"))
    insurance_fee = models.DecimalField("意外险", max_digits=10, decimal_places=2, default=Decimal("0"))
    agency_fee = models.DecimalField("院内代缴预算", max_digits=10, decimal_places=2, default=Decimal("0"))
    total_amount = models.DecimalField("支付合计", max_digits=10, decimal_places=2, default=Decimal("0"))
    special_notes = models.TextField("特殊情况备注", blank=True, default="")
    risk_level = models.CharField("风险等级", max_length=10, default="low")
    risk_flags = models.JSONField("风险标记", default=list, blank=True)
    price_snapshot = models.JSONField("价格快照", default=dict, blank=True)
    welfare = models.ForeignKey(
        "welfare.Welfare", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="orders", verbose_name="公益名额",
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    paid_at = models.DateTimeField("支付时间", null=True, blank=True)
    accepted_at = models.DateTimeField("接单时间", null=True, blank=True)
    arrive_at = models.DateTimeField("到院时间", null=True, blank=True)
    finished_at = models.DateTimeField("完成时间", null=True, blank=True)
    confirmed_at = models.DateTimeField("确认时间", null=True, blank=True)
    cancel_reason = models.CharField("取消原因", max_length=200, blank=True, default="")

    class Meta:
        verbose_name = "订单"
        verbose_name_plural = "订单"
        ordering = ["-created_at"]

    def __str__(self):
        return self.order_no

    @property
    def status_label(self):
        return self.get_status_display()

    @property
    def period_label(self):
        return dict(self.Period.choices).get(self.period, self.period)

    @property
    def is_welfare_order(self):
        return self.welfare_id is not None

    @property
    def status_flow(self):
        flow = [
            (self.Status.PENDING, "待接单"),
            (self.Status.ACCEPTED, "已接单"),
            (self.Status.IN_SERVICE, "服务中"),
            (self.Status.PENDING_CONFIRM, "待确认"),
            (self.Status.COMPLETED, "已完成"),
        ]
        idx = next((i for i, (code, _) in enumerate(flow) if code == self.status), -1)
        return [{"code": code, "label": label, "done": i <= idx} for i, (code, label) in enumerate(flow)]


class OrderNode(models.Model):
    """订单过程节点：打卡、凭证、交接留痕，仅在订单内可见。"""

    class NodeType(models.TextChoices):
        PAY = "pay", "支付托管"
        ACCEPT = "accept", "接单确认"
        ARRIVE = "arrive", "到院打卡"
        REGISTER = "register", "挂号"
        WAIT = "wait", "候诊"
        EXAM = "exam", "检查"
        REPORT = "report", "取报告"
        MEDICINE = "medicine", "取药"
        HANDOVER = "handover", "交接"
        SUMMARY = "summary", "服务小结"
        CONFIRM = "confirm", "用户确认"
        REVIEW = "review", "评价"
        RISK = "risk", "风险提示"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="nodes", verbose_name="订单")
    node_type = models.CharField("节点类型", max_length=20, choices=NodeType.choices)
    title = models.CharField("节点标题", max_length=80)
    operator = models.CharField("操作人", max_length=40, blank=True, default="")
    location = models.CharField("定位/地点", max_length=120, blank=True, default="")
    evidence = models.CharField("凭证", max_length=200, blank=True, default="")
    note = models.TextField("备注", blank=True, default="")
    created_at = models.DateTimeField("记录时间", auto_now_add=True)

    class Meta:
        verbose_name = "订单节点"
        verbose_name_plural = "订单节点"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.order.order_no}-{self.get_node_type_display()}"


class Review(models.Model):
    """服务评价。评价区不出现病情描述与处方内容（视图层过滤）。"""

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="review", verbose_name="订单")
    score = models.PositiveSmallIntegerField("评分", default=5, validators=[MinValueValidator(1), MaxValueValidator(5)])
    tags = models.JSONField("标签", default=list, blank=True)
    content = models.TextField("文字评价", blank=True, default="")
    created_at = models.DateTimeField("评价时间", auto_now_add=True)

    class Meta:
        verbose_name = "评价"
        verbose_name_plural = "评价"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order.order_no} {self.score}星"


class Complaint(models.Model):
    """投诉与纠纷处理。"""

    class Status(models.TextChoices):
        OPEN = "open", "待处理"
        PROCESSING = "processing", "处理中"
        CLOSED = "closed", "已闭环"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="complaints", verbose_name="订单")
    type = models.CharField("投诉类型", max_length=40, default="服务范围争议")
    evidence = models.TextField("证据/描述", blank=True, default="")
    status = models.CharField("处理状态", max_length=20, choices=Status.choices, default=Status.OPEN)
    conclusion = models.TextField("判定结论", blank=True, default="")
    result = models.CharField("处理结果", max_length=120, blank=True, default="")
    handler = models.CharField("处理人", max_length=40, blank=True, default="")
    created_at = models.DateTimeField("提交时间", auto_now_add=True)
    closed_at = models.DateTimeField("闭环时间", null=True, blank=True)

    class Meta:
        verbose_name = "投诉"
        verbose_name_plural = "投诉"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order.order_no} {self.type}"


class Settlement(models.Model):
    """结算流水。资金先托管、确认后结算。"""

    class PayStatus(models.TextChoices):
        PENDING = "pending", "待打款"
        PAID = "paid", "已打款"

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="settlement", verbose_name="订单")
    companion = models.ForeignKey(
        "catalog.Companion", on_delete=models.CASCADE, related_name="settlements", verbose_name="陪诊师"
    )
    gross_amount = models.DecimalField("服务费", max_digits=10, decimal_places=2, default=Decimal("0"))
    commission_rate = models.DecimalField("佣金比例", max_digits=5, decimal_places=4, default=Decimal("0.1800"))
    commission_amount = models.DecimalField("平台佣金", max_digits=10, decimal_places=2, default=Decimal("0"))
    welfare_fund = models.DecimalField("公益沉淀", max_digits=10, decimal_places=2, default=Decimal("0"))
    insurance_cost = models.DecimalField("保险成本", max_digits=10, decimal_places=2, default=Decimal("0"))
    net_amount = models.DecimalField("陪诊师结算", max_digits=10, decimal_places=2, default=Decimal("0"))
    pay_status = models.CharField("打款状态", max_length=20, choices=PayStatus.choices, default=PayStatus.PENDING)
    serial_no = models.CharField("流水号", max_length=40, blank=True, default="")
    created_at = models.DateTimeField("生成时间", auto_now_add=True)
    paid_at = models.DateTimeField("打款时间", null=True, blank=True)

    class Meta:
        verbose_name = "结算流水"
        verbose_name_plural = "结算流水"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order.order_no} 结算"


class MatchLog(models.Model):
    """匹配打分记录，供陪诊师端与稽查查看推荐理由。"""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="match_logs", verbose_name="订单")
    companion = models.ForeignKey(
        "catalog.Companion", on_delete=models.CASCADE, related_name="match_logs", verbose_name="候选陪诊师"
    )
    total_score = models.DecimalField("综合得分", max_digits=6, decimal_places=2, default=Decimal("0"))
    factors = models.JSONField("打分明细", default=dict, blank=True)
    reason = models.TextField("推荐理由", blank=True, default="")
    created_at = models.DateTimeField("生成时间", auto_now_add=True)

    class Meta:
        verbose_name = "匹配打分记录"
        verbose_name_plural = "匹配打分记录"
        ordering = ["-total_score"]

    def __str__(self):
        return f"{self.order.order_no}->{self.companion.real_name} {self.total_score}"