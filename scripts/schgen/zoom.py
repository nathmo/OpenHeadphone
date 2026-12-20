#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""zoom.py page.pdf pagenum x1 y1 x2 y2 out.png [--px 1800]

Crop a region of a schematic PDF page (sheet coordinates in mm, origin top-left,
same numbers as used in the generator script) to a PNG for close inspection.
pagenum is 1-based.
"""
import sys


def zoom(pdf, pagenum, x1, y1, x2, y2, out, px=1800):
    import pymupdf
    k = 72 / 25.4
    doc = pymupdf.open(pdf)
    page = doc[int(pagenum) - 1]
    clip = pymupdf.Rect(min(x1, x2) * k, min(y1, y2) * k, max(x1, x2) * k, max(y1, y2) * k) & page.rect
    scale = px / max(clip.width, clip.height)
    scale = min(scale, 40)
    page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=False).save(out)
    return out


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    px = 1800
    if "--px" in sys.argv:
        px = int(sys.argv[sys.argv.index("--px") + 1])
        a.remove(str(px))
    if len(a) != 7:
        sys.exit(__doc__)
    print(zoom(a[0], int(a[1]), *map(float, a[2:6]), a[6], px=px))
