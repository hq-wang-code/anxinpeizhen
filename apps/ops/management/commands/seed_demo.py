# -*- coding: utf-8 -*-
"""
文件名: seed_demo.py
描述: 演示数据生成命令。一键写入医院、服务、陪诊师、各状态订单（含过程节点、
      评价、投诉、结算、风控工单）、公益名额与合作机构，便于演示全链路。
      默认先清空业务数据再重建；加 --keep 则幂等补建（不删除）。
      体验账号：user_demo / companion_demo / admin_demo。
用法：
      python manage.py seed_demo
      python manage.py seed_demo --keep
"""
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Patient, User
from catalog.models import Companion, Hospital, ServiceType, Slot
from common.models import Agreement, OperationLog
from ops.models import Partner, RiskTicket
from ops.services import assess_order_risk
from orders.models import Complaint, MatchLog, Order, OrderNode, Review, Settlement
from orders.services import build_settlement, generate_order_no, score_companions
from welfare.models import Welfare, WelfareApplication

TODAY = date.today()


def _aware(base_date: date, hh: int, mm: int = 0) -> datetime:
    naive = datetime.combine(base_date, time(hour=hh, minute=mm))
    return timezone.make_aware(naive)


class Command(BaseCommand):
    help = "写入安心陪诊平台演示数据"

    def add_arguments(self, parser):
        parser.add_argument("--keep", action="store_true", help="保留现有数据，仅幂等补建")

    def handle(self, *args, **options):
        if not options["keep"]:
            self._flush()
        with transaction.atomic():
            hospitals = self._create_hospitals()
            services = self._create_services()
            self._create_slots(hospitals)
            users = self._create_users()
            patients = self._create_patients(users)
            companions = self._create_companions(hospitals)
            welfares = self._create_welfare(hospitals, users, patients)
            self._create_partners()
            self._create_agreements()
            self._create_orders(users, patients, hospitals, services, companions, welfares)
        self._report()

    def _flush(self):
        for model in [
            OrderNode, Review, Complaint, Settlement, MatchLog, RiskTicket,
            Order, WelfareApplication, Welfare, Patient, Companion,
            Slot, Hospital, ServiceType, Partner, Agreement, OperationLog,
        ]:
            model.objects.all().delete()
        User.objects.all().delete()
        self.stdout.write("已清空旧业务数据。")

    def _create_hospitals(self):
        data = [
            ("市第一人民医院", "本部院区", "城中区人民路 1 号", ["内科", "外科", "骨科", "超声科", "检验科", "内分泌科"], 45, "适中", "🏥"),
            ("市第一人民医院", "东院区", "东城区长乐路 88 号", ["心内科", "神经内科", "康复科", "放射科"], 38, "较近", "🏥"),
            ("省中医院", "总院", "城西区解放大道 20 号", ["中医内科", "针灸科", "推拿科", "检验科", "脾胃科"], 30, "较近", "🌿"),
            ("市妇幼保健院", "主院区", "城南区育才路 6 号", ["产科", "妇科", "超声科", "儿科", "检验科"], 55, "临近", "👶"),
            ("市中心医院", "总院", "城中区中山路 120 号", ["心内科", "消化内科", "神经内科", "检验科", "放射科"], 42, "适中", "🏨"),
        ]
        hospitals = {}
        for idx, (name, campus, addr, depts, wait, dist, emoji) in enumerate(data):
            obj = Hospital.objects.create(
                name=name, campus=campus, city="本市", address=addr, departments=depts,
                avg_wait_minutes=wait, distance_grade=dist, cover_emoji=emoji, sort_order=idx,
                notice="请携带身份证、医保卡与既往病历；部分检查需空腹，请以医生与检查单要求为准。",
            )
            hospitals[obj.full_name] = obj
        self.stdout.write(f"医院院区：{len(hospitals)}")
        return hospitals

    def _create_services(self):
        rows = [
            ("basic", "全程陪诊（基础）", "半日约 4 小时", "198.00", ["诊前提醒", "院内引导", "排队陪同", "单据交接"], "适合大多数门诊就医场景。", False),
            ("enhanced", "全程陪诊（加强）", "半日含轮椅或双人协助", "268.00", ["基础内容", "行动协助", "家属远程同步"], "适合行动不便、术后康复人群。", False),
            ("fullday", "全天陪诊", "约 8 小时", "368.00", ["多科室检查往返", "取报告", "取药交接"], "适合多科室检查与复杂就诊。", False),
            ("report", "仅代取报告", "按次", "58.00", ["凭授权取件", "当面或快递交接"], "仅需代取检验报告或胶片。", False),
            ("welfare", "公益陪诊", "同基础档", "0.00", ["与付费订单同标准流程"], "社区核验资格，志愿陪诊师服务。", True),
        ]
        services = {}
        for idx, (code, name, dur, price, incl, desc, is_w) in enumerate(rows):
            services[code] = ServiceType.objects.create(
                code=code, name=name, duration_desc=dur, base_price=Decimal(price),
                includes=incl, description=desc, is_welfare=is_w, sort_order=idx,
            )
        self.stdout.write(f"服务类型：{len(services)}")
        return services

    def _create_slots(self, hospitals):
        count = 0
        for hospital in hospitals.values():
            for offset in range(0, 7):
                d = TODAY + timedelta(days=offset)
                for period, total in (("am", 10), ("pm", 8)):
                    Slot.objects.create(
                        hospital=hospital, date=d, period=period, total_quota=total,
                        booked_quota=min(total, 2 + offset), urgent=(offset == 1),
                    )
                    count += 1
        self.stdout.write(f"可预约时段：{count}")

    def _create_users(self):
        users = {}
        users["admin"] = User.objects.create_superuser(
            username="admin_demo", password="admin123", email="admin@anxin.com",
            role=User.Role.ADMIN, first_name="平台运营", realname_verified=True,
        )
        cust_rows = [
            ("user_demo", "张桂芳", "13800000001", ["高龄老人", "低收入困难群体"]),
            ("lihua", "李华", "13800000002", ["异地就诊"]),
            ("wangfang", "王芳", "13800000003", ["孕产"]),
            ("chenmo", "陈默", "13800000004", ["残障"]),
            ("zhaomin", "赵敏", "13800000005", ["远程代下单"]),
        ]
        for username, name, phone, tags in cust_rows:
            users[username] = User.objects.create_user(
                username=username, password="123456", role=User.Role.CUSTOMER,
                first_name=name, phone=phone, realname_verified=True,
                identity_tags=tags, avatar_color="#C65F38",
            )
        self.stdout.write("账号：admin_demo / user_demo 及 4 位历史用户")
        return users

    def _create_patients(self, users):
        patients = {}
        rows = [
            ("user_demo", "张桂芳", "女", 76, "独居，听力轻度下降；行动尚可，需人陪同取药取报告。", ["高龄老人"]),
            ("lihua", "李华", "男", 45, "外地来诊，需院区导航指引，复诊一次。", ["异地就诊"]),
            ("wangfang", "王芳", "女", 29, "孕 28 周，产检需多项检查，注意久站与往返。", ["孕产"]),
            ("chenmo", "陈默", "男", 38, "下肢行动障碍，需轮椅与无障碍路线。", ["残障"]),
        ]
        for username, name, gender, age, notes, tags in rows:
            patients[username] = Patient.objects.create(
                user=users[username], name=name, gender=gender, age=age,
                phone=users[username].phone, special_notes=notes, tags=tags,
            )
        patients["zhaomin"] = Patient.objects.create(
            user=users["zhaomin"], name="赵国强", gender="男", age=71,
            phone="13900000005", special_notes="术后复查，行动缓慢，需轮椅协助。", tags=["高龄老人"],
        )
        self.stdout.write(f"就诊人：{len(patients)}")
        return patients

    def _cert(self, criminal="有效", health="有效", train="已通过", score="96"):
        return {
            "identity": {"status": "已核验", "extra": "人脸比对通过"},
            "criminal": {"status": criminal, "extra": "有效期至 2026-12"},
            "health": {"status": health, "extra": "有效期至 2026-08" if health == "有效" else "已到期，需更新"},
            "training": {"status": train, "extra": f"考核 {score} 分"},
            "promise": {"status": "已签署", "extra": "边界承诺 + 保密承诺"},
        }

    def _create_companions(self, hospitals):
        companions = {}
        rows = [
            ("companion_demo", "周慧敏", "4.90", 168, 3, ["轮椅协助", "陪同强度可选"], ["am", "pm"], ["市第一人民医院本部院区", "市中心医院总院"], "临近", "三甲医院导诊经验 4 年，擅长高龄与行动不便人群。", "approved", self._cert(), 96),
            ("pzs02", "林建国", "4.80", 142, 3, ["听力障碍沟通", "远程同步"], ["am", "pm"], ["省中医院总院", "市中心医院总院"], "较近", "耐心细致，擅长与听力下降的长者沟通并如实转述。", "approved", self._cert(), 92),
            ("pzs03", "吴晓雅", "4.95", 121, 3, ["孕产陪同", "优先时段"], ["am"], ["市妇幼保健院主院区"], "临近", "有母婴护理经验，熟悉产检流程。", "approved", self._cert(), 98),
            ("pzs04", "郑伟", "4.70", 98, 3, ["无障碍路线", "转述"], ["am", "pm"], ["市中心医院总院", "省中医院总院"], "适中", "熟悉无障碍通道，可协助轮椅通行与单据交接。", "approved", self._cert(), 90),
            ("pzs05", "孙丽", "4.85", 205, 4, ["高龄陪伴", "术后康复"], ["am", "pm"], ["市第一人民医院东院区"], "较近", "服务经验丰富，擅长术后复查陪同。", "approved", self._cert(health="已过期", score="94"), 94),
            ("pzs06", "何强", "4.60", 76, 3, ["轮椅协助"], ["am"], ["市第一人民医院本部院区"], "偏远", "新入驻陪诊师，资质待审核。", "pending", self._cert(train="待考核", score="—"), 0),
        ]
        for idx, (username, name, rating, done, limit, specs, periods, familiar, dist, bio, status, certs, score) in enumerate(rows):
            user = User.objects.create_user(
                username=username, password="123456", role=User.Role.COMPANION,
                first_name=name, phone=f"1370000{idx:04d}", realname_verified=True,
                avatar_color=["#2F7D6D", "#3B6EA5", "#7A5AA8", "#C06A2F", "#B0455B", "#4A4A8A"][idx],
            )
            comp = Companion.objects.create(
                user=user, real_name=name, status=status, avatar_color=user.avatar_color,
                certifications=certs, train_score=score, service_rating=Decimal(rating),
                completed_orders=done, daily_limit=limit, specialties=specs,
                available_periods=periods, distance_grade=dist, bio=bio,
                reject_reason="" if status != "pending" else "",
            )
            for key in familiar:
                if key in hospitals:
                    comp.familiar_hospitals.add(hospitals[key])
            companions[username] = comp
        self.stdout.write(f"陪诊师档案：{len(companions)}（含 1 位待审核、1 位健康证过期）")
        return companions

    def _create_welfare(self, hospitals, users, patients):
        w1 = Welfare.objects.create(
            batch_name="2026 年 12 月公益陪诊名额 · 第一批", hospital=hospitals["省中医院总院"],
            community="城西区民政局 · 幸福里社区", period="2026-12", total_quota=20,
            issued_quota=14, used_quota=9, status=Welfare.Status.OPEN,
        )
        w2 = Welfare.objects.create(
            batch_name="2026 年 12 月公益陪诊名额 · 第二批", hospital=hospitals["市第一人民医院本部院区"],
            community="城中区朝阳街道", period="2026-12", total_quota=15,
            issued_quota=6, used_quota=3, status=Welfare.Status.OPEN,
        )
        w3 = Welfare.objects.create(
            batch_name="2026 年 11 月公益陪诊名额（已结束）", hospital=hospitals["市妇幼保健院主院区"],
            community="城南区妇联", period="2026-11", total_quota=10,
            issued_quota=10, used_quota=8, status=Welfare.Status.CLOSED,
        )
        WelfareApplication.objects.create(
            welfare=w1, user=users["chenmo"], patient=patients["chenmo"],
            credential_no="GY2026-1201-018", verify_status=WelfareApplication.Verify.VERIFIED,
            use_status="已核销", verified_at=timezone.now(),
        )
        WelfareApplication.objects.create(
            welfare=w2, user=users["user_demo"], patient=patients["user_demo"],
            credential_no="GY2026-1205-032", verify_status=WelfareApplication.Verify.SUBMITTED,
            use_status="未核销",
        )
        self.stdout.write("公益名额：3 批 + 2 条申请")
        return {"w1": w1, "w2": w2, "w3": w3}

    def _create_partners(self):
        rows = [
            ("幸福里社区养老服务中心", "养老院", "批量采购陪诊权益包，按人次核销", "稳定订单量与预付款", "院内老人就医有承接", "已签约", "刘主任"),
            ("安心人寿保险", "保险", "陪诊作为增值权益打包进产品", "批量订单与分销佣金", "提升服务感知与续保率", "洽谈中", "王经理"),
            ("康泽体检中心", "体检", "异常指标转诊陪同、复查陪同", "转介订单", "闭环服务，减少客户流失", "已签约", "张主管"),
            ("城中区朝阳街道", "社区", "公益名额共建、志愿服务记录", "公益供给与社会认可", "可核查的民生服务台账", "合作中", "陈干事"),
        ]
        for name, ptype, form, pb, tb, status, contact in rows:
            Partner.objects.create(
                name=name, partner_type=ptype, cooperation_form=form,
                platform_benefit=pb, partner_benefit=tb, status=status, contact=contact,
            )
        self.stdout.write(f"合作机构：{len(rows)}")

    def _create_agreements(self):
        rows = [
            ("service", "陪诊服务协议", "V1.2", False,
             "平台仅提供生活服务类就医辅助，包含协助挂号、院内引导、排队陪同、单据与报告取送、沟通转述等，不构成医疗服务。"),
            ("boundary", "服务边界承诺与负面清单", "V1.2", True,
             "平台及陪诊师不判读检验结果、不给出用药建议、不代替患者选择治疗方案、不参与任何医疗操作、不签署医疗知情文书、不承诺诊疗效果。"),
            ("privacy", "隐私政策", "V1.1", False,
             "平台按最小必要原则收集信息；病历相关照片仅在订单范围内留存并脱敏，设置访问权限与导出审计；公益资料由社区保管，平台仅留存核验结论。"),
            ("welfare", "公益帮扶说明", "V1.0", False,
             "公益名额由社区或民政线下核验资格，平台负责匹配志愿陪诊师并回传服务记录与志愿时长，公益订单不抽成。"),
        ]
        for code, title, ver, boundary, content in rows:
            Agreement.objects.create(code=code, title=title, version=ver, is_boundary=boundary, content=content)
        self.stdout.write(f"协议文本：{len(rows)}")

    def _node(self, order, ntype, title, ts, operator="", location="", evidence="", note=""):
        n = OrderNode.objects.create(
            order=order, node_type=ntype, title=title, operator=operator,
            location=location, evidence=evidence, note=note,
        )
        OrderNode.objects.filter(pk=n.pk).update(created_at=ts)
        return n

    def _build_order(self, customer, patient, hospital, service, companion, status,
                     service_date, period="am", insurance="0.00", agency="0.00",
                     welfare=None, notes="", review=None):
        fee = service.base_price
        insurance_fee = Decimal(insurance)
        agency_fee = Decimal(agency)
        total = fee + insurance_fee + agency_fee
        order = Order.objects.create(
            order_no=generate_order_no(), customer=customer, patient=patient,
            hospital=hospital, service_type=service, companion=companion,
            service_date=service_date, period=period, status=status,
            escrow_status=(Order.Escrow.SETTLED if status in (Order.Status.COMPLETED, Order.Status.COMPLAINING)
                           else Order.Escrow.REFUNDED if status == Order.Status.CANCELLED else Order.Escrow.HELD),
            service_fee=fee, insurance_fee=insurance_fee, agency_fee=agency_fee, total_amount=total,
            special_notes=notes, welfare=welfare,
            price_snapshot={
                "service_name": service.name, "hospital": hospital.full_name,
                "service_fee": str(fee), "insurance_fee": str(insurance_fee),
                "agency_fee": str(agency_fee), "total": str(total),
            },
        )
        base_day = service_date - timedelta(days=1)
        created = _aware(base_day, 20, 10)
        Order.objects.filter(pk=order.pk).update(created_at=created)
        op_name = companion.real_name if companion else ""

        self._node(order, OrderNode.NodeType.PAY, "支付成功 · 资金进入平台托管", _aware(base_day, 20, 12),
                   operator="系统", evidence="托管状态：托管中")
        Order.objects.filter(pk=order.pk).update(paid_at=_aware(base_day, 20, 12))

        if status == Order.Status.PENDING:
            return order
        if status == Order.Status.CANCELLED:
            self._node(order, OrderNode.NodeType.RISK, "订单取消：用户临时行程变动", _aware(base_day, 21, 0),
                       operator="系统", note="托管资金已按规则退回。")
            Order.objects.filter(pk=order.pk).update(cancel_reason="用户临时行程变动")
            return order

        self._node(order, OrderNode.NodeType.ACCEPT, "陪诊师已接单", _aware(base_day, 21, 30),
                   operator=op_name, note="接单后已解锁就诊人完整信息。")
        Order.objects.filter(pk=order.pk).update(accepted_at=_aware(base_day, 21, 36))
        if status == Order.Status.ACCEPTED:
            return order

        day = service_date
        self._node(order, OrderNode.NodeType.ARRIVE, "到院打卡 · 核对就诊人与证件", _aware(day, 8, 20),
                   operator=op_name, location=hospital.campus, evidence="定位打卡（时间已校验）")
        Order.objects.filter(pk=order.pk).update(arrive_at=_aware(day, 8, 20))
        self._node(order, OrderNode.NodeType.REGISTER, "协助挂号/取号", _aware(day, 8, 40), operator=op_name)
        self._node(order, OrderNode.NodeType.WAIT, "候诊陪同", _aware(day, 9, 10), operator=op_name,
                   evidence="现场照片（经同意）")
        if status == Order.Status.IN_SERVICE:
            self._node(order, OrderNode.NodeType.EXAM, "陪同完成检查", _aware(day, 10, 5), operator=op_name)
            return order

        self._node(order, OrderNode.NodeType.EXAM, "陪同完成检查", _aware(day, 10, 5), operator=op_name)
        self._node(order, OrderNode.NodeType.REPORT, "代取检验报告", _aware(day, 11, 0), operator=op_name,
                   evidence="单据照片（加水印，仅订单内可见）")
        self._node(order, OrderNode.NodeType.MEDICINE, "凭处方取药", _aware(day, 11, 20), operator=op_name)
        self._node(order, OrderNode.NodeType.HANDOVER, "单据与药品当面交接", _aware(day, 11, 40), operator=op_name,
                   evidence="交接清单（已确认）")
        self._node(order, OrderNode.NodeType.SUMMARY, "服务小结已提交", _aware(day, 12, 0), operator=op_name,
                   note="已按 SOP 完成全程陪同，医嘱由陪诊师如实转述，未做任何解读或用药建议。")
        Order.objects.filter(pk=order.pk).update(finished_at=_aware(day, 12, 0))
        if status == Order.Status.PENDING_CONFIRM:
            return order

        self._node(order, OrderNode.NodeType.CONFIRM, "用户确认履约完成", _aware(day, 18, 0), operator="用户")
        Order.objects.filter(pk=order.pk).update(confirmed_at=_aware(day, 18, 0))
        if review:
            score, tags, content = review
            Review.objects.create(order=order, score=score, tags=tags, content=content)
            self._node(order, OrderNode.NodeType.REVIEW, "用户提交评价", _aware(day, 18, 20), operator="用户")
        return order

    def _create_orders(self, users, patients, hospitals, services, companions, welfares):
        H, S, C, U, P = hospitals, services, companions, users, patients

        def d(offset):
            return TODAY - timedelta(days=offset)

        o1 = self._build_order(U["user_demo"], P["user_demo"], H["市第一人民医院本部院区"], S["basic"], C["companion_demo"],
                               Order.Status.COMPLETED, d(3), insurance="15.00",
                               review=(5, ["准时", "耐心细致", "转述清晰"], "全程陪同很到位，报告和药都取好交接清楚，还帮我把医生的话原样转述给了女儿。"))
        o2 = self._build_order(U["lihua"], P["lihua"], H["市中心医院总院"], S["enhanced"], C["pzs02"],
                               Order.Status.COMPLETED, d(5), insurance="15.00",
                               review=(4, ["路线熟悉", "准时"], "对院区很熟，少走了很多弯路。"))
        o3 = self._build_order(U["wangfang"], P["wangfang"], H["市妇幼保健院主院区"], S["basic"], C["pzs03"],
                               Order.Status.COMPLETED, d(2),
                               review=(5, ["贴心", "优先时段", "家属远程同步"], "陪我跑完几个检查，还同步了进度给家人。"))
        o4 = self._build_order(U["chenmo"], P["chenmo"], H["省中医院总院"], S["basic"], C["pzs04"],
                               Order.Status.COMPLETED, d(7),
                               review=(5, ["无障碍路线", "转述清晰"], "无障碍路线很熟，轮椅通行顺畅。"))
        o5 = self._build_order(U["zhaomin"], P["zhaomin"], H["市第一人民医院东院区"], S["fullday"], C["pzs05"],
                               Order.Status.COMPLETED, d(8), insurance="15.00",
                               review=(4, ["术后康复", "远程同步"], "父亲术后复查全程照顾，照片回传及时。"))
        o6 = self._build_order(U["user_demo"], P["user_demo"], H["市第一人民医院本部院区"], S["basic"], C["companion_demo"],
                               Order.Status.PENDING_CONFIRM, TODAY, insurance="15.00")
        o7 = self._build_order(U["lihua"], P["lihua"], H["市中心医院总院"], S["basic"], C["pzs02"],
                               Order.Status.IN_SERVICE, TODAY)
        o8 = self._build_order(U["wangfang"], P["wangfang"], H["市妇幼保健院主院区"], S["basic"], C["pzs03"],
                               Order.Status.ACCEPTED, TODAY + timedelta(days=1))
        o9 = self._build_order(U["chenmo"], P["chenmo"], H["省中医院总院"], S["basic"], None,
                               Order.Status.PENDING, TODAY + timedelta(days=1), notes="下肢行动障碍，需轮椅与无障碍路线。")
        o10 = self._build_order(U["zhaomin"], P["zhaomin"], H["市第一人民医院东院区"], S["enhanced"], None,
                                Order.Status.PENDING, TODAY + timedelta(days=2), notes="术后复查，需轮椅协助。")
        o11 = self._build_order(U["lihua"], P["lihua"], H["市中心医院总院"], S["basic"], None,
                                Order.Status.CANCELLED, d(4))
        o12 = self._build_order(U["chenmo"], P["chenmo"], H["省中医院总院"], S["basic"], C["pzs04"],
                                Order.Status.COMPLAINING, d(6), review=(3, ["等待较久"], "候诊时间比预期长。"))
        o13 = self._build_order(U["chenmo"], P["chenmo"], H["省中医院总院"], S["welfare"], C["pzs04"],
                                Order.Status.COMPLETED, d(9), welfare=welfares["w1"],
                                review=(5, ["公益帮扶", "耐心细致"], "社区核验后申请到公益名额，服务同样规范。"))

        assess_order_risk(o1)
        t1 = RiskTicket.objects.filter(order=o1).first()
        if t1:
            t1.status = RiskTicket.Status.CLOSED
            t1.handler = "运营-小林"
            t1.conclusion = "已加强人员配置并提前联系家属，服务顺利完成，无异常。"
            t1.timeline = [
                {"time": "T-1 19:00", "action": "系统识别高龄独居高风险并推送", "owner": "风控规则引擎"},
                {"time": "T-1 19:30", "action": "客服电话联系家属确认特殊需求", "owner": "运营-小林"},
                {"time": "服务当日", "action": "到院打卡并全程留痕，服务正常完成", "owner": "陪诊师-周慧敏"},
            ]
            t1.closed_at = timezone.now()
            t1.save()
        assess_order_risk(o6)

        Complaint.objects.create(order=o12, type="服务范围争议", status=Complaint.Status.PROCESSING,
                                 evidence="用户认为候诊等待时间偏长，希望说明。", handler="运营-小周")

        for order in [o1, o2, o3, o4, o5, o13]:
            st = build_settlement(order)
            if order in (o1, o2, o3, o4, o13):
                st.pay_status = Settlement.PayStatus.PAID
                st.paid_at = order.confirmed_at
                st.save()

        for order in [o9, o10]:
            for r in score_companions(order)[:4]:
                MatchLog.objects.create(order=order, companion=r["companion"], total_score=r["total_score"],
                                        factors=r["factors"], reason=r["reason"])

        for comp in Companion.objects.all():
            comp.current_load = comp.orders.filter(status__in=[Order.Status.ACCEPTED, Order.Status.IN_SERVICE]).count()
            comp.save(update_fields=["current_load"])

        self.stdout.write("订单：13 单（覆盖 7 种状态 + 公益订单），含节点/评价/投诉/结算/风控")

    def _report(self):
        self.stdout.write(self.style.SUCCESS("\n演示数据写入完成，体验账号："))
        self.stdout.write("  用户端  ： user_demo / 123456")
        self.stdout.write("  陪诊师端： companion_demo / 123456")
        self.stdout.write("  运营后台： admin_demo / admin123")