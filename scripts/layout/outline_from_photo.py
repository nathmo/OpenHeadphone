#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Estimate the stock Sony WH-1000XM4 MAIN L outline from two teardown photos.

Inputs are the flat photos published by 52Audio / The Walkman Blog
(wh1000xm4_tear_13.jpg = top side, _15.jpg = bottom side, 2400 x 675 px,
the XM4 board is the left half). The pixel coordinates below were read from
those two files by scan-line edge detection on the board colour and by hand
on zoomed crops. This script only turns them into millimetres, writes
docs/layout/main-l-outline.json and, if the photos are given, draws the
result back onto them so a human can judge the fit.

    python scripts/layout/outline_from_photo.py [top.jpg bottom.jpg]

THIS IS A PHOTO ESTIMATE. Do not order boards from it: measure a real board
with calipers first and correct the numbers in OUTLINE / HOLES below.
"""
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_JSON = os.path.join(ROOT, "docs", "layout", "main-l-outline.json")

# ---- scale -----------------------------------------------------------------
# px per mm from parts of known size in the top photo (wb_13)
SCALE_REFS_TOP = [
    # what, pixels, millimetres
    ("KEY FPC, 10 contacts, 9 pitches of 0.5 mm (intensity peaks)", 78.1, 4.5),
    ("DMIC FPC, 10 contacts, 9 pitches of 0.5 mm", 79.0, 4.5),
    ("relay header, 14 leads, 13 pitches of 0.8 mm (JST SUR assumed)", 179.0, 10.4),
    ("tantalum 'A9 100 6V' length, EIA 3528 with terminals (3.5 +-0.2)", 64.0, 3.5),
    ("tantalum width (2.8 +-0.2)", 48.0, 2.8),
    ("RF test receptacle body, MHF4 class (2.0 + leads, weak)", 38.0, 2.2),
]
SCALE_REFS_BOTTOM = [
    ("proximity FFC, 6 contacts, 5 pitches of 0.5 mm, read along its 52 deg axis", 44.6, 2.5),
    ("board width equal to the top photo (566 px vs 557.5 px at 17.4)", 566.0, 557.5 / 17.4),
]
S_TOP = 17.4       # px/mm adopted for the top photo (FPC pitch 17.36 / 17.56, relay 17.2)
S_BOT = 17.8       # px/mm adopted for the bottom photo
SCALE_TOL = 0.025  # +-2.5 %: spread of the references above

# board edges in px. Top photo: left edge, top edge. Bottom photo is mirrored:
# its RIGHT edge is the top view's left edge.
TOP = dict(left=327.5, top=12.5, right=885.0, bottom=651.0)
BOT = dict(left=324.0, top=10.0, right=890.0, bottom=660.0)


def top_mm(x, y):
    return ((x - TOP["left"]) / S_TOP, (y - TOP["top"]) / S_TOP)


def bot_mm(x, y):
    return ((BOT["right"] - x) / S_BOT, (y - BOT["top"]) / S_BOT)


def r05(v):
    return round(v * 20) / 20.0


# ---- holes: centre px in each photo, diameter px ------------------------------
HOLES_PX = {
    # name: (top photo x, y, d), (bottom photo x, y, d), note
    "H1": ((810.0, 51.0, 36.6), (398.0, 50.0, 36.0), "round, screw (iFixit photo shows a screw here)"),
    "H2": ((369.0, 52.0, 36.0), (848.0, 50.0, 36.0),
           "oval about 2.1 x 2.6 mm, long axis at 45 deg, running lower-left to upper-right in the top view "
           "(read from the bottom photo); locating boss. "
           "Half hidden by a finger in the top photo"),
    "H3": ((369.0, 391.7, 35.0), (850.0, 392.0, 35.0), "round, screw"),
    "H4": ((850.0, 553.0, 31.0), (361.0, 562.0, 29.0), "round, smaller: boss or screw"),
    "H5": ((848.0, 612.0, 39.0), (363.0, 622.0, 38.0),
           "round with a gold ring: plated in the original, probably a grounding screw. "
           "Under Kapton in the top photo"),
}

# ---- outline, mm, top view, clockwise from the top-left corner ---------------
# r = corner radius. Values are the mean of both photos, rounded to 0.05 mm.
W = r05(((TOP["right"] - TOP["left"]) / S_TOP + (BOT["right"] - BOT["left"]) / S_BOT) / 2)
H_STOCK = r05(((TOP["bottom"] - TOP["top"]) / S_TOP + (BOT["bottom"] - BOT["top"]) / S_BOT) / 2)
# Our board is longer than Sony's: the bottom edge (the wire-pad side) is moved out by this
# much. PROVISIONAL: teardown photos show free cup floor there, nothing was measured. The
# wire pads, connectors and holes stay at Sony's positions, so the donor wires cross the
# added strip on the top side; set to 0 to get the stock outline back.
GROW_BOTTOM = 4.0
H = H_STOCK + GROW_BOTTOM
STEP = 0.5          # the two ends of the bottom edge sit about 0.5 mm higher
OUTLINE = [
    dict(x=0.0, y=0.0, r=1.2),            # top-left, rounded (bottom photo; finger in the top photo)
    dict(x=W, y=0.0, r=1.3),              # top-right, rounded
    dict(x=W, y=H - STEP, r=0.5),         # bottom-right
    dict(x=28.0, y=H - STEP, r=0.0),      # step down, 4.0 mm from the right edge
    dict(x=28.0, y=H, r=0.0),
    dict(x=5.8, y=H, r=0.0),              # step up, 5.8 mm from the left edge
    dict(x=5.8, y=H - STEP, r=0.0),
    dict(x=2.9, y=H - STEP, r=0.0),       # chamfer 2.9 x 3.45 mm, proximity FFC leaves across it
    dict(x=0.0, y=H - STEP - 3.45, r=0.0),
]
NOT_REPRODUCED = [
    "Break-off stub (bare FR4, about 0.4 mm proud) on the right edge, y = 20.7 to 23.5 mm: "
    "a panel tab remnant, not part of the functional outline",
    "Small relief notches (about 0.6 mm) at the two steps of the bottom edge",
]

# ---- stock parts, px in the top photo unless noted ----------------------------
def box(x0, y0, x1, y1):
    a, b = top_mm(x0, y0), top_mm(x1, y1)
    return dict(x0=r05(a[0]), y0=r05(a[1]), x1=r05(b[0]), y1=r05(b[1]))


def features():
    f = {}
    f["J1_relay_header"] = dict(
        side="top", body=box(334, 96, 384, 327), pins=14,
        lead_row=dict(x=r05(top_mm(386, 0)[0]), y_first=r05(top_mm(0, 122.0)[1]),
                      y_last=r05(top_mm(0, 301.0)[1])),
        note="white side-entry wire-to-board header, plug enters from the left edge, leads "
             "point into the board. 14 leads at 13.77 px = 0.79 mm")
    f["J2_key_fpc"] = dict(
        side="top", body=box(486, 30, 607, 100), pins=10,
        contact_row=dict(y=r05(top_mm(0, 97.0)[1]), x_first=r05(top_mm(507.1, 0)[0]),
                         x_last=r05(top_mm(585.2, 0)[0])),
        note="flex enters from the top edge side, contacts on the inner side")
    f["J3_dmic_fpc"] = dict(
        side="top", body=box(341, 456, 412, 568), pins=10,
        contact_row=dict(x=r05(top_mm(409.0, 0)[0]), y_first=r05(top_mm(0, 476.1)[1]),
                         y_last=r05(top_mm(0, 555.1)[1])),
        note="flex enters from the left edge side, contacts on the inner side")
    cx, cy = bot_mm(828.0, 573.0)
    px, py = bot_mm(803.0, 553.0)
    f["J4_prox_ffc"] = dict(
        side="bottom", centre=dict(x=r05(cx), y=r05(cy)), contact_row_centre=dict(x=r05(px), y=r05(py)),
        body_mm=[4.7, 4.3], pins=6,
        angle_deg=52,
        note="bottom side. Contact row runs parallel to the corner chamfer (about 52 deg from "
             "the X axis, the manual says 45), contacts on the inner side, cable leaves across "
             "the chamfer. Coordinates are in the top view (seen through the board)")
    pads = [dict(x=r05(top_mm(453.0 + i * (788.0 - 453.0) / 9, 0)[0]), y=r05(top_mm(0, 612.0)[1]))
            for i in range(10)]
    f["solder_pad_row"] = dict(side="top", pads=pads, pitch=r05((788.0 - 453.0) / 9 / S_TOP),
                               pad_size_mm=[1.2, 1.8],
                               note="10 wire pads, centres under solder blobs: +-0.3 mm")
    f["fb_mic_pads"] = dict(side="top", pads=[dict(x=r05(top_mm(765, 0)[0]), y=r05(top_mm(0, 543)[1])),
                                              dict(x=r05(top_mm(803, 0)[0]), y=r05(top_mm(0, 543)[1]))])
    f["antenna_keepout"] = dict(box(758, 250, 885, 408),
                                note="copper-free on every layer in the original; 1.6 x 0.8 mm chip "
                                     "antenna at its top-right corner plus a printed trace down the edge")
    f["rf_test_connector"] = dict(x=r05(top_mm(735, 0)[0]), y=r05(top_mm(0, 222)[1]),
                                  note="not needed with a pre-certified module")
    return f


def build():
    holes, spread = [], 0.0
    for name, (t, b, note) in HOLES_PX.items():
        tx, ty = top_mm(t[0], t[1])
        bx, by = bot_mm(b[0], b[1])
        # the bottom photo sees the mirrored board: compare distances from the same edges
        d = (t[2] / S_TOP + b[2] / S_BOT) / 2
        spread = max(spread, abs(tx - bx), abs(ty - by))
        h = dict(name=name, x=r05((tx + bx) / 2), y=r05((ty + by) / 2), d=round(d, 1),
                 photo_disagreement_mm=[round(tx - bx, 2), round(ty - by, 2)], note=note)
        if name == "H2":
            h.update(d=2.1, slot=[2.6, 2.1], slot_angle_deg=-45)
        holes.append(h)
    refs = [dict(what=w, px=p, mm=m, px_per_mm=round(p / m, 2)) for w, p, m in SCALE_REFS_TOP]
    refs_b = [dict(what=w, px=p, mm=round(m, 2), px_per_mm=round(p / m, 2)) for w, p, m in SCALE_REFS_BOTTOM]
    return dict(
        board="Sony WH-1000XM4 MAIN L (stock), estimate for the OpenHeadphone MAIN L replacement",
        status="PHOTO ESTIMATE, not measured. Do not order boards before a real board is "
               "measured with calipers.",
        units="mm",
        frame="origin = top-left corner of the outline bounding box, top view (side seen with "
              "the outer cover removed), X right, Y down",
        uncertainty_mm=dict(
            overall_size=round(max(W, H) * SCALE_TOL + 0.2, 1),
            feature_position="about 1.0 (scale 2.5 % of the distance from the origin, plus 0.2 "
                             "edge reading, plus lens/tilt effects up to 0.3)",
            largest_hole_disagreement_between_photos=round(spread, 2)),
        source=dict(
            photos=["wh1000xm4_tear_13.jpg (top)", "wh1000xm4_tear_15.jpg (bottom)"],
            credit="52Audio teardown, via thewalkmanblog.com/2020/08/23/sony-wh-1000xm4-teardown-by-52audio/",
            px_per_mm_top=S_TOP, px_per_mm_bottom=S_BOT, scale_tolerance=SCALE_TOL,
            scale_references_top=refs, scale_references_bottom=refs_b,
            edges_px_top=TOP, edges_px_bottom=BOT),
        size=[W, H],
        stock_size=[W, H_STOCK],
        grown="bottom edge moved out by %.1f mm beyond the stock outline (provisional, not "
              "measured); holes, connectors and wire pads are at the stock positions" % GROW_BOTTOM,
        outline=OUTLINE,
        not_reproduced=NOT_REPRODUCED,
        holes=holes,
        stock_features=features(),
    )


# ---- geometry shared with board_setup.py -------------------------------------
def rounded_path(vertices):
    """[(kind, ...)] with kind 'line' (x0,y0,x1,y1) or 'arc' (x0,y0,xm,ym,x1,y1)."""
    n, pts = len(vertices), []
    for i, v in enumerate(vertices):
        p = vertices[i - 1]
        q = vertices[(i + 1) % n]
        r = v.get("r", 0.0)
        if r <= 0:
            pts.append(((v["x"], v["y"]), None, (v["x"], v["y"])))
            continue
        def unit(a, b):
            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
            L = math.hypot(dx, dy)
            return dx / L, dy / L
        u1, u2 = unit(v, p), unit(v, q)
        ang = math.acos(max(-1, min(1, u1[0] * u2[0] + u1[1] * u2[1])))
        t = r / math.tan(ang / 2)
        a = (v["x"] + u1[0] * t, v["y"] + u1[1] * t)
        b = (v["x"] + u2[0] * t, v["y"] + u2[1] * t)
        bis = (u1[0] + u2[0], u1[1] + u2[1])
        L = math.hypot(*bis)
        c = (v["x"] + bis[0] / L * r / math.sin(ang / 2), v["y"] + bis[1] / L * r / math.sin(ang / 2))
        m = (c[0] - bis[0] / L * r, c[1] - bis[1] / L * r)
        pts.append((a, m, b))
    segs = []
    for i in range(n):
        a, m, b = pts[i]
        if m is not None:
            segs.append(("arc", a[0], a[1], m[0], m[1], b[0], b[1]))
        nxt = pts[(i + 1) % n][0]
        segs.append(("line", b[0], b[1], nxt[0], nxt[1]))
    return segs


def polygon(vertices, step_deg=10):
    """Outline as a point list (arcs sampled), for area and inside tests."""
    out = []
    for s in rounded_path(vertices):
        if s[0] == "line":
            out.append((s[1], s[2]))
        else:
            x0, y0, xm, ym, x1, y1 = s[1:]
            # circle through 3 points
            d = 2 * (x0 * (ym - y1) + xm * (y1 - y0) + x1 * (y0 - ym))
            ux = ((x0**2 + y0**2) * (ym - y1) + (xm**2 + ym**2) * (y1 - y0) + (x1**2 + y1**2) * (y0 - ym)) / d
            uy = ((x0**2 + y0**2) * (x1 - xm) + (xm**2 + ym**2) * (x0 - x1) + (x1**2 + y1**2) * (xm - x0)) / d
            r = math.hypot(x0 - ux, y0 - uy)
            a0, a1 = math.atan2(y0 - uy, x0 - ux), math.atan2(y1 - uy, x1 - ux)
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            n = max(2, int(abs(math.degrees(da)) / step_deg))
            out += [(ux + r * math.cos(a0 + da * k / n), uy + r * math.sin(a0 + da * k / n)) for k in range(n)]
    return out


def overlay(data, top_path, bot_path, out_dir):
    from PIL import Image, ImageDraw
    Z = 3
    for which, path, s, edges in (("top", top_path, S_TOP, TOP), ("bottom", bot_path, S_BOT, BOT)):
        x0, x1 = 290, 930
        im = Image.open(path).convert("RGB").crop((x0, 0, x1, 675))
        im = im.resize((im.width * Z, im.height * Z), Image.LANCZOS)
        d = ImageDraw.Draw(im)

        def px(x, y):
            if which == "top":
                return ((edges["left"] + x * s - x0) * Z, (edges["top"] + y * s) * Z)
            return ((edges["right"] - x * s - x0) * Z, (edges["top"] + y * s) * Z)

        poly = [px(*p) for p in polygon(data["outline"], 5)]
        d.line(poly + [poly[0]], fill=(255, 255, 0), width=3)
        for h in data["holes"]:
            c, r = px(h["x"], h["y"]), h["d"] / 2 * s * Z
            d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=(255, 0, 255), width=3)
            d.text((c[0] + r + 3, c[1] - 6), h["name"], fill=(255, 0, 255))
        f = data["stock_features"]

        def rect(b, col, label):
            a, c = px(b["x0"], b["y0"]), px(b["x1"], b["y1"])
            d.rectangle([min(a[0], c[0]), min(a[1], c[1]), max(a[0], c[0]), max(a[1], c[1])], outline=col, width=2)
            d.text((min(a[0], c[0]) + 3, min(a[1], c[1]) + 3), label, fill=col)
        k = f["antenna_keepout"]
        rect(k, (255, 128, 0), "antenna keep-out")
        if which == "top":
            rect(f["J1_relay_header"]["body"], (0, 255, 0), "J1")
            rect(f["J2_key_fpc"]["body"], (0, 255, 0), "J2")
            rect(f["J3_dmic_fpc"]["body"], (0, 255, 0), "J3")
            for p in f["solder_pad_row"]["pads"] + f["fb_mic_pads"]["pads"]:
                a, c = px(p["x"] - 0.6, p["y"] - 0.9), px(p["x"] + 0.6, p["y"] + 0.9)
                d.rectangle([a[0], a[1], c[0], c[1]], outline=(0, 255, 255), width=2)
        else:
            j = f["J4_prox_ffc"]
            c = px(j["centre"]["x"], j["centre"]["y"])
            d.ellipse([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], outline=(0, 255, 0), width=3)
            d.text((c[0] + 10, c[1] - 6), "J4 centre", fill=(0, 255, 0))
        # 5 mm scale bar
        a, b = px(1.0, -0.45) if which == "top" else px(6.0, -0.45), None
        d.line([a, (a[0] + 5 * s * Z, a[1])], fill=(255, 255, 255), width=4)
        d.text((a[0], a[1] + 4), "5 mm at %.1f px/mm" % s, fill=(255, 255, 255))
        out = os.path.join(out_dir, "main-l-outline-overlay-%s.jpg" % which)
        im.save(out, quality=88)
        print("wrote", os.path.relpath(out, ROOT))


def main():
    data = build()
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=1)
        fh.write("\n")
    print("wrote", os.path.relpath(OUT_JSON, ROOT))
    print("size %.2f x %.2f mm, +-%.1f mm" % (W, H, data["uncertainty_mm"]["overall_size"]))
    for r in data["source"]["scale_references_top"] + data["source"]["scale_references_bottom"]:
        print("  %6.2f px/mm  %s" % (r["px_per_mm"], r["what"]))
    for h in data["holes"]:
        print("  %s (%.2f, %.2f) d %.1f  top-bottom photo difference %s" %
              (h["name"], h["x"], h["y"], h["d"], h["photo_disagreement_mm"]))
    if len(sys.argv) == 3:
        overlay(data, sys.argv[1], sys.argv[2], os.path.dirname(OUT_JSON))


if __name__ == "__main__":
    main()
