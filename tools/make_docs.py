# -*- coding: utf-8 -*-
"""生成人读手册：A4 PDF（reportlab）+ DOCX（python-docx）。图表全部由同一套 tools 生成。"""
import io
import sys
from pathlib import Path

import fitz
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import spec        # noqa: E402
import build       # noqa: E402

FONT_REG = ROOT / "assets" / "fonts" / "NotoSansSC-Regular.ttf"
FONT_BOLD = ROOT / "assets" / "fonts" / "NotoSansSC-Bold.ttf"
P = spec.PALETTE


def svg_png(rel_path, factor=4.0):
    doc = fitz.open(str(ROOT / rel_path))
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(factor, factor))
    data = pix.tobytes("png")
    doc.close()
    im = PILImage.open(io.BytesIO(data))
    return data, im.width, im.height


# ------------------------------------------------------------------ PDF
def _styles():
    pdfmetrics.registerFont(TTFont("NotoSC", str(FONT_REG)))
    pdfmetrics.registerFont(TTFont("NotoSC-Bold", str(FONT_BOLD)))
    pdfmetrics.registerFontFamily("NotoSC", normal="NotoSC", bold="NotoSC-Bold")
    ss = getSampleStyleSheet()
    out = {
        "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontName="NotoSC-Bold", fontSize=19,
                             leading=26, textColor=colors.HexColor(P["primary"]), spaceAfter=8),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontName="NotoSC-Bold", fontSize=13,
                             leading=19, textColor=colors.HexColor(P["primary"]), spaceBefore=10,
                             spaceAfter=5),
        "body": ParagraphStyle("body", parent=ss["BodyText"], fontName="NotoSC", fontSize=9.2,
                               leading=14.6, alignment=TA_LEFT, textColor=colors.HexColor("#20242E")),
        "small": ParagraphStyle("small", parent=ss["BodyText"], fontName="NotoSC", fontSize=7.6,
                                leading=11.4, textColor=colors.HexColor("#4A5060")),
        "cell": ParagraphStyle("cell", parent=ss["BodyText"], fontName="NotoSC", fontSize=7.4, leading=10.4),
        "cellb": ParagraphStyle("cellb", parent=ss["BodyText"], fontName="NotoSC-Bold", fontSize=7.4, leading=10.4),
    }
    return out


def _table(rows, widths, st, header=True):
    data = []
    for i, r in enumerate(rows):
        style = st["cellb"] if (header and i == 0) else st["cell"]
        data.append([Paragraph(str(c), style) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    cmds = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B9BFCB")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 2.4), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4)]
    if header:
        cmds += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(P["secondary"]))]
    t.setStyle(TableStyle(cmds))
    return t


def build_pdf(insts, out_path):
    st = _styles()
    doc = SimpleDocTemplate(str(out_path), pagesize=A4,
                            leftMargin=18 * mm, rightMargin=16 * mm,
                            topMargin=16 * mm, bottomMargin=15 * mm,
                            title="会员空间导视系统 · 设计手册", author="ClawForge")
    S = []

    def header_footer(canvas, doc_):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(P["primary"]))
        canvas.rect(0, A4[1] - 8 * mm, A4[0], 8 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor(P["accent"]))
        canvas.rect(0, A4[1] - 8 * mm, 26 * mm, 8 * mm, stroke=0, fill=1)
        canvas.setFont("NotoSC", 6.6)
        canvas.setFillColor(colors.HexColor("#6B7180"))
        canvas.drawString(18 * mm, 8 * mm, "会员空间导视系统 · 图标与指示牌源文件交付 · 全部尺寸为真实 mm")
        canvas.drawRightString(A4[0] - 16 * mm, 8 * mm, "第 %d 页" % doc_.page)
        canvas.restoreState()

    # 封面
    S.append(Spacer(1, 26 * mm))
    S.append(Paragraph("会员空间平台<br/>空间导视系统 设计交付手册", st["h1"]))
    S.append(Spacer(1, 4 * mm))
    S.append(Paragraph("S4-BRAND-025 · 27 个导视图标 / 22 个指示牌实例 / 4 类指示牌 / "
                       "字高对照表 / 尺寸标注图 / 材质与安装建议", st["body"]))
    S.append(Spacer(1, 8 * mm))
    data, w, h = svg_png("icons/icon-sheet.svg", 3.2)
    S.append(Image(io.BytesIO(data), width=170 * mm, height=170 * mm * h / w))
    S.append(Spacer(1, 6 * mm))
    S.append(Paragraph("本手册所有图形均由仓库内 <b>tools/build.py</b> 从 <b>tools/spec.py</b> 的单一事实源生成；"
                       "文中尺寸为 1:1 真实毫米，可用 <b>tools/check.py</b> 复算。色板 %s / %s / %s，"
                       "中文黑体为 OFL 1.1 授权的 Noto Sans SC（随仓库 assets/fonts 提供）。"
                       % (P["primary"], P["secondary"], P["accent"]), st["small"]))
    S.append(PageBreak())

    # 1 设计原则
    S.append(Paragraph("1 设计原则与视觉规范", st["h2"]))
    S.append(Paragraph("同一套 24 栅格线性图标贯穿全部指示牌：图标线宽恒为栅格 2/24，放大到牌面时按比例换算；"
                       "中英文双语左对齐，中文黑体加粗、英文同族常规，字号比 1 : 0.6；"
                       "色板仅三种主色 + 白，避免牌面出现第四种色相。", st["body"]))
    pal = [["色值", "用途", "占牌面建议"],
           [P["primary"] + " 深海军蓝", "牌底 / 文字 / 图标", "≤ 70%"],
           [P["secondary"] + " 砂米", "浅色牌底 / 英文辅助字", "≤ 40%"],
           [P["accent"] + " 陶橙", "方向箭头 / 强调信息 / 色带", "≤ 10%"],
           ["#FFFFFF 白", "深底牌面文字", "—"]]
    S.append(_table(pal, [42 * mm, 88 * mm, 32 * mm], st))
    S.append(Spacer(1, 3 * mm))

    # 2 尺寸体系
    S.append(Paragraph("2 尺寸体系（四种安装基准）", st["h2"]))
    S.append(Paragraph("方向指引牌高度随行数增长：<b>H = 2 × 留白 + 行数 × 行距</b>，行距 = 1.75 × 中文字高；"
                       "其余三类为固定基准尺寸，内容在框内垂直居中。", st["body"]))
    rows = [["类型", "安装", "宽 mm", "高 mm", "高度规则", "中文字高", "设计视距", "行数"]]
    for r in spec.size_rows():
        rows.append([r["type_name"], r["mount_name"], r["w_mm"], r["h_mm"], r["h_rule"],
                     r["h_char_mm"], r["distance_mm"], r["lines"]])
    S.append(_table(rows, [26 * mm, 20 * mm, 15 * mm, 15 * mm, 44 * mm, 17 * mm, 18 * mm, 12 * mm], st))
    S.append(Spacer(1, 3 * mm))

    # 3 字高对照表
    S.append(Paragraph("3 字高对照表与计算依据", st["h2"]))
    S.append(Paragraph("依据 ISO 24502 / GB/T 31525 的视角法：字符全高对应视距张角不小于 <b>17′</b>，"
                       "笔画（约 1/5 字高）即 3.4′，满足 20/40 视力 5′ 笔画的最小可辨要求。"
                       "小角近似 h = D × tan17′ ≈ D / 202.2，按 5 mm 向上取整。", st["body"]))
    rows = [["视距 mm", "视距 m", "中文字高 mm", "最小英文大写高 mm", "算式"]]
    for r in spec.CHAR_TABLE:
        rows.append([r["distance_mm"], r["distance_m"], r["h_cjk"], r["h_en"],
                     "ceil((%d / 202.18) / 5) × 5 = %d" % (r["distance_mm"], r["h_cjk"])])
    S.append(_table(rows, [24 * mm, 20 * mm, 30 * mm, 34 * mm, 62 * mm], st))
    S.append(Spacer(1, 3 * mm))

    # 4 图标
    S.append(Paragraph("4 图标系统（27 个 · 24×24 栅格 · 线宽 2）", st["h2"]))
    S.append(Paragraph("全部为单色描边路径，无填充、无渐变，viewBox 统一 0 0 24 24，stroke-width 统一 2，"
                       "端点与转角为 round。以下为 9 列栅格预览，逐枚源文件见 icons/。", st["body"]))
    data, w, h = svg_png("icons/icon-grid.svg", 4.0)
    S.append(Image(io.BytesIO(data), width=174 * mm, height=174 * mm * h / w))
    S.append(Spacer(1, 2 * mm))
    names = ["%s %s" % (i[1], i[2]) for i in spec.ICONS]
    rows = [["#", "中文", "英文", "源文件"]] + [
        [i + 1, spec.ICONS[i][1], spec.ICONS[i][2], "icons/%s.svg" % spec.ICONS[i][0]]
        for i in range(len(spec.ICONS))]
    S.append(_table(rows, [10 * mm, 30 * mm, 62 * mm, 74 * mm], st))
    S.append(PageBreak())

    # 5 指示牌
    S.append(Paragraph("5 四类指示牌", st["h2"]))
    S.append(Paragraph("每类给出设计依据、排版规则与一张 1:10 的示图；全部 22 个实例的 1:1 印刷文件见 print/plates/，"
                       "尺寸标注图见 signs/annotated/。", st["body"]))
    for t in ("directional", "function", "meeting", "notice"):
        S.append(Paragraph("5.%d %s" % (("directional", "function", "meeting", "notice").index(t) + 1,
                                        spec.TYPE_NAMES[t]), st["h2"]))
        sub = [i for i in insts if i["type"] == t]
        S.append(Paragraph(_type_note(t, sub), st["body"]))
        pick = {"directional": "dir-hanging-3line", "function": "function-wall-pantry",
                "meeting": "meeting-wall-a02", "notice": "notice-wall-noseat"}[t]
        data, w, h = svg_png("print/proofs/%s_300dpi.png" % pick, 0.16)
        S.append(Image(io.BytesIO(data), width=170 * mm, height=170 * mm * h / w))
        S.append(Paragraph("图示：%s（1:1 印刷文件的 300 dpi 预览）" % pick, st["small"]))
        rows = [["实例", "安装", "宽 × 高 mm", "中文字高", "视距 mm", "行/项"]]
        for i in sorted(sub, key=lambda x: x["id"]):
            rows.append([i["id"], spec.MOUNTS[i["mount"]],
                         "%d × %d" % (i["h_char"] and _wh(i)[0], _wh(i)[1]),
                         i["h_char"], i["distance_mm"],
                         len(i["lines"]) if i["type"] == "directional" else "—"])
        S.append(_table(rows, [58 * mm, 22 * mm, 26 * mm, 20 * mm, 20 * mm, 16 * mm], st))
        S.append(Spacer(1, 2 * mm))

    S.append(PageBreak())
    # 6 材质
    S.append(Paragraph("6 材质与安装建议", st["h2"]))
    rows = [["类型", "安装", "面板", "厚 mm", "表面", "固定方式", "固定件", "间距 mm"]]
    for m in spec.MATERIALS:
        rows.append([spec.TYPE_NAMES[m["type"]], spec.MOUNTS[m["mount"]], m["panel"], m["thickness_mm"],
                     m["finish"], m["fixing"], m["fastener"], m["spacing_mm"]])
    S.append(_table(rows, [24 * mm, 18 * mm, 30 * mm, 12 * mm, 26 * mm, 30 * mm, 22 * mm, 15 * mm], st))

    # 7 复现
    S.append(Paragraph("7 复现与校验", st["h2"]))
    S.append(Paragraph("在仓库根目录依次执行（Python 3.11 + pypdf / PyMuPDF / Pillow / python-docx / reportlab）：", st["body"]))
    for cmd in ("python tools/build.py", "python tools/check.py"):
        S.append(Paragraph('<font face="Courier">%s</font>' % cmd, st["small"]))
    S.append(Paragraph("check.py 会逐条断言本手册与源文件中的数值（页面尺寸、出血、字高、线宽、文本不溢出、"
                       "标注值与几何长度一致等），并在 docs/checks/report.txt 留下实测报告。", st["small"]))

    doc.build(S, onFirstPage=header_footer, onLaterPages=header_footer)
    return out_path


def _wh(inst):
    if inst["type"] == "directional":
        g = spec.DIRECTIONAL_GEOM[inst["mount"]]
        return g["w"], g["pad"] * 2 + g["pitch"] * len(inst["lines"])
    s = spec.SIGN_SIZES[(inst["type"], inst["mount"])]
    return s["w"], s["h"]


def _type_note(t, subs):
    if t == "directional":
        return ("方向指引牌分吊挂（900 mm 宽，视距 8 m）、挂墙（600 mm，4 m）、立地（1200 mm，15 m）三种基准；"
                "高度随行数 n 变化：H = 2 × 25 + 70n（吊挂）。左侧 12 mm 陶橙色带是统一的视觉锚点，"
                "箭头以 0.72 × 字高为高，与首行文字垂直居中。")
    if t == "function":
        return ("功能区门牌含「编号 + 名称 + 英文 + 容纳人数」，容纳人数右对齐并以陶橙加粗，"
                "与英文小字形成 2 行信息块；图标区宽度恒为 110 mm（含左侧留白），保证 4 类门牌在走廊里节奏一致。")
    if t == "meeting":
        return ("会议室门牌为白底 + 1.6 mm 深色描边，右侧留 90 × 50 mm 虚线状态卡位，可插入「使用中/空闲」"
                "亚克力卡片而不必更换牌面；名称、英文、容纳人数三行左对齐，字号 15 / 8.25 / 7.5 mm。")
    return ("提示牌为深底 + 陶橙图标，单句提示语 + 英文副行；立地版为 300 × 600 mm 竖版，"
            "视距 6 m 时字高 30 mm，适合电梯厅与通道转角。")


# ------------------------------------------------------------------ DOCX
def build_docx(insts, out_path):
    from docx import Document
    from docx.shared import Pt, Mm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    d = Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(18)
    sec.top_margin = Mm(16)
    style = d.styles["Normal"]
    style.font.name = "Noto Sans SC"
    style.font.size = Pt(10)

    def head(txt, lvl=1):
        p = d.add_heading(txt, level=lvl)
        for r in p.runs:
            r.font.name = "Noto Sans SC"
            r.font.color.rgb = RGBColor(0x1F, 0x2A, 0x44)

    def para(txt, size=9.5):
        p = d.add_paragraph()
        r = p.add_run(txt)
        r.font.size = Pt(size)
        r.font.name = "Noto Sans SC"
        return p

    def pic(rel, width_mm):
        data, w, h = svg_png(rel, 3.0)
        tmp = ROOT / "docs" / "checks" / ("_docx_" + Path(rel).stem + ".png")
        tmp.write_bytes(data)
        d.add_picture(str(tmp), width=Mm(width_mm))
        tmp.unlink()

    def table(rows, widths=None):
        t = d.add_table(rows=0, cols=len(rows[0]))
        t.style = "Table Grid"
        for r in rows:
            cells = t.add_row().cells
            for c, v in zip(cells, r):
                c.text = ""
                run = c.paragraphs[0].add_run(str(v))
                run.font.size = Pt(7.5)
                run.font.name = "Noto Sans SC"
        return t

    d.add_heading("会员空间导视系统 · 交付说明", 0)
    para("S4-BRAND-025｜27 个导视图标 · 22 个指示牌实例 · 4 类指示牌 · 字高对照表 · 尺寸标注图 · 材质安装建议", 11)
    para("本文件与 PDF 手册、SVG 源文件、1:1 印刷 PDF 同源，均由仓库 tools/ 生成，可用 tools/check.py 复算。")
    pic("icons/icon-sheet.svg", 170)

    head("1 尺寸体系")
    rows = [["类型", "安装", "宽 mm", "高 mm", "高度规则", "中文字高 mm", "设计视距 mm"]]
    for r in spec.size_rows():
        rows.append([r["type_name"], r["mount_name"], r["w_mm"], r["h_mm"], r["h_rule"],
                     r["h_char_mm"], r["distance_mm"]])
    table(rows)

    head("2 字高对照表")
    para("ISO 24502 视角法：字符全高张角 ≥ 17′，h = D × tan17′ ≈ D / 202.18，按 5 mm 向上取整，英文 = 0.6 × 中文。")
    rows = [["视距 mm", "中文字高 mm", "英文大写高 mm", "算式"]]
    for r in spec.CHAR_TABLE:
        rows.append([r["distance_mm"], r["h_cjk"], r["h_en"],
                     "ceil((%d / 202.18) / 5) × 5" % r["distance_mm"]])
    table(rows)

    head("3 图标目录（27 个 · 24×24 · 线宽 2）")
    pic("icons/icon-grid.svg", 170)
    rows = [["#", "中文", "英文", "源文件"]]
    for i, ic in enumerate(spec.ICONS):
        rows.append([i + 1, ic[1], ic[2], "icons/%s.svg" % ic[0]])
    table(rows)

    head("4 四类指示牌")
    for t in ("directional", "function", "meeting", "notice"):
        head(spec.TYPE_NAMES[t], 2)
        para(_type_note(t, [i for i in insts if i["type"] == t]))
        pick = {"directional": "dir-hanging-3line", "function": "function-wall-pantry",
                "meeting": "meeting-wall-a02", "notice": "notice-wall-noseat"}[t]
        pic("print/proofs/%s_300dpi.png" % pick, 168)

    head("5 材质与安装建议")
    rows = [["类型", "安装", "面板", "厚 mm", "表面", "固定方式", "固定件", "间距 mm"]]
    for m in spec.MATERIALS:
        rows.append([spec.TYPE_NAMES[m["type"]], spec.MOUNTS[m["mount"]], m["panel"], m["thickness_mm"],
                     m["finish"], m["fixing"], m["fastener"], m["spacing_mm"]])
    table(rows)

    head("6 复现")
    para("python tools/build.py; python tools/check.py  （Python 3.11 + pypdf / PyMuPDF / Pillow / python-docx / reportlab）")
    d.save(str(out_path))
    return out_path


def build_all():
    insts = build.build_instances()
    md = ROOT / "docs"
    md.mkdir(parents=True, exist_ok=True)
    build_pdf(insts, md / "manual-A4.pdf")
    build_docx(insts, ROOT / "docs" / "delivery-notes.docx")
    return ["docs/manual-A4.pdf", "docs/delivery-notes.docx"]
