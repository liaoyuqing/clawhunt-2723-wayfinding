# -*- coding: utf-8 -*-
"""印刷输出：1:1 尺寸 PDF（含 3 mm 出血 / TrimBox）+ 300 dpi 取证 PNG。

图元（矩形/圆/路径/图标）以 SVG 载体交给 PyMuPDF 矢量解析后作为 Form XObject 贴入，
文字另用页内嵌 Noto Sans SC 字体写入，保证 PDF 内文字可选中、可再编辑。
"""
import sys
import tempfile
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import spec          # noqa: E402
import layout        # noqa: E402
import render_svg    # noqa: E402
import build as build_mod  # noqa: E402

BLEED_MM = 3.0
PROOF_DPI = 300
FONT_REG = ROOT / "assets" / "fonts" / "NotoSansSC-Regular.ttf"
FONT_BOLD = ROOT / "assets" / "fonts" / "NotoSansSC-Bold.ttf"


def mm2pt(v):
    return float(v) * 72.0 / 25.4


def rgb(hexcolor):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def shapes_only_svg(lay, w_mm, h_mm, offset_mm):
    parts = [render_svg.prim_to_svg(p) for p in lay["prims"] if p["t"] != "text"]
    body = "".join(parts)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%smm" height="%smm" viewBox="0 0 %s %s">'
            '<g transform="translate(%s %s)">%s</g></svg>'
            % (render_svg.num(w_mm), render_svg.num(h_mm), render_svg.num(w_mm), render_svg.num(h_mm),
               render_svg.num(offset_mm), render_svg.num(offset_mm), body))


def draw_texts(page, lay, offset_mm, font_reg, font_bold):
    for p in lay["prims"]:
        if p["t"] != "text":
            continue
        f = font_bold if p.get("bold") else font_reg
        fs = mm2pt(p["size"])
        wpt = f.text_length(p["s"], fontsize=fs)
        x = mm2pt(p["x"] + offset_mm)
        if p.get("anchor") == "middle":
            x -= wpt / 2.0
        elif p.get("anchor") == "end":
            x -= wpt
        page.insert_text((x, mm2pt(p["y"] + offset_mm)), p["s"],
                         fontname="noto-bold" if p.get("bold") else "noto",
                         fontfile=str(FONT_BOLD if p.get("bold") else FONT_REG),
                         fontsize=fs, color=rgb(p["fill"]))


def plate_pdf(inst, lay, outdir, tmpdir):
    W, H = lay["w"], lay["h"]
    page_w, page_h = W + 2 * BLEED_MM, H + 2 * BLEED_MM
    doc = fitz.open()
    page = doc.new_page(width=mm2pt(page_w), height=mm2pt(page_h))

    # 满版底色（延伸进出血区）
    bg = [p for p in lay["prims"] if p["t"] == "rect" and p.get("w", 0) >= W - 0.01 and p.get("h", 0) >= H - 0.01]
    bg_color = bg[0]["fill"] if bg else spec.PALETTE["secondary"]
    page.draw_rect(fitz.Rect(0, 0, mm2pt(page_w), mm2pt(page_h)), color=None, fill=rgb(bg_color))

    svg = shapes_only_svg(lay, page_w, page_h, BLEED_MM)
    tmp = Path(tmpdir) / ("%s.svg" % inst["id"])
    tmp.write_text(svg, encoding="utf-8")
    src = fitz.open(tmp)
    src_pdf = fitz.open("pdf", src.convert_to_pdf())
    target = fitz.Rect(0, 0, mm2pt(page_w), mm2pt(page_h))
    page.show_pdf_page(target, src_pdf, 0)

    page.insert_font(fontname="noto", fontfile=str(FONT_REG))
    page.insert_font(fontname="noto-bold", fontfile=str(FONT_BOLD))
    draw_texts(page, lay, BLEED_MM,
               fitz.Font(fontfile=str(FONT_REG)), fitz.Font(fontfile=str(FONT_BOLD)))

    # 版面校准标记（在出血区外沿，裁切后不可见）
    page.draw_rect(fitz.Rect(mm2pt(BLEED_MM), mm2pt(BLEED_MM),
                             mm2pt(BLEED_MM + W), mm2pt(BLEED_MM + H)),
                   color=rgb("#00A0A0"), width=0.2, dashes="[1 2] 0")

    mb = fitz.Rect(0, 0, mm2pt(page_w), mm2pt(page_h))
    page.set_mediabox(mb)
    mb = page.mediabox                      # 取回归一化后的 MediaBox，避免浮点越界
    b = mm2pt(BLEED_MM)
    page.set_bleedbox(mb)
    page.set_trimbox(fitz.Rect(mb.x0 + b, mb.y0 + b, mb.x1 - b, mb.y1 - b))
    doc.set_metadata({"title": inst["title"] + " " + inst["id"], "creator": "wayfinding-build",
                      "producer": "PyMuPDF", "subject": "1:1 print plate, 3 mm bleed"})
    try:
        doc.subset_fonts()          # 只保留用到的字形，避免每个 PDF 都背 2.3 MB 全字库
    except Exception:
        pass
    pdf_path = outdir / "plates" / ("%s.pdf" % inst["id"])
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(pdf_path, deflate=True, garbage=4)

    pix = page.get_pixmap(dpi=PROOF_DPI)
    png_path = outdir / "proofs" / ("%s_300dpi.png" % inst["id"])
    png_path.parent.mkdir(parents=True, exist_ok=True)
    pix.save(png_path)
    doc.close()
    src_pdf.close()
    src.close()
    return pdf_path, png_path, (page_w, page_h)


def build_all():
    insts = build_mod.build_instances()
    outdir = ROOT / "print"
    tmpdir = tempfile.mkdtemp(prefix="wf-svg-")
    merged = fitz.open()
    info = []
    for inst in insts:
        lay = layout.layout(inst)
        pdf_path, png_path, size = plate_pdf(inst, lay, outdir, tmpdir)
        d = fitz.open(pdf_path)
        merged.insert_pdf(d)
        d.close()
        info.append("%s %.0f×%.0fmm" % (inst["id"], size[0], size[1]))
    try:
        merged.subset_fonts()
    except Exception:
        pass
    merged.save(outdir / "plates-1to1.pdf", deflate=True, garbage=4)
    merged.close()
    info.append("plates-1to1.pdf")
    return info
