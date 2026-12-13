# -*- coding: utf-8 -*-
"""用仓库自带 Noto Sans SC 实测字宽（mm）。不依赖网络与系统字体。"""
from pathlib import Path
from PIL import ImageFont

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_FILES = {False: FONT_DIR / "NotoSansSC-Regular.ttf", True: FONT_DIR / "NotoSansSC-Bold.ttf"}
PX_PER_MM = 8
_cache = {}


def font_file(bold=False):
    return FONT_FILES[bool(bold)]


def _font(size_px, bold=False):
    key = (size_px, bool(bold))
    if key not in _cache:
        _cache[key] = ImageFont.truetype(str(font_file(bold)), size_px)
    return _cache[key]


def text_width_mm(s, h_mm, bold=False):
    """字符串在给定中文整字高 h_mm 下的实际排版宽度（mm）。"""
    size = max(8, int(round(h_mm * PX_PER_MM)))
    f = _font(size, bold)
    return f.getlength(s) / float(size) * h_mm


def covered(s):
    """返回字符串中不被自带字体覆盖的字符。"""
    f = _font(64, False)
    missing = []
    for ch in set(s):
        if ch.strip() == "":
            continue
        try:
            if f.getmask(ch).getbbox() is None and ch.isprintable():
                # 空白字形无 bbox，用 getlength 判断
                if f.getlength(ch) == 0:
                    missing.append(ch)
        except Exception:
            missing.append(ch)
    return "".join(sorted(missing))
