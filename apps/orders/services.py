# -*- coding: utf-8 -*-
"""
文件名: orders/services.py
描述: 订单履约的唯一业务入口。
      · apply_transition：七态状态机的唯一入口，负责校验合法性、写 OrderNode 时间轴、
        生成 Settlement、记录 OperationLog。视图不得直接修改订单状态。
      · score_companions：四项加权匹配打分（时段 / 院区熟悉度 / 评分与好评率 / 特殊需求），
        理由可解释，权重来自 settings.MATCHING_WEIGHTS（.env 可覆盖）。
      · build_settlement：按比例计提佣金与公益沉淀；公益订单不抽成。
"""
import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from catalog.models import Companion
from common.models import OperationLog
from orders.models import Order, OrderNode, Settlement

_CENT = Decimal("0.01")


class TransitionError(Exception):
    """非法状态流转或参数缺失时抛出。"""


def generate_order_no() -> str:
    """业务订单号：AX + 时间 + 随机段。"""
    return "AX" + timezone.now().strftime("%Y%m%d%H%M%S") + uuid.uuid4().hex[:4].upper()


def _q(value: Decimal) -> Decimal:
    return Decimal(value).quantize(_CENT, rounding=ROUND_HALF_UP)


# ---------- 结算 ----------
def build_settlement(order: Order) -> Settlement:
    """为已完成订单生成结算流水；已存在则返回。"""
    existing = getattr(order, "settlement", None)
    if existing is not None:
        return existing

    gross = order.service_fee or Decimal("0")
    rate = Decimal(str(settings.COMMISSION_RATE))
    welfare_rate = Decimal(str(settings.WELFARE_FUND_RATE))
    if order.is_welfare_order:
        commission = Decimal("0.00")
        welfare_fund = Decimal("0.00")
    else:
        commission = _q(gross * rate)
        welfare_fund = _q(gross * welfare_rate)
    net = _q(gross - commission - welfare_fund)
    if net < 0:
        net = Decimal("0.00")

    return Settlement.objects.create(
        order=order,
        companion=order.companion,
        gross_amount=_q(gross),
        commission_rate=rate,
        commission_amount=commission,
        welfare_fund=welfare_fund,
        insurance_cost=_q(order.insurance_fee or Decimal("0")),
        net_amount=net,
        pay_status=Settlement.PayStatus.PENDING,
        serial_no="ST" + uuid.uuid4().hex[:12].upper(),
    )


# ---------- 匹配打分 ----------
def _special_score(companion: Companion, special_notes: str) -> float:
    notes = special_notes or ""
    for tag in companion.specialties or []:
        if tag and tag in notes:
            return 1.0
    return 0.2


def score_companions(order: Order) -> list:
    """对可接单的陪诊师打分，返回按总分降序的明细列表。

    每项：{companion, total_score, factors:{四项}, reason}
    """
    weights = settings.MATCHING_WEIGHTS
    candidates = Companion.objects.filter(status=Companion.Status.APPROVED)
    results = []
    for comp in candidates:
        period_score = 1.0 if order.period in (comp.available_periods or []) else 0.4
        hospital_score = 1.0 if comp.familiar_hospitals.filter(id=order.hospital_id).exists() else 0.3
        rating_score = float(comp.service_rating) / 5.0
        special_score = _special_score(comp, order.special_notes)

        total = (
            period_score * weights["period"]
            + hospital_score * weights["hospital"]
            + rating_score * weights["rating"]
            + special_score * weights["special"]
        ) * 100

        factors = {
            "时段匹配": {"score": round(period_score * 100, 1), "weight": int(weights["period"] * 100)},
            "院区熟悉度": {"score": round(hospital_score * 100, 1), "weight": int(weights["hospital"] * 100)},
            "评分好评率": {"score": round(rating_score * 100, 1), "weight": int(weights["rating"] * 100)},
            "特殊需求": {"score": round(special_score * 100, 1), "weight": int(weights["special"] * 100)},
        }
        tags = []
        if period_score >= 1.0:
            tags.append("时段匹配")
        if hospital_score >= 1.0:
            tags.append("熟悉该院区")
        if special_score >= 1.0:
            tags.append("具备对应经验")
        tags.append(f"评分 {comp.service_rating}")
        reason = "；".join(tags)

        results.append(
            {
                "companion": comp,
                "total_score": round(Decimal(str(total)), 2),
                "factors": factors,
                "reason": reason,
            }
        )
    results.sort(key=lambda item: item["total_score"], reverse=True)
    return results


# ---------- 状态机 ----------
def _node(order, node_type, title, operator="", location="", evidence="", note=""):
    return OrderNode.objects.create(
        order=order,
        node_type=node_type,
        title=title,
        operator=operator,
        location=location,
        evidence=evidence,
        note=note,
    )


def _log(order, action, actor, detail=""):
    OperationLog.log(action=action, actor=actor, target=order.order_no, detail=detail)


def _do_pay(order, actor, **kwargs):
    if order.paid_at is not None:
        return order
    order.paid_at = timezone.now()
    order.save(update_fields=["paid_at"])
    _node(order, OrderNode.NodeType.PAY, "支付成功 · 资金进入平台托管", operator="系统", evidence="托管状态：托管中",
          note="费用将在服务确认后按约定结算给陪诊师。")
    _log(order, "支付托管", actor, f"金额 ¥{order.total_amount}")
    return order


def _do_accept(order, actor, companion=None, **kwargs):
    if order.status != Order.Status.PENDING:
        raise TransitionError("当前订单状态不可接单。")
    if companion is None:
        companion = order.companion
    if companion is None:
        raise TransitionError("接单需要指定陪诊师。")
    if not companion.can_accept:
        raise TransitionError("该陪诊师当前不可接单（资质或当日负载受限）。")
    order.companion = companion
    order.status = Order.Status.ACCEPTED
    order.accepted_at = timezone.now()
    order.save(update_fields=["companion", "status", "accepted_at"])
    companion.current_load += 1
    companion.save(update_fields=["current_load"])
    _node(order, OrderNode.NodeType.ACCEPT, "陪诊师已接单", operator=companion.real_name,
          note="接单后已解锁就诊人完整信息，双方建立沟通窗口。")
    _log(order, "接单", companion.real_name, "已接单并解锁就诊人信息")
    return order


def _do_arrive(order, actor, location="院区门诊楼", **kwargs):
    if order.status != Order.Status.ACCEPTED:
        raise TransitionError("订单未处于已接单状态，无法到院打卡。")
    order.status = Order.Status.IN_SERVICE
    order.arrive_at = timezone.now()
    order.save(update_fields=["status", "arrive_at"])
    op = order.companion.real_name if order.companion else actor
    _node(order, OrderNode.NodeType.ARRIVE, "到院打卡 · 核对就诊人与证件", operator=op, location=location,
          evidence=f"定位打卡：{location}（时间已校验）")
    _log(order, "到院打卡", op, f"定位：{location}")
    return order


def _do_node(order, actor, node_type="exam", title="节点打卡", location="", evidence="", **kwargs):
    if order.status != Order.Status.IN_SERVICE:
        raise TransitionError("订单未处于服务中状态，无法记录节点。")
    valid = {c for c, _ in OrderNode.NodeType.choices}
    if node_type not in valid:
        raise TransitionError("未知的节点类型。")
    op = order.companion.real_name if order.companion else actor
    _node(order, node_type, title, operator=op, location=location, evidence=evidence)
    _log(order, "节点打卡", op, title)
    return order


def _do_summary(order, actor, summary="", handover="", **kwargs):
    if order.status != Order.Status.IN_SERVICE:
        raise TransitionError("订单未处于服务中状态，无法提交小结。")
    order.status = Order.Status.PENDING_CONFIRM
    order.finished_at = timezone.now()
    order.save(update_fields=["status", "finished_at"])
    op = order.companion.real_name if order.companion else actor
    _node(order, OrderNode.NodeType.SUMMARY, "服务小结已提交", operator=op, evidence=handover, note=summary)
    _log(order, "提交小结", op, summary[:60])
    return order


def _do_confirm(order, actor, **kwargs):
    if order.status != Order.Status.PENDING_CONFIRM:
        raise TransitionError("订单未处于待确认状态，无法确认。")
    order.status = Order.Status.COMPLETED
    order.confirmed_at = timezone.now()
    order.escrow_status = Order.Escrow.SETTLED
    order.save(update_fields=["status", "confirmed_at", "escrow_status"])
    _node(order, OrderNode.NodeType.CONFIRM, "用户确认履约完成", operator=actor)
    if order.companion:
        order.companion.completed_orders += 1
        order.companion.save(update_fields=["completed_orders"])
        build_settlement(order)
    if order.welfare_id:
        welfare = order.welfare
        welfare.used_quota = min(welfare.used_quota + 1, welfare.total_quota)
        welfare.save(update_fields=["used_quota"])
    _log(order, "确认履约", actor, "已生成结算")
    return order


def _do_cancel(order, actor, reason="用户取消", **kwargs):
    if order.status not in (Order.Status.PENDING, Order.Status.ACCEPTED):
        raise TransitionError("当前订单状态不可取消。")
    if order.companion and order.status == Order.Status.ACCEPTED:
        order.companion.current_load = max(0, order.companion.current_load - 1)
        order.companion.save(update_fields=["current_load"])
    order.status = Order.Status.CANCELLED
    order.escrow_status = Order.Escrow.REFUNDED
    order.cancel_reason = reason
    order.save(update_fields=["status", "escrow_status", "cancel_reason"])
    _node(order, OrderNode.NodeType.RISK, f"订单取消：{reason}", operator="系统", note="托管资金已按规则退回。")
    _log(order, "取消订单", actor, reason)
    return order


def _do_complain(order, actor, complaint_type="服务范围争议", evidence="", **kwargs):
    from orders.models import Complaint

    if order.status == Order.Status.CANCELLED:
        raise TransitionError("已取消订单不可发起投诉。")
    order.status = Order.Status.COMPLAINING
    order.save(update_fields=["status"])
    Complaint.objects.create(order=order, type=complaint_type, evidence=evidence, handler="")
    _log(order, "发起投诉", actor, complaint_type)
    return order


_ACTIONS = {
    "pay": _do_pay,
    "accept": _do_accept,
    "arrive": _do_arrive,
    "node": _do_node,
    "summary": _do_summary,
    "confirm": _do_confirm,
    "cancel": _do_cancel,
    "complain": _do_complain,
}


@transaction.atomic
def apply_transition(order: Order, action: str, actor: str = "系统", **kwargs) -> Order:
    """状态机唯一入口。禁止在视图里直接改订单状态。"""
    handler = _ACTIONS.get(action)
    if handler is None:
        raise TransitionError(f"未知动作：{action}")
    return handler(order, actor, **kwargs)