# -*- coding: utf-8 -*-
"""
文件名: ops/services.py
描述: 风控与合规校验。下单后识别高风险订单并生成风险工单（时间 + 动作 + 责任人时间线）。
      资质过期拦截：健康证明 / 无犯罪记录过期时暂停接单权限。
"""
from django.utils import timezone

from ops.models import RiskTicket

HIGH_RISK_TAGS = ["高龄老人", "残障"]
HIGH_RISK_KEYWORDS = ["轮椅", "行动不便", "行动严重受限", "独居", "术后", "特殊病情"]


def _now_label() -> str:
    return timezone.localtime(timezone.now()).strftime("%Y-%m-%d %H:%M")


def assess_order_risk(order):
    """评估风险并落库标记；命中高风险时创建风险工单。返回 (order, ticket)。"""
    flags = []
    tags = (order.patient.tags if order.patient else []) or []
    notes = order.special_notes or ""
    for tag in HIGH_RISK_TAGS:
        if tag in tags:
            flags.append(tag)
    for keyword in HIGH_RISK_KEYWORDS:
        if keyword in notes and keyword not in flags:
            flags.append(keyword)

    order.risk_level = "high" if flags else "low"
    order.risk_flags = flags
    order.save(update_fields=["risk_level", "risk_flags"])

    ticket = None
    if flags:
        ticket = RiskTicket.objects.create(
            order=order,
            rule="高风险订单提醒",
            level="high",
            trigger_reason="命中高风险特征：" + "、".join(flags) + "，建议加强人员配置并提前联系确认。",
            status=RiskTicket.Status.OPEN,
            timeline=[{"time": _now_label(), "action": "系统按规则自动识别并推送管理员", "owner": "风控规则引擎"}],
        )
    return order, ticket


def qualification_expired(companion) -> bool:
    certs = companion.certifications or {}
    for key in ("criminal", "health"):
        item = certs.get(key, {})
        if isinstance(item, dict) and item.get("status") == "已过期":
            return True
    return False


def close_ticket(ticket, handler, conclusion):
    """闭环风险工单，追加时间线。"""
    ticket.status = RiskTicket.Status.CLOSED
    ticket.handler = handler
    ticket.conclusion = conclusion
    ticket.closed_at = timezone.now()
    timeline = list(ticket.timeline or [])
    timeline.append({"time": _now_label(), "action": "处置完成并闭环：" + conclusion, "owner": handler})
    ticket.timeline = timeline
    ticket.save()
    return ticket