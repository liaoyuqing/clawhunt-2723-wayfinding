# -*- coding: utf-8 -*-
"""生成目视取证图（不是断言依据，只用于人工复核渲染效果）。输出到 docs/checks/。"""
import io
import sys
from pathlib import Path

import fitz
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "checks"


def rast(rel, width):
    doc = fitz.open(str(ROOT / rel))
    page = doc[0]
    z = width / page.rect.width
    pix = page.get_pixmap(matrix=fitz.Matrix(z, z))
    im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    doc.close()
    return im


def stack(tiles, path, width=None):
    w = width or max(t.width for t in tiles)
    canvas = Image.new("RGB", (w + 20, sum(t.height for t in tiles) + 10 * (len(tiles) + 1)), (255, 255, 255))
    y = 10
    for t in tiles:
        if t.width > w:
            t = t.resize((w, int(t.height * w / t.width)))
        canvas.paste(t, (10, y))
        y += t.height + 10
    canvas.save(path)
    return canvas.size


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rast("icons/icon-grid.svg", 2400).save(OUT / "icons-proof.png")
    rast("icons/icon-grid.svg", 2160).save(OUT / "icon-grid-proof.png")
    rast("icons/icon-sheet.svg", 2200).save(OUT / "icon-sheet-proof.png")
    signs = ["dir-hanging-3line", "dir-floor-3line", "function-wall-pantry",
             "meeting-wall-a02", "notice-wall-noseat", "notice-floor-quiet"]
    stack([rast("print/proofs/%s_300dpi.png" % s, 1100) for s in signs], OUT / "signs-proof.png")
    ann = ["function-wall-pantry", "dir-hanging-3line", "meeting-wall-a02", "notice-wall-noseat"]
    stack([rast("signs/annotated/%s.svg" % a, 1400) for a in ann], OUT / "annotated-proof.png")
    doc = fitz.open(str(ROOT / "docs" / "manual-A4.pdf"))
    pages = []
    for i in range(min(4, doc.page_count)):
        pix = doc[i].get_pixmap(matrix=fitz.Matrix(1.1, 1.1))
        pages.append(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))
    w = sum(p.width for p in pages) + 10 * (len(pages) + 1)
    h = max(p.height for p in pages) + 20
    canvas = Image.new("RGB", (w, h), (255, 255, 255))
    x = 10
    for p in pages:
        canvas.paste(p, (x, 10))
        x += p.width + 10
    canvas.save(OUT / "manual-proof.png")
    print("ok")


if __name__ == "__main__":
    main()
