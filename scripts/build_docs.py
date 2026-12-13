# -*- coding: utf-8 -*-
"""
文件名: build_docs.py
描述: 依据 docs/项目说明.md 生成 Word 说明文档，并生成 5 页答辩 PPTX（参赛材料）。
用法：python scripts/build_docs.py
"""
import os

from docx import Document
from docx.shared import Pt
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Pt as PPt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD_PATH = os.path.join(ROOT, "docs", "项目说明.md")
DOCX_PATH = os.path.join(ROOT, "docs", "安心陪诊_项目说明.docx")
PPTX_PATH = os.path.join(ROOT, "docs", "安心陪诊_答辩稿.pptx")


def build_docx():
    doc = Document()
    style = doc.styles["Normal"]
    style.font.size = Pt(11)
    if os.path.exists(MD_PATH):
        with open(MD_PATH, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.rstrip("\n")
                if not line.strip():
                    continue
                if line.startswith("# "):
                    doc.add_heading(line[2:], level=1)
                elif line.startswith("## "):
                    doc.add_heading(line[3:], level=2)
                elif line.startswith("### "):
                    doc.add_heading(line[4:], level=3)
                elif line.startswith("|"):
                    if set(line.replace("|", "").replace(" ", "")) <= set("-:"):
                        continue
                    doc.add_paragraph(line.replace("|", " | ").strip())
                elif line.startswith("- "):
                    doc.add_paragraph(line[2:], style="List Bullet")
                else:
                    doc.add_paragraph(line)
    else:
        doc.add_heading("安心陪诊 · 项目说明", level=0)
    doc.save(DOCX_PATH)
    print("已生成：", DOCX_PATH)


def _add_bullets(tf, bullets):
    tf.clear()
    for i, text in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "• " + text
        p.font.size = PPt(18)


def build_pptx():
    prs = Presentation()
    slides = [
        ("问题｜独自就医难在“流程”，不在“看病”", [
            "六个卡点：挂号、院内动线、排队缴费、检查往返、取报告取药、沟通转述",
            "三类供给缺口：护工困于病房、私下陪诊无审核、公益缺稳定供给",
            "结论：缺的不是“人”，而是可核验的人、可追溯的服务、可监管的流程",
        ]),
        ("方案｜双端一后台一屏，边界清晰可合规", [
            "用户端 / 陪诊师端 / 运营后台 / 数据大屏，共用账号与订单",
            "七态状态机 + 全链路留痕（时间 + 操作人 + 凭证）",
            "四项加权匹配、理由可解释；指标口径与后台同源",
            "红线：不诊疗、不判读、不建议、不签署；费用自行缴医院",
        ]),
        ("演示｜一单闭环走完三端", [
            "用户下单 → 陪诊师接单/打卡/小结 → 用户确认/评价 → 后台大屏与审核",
            "证据：确认页费用明细、订单时间轴、接单大厅匹配理由、数据大屏",
            "现场可双击 offline_demo/index.html 三步演示",
        ]),
        ("技术｜Django5 + Jinja2 + 原生前端，断网可跑", [
            "架构：config + 七 app；状态机唯一入口、指标唯一出口",
            "前端三层 CSS + 四个 JS + 自研 SVG，无 CDN、无构建工具",
            "数据：SQLite/MySQL 由 .env 切换；seed_demo 一键演示数据",
            "质量：check 0 issues；自检 63 项通过；离线闭环 10 项 PASS",
        ]),
        ("分工与展望｜轻资产可复制", [
            "分工（按本队填写）：产品/前端 ＿ 人；后端/数据 ＿ 人；运营/合规 ＿ 人",
            "双轨模式：付费订单支撑运营，固定比例沉淀公益名额，公益不抽成",
            "下一步：试点 2–3 家三甲院区，验证完成率、接单时长、投诉闭环、公益核销",
        ]),
    ]
    accent = RGBColor(0xC6, 0x5F, 0x38)
    for title, bullets in slides:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = title
        slide.shapes.title.text_frame.paragraphs[0].font.color.rgb = accent
        _add_bullets(slide.placeholders[1].text_frame, bullets)
    prs.save(PPTX_PATH)
    print("已生成：", PPTX_PATH)


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    build_docx()
    build_pptx()