# -*- coding: utf-8 -*-
"""构建全部交付产物：图标 SVG、指示牌 SVG、标注图、规格表、手册、印刷文件、取证图。

用法： python tools/build.py [--only assets|print|docs]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import spec          # noqa: E402
import layout        # noqa: E402
import render_svg    # noqa: E402


def write(path, text):
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline=chr(10)) as f:
        f.write(text)
    return path


DIR_LINES = {
    "hanging": [
        {"zh": "F1 前台", "en": "RECEPTION", "arrow": "right"},
        {"zh": "F2 路演厅", "en": "AUDITORIUM", "arrow": "right"},
        {"zh": "F2 茶水间", "en": "PANTRY", "arrow": "up"},
        {"zh": "F3 会议室", "en": "MEETING ROOM", "arrow": "up"},
        {"zh": "F3 会员活动区", "en": "MEMBER ACTIVITY", "arrow": "up-right"},
    ],
    "wall": [
        {"zh": "F1 访客等候区", "en": "VISITOR WAITING", "arrow": "right"},
        {"zh": "F2 电话间", "en": "PHONE ROOM", "arrow": "right"},
        {"zh": "F2 打印区", "en": "PRINT AREA", "arrow": "up"},
        {"zh": "F3 储物柜", "en": "LOCKERS", "arrow": "up"},
        {"zh": "F3 母婴室", "en": "NURSERY", "arrow": "left"},
    ],
    "floor": [
        {"zh": "F1 前台", "en": "RECEPTION", "arrow": "right"},
        {"zh": "F2 路演厅", "en": "AUDITORIUM", "arrow": "up"},
        {"zh": "F3 会议室", "en": "MEETING ROOM", "arrow": "up"},
        {"zh": "F3 会员活动区", "en": "MEMBER ACTIVITY", "arrow": "up-right"},
        {"zh": "F2 茶水间", "en": "PANTRY", "arrow": "left"},
    ],
}

STATIC_INSTANCES = [
    {"id": "function-wall-pantry", "type": "function", "mount": "wall", "icon": "pantry",
     "code": "F2-B-07", "zh": "F2-B-07 茶水间", "en": "PANTRY",
     "capacity": "容纳 10 人", "capacity_en": "CAP 10"},
    {"id": "function-decal-lockers", "type": "function", "mount": "decal", "icon": "lockers",
     "code": "F2-B-11", "zh": "F2-B-11 储物柜", "en": "LOCKERS",
     "capacity": "容纳 24 人", "capacity_en": "CAP 24"},
    {"id": "meeting-wall-a02", "type": "meeting", "mount": "wall", "icon": "meeting-room",
     "code": "F3-A-02", "zh": "F3-A-02 会议室", "en": "MEETING ROOM", "capacity": "容纳 12 人"},
    {"id": "meeting-decal-a03", "type": "meeting", "mount": "decal", "icon": "meeting-room",
     "code": "F3-A-03", "zh": "F3-A-03 会议室", "en": "MEETING ROOM", "capacity": "容纳 8 人"},
    {"id": "notice-decal-nosmoking", "type": "notice", "mount": "decal", "icon": "no-smoking",
     "zh": "禁烟", "en": "NO SMOKING"},
    {"id": "notice-wall-noseat", "type": "notice", "mount": "wall", "icon": "no-seat-holding",
     "zh": "请勿占座", "en": "NO SEAT HOLDING"},
    {"id": "notice-floor-quiet", "type": "notice", "mount": "floor", "icon": "quiet-zone",
     "zh": "安静区", "en": "QUIET ZONE"},
]

ANNOTATE = {
    "directional": "dir-hanging-3line",
    "function": "function-wall-pantry",
    "meeting": "meeting-wall-a02",
    "notice": "notice-wall-noseat",
}


def build_instances():
    out = []
    for mount, pool in DIR_LINES.items():
        g = spec.DIRECTIONAL_GEOM[mount]
        for n in range(1, 6):
            lines = [dict(x) for x in pool[:n]]
            out.append({
                "id": "dir-%s-%dline" % (mount, n),
                "type": "directional", "mount": mount,
                "title": "%s %s %d 行" % (spec.TYPE_NAMES["directional"], spec.MOUNTS[mount], n),
                "distance_mm": g["distance_mm"], "h_char": g["h_char"],
                "lines": lines,
            })
    for s in STATIC_INSTANCES:
        s = dict(s)
        sz = spec.SIGN_SIZES[(s["type"], s["mount"])]
        s["title"] = "%s %s %d×%d" % (spec.TYPE_NAMES[s["type"]], spec.MOUNTS[s["mount"]], sz["w"], sz["h"])
        s["distance_mm"] = sz["distance_mm"]
        s["h_char"] = sz["h_char"]
        out.append(s)
    return out


def meta_of(inst, lay):
    return {
        "id": inst["id"], "type": inst["type"], "mount": inst["mount"],
        "w_mm": round(lay["w"], 2), "h_mm": round(lay["h"], 2),
        "h_char_mm": lay["h_char"], "distance_mm": inst["distance_mm"],
        "scale": "1:10", "unit": "mm",
        "lines": inst.get("lines", []),
        "code": inst.get("code"), "capacity": inst.get("capacity"),
        "text_zone": {"x": round(lay["text_x"], 2), "w": round(lay["w"] - lay["text_x"] - lay["pad"], 2)},
        "status_slot": lay.get("slot"),
    }


def annotate_meta(inst, lay):
    if inst["type"] == "directional":
        g = spec.DIRECTIONAL_GEOM[inst["mount"]]
        zh_top = g["pad"] + 0.12 * g["h_char"]
        zones = [("箭头区", 8, g["h_char"] * 2.2),
                 ("文字区（中英双语，左对齐）", lay["text_x"], g["h_char"] * 2.2),
                 ("行距 %d mm = 1.75 × 字高" % g["pitch"], lay["text_x"], g["h_char"] * 3.4)]
    elif inst["type"] == "function":
        zh_top = (lay["h"] - layout.stack_height(lay["h_char"])) / 2.0 + 0.12 * lay["h_char"]
        zones = [("图标区 %d×%d" % (4 * lay["h_char"], 4 * lay["h_char"]), lay["pad"], lay["h"] + 26),
                 ("文字区（名称 + 英文）", lay["text_x"], lay["h"] + 26),
                 ("容量区（右对齐）", lay["w"] - spec.CAP_ZONE_MM, lay["h"] + 46)]
    elif inst["type"] == "meeting":
        zh_top = lay["h"] / 2.0 - 0.15 * lay["h_char"] - 0.86 * lay["h_char"]
        zones = [("名称 + 容量", lay["text_x"], lay["h"] + 26),
                 ("状态卡位 %d×%d" % (lay["slot"]["w"], lay["slot"]["h"]), lay["slot"]["x"], lay["h"] + 26)]
    else:
        zh_top = (lay["h"] - layout.stack_height(lay["h_char"])) / 2.0 + 0.12 * lay["h_char"]
        zones = [("图标区", lay["pad"], lay["h"] + 26),
                 ("文字区（提示语 + 英文）", lay["text_x"], lay["h"] + 26)]
    return {"zh_top": round(zh_top, 2), "zones": zones}


def build_assets():
    insts = build_instances()
    for iid, zh, en, prims in spec.ICONS:
        write("icons/%s.svg" % iid, render_svg.icon_document({"id": iid, "zh": zh, "en": en}))
    write("icons/icon-sheet.svg", render_svg.icon_sheet())
    write("icons/icon-grid.svg", render_svg.icon_grid())

    meta_all = []
    for inst in insts:
        lay = layout.layout(inst)
        meta = meta_of(inst, lay)
        meta["title"] = inst["title"]
        meta_all.append(meta)
        write("signs/svg/%s.svg" % inst["id"], render_svg.sign_document(inst, lay, meta))
    write("signs/instances.json", json.dumps(meta_all, ensure_ascii=False, indent=2) + chr(10))

    for t, iid in ANNOTATE.items():
        inst = [i for i in insts if i["id"] == iid][0]
        lay = layout.layout(inst)
        write("signs/annotated/%s.svg" % iid, render_svg.annotation_document(inst, lay))
    return insts


def build_specs():
    rows = spec.size_rows()
    with open(ROOT / "specs" / "size-system.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator=chr(10))
        w.writerow(["类型", "type", "安装方式", "mount", "宽 mm", "高 mm", "高度规则",
                    "中文字高 mm", "设计视距 mm", "行数"])
        for r in rows:
            w.writerow([r["type_name"], r["type"], r["mount_name"], r["mount"], r["w_mm"], r["h_mm"],
                        r["h_rule"], r["h_char_mm"], r["distance_mm"], r["lines"]])
    with open(ROOT / "specs" / "char-height.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator=chr(10))
        w.writerow(["观看距离 mm", "观看距离 m", "最小中文字高 mm", "最小英文大写高 mm", "视角基准"])
        for r in spec.CHAR_TABLE:
            w.writerow([r["distance_mm"], r["distance_m"], r["h_cjk"], r["h_en"], "17′"])
    with open(ROOT / "specs" / "materials.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator=chr(10))
        w.writerow(["类型", "type", "安装方式", "mount", "面板材质", "厚度 mm", "表面处理",
                    "固定方式", "固定件", "固定点间距 mm", "安装建议"])
        for m in spec.MATERIALS:
            w.writerow([spec.TYPE_NAMES[m["type"]], m["type"], spec.MOUNTS[m["mount"]], m["mount"],
                        m["panel"], m["thickness_mm"], m["finish"], m["fixing"], m["fastener"],
                        m["spacing_mm"], m["note"]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["assets", "specs", "print", "docs"], default=None)
    args = ap.parse_args()
    if args.only in (None, "assets"):
        insts = build_assets()
        print("assets: %d icons, %d signs" % (len(spec.ICONS), len(insts)))
    if args.only in (None, "specs"):
        build_specs()
        print("specs: size-system.csv, char-height.csv, materials.csv")
    if args.only in (None, "print"):
        import render_pdf
        info = render_pdf.build_all()
        print("print: " + ", ".join(info))
    if args.only in (None, "docs"):
        import make_docs
        info = make_docs.build_all()
        print("docs: " + ", ".join(info))


if __name__ == "__main__":
    main()
