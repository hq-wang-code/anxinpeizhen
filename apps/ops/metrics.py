# -*- coding: utf-8 -*-
"""
文件名: ops/metrics.py
描述: 指标的唯一出口。后台首页、数据大屏、JSON 指标接口与 CSV 报表均调用 overview()，
      保证同一指标在所有页面口径一致、数值一致。
"""
from datetime import timedelta
from statistics import median

from django.db.models import Sum
from django.utils import timezone

from catalog.models import Companion, Hospital
from orders.models import Complaint, Order, Settlement
from welfare.models import Welfare


def _median_minutes(pairs) -> int:
    """计算时间差的中位数（分钟）。"""
    values = []
    for accepted, paid in pairs:
        if accepted and paid:
            values.append((accepted - paid).total_seconds() / 60)
    if not values:
        return 0
    return int(round(median(values)))


def overview() -> dict:
    """一次性计算全部核心指标。"""
    today = timezone.localdate()
    paid_qs = Order.objects.filter(paid_at__isnull=False)
    paid_count = paid_qs.count()
    completed_count = Order.objects.filter(status=Order.Status.COMPLETED).count()
    cancelled_count = Order.objects.filter(status=Order.Status.CANCELLED).count()
    pending_count = Order.objects.filter(status=Order.Status.PENDING).count()
    today_orders = Order.objects.filter(paid_at__date=today).count()
    complaint_orders = Order.objects.filter(status=Order.Status.COMPLAINING).count()

    def rate(num, den):
        return round(num / den * 100, 1) if den else 0.0

    accept_pairs = Order.objects.filter(accepted_at__isnull=False).values_list("accepted_at", "paid_at")

    # 院区订单分布
    distribution = []
    total_orders = Order.objects.count()
    for hospital in Hospital.objects.all():
        count = hospital.orders.count()
        distribution.append(
            {
                "name": hospital.full_name,
                "campus": hospital.campus,
                "count": count,
                "pct": rate(count, total_orders),
            }
        )
    distribution.sort(key=lambda item: item["count"], reverse=True)

    # 陪诊师榜单（完成单量与好评率综合）
    rank = []
    for comp in Companion.objects.filter(status=Companion.Status.APPROVED):
        rank.append(
            {
                "name": comp.real_name,
                "completed": comp.orders.filter(status=Order.Status.COMPLETED).count(),
                "rating": float(comp.service_rating),
                "load": comp.current_load,
                "color": comp.avatar_color,
            }
        )
    rank.sort(key=lambda item: (item["completed"], item["rating"]), reverse=True)

    # 公益
    welfare_total = Welfare.objects.aggregate(total=Sum("total_quota"))["total"] or 0
    welfare_used = Welfare.objects.aggregate(used=Sum("used_quota"))["used"] or 0

    # 收入构成（结算表口径）
    revenue = Settlement.objects.aggregate(
        gross=Sum("gross_amount"),
        commission=Sum("commission_amount"),
        welfare_fund=Sum("welfare_fund"),
        net=Sum("net_amount"),
    )

    # 近 7 天订单趋势
    trend = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        count = Order.objects.filter(created_at__date=d).count()
        trend.append({"label": d.strftime("%m-%d"), "count": count, "date": d.isoformat()})
    trend_max = max([item["count"] for item in trend] + [1])

    recent_orders = list(Order.objects.select_related("hospital", "service_type", "customer").all()[:8])

    return {
        "today_orders": today_orders,
        "pending_orders": pending_count,
        "completion_rate": rate(completed_count, paid_count),
        "cancel_rate": rate(cancelled_count, paid_count),
        "avg_accept_minutes": _median_minutes(accept_pairs),
        "paid_count": paid_count,
        "completed_count": completed_count,
        "cancelled_count": cancelled_count,
        "complaint_orders": complaint_orders,
        "complaint_rate": rate(complaint_orders, completed_count),
        "hospital_distribution": distribution,
        "companion_rank": rank,
        "welfare_total": welfare_total,
        "welfare_used": welfare_used,
        "welfare_usage": rate(welfare_used, welfare_total),
        "revenue": {
            "gross": float(revenue["gross"] or 0),
            "commission": float(revenue["commission"] or 0),
            "welfare_fund": float(revenue["welfare_fund"] or 0),
            "net": float(revenue["net"] or 0),
        },
        "trend": trend,
        "trend_max": trend_max,
        "recent_orders": recent_orders,
        "total_orders": total_orders,
        "available_slots": _available_slots(),
    }


def _available_slots() -> int:
    """可预约时段总数（剩余名额 > 0 的时段数）。"""
    from catalog.models import Slot

    return sum(1 for slot in Slot.objects.filter(date__gte=timezone.localdate()) if slot.remaining > 0)


def complaint_stats() -> dict:
    """投诉统计（供报表）。"""
    total = Complaint.objects.count()
    open_count = Complaint.objects.exclude(status=Complaint.Status.CLOSED).count()
    return {"total": total, "open": open_count, "closed": total - open_count}