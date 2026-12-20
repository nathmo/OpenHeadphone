#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Estimate the stock Sony SUB R (right cup) board outline from one photo.

The input is a spare-part listing photo captioned "For Sony WH1000XM3 Right Ear
PCB" (960 x 960 px, board seen from its component side, close to square-on).
NOTE THE MODEL: it is an XM3 board, the donor is an XM4. The two are believed to
be close, nothing more. The pixel coordinates below were read from that photo by
segmenting the blue solder mask and simplifying the contour; the two long curved
edges are circle fits (largest deviation 1.6 px). This script only turns them
into millimetres and writes docs/layout/sub-r-outline.json.

    python scripts/layout/sub_r_outline_from_photo.py [photo.png overlay.jpg]

THIS IS A PHOTO ESTIMATE WITH A WEAK SCALE. Do not order boards from it: measure
a real XM4 right-cup board with calipers and correct S, VERTS and HOLES_PX.
"""
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_JSON = os.path.join(ROOT, "docs", "layout", "sub-r-outline.json")

# ---- scale -----------------------------------------------------------------
# No connector pitch is readable in this photo (it is small and heavily smoothed),
# so the scale rests on guesses about what the parts are.
SCALE_REFS = [
    # what, pixels, millimetres assumed
    ("round QC sticker, assumed 8 mm", 74.9, 8.0),
    ("two capacitors next to the QFN, assumed 0805 (2.0 mm long)", 21.0, 2.0),
    ("grey inductor, assumed 2520 (2.5 mm long)", 25.0, 2.5),
    ("small hole, assumed a 2.2 mm screw hole like MAIN L's", 21.3, 2.2),
]
S = 9.5            # px/mm adopted
SCALE_TOL = 0.10   # +-10 %: spread of the guesses above

X0, Y0 = 194.0, 302.0   # px of the top-left corner of the outline bounding box


def to_mm(x, y):
    return ((x - X0) / S, (y - Y0) / S)


def r05(v):
    return round(v * 20) / 20.0


# ---- outline, photo px, in drawing order -------------------------------------
# (x, y) or (x, y, (cx, cy)): the edge from this vertex to the next one is an arc
# around that fitted circle centre.
OUTER_L = (459.3, 393.9)    # outer edge, left part: r = 260 px
OUTER_R = (410.7, 232.4)    # outer edge, right part: r = 429 px
INNER = (543.4, 284.3)      # inner edge: r = 282 px
VERTS = [
    (211, 302), (198, 316), (195, 355), (194, 385),     # left end ("head" with the large hole)
    (196, 395), (208, 402),                             # step in
    (224, 479), (218, 491, OUTER_L),                    # small step out, then the outer curve
    (414, 649),                                         # straight across the tab notch (not reproduced)
    (504, 651, OUTER_R),
    (735, 515), (737, 505), (755, 485), (766, 479),     # step out to the wider right end
    (793, 437), (791, 432), (767, 408), (756, 408),     # right end
    (675, 496), (646, 520), (604, 562), (576, 590),     # inner edge of the right arm
    (565, 592), (555, 588),                             # bottom of the V notch
    (539, 572), (527, 564), (487, 564), (439, 558),     # straight part (wires lie across it in the photo)
    (421, 546), (389, 520, INNER),                      # inner curve
    (265, 336), (243, 318), (236, 318), (219, 304),
]

# ---- holes: centre px, diameter px -------------------------------------------
HOLES_PX = {
    "H1": (232.6, 349.2, 42.0, "large round hole in the left end: locating boss"),
    "H2": (255.0, 508.5, 21.3, "small, looks silver in the photo: screw hole, or a metal pin sitting in it"),
    "H3": (508.0, 608.0, 33.0, "round with a plated ring (ring outer diameter about 3.9 mm): grounding screw"),
}
NOT_REPRODUCED = [
    "Notch with a gold tab on the outer edge, x = 23.4 to 29.4 mm",
    "Gold part in the step where the right arm widens, about (57.5, 20.5)",
    "Small relief steps under 0.5 mm along the left edge",
]


def outline():
    out = []
    n = len(VERTS)
    for i, v in enumerate(VERTS):
        x, y = to_mm(v[0], v[1])
        p = dict(x=r05(x), y=r05(y))
        if len(v) == 3:
            cx, cy = v[2]
            w = VERTS[(i + 1) % n]
            a = (v[0] - cx, v[1] - cy)
            b = (w[0] - cx, w[1] - cy)
            ra, rb = math.hypot(*a), math.hypot(*b)
            bis = (a[0] / ra + b[0] / rb, a[1] / ra + b[1] / rb)
            L = math.hypot(*bis)
            r = (ra + rb) / 2
            mx, my = to_mm(cx + bis[0] / L * r, cy + bis[1] / L * r)
            p["arc_mid"] = dict(x=round(mx, 3), y=round(my, 3))
            p["arc_radius"] = round(r / S, 1)
        out.append(p)
    return out


def path(vertices):
    """[(kind, ...)] with kind 'line' (x0,y0,x1,y1) or 'arc' (x0,y0,xm,ym,x1,y1):
    same form as outline_from_photo.rounded_path."""
    segs, n = [], len(vertices)
    for i, v in enumerate(vertices):
        w = vertices[(i + 1) % n]
        if "arc_mid" in v:
            segs.append(("arc", v["x"], v["y"], v["arc_mid"]["x"], v["arc_mid"]["y"], w["x"], w["y"]))
        else:
            segs.append(("line", v["x"], v["y"], w["x"], w["y"]))
    return segs


def polygon(vertices, step_deg=5):
    """Outline as a point list (arcs sampled), for area and inside tests."""
    out = []
    for s in path(vertices):
        if s[0] == "line":
            out.append((s[1], s[2]))
            continue
        x0, y0, xm, ym, x1, y1 = s[1:]
        d = 2 * (x0 * (ym - y1) + xm * (y1 - y0) + x1 * (y0 - ym))
        ux = ((x0**2 + y0**2) * (ym - y1) + (xm**2 + ym**2) * (y1 - y0) + (x1**2 + y1**2) * (y0 - ym)) / d
        uy = ((x0**2 + y0**2) * (x1 - xm) + (xm**2 + ym**2) * (x0 - x1) + (x1**2 + y1**2) * (xm - x0)) / d
        r = math.hypot(x0 - ux, y0 - uy)
        a0, a1 = math.atan2(y0 - uy, x0 - ux), math.atan2(y1 - uy, x1 - ux)
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        k = max(2, int(abs(math.degrees(da)) / step_deg))
        out += [(ux + r * math.cos(a0 + da * j / k), uy + r * math.sin(a0 + da * j / k)) for j in range(k)]
    return out


def build():
    o = outline()
    pts = polygon(o, 2)
    W = r05(max(p[0] for p in pts))
    H = r05(max(p[1] for p in pts))
    area = abs(sum(pts[i - 1][0] * p[1] - p[0] * pts[i - 1][1] for i, p in enumerate(pts))) / 2
    holes = [dict(name=k, x=r05(to_mm(x, y)[0]), y=r05(to_mm(x, y)[1]), d=round(d / S, 1), note=note)
             for k, (x, y, d, note) in HOLES_PX.items()]
    return dict(
        board="Sony SUB R (stock right-cup board), estimate for the OpenHeadphone SUB R replacement",
        status="PHOTO ESTIMATE from an XM3 spare-part photo, scale guessed, not measured. Do not "
               "order boards before a real WH-1000XM4 right-cup board is measured with calipers.",
        units="mm",
        frame="origin = top-left corner of the outline bounding box, component side up as in the "
              "photo, X right, Y down. Which way that side faces in the cup is not known",
        uncertainty_mm=dict(
            overall_size=round(max(W, H) * SCALE_TOL + 0.3, 1),
            shape="edge reading about 0.3; the scale error stretches everything by the same factor",
            perspective="not corrected; the round holes look round, so the view is close to square-on"),
        source=dict(
            photo="spare-part listing photo captioned 'For Sony Wh1000xm3 Right Ear PCB', 960 x 960 px, "
                  "not stored in the repository",
            model_warning="XM3 board, the donor is an XM4",
            px_per_mm=S, scale_tolerance=SCALE_TOL,
            scale_references=[dict(what=w, px=p, mm=m, px_per_mm=round(p / m, 2)) for w, p, m in SCALE_REFS],
            origin_px=[X0, Y0]),
        size=[W, H],
        area_mm2=round(area),
        outline=o,
        not_reproduced=NOT_REPRODUCED,
        holes=holes,
    )


def overlay(data, photo, out):
    from PIL import Image, ImageDraw
    Z, cx0, cy0 = 3, 170, 280
    im = Image.open(photo).convert("RGB").crop((cx0, cy0, 820, 700))
    im = im.resize((im.width * Z, im.height * Z), Image.LANCZOS)
    d = ImageDraw.Draw(im)

    def px(x, y):
        return ((X0 + x * S - cx0 + 0.5) * Z, (Y0 + y * S - cy0 + 0.5) * Z)

    poly = [px(*p) for p in polygon(data["outline"], 2)]
    d.line(poly + [poly[0]], fill=(255, 255, 0), width=2)
    for h in data["holes"]:
        c, r = px(h["x"], h["y"]), h["d"] / 2 * S * Z
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=(255, 0, 255), width=2)
        d.text((c[0] + r + 3, c[1] - 6), h["name"], fill=(255, 0, 255))
    a = px(30.0, 2.0)
    d.line([a, (a[0] + 10 * S * Z, a[1])], fill=(0, 0, 0), width=4)
    d.text((a[0], a[1] + 6), "10 mm at %.1f px/mm (+-%d %%)" % (S, SCALE_TOL * 100), fill=(0, 0, 0))
    im.save(out, quality=88)
    print("wrote", out)


def main():
    data = build()
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=1)
        fh.write("\n")
    print("wrote", os.path.relpath(OUT_JSON, ROOT))
    print("size %.2f x %.2f mm, +-%.1f mm, area %d mm2" %
          (data["size"][0], data["size"][1], data["uncertainty_mm"]["overall_size"], data["area_mm2"]))
    for r in data["source"]["scale_references"]:
        print("  %6.2f px/mm  %s" % (r["px_per_mm"], r["what"]))
    for h in data["holes"]:
        print("  %s (%.2f, %.2f) d %.1f" % (h["name"], h["x"], h["y"], h["d"]))
    if len(sys.argv) == 3:
        overlay(data, sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
