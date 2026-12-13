# -*- coding: utf-8 -*-
"""图元 → SVG。所有坐标单位为真实 mm，外层 g 缩放 0.1 得到 1:10 图。"""
import json

import metrics
import spec


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def num(v):
    s = ("%.3f" % float(v)).rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def _icon_body(icon_id, color, sw):
    prims = spec.ICON_BY_ID[icon_id]["prims"]
    out = ['<g fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round">'
           % (color, num(sw))]
    for p in prims:
        if p["t"] == "rect":
            rx = ' rx="%s"' % num(p["rx"]) if p.get("rx") else ""
            out.append('<rect x="%s" y="%s" width="%s" height="%s"%s/>'
                       % (num(p["x"]), num(p["y"]), num(p["w"]), num(p["h"]), rx))
        elif p["t"] == "circle":
            out.append('<circle cx="%s" cy="%s" r="%s"/>' % (num(p["cx"]), num(p["cy"]), num(p["r"])))
        else:
            out.append('<path d="%s"/>' % esc(p["d"]))
    out.append("</g>")
    return "".join(out)


def icon_element(p):
    """图标在 mm 坐标系里的放置：图标自身 24 栅格，按 size 缩放。"""
    s = p["size"] / float(spec.ICON_GRID)
    return ('<g transform="translate(%s %s) scale(%s)">%s</g>'
            % (num(p["x"]), num(p["y"]), num(s), _icon_body(p["name"], p["color"], spec.ICON_STROKE)))


def prim_to_svg(p):
    t = p["t"]
    if t == "rect":
        fill = p.get("fill") or "none"
        stroke = p.get("stroke")
        attrs = 'x="%s" y="%s" width="%s" height="%s" fill="%s"' % (
            num(p["x"]), num(p["y"]), num(p["w"]), num(p["h"]), fill)
        if p.get("rx"):
            attrs += ' rx="%s"' % num(p["rx"])
        if stroke:
            attrs += ' stroke="%s" stroke-width="%s"' % (stroke, num(p.get("sw") or 0.6))
        if p.get("dash"):
            attrs += ' stroke-dasharray="%s"' % p["dash"]
        return "<rect %s/>" % attrs
    if t == "text":
        anchor = p.get("anchor", "start")
        weight = "700" if p.get("bold") else "400"
        return ('<text x="%s" y="%s" font-family="Noto Sans SC" font-size="%s" font-weight="%s" '
                'fill="%s" text-anchor="%s">%s</text>'
                % (num(p["x"]), num(p["y"]), num(p["size"]), weight, p["fill"], anchor, esc(p["s"])))
    if t == "path":
        attrs = 'd="%s" fill="%s"' % (esc(p["d"]), p.get("fill") or "none")
        if p.get("stroke"):
            attrs += ' stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"' % (
                p["stroke"], num(p.get("sw") or 1))
        return "<path %s/>" % attrs
    if t == "icon":
        return icon_element(p)
    raise ValueError("unknown prim %r" % (t,))


def sign_document(inst, lay, meta):
    W, H = lay["w"], lay["h"]
    caption_h = 18.0
    vb_w, vb_h = (W) / 10.0, (H + caption_h) / 10.0
    P = spec.PALETTE
    body = "".join(prim_to_svg(p) for p in lay["prims"])
    caption = ('<text x="0" y="%s" font-family="Noto Sans SC" font-size="%s" font-weight="400" '
               'fill="%s">1:10 · 实际 %s × %s mm · 单位 mm</text>'
               % (num(H + 11), num(12), P["muted"], num(W), num(H)))
    meta_json = json.dumps(meta, ensure_ascii=False, sort_keys=True)
    return ('<?xml version="1.0" encoding="UTF-8"?>' + chr(10) +
            '<svg xmlns="http://www.w3.org/2000/svg" width="%smm" height="%smm" viewBox="0 0 %s %s" '
            'data-type="%s" data-mount="%s" data-scale="1:10" data-unit="mm" data-lines="%d" '
            'data-char-h-mm="%s" data-viewing-mm="%d">' % (
                num(vb_w), num(vb_h), num(vb_w), num(vb_h), inst["type"], inst["mount"],
                len(inst.get("lines", []) or [{}]), num(lay["h_char"]), inst["distance_mm"]) + chr(10) +
            '<title>%s / %s</title>' % (esc(inst["title"]), esc(inst["id"])) + chr(10) +
            '<metadata id="spec">%s</metadata>' % esc(meta_json) + chr(10) +
            '<g transform="scale(0.1)">' + body + caption + '</g>' + chr(10) +
            '</svg>' + chr(10))


def icon_document(icon):
    body = _icon_body(icon["id"], spec.PALETTE["primary"], spec.ICON_STROKE)
    return ('<?xml version="1.0" encoding="UTF-8"?>' + chr(10) +
            '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
            'data-icon="%s" role="img" aria-label="%s / %s">' % (icon["id"], esc(icon["zh"]), esc(icon["en"])) + chr(10) +
            '<title>%s / %s</title>' % (esc(icon["zh"]), esc(icon["en"])) + chr(10) +
            body + chr(10) + '</svg>' + chr(10))


def icon_sheet():
    """人读版图标总表：6 × 5 格，带中英文名。"""
    P = spec.PALETTE
    cols, rows, cell = 6, 5, 60
    W, H = cols * cell, rows * cell + 20
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H),
           '<rect x="0" y="0" width="%d" height="%d" fill="%s"/>' % (W, H, P["white"]),
           '<text x="6" y="12" font-family="Noto Sans SC" font-size="7" font-weight="700" fill="%s">'
           '图标总表 · %d 个 · 24×24 栅格 · 线宽 2</text>' % (P["primary"], len(spec.ICONS))]
    for i, (iid, zh, en, _) in enumerate(spec.ICONS):
        cx = (i % cols) * cell + 6
        cy = (i // cols) * cell + 24
        out.append('<g transform="translate(%s %s) scale(1.5)">%s</g>'
                   % (num(cx + 6), num(cy), _icon_body(iid, P["primary"], spec.ICON_STROKE)))
        out.append('<text x="%s" y="%s" font-family="Noto Sans SC" font-size="4.2" fill="%s">%s</text>'
                   % (num(cx + 2), num(cy + 47), P["primary"], esc(zh)))
        out.append('<text x="%s" y="%s" font-family="Noto Sans SC" font-size="3.2" fill="%s">%s</text>'
                   % (num(cx + 2), num(cy + 53), P["muted"], esc(en)))
    out.append('</svg>')
    return chr(10).join(out) + chr(10)


def icon_grid():
    """无文字的图标矩阵（用于 240 px 栅格渲染取证）。"""
    cols, cell = 9, 24
    rows = (len(spec.ICONS) + cols - 1) // cols
    W, H = cols * cell, rows * cell
    P = spec.PALETTE
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
           'data-grid="24" data-count="%d">' % (W, H, W, H, len(spec.ICONS)),
           '<rect x="0" y="0" width="%d" height="%d" fill="%s"/>' % (W, H, P["white"])]
    for i, (iid, zh, en, _) in enumerate(spec.ICONS):
        x, y = (i % cols) * cell, (i // cols) * cell
        out.append('<g transform="translate(%s %s)">%s</g>' % (num(x), num(y), _icon_body(iid, P["primary"], spec.ICON_STROKE)))
    out.append('</svg>')
    return chr(10).join(out) + chr(10)


# ------------------------------------------------------------------ 尺寸标注图
def annotation_document(inst, lay):
    """1:10 尺寸标注图：几何按真实 mm 绘制，整体缩放 0.1；标注文字放大以便 1:10 打印可读。"""
    W, H, h = lay["w"], lay["h"], lay["h_char"]
    P = spec.PALETTE
    mx, my = 130.0, 240.0
    legend = _legend(inst, lay)
    title = "%s 尺寸标注图 · %s" % (spec.TYPE_NAMES[inst["type"]], inst["id"])
    sub = "1:10 · 实际 %s × %s mm · 单位 mm · 标注文字非按比例 · 图标栅格 24 / 线宽比 2:24" % (num(W), num(H))
    need = max(W + mx + 130.0,
               metrics.text_width_mm(title, 40, bold=True) + 20.0,
               metrics.text_width_mm(sub, 24) + 20.0,
               max(metrics.text_width_mm(s, 23) for s in legend) + 20.0)
    canvas_w = need
    canvas_h = my + H + 130.0 + 34.0 * len(legend) + 40.0
    g = []

    def ticks(x, y, ang):
        g.append('<path d="M%s %s L%s %s" stroke="%s" stroke-width="2.2" fill="none"/>'
                 % (num(x - 7), num(y + 7), num(x + 7), num(y - 7), P["muted"]))

    def dim_h(x1, x2, y, label, ext_from=None, color=None):
        c = color or P["muted"]
        if ext_from is not None:
            for xx in (x1, x2):
                g.append('<path d="M%s %s V%s" stroke="%s" stroke-width="0.8" fill="none"/>'
                         % (num(xx), num(ext_from), num(y), c))
        g.append('<path d="M%s %s H%s" stroke="%s" stroke-width="1.2" fill="none"/>' % (num(x1), num(y), num(x2), c))
        for xx in (x1, x2):
            ticks(xx, y, 0)
        g.append('<text x="%s" y="%s" font-family="Noto Sans SC" font-size="24" fill="%s" text-anchor="middle">%s</text>'
                 % (num((x1 + x2) / 2.0), num(y - 12), c, esc(label)))

    def dim_v(y1, y2, x, label, ext_from=None, color=None):
        c = color or P["muted"]
        if ext_from is not None:
            for yy in (y1, y2):
                g.append('<path d="M%s %s H%s" stroke="%s" stroke-width="0.8" fill="none"/>'
                         % (num(ext_from), num(yy), num(x), c))
        g.append('<path d="M%s %s V%s" stroke="%s" stroke-width="1.2" fill="none"/>' % (num(x), num(y1), num(y2), c))
        for yy in (y1, y2):
            ticks(x, yy, 90)
        cy = (y1 + y2) / 2.0
        g.append('<text x="%s" y="%s" font-family="Noto Sans SC" font-size="24" fill="%s" text-anchor="middle" '
                 'transform="rotate(-90 %s %s)">%s</text>'
                 % (num(x - 12), num(cy), c, num(x - 12), num(cy), esc(label)))

    # 标题与规格行
    g.append('<text x="0" y="50" font-family="Noto Sans SC" font-size="40" font-weight="700" fill="%s">%s</text>'
             % (P["primary"], esc(title)))
    g.append('<text x="0" y="96" font-family="Noto Sans SC" font-size="24" fill="%s">%s</text>'
             % (P["muted"], esc(sub)))

    # 图元 + 外廓
    g.append('<g transform="translate(%s %s)">' % (num(mx), num(my)))
    for p in lay["prims"]:
        g.append(prim_to_svg(p))
    g.append('<rect x="0" y="0" width="%s" height="%s" fill="none" stroke="%s" stroke-width="1.4"/>'
             % (num(W), num(H), P["muted"]))
    g.append('</g>')
    gx, gy = mx, my

    # 整体宽高
    dim_h(gx, gx + W, gy + H + 58, num(W), ext_from=gy + H)
    dim_v(gy, gy + H, gx + W + 58, num(H), ext_from=gx + W)

    # 分区宽度
    m = lay.get("measures", {})
    if m.get("icon_w"):
        dim_h(gx, gx + m["icon_w"], gy - 34, num(m["icon_w"]), ext_from=gy, color=P["accent"])
    if m.get("text_w"):
        dim_h(gx + m["text_x"], gx + m["text_x"] + m["text_w"], gy - 66, num(m["text_w"]),
              ext_from=gy, color=P["accent"])
    if m.get("cap_w"):
        dim_h(gx + W - m["cap_w"], gx + W, gy + H + 104, num(m["cap_w"]), ext_from=gy + H, color=P["accent"])
    if m.get("slot"):
        s = m["slot"]
        dim_h(gx + s["x"], gx + s["x"] + s["w"], gy + H + 104, num(s["w"]), ext_from=gy + H, color=P["accent"])
        dim_v(gy + s["y"], gy + s["y"] + s["h"], gx + W + 20, num(s["h"]))
    # 字高
    zt = gy + m.get("zh_top", 0.12 * h)
    first_zh = (inst.get("lines") or [{}])[0].get("zh") or inst.get("zh") or ""
    w0 = metrics.text_width_mm(first_zh, h, bold=True)
    dim_v(zt, zt + h, gx + (m.get("text_x") or 40) + w0 + 34, num(h), color=P["accent"])

    # 图例 / 计算式
    y = gy + H + 160
    for line in legend:
        g.append('<text x="0" y="%s" font-family="Noto Sans SC" font-size="23" fill="%s">%s</text>'
                 % (num(y), P["primary"], esc(line)))
        y += 34

    return ('<?xml version="1.0" encoding="UTF-8"?>' + chr(10) +
            '<svg xmlns="http://www.w3.org/2000/svg" width="%smm" height="%smm" viewBox="0 0 %s %s" '
            'data-annotation="%s" data-scale="1:10" data-unit="mm" data-char-h-mm="%s">'
            % (num(canvas_w / 10.0), num(canvas_h / 10.0), num(canvas_w / 10.0), num(canvas_h / 10.0),
               inst["id"], num(h)) + chr(10) +
            '<title>%s 尺寸标注图 / %s</title>' % (esc(inst["title"]), esc(inst["id"])) + chr(10) +
            '<g transform="scale(0.1)">' + "".join(g) + '</g>' + chr(10) + '</svg>' + chr(10))


def _legend(inst, lay):
    W, H, h = lay["w"], lay["h"], lay["h_char"]
    m = lay.get("measures", {})
    out = []
    out.append("1 面板 %s × %s mm，四角 R4；中文字高 %s mm，英文 %s mm（0.6 × 中文字高）"
               % (num(W), num(H), num(h), num(round(h * spec.EN_RATIO, 2))))
    if inst["type"] == "directional":
        out.append("2 左侧色带 12 mm；箭头区 %s mm，箭头高度 %.1f mm（0.72 × 字高）"
                   % (num(m.get("icon_w", 0)), 0.72 * h))
        out.append("3 文字区 %s mm，行距 %s mm = 1.75 × 字高；行数 %d，总高 %s mm"
                   % (num(m.get("text_w", 0)), num(m.get("pitch", 0)), len(inst["lines"]), num(H)))
        out.append("4 首行文字上沿距面板上边 %s mm，末行距下边同值（垂直等距）"
                   % num(round(spec.DIRECTIONAL_GEOM[inst["mount"]]["pad"], 1)))
    elif inst["type"] == "function":
        out.append("2 图标区 %s × %s mm，线宽 %.1f mm（图标 24 栅格线宽 2 等比放大）"
                   % (num(m.get("icon_w", 0)), num(m.get("icon_w", 0)), m.get("icon_w", 0) * 2.0 / 24.0))
        out.append("3 文字区 %s mm（图标右缘至容量区左缘），左对齐" % num(m.get("text_w", 0)))
        out.append("4 容量区 %s mm 右对齐，距右边 %s mm；容纳人数与英文同族色 #E4572E"
                   % (num(m.get("cap_w", 0)), num(m.get("pad", 0))))
    elif inst["type"] == "meeting":
        s = m.get("slot", {"w": 0, "h": 0})
        out.append("2 图标区 %s × %s mm；文字区 %s mm" % (num(m.get("icon_w", 0)), num(m.get("icon_w", 0)),
                                                    num(m.get("text_w", 0))))
        out.append("3 状态卡位 %s × %s mm（虚线 R2，可插卡片），距右边 %s mm"
                   % (num(s.get("w", 0)), num(s.get("h", 0)), num(m.get("pad", 0))))
        out.append("4 三行左对齐：名称 %s / 英文 %s / 容纳 %s mm" % (num(h), num(round(h * 0.55, 2)), num(round(h * 0.5, 2))))
    else:
        out.append("2 图标区 %s × %s mm；线宽 %.1f mm" % (num(m.get("icon_w", 0)), num(m.get("icon_w", 0)),
                                                  m.get("icon_w", 0) * 2.0 / 24.0))
        out.append("3 文字区 %s mm，中英双语左对齐" % num(m.get("text_w", 0)))
    out.append("%d 视距 %s mm → 最小字高 %s mm（17′ 视角基准，h = D × tan17′，见 specs/char-height.csv）"
               % (5, num(inst["distance_mm"]), num(spec.h_min_mm(inst["distance_mm"]))))
    return out
