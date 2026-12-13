# -*- coding: utf-8 -*-
"""把指示牌实例排成图元（单位 mm）。SVG 与 PDF 两个渲染器共用这套图元。"""
import spec


def stack(row_top, h):
    """中文 + 英文两行的基线位置：0.12h 上留白 + 0.86h 中文 + 0.10h 间隙 + 0.45h 英文。"""
    top = row_top + 0.12 * h
    zh_base = top + 0.86 * h
    en_size = h * spec.EN_RATIO
    en_base = zh_base + h * spec.TEXT_GAP_RATIO + 0.75 * en_size
    return zh_base, en_base, en_size


def stack_height(h):
    """整块双语文字占用的高度。"""
    return 0.12 * h + 0.86 * h + spec.TEXT_GAP_RATIO * h + 0.75 * h * spec.EN_RATIO + 0.20 * h * spec.EN_RATIO


def plate(w, h, fill, rx=6.0, stroke=None, sw=0.0):
    return [{"t": "rect", "x": 0, "y": 0, "w": w, "h": h, "rx": rx, "fill": fill,
             "stroke": stroke, "sw": sw}]


def icon(name, x, y, size, color, sw_ratio=None):
    return {"t": "icon", "name": name, "x": x, "y": y, "size": size, "color": color,
            "sw": (spec.ICON_STROKE / float(spec.ICON_GRID)) * size if sw_ratio is None else sw_ratio}


def chevron(kind, cx, cy, h, color):
    """方向箭头：以字高 h 为基准的折线。"""
    a = 0.36 * h
    sw = 0.16 * h
    if kind == "right":
        pts = [(cx - a, cy - a), (cx + a * 0.55, cy), (cx - a, cy + a)]
    elif kind == "left":
        pts = [(cx + a, cy - a), (cx - a * 0.55, cy), (cx + a, cy + a)]
    elif kind == "up":
        pts = [(cx - a, cy + a * 0.6), (cx, cy - a * 0.7), (cx + a, cy + a * 0.6)]
    elif kind == "up-right":
        pts = [(cx - a * 0.8, cy + a * 0.8), (cx + a * 0.6, cy - a * 0.6)]
        head = [(cx + a * 0.6, cy - a * 0.6), (cx - a * 0.15, cy - a * 0.6),
                (cx + a * 0.6, cy + a * 0.15)]
        return [{"t": "path", "d": "M%.2f %.2f L%.2f %.2f" % (pts[0][0], pts[0][1], pts[1][0], pts[1][1]),
                 "stroke": color, "sw": sw, "fill": None, "cap": "round"},
                {"t": "path", "d": "M%.2f %.2f L%.2f %.2f L%.2f %.2f" % tuple(sum(head, ())),
                 "stroke": color, "sw": sw, "fill": None, "cap": "round"}]
    else:
        raise ValueError("unknown arrow: %s" % kind)
    d = "M%.2f %.2f L%.2f %.2f L%.2f %.2f" % (pts[0][0], pts[0][1], pts[1][0], pts[1][1], pts[2][0], pts[2][1])
    return [{"t": "path", "d": d, "stroke": color, "sw": sw, "fill": None, "cap": "round"}]


def layout_directional(inst):
    g = spec.DIRECTIONAL_GEOM[inst["mount"]]
    W = g["w"]
    h = g["h_char"]
    pad = g["pad"]
    n = len(inst["lines"])
    H = pad * 2 + g["pitch"] * n
    P = spec.PALETTE
    prims = plate(W, H, P["primary"], rx=4.0)
    prims.append({"t": "rect", "x": 0, "y": 0, "w": 12, "h": H, "rx": 0, "fill": P["accent"], "stroke": None, "sw": 0})
    text_x = pad + 1.45 * h
    for i, line in enumerate(inst["lines"]):
        row_top = pad + i * g["pitch"]
        cy = row_top + g["pitch"] / 2.0
        prims += chevron(line["arrow"], pad + 0.55 * h, cy, h, P["accent"])
        zh_base, en_base, en_size = stack(row_top, h)
        prims.append({"t": "text", "x": text_x, "y": zh_base, "s": line["zh"], "size": h,
                      "fill": P["white"], "anchor": "start", "bold": True})
        prims.append({"t": "text", "x": text_x, "y": en_base, "s": line["en"], "size": en_size,
                      "fill": P["secondary"], "anchor": "start", "bold": False})
    return {"w": W, "h": H, "prims": prims, "text_x": text_x, "pad": pad, "h_char": h,
            "measures": {"icon_w": round(text_x, 2), "text_x": text_x,
                         "text_w": round(W - text_x - pad, 2), "pitch": g["pitch"],
                         "zh_top": round(pad + 0.12 * h, 2)}}


def layout_function(inst):
    s = spec.SIGN_SIZES[("function", inst["mount"])]
    W, H, h = s["w"], s["h"], s["h_char"]
    P = spec.PALETTE
    pad = 30 if W >= 400 else 16
    icon_size = 4.0 * h
    prims = plate(W, H, P["secondary"], rx=4.0)
    prims.append({"t": "rect", "x": 0, "y": 0, "w": 10, "h": H, "rx": 0, "fill": P["primary"], "stroke": None, "sw": 0})
    prims.append(icon(inst["icon"], pad, (H - icon_size) / 2.0, icon_size, P["primary"]))
    text_x = pad + icon_size + (16 if W >= 400 else 10)
    total = stack_height(h)
    row_top = (H - total) / 2.0
    zh_base, en_base, en_size = stack(row_top, h)
    prims.append({"t": "text", "x": text_x, "y": zh_base, "s": inst["zh"], "size": h,
                  "fill": P["primary"], "anchor": "start", "bold": True})
    prims.append({"t": "text", "x": text_x, "y": en_base, "s": inst["en"], "size": en_size,
                  "fill": P["primary"], "anchor": "start", "bold": False})
    cap_size = h * 0.6
    cap_x = W - pad
    prims.append({"t": "text", "x": cap_x, "y": H / 2.0 + 0.1 * h, "s": inst["capacity"], "size": cap_size,
                  "fill": P["accent"], "anchor": "end", "bold": True})
    prims.append({"t": "text", "x": cap_x, "y": H / 2.0 + 0.1 * h + 1.05 * cap_size,
                  "s": inst["capacity_en"], "size": cap_size * 0.72,
                  "fill": P["primary"], "anchor": "end", "bold": False})
    return {"w": W, "h": H, "prims": prims, "text_x": text_x, "pad": pad, "h_char": h,
            "cap_left": cap_x - spec.CAP_ZONE_MM,
            "measures": {"icon_w": round(text_x - (16 if W >= 400 else 10), 2), "text_x": text_x,
                         "text_w": round(cap_x - spec.CAP_ZONE_MM - text_x, 2),
                         "cap_w": spec.CAP_ZONE_MM, "pad": pad,
                         "zh_top": round(row_top + 0.12 * h, 2)}}


def layout_meeting(inst):
    s = spec.SIGN_SIZES[("meeting", inst["mount"])]
    W, H, h = s["w"], s["h"], s["h_char"]
    P = spec.PALETTE
    pad = 30 if W >= 400 else 16
    icon_size = 4.6 * h
    prims = plate(W, H, P["white"], rx=4.0, stroke=P["primary"], sw=1.6)
    prims.append(icon(inst["icon"], pad, (H - icon_size) / 2.0, icon_size, P["accent"]))
    text_x = pad + icon_size + 16
    zh_base = H / 2.0 - 0.15 * h
    prims.append({"t": "text", "x": text_x, "y": zh_base, "s": inst["zh"], "size": h,
                  "fill": P["primary"], "anchor": "start", "bold": True})
    prims.append({"t": "text", "x": text_x, "y": zh_base + 1.02 * h, "s": inst["en"], "size": h * 0.55,
                  "fill": P["primary"], "anchor": "start", "bold": False})
    prims.append({"t": "text", "x": text_x, "y": zh_base + 1.02 * h + 0.85 * h * 0.55,
                  "s": inst["capacity"], "size": h * 0.5,
                  "fill": P["accent"], "anchor": "start", "bold": False})
    slot = spec.STATUS_SLOT_MM
    sx = W - pad - slot["w"]
    sy = (H - slot["h"]) / 2.0
    prims.append({"t": "rect", "x": sx, "y": sy, "w": slot["w"], "h": slot["h"], "rx": 2.0,
                  "fill": None, "stroke": P["accent"], "sw": 1.0, "dash": "3 2"})
    prims.append({"t": "text", "x": sx + slot["w"] / 2.0, "y": sy + slot["h"] / 2.0 + 2.0,
                  "s": "状态卡位", "size": 8.0, "fill": P["primary"], "anchor": "middle", "bold": True})
    prims.append({"t": "text", "x": sx + slot["w"] / 2.0, "y": sy + slot["h"] / 2.0 + 9.6,
                  "s": "CARD SLOT", "size": 5.0, "fill": P["muted"], "anchor": "middle", "bold": False})
    return {"w": W, "h": H, "prims": prims, "text_x": text_x, "pad": pad, "h_char": h,
            "slot": {"x": sx, "y": sy, "w": slot["w"], "h": slot["h"]},
            "measures": {"icon_w": round(text_x - 16, 2), "text_x": text_x,
                         "text_w": round(sx - 12 - text_x, 2), "pad": pad,
                         "slot": {"x": sx, "y": sy, "w": slot["w"], "h": slot["h"]},
                         "zh_top": round(zh_base - 0.86 * h, 2)}}


def layout_notice(inst):
    s = spec.SIGN_SIZES[("notice", inst["mount"])]
    W, H, h = s["w"], s["h"], s["h_char"]
    P = spec.PALETTE
    pad = 20 if W <= 320 else 30
    icon_size = 2.2 * h
    prims = plate(W, H, P["primary"], rx=4.0)
    prims.append({"t": "rect", "x": 0, "y": 0, "w": 10, "h": H, "rx": 0, "fill": P["accent"], "stroke": None, "sw": 0})
    prims.append(icon(inst["icon"], pad, (H - icon_size) / 2.0, icon_size, P["accent"]))
    text_x = pad + icon_size + 0.9 * h
    total = stack_height(h)
    row_top = (H - total) / 2.0
    zh_base, en_base, en_size = stack(row_top, h)
    prims.append({"t": "text", "x": text_x, "y": zh_base, "s": inst["zh"], "size": h,
                  "fill": P["white"], "anchor": "start", "bold": True})
    prims.append({"t": "text", "x": text_x, "y": en_base, "s": inst["en"], "size": en_size,
                  "fill": P["secondary"], "anchor": "start", "bold": False})
    return {"w": W, "h": H, "prims": prims, "text_x": text_x, "pad": pad, "h_char": h,
            "measures": {"icon_w": round(text_x - 0.9 * h + 0.9 * h, 2), "text_x": text_x,
                         "text_w": round(W - text_x - pad, 2),
                         "zh_top": round(row_top + 0.12 * h, 2)}}


LAYOUTS = {
    "directional": layout_directional,
    "function": layout_function,
    "meeting": layout_meeting,
    "notice": layout_notice,
}


def layout(inst):
    return LAYOUTS[inst["type"]](inst)
