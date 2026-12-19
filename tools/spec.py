# -*- coding: utf-8 -*-
"""会员空间导视系统 · 单一事实源。

本模块只放"设计常量"：色板、图标几何、尺寸体系、字高公式、材质建议。
所有交付产物（SVG / PDF / DOCX / CSV / Markdown 表格）都由 tools/build.py 从这里生成，
tools/check.py 再用独立代码复核产物，避免"看起来对"。
"""
from math import ceil, radians

PALETTE = {
    "primary": "#1F2A44",    # 主色 深海军蓝
    "secondary": "#E8DCC8",  # 辅色 砂米
    "accent": "#E4572E",     # 强调色 陶橙
    "white": "#FFFFFF",
    "muted": "#7A8296",    # 标注灰，仅用于图纸标注与说明文字，不用于牌面
}

# ---------------------------------------------------------------- 字高
# 视角基准：中文字符全高在视距上张角 17′（1′ = 1/60°）。
# 17′ 下笔画（约 1/5 字高）占 3.4′，满足 20/40 视力下 5′ 笔画的最小可辨要求。
# 由此 h = D * tan(17′)，小角近似 h ≈ D * 17′/60 * π/180，即 D ≈ 202.2 h。
ARC_MIN_CJK = 17.0


def visual_factor():
    """每 1 mm 字高可支撑的观看距离（mm）。"""
    return 1.0 / radians(ARC_MIN_CJK / 60.0)


def h_min_mm(distance_mm):
    """最小中文字高，按 5 mm 向上取整（工程取整）。"""
    return int(ceil((distance_mm / visual_factor()) / 5.0) * 5)


def en_size_mm(h_mm):
    """英文/数字字号 = 0.6 × 中文字高（双语字号比 1 : 0.6）。"""
    return round(h_mm * 0.6, 2)


DISTANCES_MM = [1500, 2500, 4000, 6000, 8000, 15000, 30000]
CHAR_TABLE = [
    {
        "distance_mm": d,
        "distance_m": round(d / 1000.0, 1),
        "h_cjk": h_min_mm(d),
        "h_en": en_size_mm(h_min_mm(d)),
    }
    for d in DISTANCES_MM
]

LINE_PITCH_RATIO = 1.75   # 行距 = 1.75 × 中文字高
EN_RATIO = 0.6            # 英文 = 0.6 × 中文
TEXT_GAP_RATIO = 0.16     # 中英基线间距 = 0.16 × 中文字高（含中文字面下伸 0.12h）

# ---------------------------------------------------------------- 图标
# 统一 24 × 24 栅格、线宽 2（= 1/12 em）、圆头圆角。
ICON_GRID = 24
ICON_STROKE = 2


def R(x, y, w, h, rx=0):
    return {"t": "rect", "x": x, "y": y, "w": w, "h": h, "rx": rx}


def C(cx, cy, r):
    return {"t": "circle", "cx": cx, "cy": cy, "r": r}


def P(d):
    return {"t": "path", "d": d}


# (id, 中文名, 英文名, 图元)
ICONS = [
    ("entrance", "入口", "ENTRANCE",
     [R(3.5, 2.5, 4, 19, 1), P("M7.5 12 H20.5"), P("M17.5 9 L20.5 12 L17.5 15")]),
    ("reception", "前台", "RECEPTION",
     [R(2.5, 12.5, 19, 3.5, 1), C(12, 6, 2.4), P("M7 12.5 V11.4 A5 5 0 0 1 17 11.4 V12.5")]),
    ("meeting-room", "会议室", "MEETING ROOM",
     [R(3, 9, 18, 6, 1.5), C(7, 5.5, 1.5), C(12, 5.5, 1.5), C(17, 5.5, 1.5),
      C(7, 18.5, 1.5), C(12, 18.5, 1.5), C(17, 18.5, 1.5)]),
    ("auditorium", "路演厅", "AUDITORIUM",
     [R(3, 4, 18, 10, 1), P("M10.5 7 L15 9.5 L10.5 12 Z"),
      R(4.5, 16.5, 4, 3.5, 1), R(10, 16.5, 4, 3.5, 1), R(15.5, 16.5, 4, 3.5, 1)]),
    ("phone-room", "电话间", "PHONE ROOM",
     [R(5, 2.5, 14, 19, 2), C(12, 9, 2.2), P("M8.5 16.5 V15.6 A3.5 3.5 0 0 1 15.5 15.6 V16.5")]),
    ("pantry", "茶水间", "PANTRY",
     [P("M5 9 H15 V14 A5 5 0 0 1 5 14 Z"),
      P("M15 10.5 H16.6 A2.7 2.7 0 0 1 16.6 15.9 H15"),
      P("M8 6.5 V4"), P("M12 6.5 V3.5")]),
    ("restroom-m", "洗手间（男）", "RESTROOM (MEN)",
     [C(12, 4.5, 2), P("M12 6.5 V13"), P("M8 9.5 H16"),
      P("M12 13 L8.5 20"), P("M12 13 L15.5 20")]),
    ("restroom-f", "洗手间（女）", "RESTROOM (WOMEN)",
     [C(12, 4.5, 2), P("M12 6.5 V9.5"), P("M8 9.5 H16 L18 17 H6 Z"),
      P("M10 17 V20"), P("M14 17 V20")]),
    ("restroom-accessible", "无障碍洗手间", "ACCESSIBLE RESTROOM",
     # 返修 1：按通用无障碍设施符号（ISO 7001 / GB/T 10001.9）的惯例，改为面朝右的侧视轮椅使用者。
     # 头部圆 → 自髋部前倾向上的躯干；轮椅大轮顶点托住髋部，大腿水平至膝、小腿竖直向下、
     # 脚踏水平前伸；大轮带轮毂，右下为前小轮。全部仍是 24 栅格、线宽 2 的描边图元。
     [C(9.6, 16.1, 4.8), C(9.6, 16.1, 0.9), C(19.2, 19.6, 1.6), C(12.9, 3.95, 1.85),
      P("M9.6 11.3 L11.8 6.1"), P("M9.6 11.3 H16.8 V15.5 M15.8 15.5 H20")]),
    ("nursery", "母婴室", "NURSERY",
     [P("M11 2.5 H13 V4.5 H11 Z"), R(9.5, 4.5, 5, 14.5, 1.5),
      P("M10.5 9 H13.5"), P("M10.5 11.5 H13.5"), P("M10.5 14 H13.5")]),
    ("elevator", "电梯", "LIFT",
     [R(4, 3, 16, 18, 1.5), P("M12 11 V6"), P("M9.5 8.5 L12 6 L14.5 8.5"),
      P("M12 13 V18"), P("M9.5 15.5 L12 18 L14.5 15.5")]),
    ("stairs", "楼梯", "STAIRS",
     [P("M3 20 H7 V16 H11 V12 H15 V8 H21")]),
    ("emergency-exit", "安全出口", "EMERGENCY EXIT",
     [R(16.5, 2.5, 5, 19, 0.5), C(7, 4.6, 1.8), P("M7.6 6.4 L8.8 11.4"),
      P("M7.8 7.8 L11.6 7"), P("M7.8 8.2 L4.8 10.2"),
      P("M8.8 11.4 L11.6 14.6 L12.6 18.6"), P("M8.8 11.4 L6 14.8 L4.6 18.6")]),
    ("print-area", "打印区", "PRINT AREA",
     [R(3.5, 9, 17, 8, 1.5), R(7, 4.5, 10, 4.5, 0.5), P("M7.5 14 H16.5"), C(17.5, 11.5, 0.8)]),
    ("lockers", "储物柜", "LOCKERS",
     [R(4, 3, 16, 18, 1.5), P("M12 3 V21"), P("M8.6 12 H10"), P("M14 12 H15.4"),
      P("M6.5 6.5 H9.5"), P("M14.5 6.5 H17.5")]),
    ("lounge", "休息区", "LOUNGE",
     [P("M6.5 10 V7.5 A2.5 2.5 0 0 1 9 5 H15 A2.5 2.5 0 0 1 17.5 7.5 V10"),
      R(4, 10, 16, 5.5, 1.5), P("M7 15.5 V19"), P("M17 15.5 V19")]),
    ("member-activity", "会员活动区", "MEMBER ACTIVITY",
     [C(7.5, 8, 2), P("M4 18 V16.5 A3.5 3.5 0 0 1 11 16.5 V18"),
      C(16.5, 8, 2), P("M13 18 V16.5 A3.5 3.5 0 0 1 20 16.5 V18"),
      P("M12 3.2 L13.6 5.6 L12 8 L10.4 5.6 Z")]),
    ("visitor-waiting", "访客等候区", "VISITOR WAITING",
     [R(4, 13, 11, 3, 1), P("M4 16 V8.5"), P("M5.5 16 V19.5"), P("M13.5 16 V19.5"),
      C(18.6, 7, 2.6), P("M18.6 5.9 V7"), P("M18.6 7 H19.6")]),
    ("parcel", "快递收发", "PARCEL",
     [R(4, 8, 16, 12, 1), P("M4 8 L7.5 4.5 H16.5 L20 8"), P("M12 8 V20")]),
    ("no-smoking", "禁烟", "NO SMOKING",
     [C(12, 12, 9), P("M6.8 12 H15.2"), P("M15.2 12 H15.2"),
      P("M16.6 10.4 A1.7 1.7 0 0 1 16.6 13.6"), P("M5.6 5.6 L18.4 18.4")]),
    ("wifi", "无线网络", "WI-FI",
     [P("M4.5 10 A10.6 10.6 0 0 1 19.5 10"), P("M7.8 13.4 A6.2 6.2 0 0 1 16.2 13.4"),
      P("M10.3 16.2 A2.8 2.8 0 0 1 13.7 16.2"), C(12, 19, 1.3)]),
    ("charging", "充电", "CHARGING",
     [R(5, 7, 11, 10, 2), P("M16 10.5 H18 V13.5 H16"),
      P("M12.3 8.8 L9.5 12.3 H12.6 L10.4 15.4")]),
    ("waste-sorting", "垃圾分类", "WASTE SORTING",
     [R(3.5, 5.5, 17, 2.5, 1), P("M9.5 5.5 V4 H14.5 V5.5"),
      P("M6 8 V17.5 A2.5 2.5 0 0 0 8.5 20 H15.5 A2.5 2.5 0 0 0 18 17.5 V8"),
      P("M10 11 V16"), P("M14 11 V16")]),
    ("quiet-zone", "安静区", "QUIET ZONE",
     [P("M4 10 H7 L12 6 V18 L7 14 H4 Z"), P("M15 9 A4.2 4.2 0 0 1 15 15"),
      P("M17.5 6.5 A7.7 7.7 0 0 1 17.5 17.5"), P("M3.5 3.5 L20.5 20.5")]),
    ("no-seat-holding", "请勿占座", "NO SEAT HOLDING",
     [C(12, 12, 9), P("M9 6.5 V13.5"), P("M9 9.5 H14 A1.5 1.5 0 0 1 15.5 11 V13.5"),
      P("M11 13.5 V17"), P("M5.6 5.6 L18.4 18.4")]),
    ("information", "问询", "INFORMATION",
     [C(12, 12, 9), C(12, 8, 1.1), P("M12 11 V16.5")]),
    ("first-aid", "急救", "FIRST AID",
     [R(3, 6, 18, 14, 2), P("M12 9.5 V16.5"), P("M8.5 13 H15.5"), P("M9 6 V4 H15 V6")]),
]

ICON_BY_ID = {i[0]: {"id": i[0], "zh": i[1], "en": i[2], "prims": i[3]} for i in ICONS}

# ---------------------------------------------------------------- 安装方式 / 尺寸体系
MOUNTS = {
    "hanging": "吊挂",
    "wall": "挂墙",
    "floor": "立地",
    "decal": "贴门",
}

# 方向指引：行数 n 决定高度 H = 2*pad + n*pitch；pitch = 1.75 × 中文字高
DIRECTIONAL_GEOM = {
    "hanging": {"w": 900, "h_char": 40, "pitch": 70, "pad": 25, "distance_mm": 8000},
    "wall": {"w": 600, "h_char": 20, "pitch": 36, "pad": 25, "distance_mm": 4000},
    "floor": {"w": 1200, "h_char": 75, "pitch": 132, "pad": 40, "distance_mm": 15000},
}

# 其余三类：固定幅面
SIGN_SIZES = {
    ("function", "wall"): {"w": 600, "h": 200, "h_char": 20, "distance_mm": 2000},
    ("function", "decal"): {"w": 300, "h": 120, "h_char": 10, "distance_mm": 1500},
    ("meeting", "wall"): {"w": 500, "h": 180, "h_char": 15, "distance_mm": 2500},
    ("meeting", "decal"): {"w": 420, "h": 150, "h_char": 10, "distance_mm": 1500},
    ("notice", "decal"): {"w": 300, "h": 100, "h_char": 10, "distance_mm": 1500},
    ("notice", "wall"): {"w": 400, "h": 150, "h_char": 20, "distance_mm": 2000},
    ("notice", "floor"): {"w": 300, "h": 600, "h_char": 30, "distance_mm": 6000},
}

TYPE_NAMES = {
    "directional": "方向指引牌",
    "function": "功能区门牌",
    "meeting": "会议室门牌",
    "notice": "提示牌",
}

STATUS_SLOT_MM = {"w": 90, "h": 50}
CAP_ZONE_MM = 130.0

# 尺寸体系表（4 种安装方式 × 4 类指示牌，含不适用的组合）
def size_rows():
    rows = []
    for t, tname in TYPE_NAMES.items():
        for m, mname in MOUNTS.items():
            if t == "directional" and m in DIRECTIONAL_GEOM:
                g = DIRECTIONAL_GEOM[m]
                hs = [g["pad"] * 2 + g["pitch"] * n for n in (1, 2, 3, 4, 5)]
                rows.append({
                    "type": t, "type_name": tname, "mount": m, "mount_name": mname,
                    "w_mm": g["w"],
                    "h_mm": "%d–%d" % (hs[0], hs[-1]),
                    "h_rule": "H = %d + %d × 行数" % (g["pad"] * 2, g["pitch"]),
                    "h_char_mm": g["h_char"],
                    "distance_mm": g["distance_mm"],
                    "lines": "1–5",
                })
            elif (t, m) in SIGN_SIZES:
                s = SIGN_SIZES[(t, m)]
                rows.append({
                    "type": t, "type_name": tname, "mount": m, "mount_name": mname,
                    "w_mm": s["w"], "h_mm": str(s["h"]), "h_rule": "固定幅面",
                    "h_char_mm": s["h_char"], "distance_mm": s["distance_mm"],
                    "lines": "1",
                })
            else:
                rows.append({
                    "type": t, "type_name": tname, "mount": m, "mount_name": mname,
                    "w_mm": "", "h_mm": "", "h_rule": "不适用", "h_char_mm": "",
                    "distance_mm": "", "lines": "",
                })
    return rows


# ---------------------------------------------------------------- 材质与安装
MATERIALS = [
    {"type": "directional", "mount": "hanging", "panel": "铝板 3003-H24", "thickness_mm": 2.0,
     "finish": "阳极氧化（砂面）+ 背面同色喷涂", "fixing": "顶装吊挂件 + 双面吊索",
     "fastener": "M8 内膨胀螺栓 + φ4 钢丝吊索", "spacing_mm": 600,
     "note": "吊杆净长 ≥ 300 mm；顶面结构需预埋，吊点间距 ≤ 600 mm"},
    {"type": "directional", "mount": "wall", "panel": "亚克力 PMMA", "thickness_mm": 5.0,
     "finish": "背喷 + UV 打印", "fixing": "隐形铝合金挂件（离墙 15 mm）",
     "fastener": "M6 尼龙膨胀管", "spacing_mm": 400,
     "note": "离墙留 15 mm 阴影缝；基层为轻钢龙骨时加装 18 mm 阻燃板衬板"},
    {"type": "directional", "mount": "floor", "panel": "铝板 3003-H24", "thickness_mm": 2.5,
     "finish": "氟碳喷涂（三涂）", "fixing": "钢制底座 + 可调脚",
     "fastener": "M10 化学锚栓", "spacing_mm": 500,
     "note": "底座埋入地面饰面层，完成面与地面齐平；底座腔体留排水孔"},
    {"type": "function", "mount": "wall", "panel": "亚克力 PMMA", "thickness_mm": 5.0,
     "finish": "UV 打印（白墨打底）", "fixing": "背胶 + 不锈钢挂件",
     "fastener": "M4 自攻螺钉 + 3M VHB 胶带", "spacing_mm": 300,
     "note": "门侧墙面安装，牌面中心距地 1500 mm"},
    {"type": "function", "mount": "decal", "panel": "亚克力 PMMA", "thickness_mm": 3.0,
     "finish": "UV 打印 + 哑光覆膜", "fixing": "3M 467MP 背胶满贴",
     "fastener": "无（背胶）", "spacing_mm": 0,
     "note": "门板清洁、除油、干燥后贴附；环境温度 ≥ 10 ℃"},
    {"type": "meeting", "mount": "wall", "panel": "铝板 3003-H24", "thickness_mm": 2.0,
     "finish": "阳极氧化 + 丝网印刷", "fixing": "背胶 + 挂件，右侧预留状态卡位",
     "fastener": "M4 自攻螺钉 + 双面胶", "spacing_mm": 300,
     "note": "状态卡位 90 × 50 mm，深度 3 mm，插卡口朝下防尘"},
    {"type": "meeting", "mount": "decal", "panel": "亚克力 PMMA", "thickness_mm": 3.0,
     "finish": "UV 打印 + 哑光覆膜", "fixing": "背胶 + 亚克力插槽",
     "fastener": "无（背胶）", "spacing_mm": 0,
     "note": "贴门版状态卡位改为外贴亚克力插槽，槽口倒角 1 mm"},
    {"type": "notice", "mount": "decal", "panel": "亚克力 PMMA", "thickness_mm": 3.0,
     "finish": "UV 打印 + 哑光防眩膜", "fixing": "3M 467MP 背胶满贴",
     "fastener": "无（背胶）", "spacing_mm": 0,
     "note": "视线高度 1200–1600 mm；避免正对强光源产生眩光"},
    {"type": "notice", "mount": "wall", "panel": "铝板 3003-H24", "thickness_mm": 2.0,
     "finish": "丝网印刷 + 哑光清漆", "fixing": "挂件 + 背胶",
     "fastener": "M4 自攻螺钉", "spacing_mm": 400,
     "note": "与门牌同一水平线安装，误差 ≤ 3 mm"},
    {"type": "notice", "mount": "floor", "panel": "铝板 3003-H24", "thickness_mm": 2.5,
     "finish": "氟碳喷涂（三涂）", "fixing": "配重底座（≥ 25 kg）",
     "fastener": "M10 化学锚栓（可选）", "spacing_mm": 500,
     "note": "人流动线外侧 300 mm；底座加防倾覆斜撑"},
]
