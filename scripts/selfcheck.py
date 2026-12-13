# -*- coding: utf-8 -*-
"""
文件名: scripts/selfcheck.py
描述: 端到端自检脚本。覆盖：全部页面 GET、登录/下单/取消/评价/投诉/公益申请/
      接单/到院/节点/小结/确认/资质审核/风险闭环/投诉闭环等 POST 闭环。
用法（项目根目录）：
      python scripts/selfcheck.py
退出码：0 全部通过；1 存在失败。
注意：会在当前数据库上产生测试数据，运行后可重新执行 python manage.py seed_demo 复原。
"""
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402

from accounts.models import User  # noqa: E402
from catalog.models import Companion, Hospital, ServiceType  # noqa: E402
from ops.models import RiskTicket  # noqa: E402
from orders.models import Complaint, Order, Review, Settlement  # noqa: E402
from welfare.models import Welfare, WelfareApplication  # noqa: E402

RESULTS = []


def check(label, cond, extra=""):
    RESULTS.append((label, cond))
    print(("PASS " if cond else "FAIL ") + label + ("  -> " + extra if extra and not cond else ""))


def get(client, url, label, expect=200):
    try:
        r = client.get(url)
        check(label, r.status_code == expect, f"status={r.status_code}")
        return r
    except Exception as exc:  # noqa: BLE001
        check(label, False, f"{type(exc).__name__}: {exc}")
        return None


def post(client, url, data, label, expect=302):
    try:
        r = client.post(url, data)
        check(label, r.status_code == expect, f"status={r.status_code}")
        return r
    except Exception as exc:  # noqa: BLE001
        check(label, False, f"{type(exc).__name__}: {exc}")
        return None


def main():
    # ---------- 匿名 GET ----------
    anon = Client()
    h0 = Hospital.objects.first()
    c0 = Companion.objects.first()
    for u, label in [
        ("/", "首页"), ("/services/", "服务与价格"), ("/hospitals/", "院区列表"),
        (f"/hospitals/{h0.id}/", "院区详情"), ("/companions/", "陪诊师列表"),
        (f"/companions/{c0.id}/", "陪诊师档案"), ("/about/", "关于我们"), ("/login/", "登录页"),
    ]:
        get(anon, u, label)
    get(anon, "/orders/", "未登录访问订单跳转登录", expect=302)

    # ---------- 登录 POST ----------
    login_client = Client()
    post(login_client, "/login/", {"username": "user_demo", "password": "123456"}, "登录 POST")
    post(login_client, "/logout/", {}, "退出 POST")
    get(anon, "/register/", "注册页")
    User.objects.filter(username="selfcheck_user").delete()
    post(Client(), "/register/", {
        "username": "selfcheck_user", "password": "123456", "name": "自检客户", "phone": "13900000000",
    }, "注册 POST")
    check("注册后账号存在", User.objects.filter(username="selfcheck_user").exists())

    # ---------- 用户端 GET ----------
    user = User.objects.get(username="user_demo")
    cu = Client()
    cu.force_login(user)
    h = Hospital.objects.first()
    s = ServiceType.objects.filter(is_welfare=False).first()
    own_order = Order.objects.filter(customer=user).first()
    for u, label in [
        ("/orders/", "我的订单列表"), ("/mine/", "个人中心"), ("/welfare/", "公益专区"),
        (f"/booking/slot/{h.id}/", "档期选择"),
        (f"/checkout/?hospital={h.id}&service={s.id}", "确认下单页"),
        (f"/orders/{own_order.id}/", "订单详情"),
        (f"/orders/{own_order.id}/review/", "评价投诉页"),
    ]:
        get(cu, u, label)

    # ---------- 用户端 POST 闭环 ----------
    before = user.orders.count()
    post(cu, "/checkout/", {
        "hospital": h.id, "service": s.id, "service_date": "2026-12-20", "period": "am",
        "patient_name": "自检就诊人", "special_notes": "行动不便，需轮椅", "insurance": "1",
    }, "确认下单 POST（创建订单）")
    check("下单后订单数 +1", user.orders.count() == before + 1)
    new_order = user.orders.order_by("-id").first()
    post(cu, f"/orders/{new_order.id}/cancel/", {"reason": "自检取消"}, "取消订单 POST")
    new_order.refresh_from_db()
    check("取消后状态为已取消", new_order.status == Order.Status.CANCELLED)

    completed = Order.objects.filter(customer=user, status=Order.Status.COMPLETED).first()
    if completed:
        post(cu, f"/orders/{completed.id}/review/", {
            "score": "5", "tags": ["准时", "耐心细致"], "content": "自检评价：流程协助到位。",
        }, "提交评价 POST")
        check("评价已写入", Review.objects.filter(order=completed).exists())
        post(cu, f"/orders/{completed.id}/review/", {
            "complaint_type": "费用争议", "complaint_evidence": "自检投诉",
        }, "提交投诉 POST")
        check("投诉工单已生成", Complaint.objects.filter(order=completed).exists())

    open_welfare = Welfare.objects.filter(status=Welfare.Status.OPEN).first()
    if open_welfare:
        wa_before = WelfareApplication.objects.count()
        post(cu, "/welfare/", {
            "welfare_id": open_welfare.id, "credential_no": "SELFCHECK-001",
        }, "公益申请 POST")
        check("公益申请已写入", WelfareApplication.objects.count() == wa_before + 1)

    # ---------- 陪诊师端 GET + 接单闭环 ----------
    comp_user = User.objects.get(username="companion_demo")
    cc = Client()
    cc.force_login(comp_user)
    comp = comp_user.companion_profile
    own_work_order = comp.orders.first()
    for u, label in [
        ("/work/", "工作台"), ("/work/hall/", "接单大厅"), ("/work/orders/", "陪诊师订单"),
        ("/work/income/", "收入结算"), ("/work/profile/", "培训档案"),
        (f"/work/checkin/{own_work_order.id}/", "服务打卡页"),
        (f"/work/summary/{own_work_order.id}/", "服务小结页"),
    ]:
        get(cc, u, label)

    pending = Order.objects.filter(status=Order.Status.PENDING).first()
    if pending:
        post(cc, f"/work/hall/{pending.id}/accept/", {}, "接单 POST")
        pending.refresh_from_db()
        check("接单后状态为已接单", pending.status == Order.Status.ACCEPTED)
        post(cc, f"/work/checkin/{pending.id}/", {"action": "arrive", "location": "门诊楼"},
             "到院打卡 POST")
        pending.refresh_from_db()
        check("到院后状态为服务中", pending.status == Order.Status.IN_SERVICE)
        post(cc, f"/work/checkin/{pending.id}/", {
            "action": "node", "node_type": "exam", "title": "自检检查节点",
        }, "节点打卡 POST")
        post(cc, f"/work/summary/{pending.id}/", {"summary": "自检小结", "handover": "报告已交接"},
             "提交小结 POST")
        pending.refresh_from_db()
        check("小结后状态为待确认", pending.status == Order.Status.PENDING_CONFIRM)

        # 管理员确认履约
        admin = User.objects.get(username="admin_demo")
        ca = Client()
        ca.force_login(admin)
        post(ca, f"/orders/{pending.id}/confirm/", {}, "确认履约 POST")
        pending.refresh_from_db()
        check("确认后状态为已完成", pending.status == Order.Status.COMPLETED)
        check("确认后生成结算", Settlement.objects.filter(order=pending).exists())
    else:
        ca = Client()
        ca.force_login(User.objects.get(username="admin_demo"))

    # ---------- 后台 GET ----------
    any_order = Order.objects.first()
    for u, label in [
        ("/ops/", "后台总览"), ("/ops/qualifications/", "资质审核"), ("/ops/orders/", "全量订单"),
        (f"/ops/orders/{any_order.id}/", "稽查详情"), ("/ops/risk/", "风险工单"),
        ("/ops/complaints/", "投诉处理"), ("/ops/welfare/", "公益台账"),
        ("/ops/partners/", "合作机构"), ("/ops/logs/", "操作日志"),
        ("/dashboard/", "数据大屏"),
    ]:
        get(ca, u, label)
    get(ca, "/ops/metrics.json", "JSON 指标")
    get(ca, "/ops/reports/export.csv", "CSV 导出")

    # ---------- 后台 POST ----------
    pending_comp = Companion.objects.filter(status=Companion.Status.PENDING).first()
    if pending_comp:
        post(ca, f"/ops/qualifications/{pending_comp.id}/approve/", {}, "资质审核通过 POST")
        pending_comp.refresh_from_db()
        check("审核后资质为已通过", pending_comp.status == Companion.Status.APPROVED)
    else:
        check("存在待审核陪诊师用于审核闭环", False, "无待审核数据")

    ticket = RiskTicket.objects.exclude(status=RiskTicket.Status.CLOSED).first()
    if ticket:
        post(ca, f"/ops/risk/{ticket.id}/close/", {"conclusion": "自检闭环"}, "风险工单闭环 POST")
        ticket.refresh_from_db()
        check("风险工单已闭环", ticket.status == RiskTicket.Status.CLOSED)

    complaint = Complaint.objects.exclude(status=Complaint.Status.CLOSED).first()
    if complaint:
        post(ca, f"/ops/complaints/{complaint.id}/close/", {
            "conclusion": "自检判定", "result": "协调完成",
        }, "投诉闭环 POST")
        complaint.refresh_from_db()
        check("投诉已闭环", complaint.status == Complaint.Status.CLOSED)

    # ---------- 汇总 ----------
    total = len(RESULTS)
    passed = sum(1 for _, ok in RESULTS if ok)
    print("\n========== 自检汇总 ==========")
    print(f"共 {total} 项，通过 {passed} 项，失败 {total - passed} 项")
    if total - passed:
        for label, ok in RESULTS:
            if not ok:
                print("  FAILED:", label)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())