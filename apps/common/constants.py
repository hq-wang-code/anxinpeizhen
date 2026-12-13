# -*- coding: utf-8 -*-
"""
文件名: common/constants.py
描述: 口径常量与合规文案的唯一来源。状态中文、七状态配色药丸、指标口径定义集中于此，
      供后台、大屏、报表共用，避免同一指标出现两个数。
"""

# 订单七状态：中文与 `.status-pill` 配色类名。
STATUS_META = {
    "pending": {"label": "待接单", "pill": "status-pending"},
    "accepted": {"label": "已接单", "pill": "status-accepted"},
    "in_service": {"label": "服务中", "pill": "status-in-service"},
    "pending_confirm": {"label": "待确认", "pill": "status-pending-confirm"},
    "completed": {"label": "已完成", "pill": "status-completed"},
    "cancelled": {"label": "已取消", "pill": "status-cancelled"},
    "complaining": {"label": "投诉中", "pill": "status-complaining"},
}

# 指标口径定义（写死口径，界面标注来源）。
METRIC_DEFS = {
    "today_orders": "当日 0 点至当前时刻支付的订单数",
    "pending_orders": "当前处于待接单状态的订单数",
    "completion_rate": "已完成订单数 / 已支付订单数",
    "cancel_rate": "已取消订单数 / 已支付订单数",
    "avg_accept_minutes": "接单时间戳与支付时间戳之差的中位数（分钟）",
    "hospital_distribution": "按院区聚合的订单量占比",
    "companion_rank": "按完成单量与好评率综合排序",
    "welfare_usage": "已核销公益名额 / 已发放名额",
    "commission_income": "订单服务费按比例计提后的合计金额",
    "complaint_rate": "投诉订单数 / 已完成订单数",
    "revenue": "服务费构成：平台佣金 + 陪诊师结算 + 公益沉淀",
}

# 合规声明（三处一致：页脚、关于页、协议）。
COMPLIANCE_LONG = (
    "安心陪诊仅提供生活服务类就医辅助，包括挂号协助、院内引导、排队陪同、"
    "单据交接与如实转述医嘱，不构成医疗服务。平台及陪诊师不从事诊疗、护理、治疗，"
    "不做医疗判断、不解读检验结果、不给用药建议。挂号费与检查费由用户自行向医院缴纳，"
    "平台不代收、不加价。"
)

COMPLIANCE_SHORT = "生活服务类就医辅助平台，非医疗服务；不诊疗、不判读、不建议。"

SERVICE_HOURS = "服务时间 08:00–20:00"
HOTLINE = "400-800-2026"

# 门诊服务定价的参考档位（列表展示用；真实价格以服务类型表与下单页为准）。
# 键为服务编码，值仅用于首页宫格展示价签，金额不写入模板。