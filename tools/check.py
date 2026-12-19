# -*- coding: utf-8 -*-
"""逐条 AC 的可度量校验：只读产物、独立复算，不 import 生成用模块。

用法：python tools/check.py [--quiet]
输出：每条断言一行 PASS/FAIL + 实测数值；报告写入 docs/checks/report.txt；有 FAIL 则退出码 1。
"""
import csv
import io
import json
import math
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import fitz
import pypdf
from PIL import Image, ImageFont

Image.MAX_IMAGE_PIXELS = None

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
SVG_NS = "{http://www.w3.org/2000/svg}"
FONT_REG = ROOT / "assets" / "fonts" / "NotoSansSC-Regular.ttf"
FONT_BOLD = ROOT / "assets" / "fonts" / "NotoSansSC-Bold.ttf"
PT_MM = 72.0 / 25.4
BLEED = 3.0
PX_PER_MM = 8
RESULTS = []
FONTS = {}


def ok(cond, aid, msg):
    RESULTS.append((bool(cond), aid, msg))
    print("%s  %-8s %s" % ("PASS" if cond else "FAIL", aid, msg))
    return bool(cond)


def font(bold=False):
    key = bool(bold)
    if key not in FONTS:
        FONTS[key] = ImageFont.truetype(str(FONT_BOLD if bold else FONT_REG), 100)
    return FONTS[key]


def text_mm(s, size_mm, bold=False):
    return font(bold).getlength(s) / 100.0 * size_mm


def svg(path):
    tree = ET.parse(str(path))
    return tree.getroot()


def elems(root, tag):
    return root.iter(SVG_NS + tag)


def load(path):
    return path.read_text(encoding="utf-8")


def path_segments(d):
    """独立解析绝对坐标的 M/L/H/V 折线（线形图标只用这几种命令）→ [(起点, 终点), ...]。"""
    toks = re.findall(r"[MLHV]|-?\d+(?:\.\d+)?", d)
    segs, i, cmd, cur = [], 0, None, None
    while i < len(toks):
        if toks[i] in ("M", "L", "H", "V"):
            cmd = toks[i]
            i += 1
        if cmd == "M":
            cur = (float(toks[i]), float(toks[i + 1]))
            i += 2
            cmd = "L"
        elif cmd == "L":
            nxt = (float(toks[i]), float(toks[i + 1]))
            i += 2
            segs.append((cur, nxt))
            cur = nxt
        elif cmd == "H":
            nxt = (float(toks[i]), cur[1])
            i += 1
            segs.append((cur, nxt))
            cur = nxt
        elif cmd == "V":
            nxt = (cur[0], float(toks[i]))
            i += 1
            segs.append((cur, nxt))
            cur = nxt
        else:
            raise ValueError("unsupported path command %r in %r" % (cmd, d))
    return segs


def main():
    inst_path = ROOT / "signs" / "instances.json"
    insts = json.loads(load(inst_path))
    for i in insts:                      # 兼容快照字段名
        i.setdefault("h_char", i.get("h_char_mm"))
    by_id = {i["id"]: i for i in insts}
    icons = sorted((ROOT / "icons").glob("*.svg"))

    # ---------------------------------------------------------------- A 结构
    names = [p.stem for p in icons if p.stem not in ("icon-sheet", "icon-grid")]
    ok(len(names) >= 24, "AC1.1", "图标数 %d 个（要求 ≥ 24）" % len(names))
    ok(len(set(names)) == len(names), "AC1.2", "图标文件名唯一：%d/%d" % (len(set(names)), len(names)))
    types = sorted({i["type"] for i in insts})
    ok(types == ["directional", "function", "meeting", "notice"], "AC2.1",
       "指示牌类型 %d 类：%s" % (len(types), "/".join(types)))
    dir_insts = [i for i in insts if i["type"] == "directional"]
    ok(len(dir_insts) == 15, "AC2.2", "方向指引牌实例 %d 个（3 安装 × 1–5 行）" % len(dir_insts))
    lines_seen = sorted({len(i["lines"]) for i in dir_insts})
    ok(lines_seen == [1, 2, 3, 4, 5], "AC2.3", "行数覆盖 %s" % lines_seen)

    # ---------------------------------------------------------------- B 图标
    bad_grid, bad_stroke, bad_fill, sw_set = [], [], [], set()
    for nm in names:
        r = svg(ROOT / "icons" / ("%s.svg" % nm))
        w, h, vb = r.get("width"), r.get("height"), r.get("viewBox")
        if (w, h, vb) != ("24", "24", "0 0 24 24"):
            bad_grid.append("%s:(%s,%s,%s)" % (nm, w, h, vb))
        groups = 0
        for el in r.iter():
            tag = el.tag.split("}")[-1]
            sw = el.get("stroke-width")
            if sw is not None:
                sw_set.add(sw)
                if sw != "2":
                    bad_stroke.append("%s:%s" % (nm, sw))
                if el.get("stroke-linecap") != "round" or el.get("stroke-linejoin") != "round":
                    bad_stroke.append("%s:cap/join" % nm)
                groups += 1
            if tag in ("rect", "circle", "path") and el.get("fill") not in (None, "none"):
                bad_fill.append("%s:%s" % (nm, el.get("fill")))
        if groups == 0:
            bad_stroke.append("%s:no-stroke" % nm)
    ok(not bad_grid, "AC1.3", "24 个图标栅格统一 24×24、viewBox 0 0 24 24（异常 %d）" % len(bad_grid))
    ok(sw_set == {"2"} and not bad_stroke, "AC1.4",
       "全部图标线宽取值集合 %s，端点/转角 round（异常 %d）" % (sorted(sw_set), len(bad_stroke)))
    ok(not bad_fill, "AC1.5", "图标均为单色描边、无填充（异常 %d）" % len(bad_fill))

    # 几何边界：渲染后取墨迹 bbox，必须在 1–23 之内
    out_of_box = []
    for nm in names:
        d = fitz.open(str(ROOT / "icons" / ("%s.svg" % nm)))
        pix = d[0].get_pixmap(matrix=fitz.Matrix(10, 10))
        from PIL import Image
        im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")
        bbox = im.point(lambda v: 255 - v).getbbox()
        d.close()
        if bbox is None:
            out_of_box.append("%s:empty" % nm)
            continue
        x0, y0, x1, y1 = [v / 10.0 for v in bbox]
        if x0 < 0.8 or y0 < 0.8 or x1 > 23.2 or y1 > 23.2:
            out_of_box.append("%s:[%.1f,%.1f,%.1f,%.1f]" % (nm, x0, y0, x1, y1))
    ok(not out_of_box, "AC1.6", "图标墨迹全部落在 24 栅格内（1 mm 安全边），异常 %s" % (out_of_box or "无"))

    sheet = load(ROOT / "icons" / "icon-sheet.svg")
    ok(sheet.count("<text") >= 2 * len(names), "AC1.7",
       "图标总表含 %d 条中英文标签（≥ %d）" % (sheet.count("<text"), 2 * len(names)))

    # ---------------------------------------------------------------- B2 返修 1：无障碍图标
    # 独立读 restroom-accessible.svg 的圆与折线，验证通用轮椅人形侧影的特征，而非比对源码字符串。
    acc_path = ROOT / "icons" / "restroom-accessible.svg"
    acc_txt = load(acc_path)
    acc_root = svg(acc_path)
    circ = [(float(e.get("cx")), float(e.get("cy")), float(e.get("r")))
            for e in acc_root.iter(SVG_NS + "circle")]
    segs = []
    for e in acc_root.iter(SVG_NS + "path"):
        segs += path_segments(e.get("d"))
    old_frag = '<circle cx="11.5" cy="4.2" r="1.9"/>'   # 旧图：正面人形 + 下方完整圆环
    a_ok = False
    a_notes = []
    if circ and segs:
        head = min(circ, key=lambda c: c[1])
        big = max(circ, key=lambda c: c[2])
        hub = [c for c in circ if abs(c[0] - big[0]) < 0.01 and abs(c[1] - big[1]) < 0.01
               and c[2] <= 1.2]
        caster = [c for c in circ if c[0] > big[0] + 5 and c[1] > big[1] and c[2] < big[2] / 2.0]
        hip = (big[0], big[1] - big[2])

        def eq(a, b):
            return abs(a[0] - b[0]) < 0.011 and abs(a[1] - b[1]) < 0.011

        torso = [s for s in segs if eq(s[0], hip) and s[1][1] <= hip[1] - 3 and s[1][0] >= hip[0] + 0.5]
        seat = [s for s in segs if abs(s[0][1] - hip[1]) < 0.011 and abs(s[1][1] - hip[1]) < 0.011
                and eq(s[0], hip) and s[1][0] >= hip[0] + 4]
        shin, foot = [], []
        if seat:
            knee = seat[0][1]
            shin = [s for s in segs if eq(s[0], knee) and abs(s[1][0] - knee[0]) < 0.011
                    and s[1][1] >= knee[1] + 3]
            if shin:
                foot_pt = shin[0][1]
                foot = [s for s in segs if abs(s[0][1] - foot_pt[1]) < 0.011
                        and abs(s[1][1] - foot_pt[1]) < 0.011
                        and min(s[0][0], s[1][0]) <= foot_pt[0] <= max(s[0][0], s[1][0])
                        and max(s[0][0], s[1][0]) >= foot_pt[0] + 2]
        if head and big and hub and caster and torso and seat and shin and foot:
            c = caster[0]
            gap_leg = shin[0][0][0] - (big[0] + big[2]) - 2.0     # 小腿右缘墨迹 − 大轮右缘墨迹
            gap_foot = c[1] - c[2] - foot[0][1][1] - 2.0         # 小轮上缘墨迹 − 脚踏下缘墨迹
            a_ok = (head[1] + head[2] < big[1] - big[2]          # 头在大轮之上
                    and head[0] > big[0] + 2                      # 头位于轮心前方（面朝右）
                    and c[0] > big[0] + big[2]                    # 前小轮在大轮前方
                    and gap_leg >= 0.3 and gap_foot >= 0.3)       # 轮腿、脚踏/小轮互不粘连
            a_notes = ["头 r%.2f(%.2f,%.2f)" % (head[2], head[0], head[1]),
                       "大轮 r%.2f" % big[2], "轮毂 r%.2f" % hub[0][2], "小轮 r%.2f" % c[2],
                       "前倾躯干／水平大腿／竖直小腿／水平脚踏连续",
                       "腿-大轮净距 %.2f" % gap_leg, "脚踏-小轮净距 %.2f" % gap_foot]
    ok(a_ok, "AC1.8", "无障碍图标为侧视轮椅人形：%s"
       % ("；".join(a_notes) if a_ok else "几何不成立或缺少部件"))

    # 更新后的图标必须原样进入总表与 9 列栅格矩阵；旧正面图元不得残留在任何导出里。
    body = re.search(r'<g fill="none"[^>]*>.*?</g>', acc_txt, re.S)
    embeds = []
    if body:
        embeds = [load(ROOT / rel).count(body.group(0)) for rel in
                  ("icons/icon-sheet.svg", "icons/icon-grid.svg")]
    stale_icons = [rel for rel in ("icons/restroom-accessible.svg", "icons/icon-sheet.svg",
                                   "icons/icon-grid.svg") if old_frag in load(ROOT / rel)]
    ok(bool(body) and embeds == [1, 1] and not stale_icons, "AC1.9",
       "更新后的无障碍图形已原样嵌入总表与栅格矩阵（份数 %s，各应为 1；旧正面图元残留 %d）"
       % (embeds or "无法提取", len(stale_icons)))

    # ---------------------------------------------------------------- C 指示牌
    missing_icon = []
    for i in insts:
        if i.get("icon") and not (ROOT / "icons" / ("%s.svg" % i["icon"])).exists():
            missing_icon.append("%s->%s" % (i["id"], i["icon"]))
    ok(not missing_icon, "AC2.4", "牌面引用的图标全部存在（缺失 %d）" % len(missing_icon))

    texts_total, noto_font, no_text = 0, 0, []
    for i in insts:
        r = svg(ROOT / "signs" / "svg" / ("%s.svg" % i["id"]))
        t = [el for el in r.iter(SVG_NS + "text")]
        texts_total += len(t)
        if not t:
            no_text.append(i["id"])
        noto_font += sum(1 for el in t if "Noto Sans SC" in (el.get("font-family") or ""))
    ok(not no_text, "AC2.5", "22 个牌面均含可编辑 <text> 元素（共 %d 条，Noto 字体 %d 条）"
       % (texts_total, noto_font))
    ok(noto_font == texts_total, "AC2.6", "全部文本使用随仓库字体 Noto Sans SC（%d/%d）" % (noto_font, texts_total))

    # 方向指引：行数 = 中文行数 = data-lines
    line_bad = []
    for i in dir_insts:
        r = svg(ROOT / "signs" / "svg" / ("%s.svg" % i["id"]))
        bold = [el for el in r.iter(SVG_NS + "text") if el.get("font-weight") == "700"]
        dl = int(r.get("data-lines"))
        if len(bold) != len(i["lines"]) or dl != len(i["lines"]):
            line_bad.append("%s:%d/%d/%d" % (i["id"], len(bold), dl, len(i["lines"])))
    ok(not line_bad, "AC2.7", "1–5 行方向牌的中文行数与 data-lines 一致（异常 %s）" % (line_bad or "无"))

    # 功能区：容纳人数
    cap_rows = []
    for i in [x for x in insts if x["type"] == "function"]:
        svg_txt = load(ROOT / "signs" / "svg" / ("%s.svg" % i["id"]))
        m = re.search(r"容纳\s*(\d+)\s*人", svg_txt)
        cap_rows.append((i["id"], int(m.group(1)) if m else None))
    ok(all(c and c > 0 for _, c in cap_rows), "AC2.8",
       "功能区门牌容纳人数：%s" % ", ".join("%s=%s人" % (a, b) for a, b in cap_rows))

    # 会议室：状态卡位
    slot_bad = []
    for i in [x for x in insts if x["type"] == "meeting"]:
        r = svg(ROOT / "signs" / "svg" / ("%s.svg" % i["id"]))
        dashed = [el for el in r.iter(SVG_NS + "rect") if el.get("stroke-dasharray")]
        good = [el for el in dashed
                if abs(float(el.get("width")) - 90) < 0.01 and abs(float(el.get("height")) - 50) < 0.01]
        if not good:
            slot_bad.append(i["id"])
        else:
            cap = re.search(r"容纳\s*(\d+)\s*人", load(ROOT / "signs" / "svg" / ("%s.svg" % i["id"])))
            if not cap:
                slot_bad.append(i["id"] + ":no-capacity")
    ok(not slot_bad, "AC2.9", "会议室门牌含 90×50 mm 虚线状态卡位与容纳人数（异常 %s）" % (slot_bad or "无"))

    # 文本不溢出：用字体度量复算每段文字的实际宽度
    overflow = []
    for i in insts:
        W = float(i["w_mm"])
        for el in svg(ROOT / "signs" / "svg" / ("%s.svg" % i["id"])).iter(SVG_NS + "text"):
            s = el.text or ""
            size = float(el.get("font-size"))
            bold = el.get("font-weight") == "700"
            wmm = text_mm(s, size, bold)
            x = float(el.get("x"))
            anchor = el.get("text-anchor") or "start"
            x0 = x - wmm / 2 if anchor == "middle" else (x - wmm if anchor == "end" else x)
            if x0 < -0.5 or x0 + wmm > W + 0.5:
                overflow.append("%s:%s(%.1f..%.1f / W=%.0f)" % (i["id"], s[:8], x0, x0 + wmm, W))
    ok(not overflow, "AC2.10", "全部 %d 个牌面无文字溢出（越界 %d 处）%s"
       % (len(insts), len(overflow), (" 例：" + overflow[0]) if overflow else ""))

    # 返修 1 影响面：实例登记表没有牌面引用无障碍图标（所以无需改动牌面）；仍全量复检旧图元残留。
    acc_users = [i["id"] for i in insts if i.get("icon") == "restroom-accessible"]
    panel_files = list((ROOT / "signs" / "svg").glob("*.svg")) + list((ROOT / "signs" / "annotated").glob("*.svg"))
    stale_panels = [p.name for p in panel_files if old_frag in load(p)]
    ok(not acc_users and not stale_panels, "AC2.11",
       "牌面实例引用 restroom-accessible 的 %d 个；%d 个牌面/标注 SVG 复检旧正面图元残留 %d"
       % (len(acc_users), len(panel_files), len(stale_panels)))

    # ---------------------------------------------------------------- D 字高表
    rows = list(csv.DictReader(open(ROOT / "specs" / "char-height.csv", encoding="utf-8")))
    ok(len(rows) >= 3, "AC3.1", "字高对照表 %d 个观看距离（要求 ≥ 3）" % len(rows))
    bad = []
    for r in rows:
        D = float(r["观看距离 mm"])
        h = math.ceil((D * math.tan(math.radians(17.0 / 60.0))) / 5.0) * 5
        if int(r["最小中文字高 mm"]) != h:
            bad.append("%s:%s≠%d" % (D, r["最小中文字高 mm"], h))
        if abs(float(r["最小英文大写高 mm"]) - round(0.6 * h, 2)) > 0.01:
            bad.append("%s:en" % D)
    ok(not bad, "AC3.2", "字高按 h = ceil(D·tan17′/5)·5 独立复算一致，英文 = 0.6h（异常 %s）" % (bad or "无"))
    hs = [int(r["最小中文字高 mm"]) for r in rows]
    ds = [float(r["观看距离 mm"]) for r in rows]
    ok(all(b > a for a, b in zip(hs, hs[1:])) and all(b > a for a, b in zip(ds, ds[1:])),
       "AC3.3", "视距与字高严格递增：%s → %s mm" % (int(ds[0]), int(hs[0])))
    # 每个牌面的字高都 ≥ 该视距的最小值
    small = []
    for i in insts:
        need = math.ceil((i["distance_mm"] * math.tan(math.radians(17.0 / 60.0))) / 5.0) * 5
        if i["h_char"] < need:
            small.append("%s:%s<%d" % (i["id"], i["h_char"], need))
    ok(not small, "AC3.4", "22 个牌面字高均 ≥ 其设计视距的最小字高（不足 %d）" % len(small))

    # ---------------------------------------------------------------- E 虚构名称
    name_rows = [i for i in insts if i.get("code") or i["type"] in ("function", "meeting")]
    codes = [i["code"] for i in name_rows]
    pat = re.compile(r"^F\d-[A-Z]-\d{2}$")
    ok(all(pat.match(c) for c in codes) and len(set(codes)) == len(codes), "AC4.1",
       "区域/房间编号 %d 个均为 F<层>-<分区>-<序号> 且唯一：%s" % (len(codes), sorted(codes)))
    forbidden = ["有限公司", "股份", "集团", "科技", "银行", "医院", "大学", "酒店", "大厦", "广场",
                 "中心", "邮箱", "@", "http", "www", "品牌", "服饰", "地产", "控股"]
    pat_phone = re.compile(r"1[3-9]\d{9}|\d{3,4}-\d{7,8}")
    hits = []
    for i in insts:
        blob = json.dumps(i, ensure_ascii=False)
        for f in forbidden:
            if f in blob:
                hits.append("%s:%s" % (i["id"], f))
        if pat_phone.search(blob):
            hits.append("%s:phone-like" % i["id"])
    ok(not hits, "AC4.2", "牌面文案无客户/品牌/联系方式（命中 %s）" % (hits or "无"))
    charset_bad = []
    for i in insts:
        for s in [i.get("zh", "")] + [l["zh"] for l in i.get("lines", []) or []]:
            for ch in s:
                if not (unicodedata.category(ch).startswith(("Lo", "Lu", "Ll", "Nd", "Zs")) or ch in " -"):
                    charset_bad.append("%s:%r" % (i["id"], ch))
    ok(not charset_bad, "AC4.3", "中文文案字符集仅汉字/数字/空格/连字符（异常 %s）" % (charset_bad[:3] or "无"))

    # ---------------------------------------------------------------- F 标注图 / 材质
    ann = sorted((ROOT / "signs" / "annotated").glob("*.svg"))
    ok(len(ann) == 4, "AC5.1", "尺寸标注图 %d 张（4 类各 1 张）" % len(ann))
    dim_bad, scales = [], []
    for p in ann:
        r = svg(p)
        scales.append(r.get("data-scale"))
        W = float(re.search(r'data-char-h-mm="([\d.]+)"', load(p)).group(1))  # 占位，后面用文本校验
        txt = load(p)
        labels = [t.strip() for t in re.findall(r">([0-9]{2,4})</text>", txt)]
        horiz = re.findall(r'd="M([\d.]+) [\d.]+ H([\d.]+)"', txt)
        vert = re.findall(r'd="M([\d.]+) ([\d.]+) V([\d.]+)"', txt)
        lens = [abs(float(a) - float(b)) for a, b in horiz]
        vlens = [abs(float(y2) - float(y1)) for _, y1, y2 in vert]
        if not labels or not horiz or not vert:
            dim_bad.append("%s:缺标注线" % p.stem)
            continue
        for lab in labels:
            v = float(lab)
            if not any(abs(v - L) < 0.6 for L in lens + vlens):
                dim_bad.append("%s:%s≠几何" % (p.stem, lab))
    ok(set(scales) == {"1:10"} and not dim_bad, "AC5.2",
       "标注值 = 对应标注线长度（±0.6 mm），比例 %s，异常 %s" % (sorted(set(scales)), dim_bad[:3] or "无"))

    mat = list(csv.DictReader(open(ROOT / "specs" / "materials.csv", encoding="utf-8")))
    ok(len(mat) >= 8, "AC5.3", "材质与安装建议 %d 行（≥ 8）" % len(mat))
    mounts = {m["mount"] for m in mat}
    ok(mounts >= {"wall", "hanging", "floor", "decal"}, "AC5.4",
       "材质表覆盖四种安装基准：%s" % sorted(mounts))
    thick_ok = all(float(m["厚度 mm"]) > 0 for m in mat)
    wall_sp = [float(m["固定点间距 mm"]) for m in mat if m["mount"] in ("wall", "hanging")]
    ok(thick_ok and all(s > 0 for s in wall_sp) and "无" in "".join(m["固定件"] for m in mat), "AC5.5",
       "厚度均 > 0；挂墙/吊挂固定点间距 %s mm" % sorted({int(s) for s in wall_sp}))
    sz = list(csv.DictReader(open(ROOT / "specs" / "size-system.csv", encoding="utf-8")))
    ok(len(sz) == 16, "AC5.6", "尺寸体系 %d 行 = 4 类 × 4 安装" % len(sz))
    ok(all(i["type"] in {r["type"] for r in sz} for i in insts), "AC5.7",
       "全部实例类型均出现在尺寸体系表中")

    # ---------------------------------------------------------------- G 印刷件
    plates = sorted((ROOT / "print" / "plates").glob("*.pdf"))
    ok(len(plates) == len(insts), "AC6.1", "1:1 印刷 PDF %d 个（= 实例数 %d）" % (len(plates), len(insts)))
    box_bad, png_bad, font_bad, text_bad = [], [], [], []
    for i in insts:
        p = ROOT / "print" / "plates" / ("%s.pdf" % i["id"])
        r = pypdf.PdfReader(str(p))
        page = r.pages[0]
        mb = page.mediabox
        w_mm, h_mm = float(mb.width) / PT_MM, float(mb.height) / PT_MM
        if abs(w_mm - (i["w_mm"] + 2 * BLEED)) > 0.2 or abs(h_mm - (i["h_mm"] + 2 * BLEED)) > 0.2:
            box_bad.append("%s:%.1f×%.1f" % (i["id"], w_mm, h_mm))
        tb, bb = page.trimbox, page.bleedbox
        if (abs(float(tb.left) / PT_MM - BLEED) > 0.05 or abs(float(tb.bottom) / PT_MM - BLEED) > 0.05
                or abs(float(bb.width) - float(mb.width)) > 0.02):
            box_bad.append("%s:trim" % i["id"])
        if abs(float(tb.width) / PT_MM - i["w_mm"]) > 0.2:
            box_bad.append("%s:trim-w" % i["id"])
        png = ROOT / "print" / "proofs" / ("%s_300dpi.png" % i["id"])
        im = Image.open(png)
        exp_w = round((i["w_mm"] + 2 * BLEED) / 25.4 * 300)
        exp_h = round((i["h_mm"] + 2 * BLEED) / 25.4 * 300)
        if abs(im.width - exp_w) > 2 or abs(im.height - exp_h) > 2:
            png_bad.append("%s:%d×%d≠%d×%d" % (i["id"], im.width, im.height, exp_w, exp_h))
        res_w = im.width / ((i["w_mm"] + 2 * BLEED) / 25.4)
        if res_w < 298:
            png_bad.append("%s:%.0fdpi" % (i["id"], res_w))
        fonts = []
        for k, v in (page.get("/Resources", {}).get("/Font", {}) or {}).items():
            fonts.append(str(v.get_object().get("/BaseFont")))
        if not fonts:
            font_bad.append(i["id"])
        txt = page.extract_text() or ""
        if len(txt.strip()) < 2:
            text_bad.append(i["id"])
    ok(not box_bad, "AC6.2", "页面 = 版面 + 2×3 mm 出血，TrimBox 内缩 3 mm，BleedBox = MediaBox（异常 %s）"
       % (box_bad[:3] or "无"))
    ok(not png_bad, "AC6.3", "300 dpi 取证图象素与出血尺寸吻合（±2 px），实测 ≥ 298 dpi（异常 %s）"
       % (png_bad[:3] or "无"))
    ok(not font_bad and not text_bad, "AC6.4",
       "印刷 PDF 内嵌字体且文字可提取（缺字体 %d / 无文字 %d）" % (len(font_bad), len(text_bad)))
    merged = pypdf.PdfReader(str(ROOT / "print" / "plates-1to1.pdf"))
    ok(len(merged.pages) == len(insts), "AC6.5", "合订印刷本 %d 页" % len(merged.pages))

    # ---------------------------------------------------------------- H 文档
    docx = ROOT / "docs" / "delivery-notes.docx"
    from docx import Document
    dd = Document(str(docx))
    ok(len(dd.paragraphs) >= 20 and len(dd.tables) >= 4 and len(dd.inline_shapes) >= 3, "AC7.1",
       "DOCX：段落 %d / 表格 %d / 图片 %d" % (len(dd.paragraphs), len(dd.tables), len(dd.inline_shapes)))
    manual = pypdf.PdfReader(str(ROOT / "docs" / "manual-A4.pdf"))
    ok(manual.pages[0].mediabox.width > 500 and len(manual.pages) >= 5, "AC7.2",
       "A4 设计手册 %d 页，首页宽 %.1f pt" % (len(manual.pages), float(manual.pages[0].mediabox.width)))

    fails = [r for r in RESULTS if not r[0]]
    print("")
    print("---- %d 条断言：%d PASS / %d FAIL ----" % (len(RESULTS), len(RESULTS) - len(fails), len(fails)))
    rep = ROOT / "docs" / "checks" / "report.txt"
    rep.parent.mkdir(parents=True, exist_ok=True)
    with open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write("会员空间导视系统 · 校验报告\n")
        f.write("python %s\n\n" % sys.version.split()[0])
        for r, aid, msg in RESULTS:
            f.write("%s  %-8s %s\n" % ("PASS" if r else "FAIL", aid, msg))
        f.write("\n%d PASS / %d FAIL\n" % (len(RESULTS) - len(fails), len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
