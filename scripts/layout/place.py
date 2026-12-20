#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Placement study for MAIN L. Re-runnable, keyed by reference.

Three kinds of entries:
  FIXED    reference -> x, y, rotation, side. Connectors at the stock positions,
           the module, the ICs. Edit these by hand.
  ANCHOR   reference -> "REF.PAD": put this part as close as possible to that pad
           (decoupling capacitors, whose nets alone do not say where they belong),
           or reference -> (x, y) for parts with no signal net.
  the rest every other footprint is placed automatically, nearest free spot to
           the pads it connects to (ground and the supply rails are ignored), on
           either side unless SIDE says otherwise.
Anything that finds no free spot is parked right of the board and listed.

Only MAIN L is placed. The footprints of the right-cup board (SUB R, references
8xx: schematic sheet 8) are in the same PCB file but have no outline yet; they are
set down in a grid below MAIN L and take no part in the placement.

Coordinates: mm from the top-left corner of the outline bounding box, top view
(module side), X right, Y down. Rotation is KiCad's footprint orientation in
degrees; side is F (top) or B (bottom). Bottom-side parts are given in the same
top-view frame.

Usage (KiCad's Python):  python scripts/layout/place.py
Writes OpenHeadphone.kicad_pcb and docs/layout/main-l-placement.csv.
"""
import csv
import json
import math
import os
import re
import sys
import tempfile

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from outline_from_photo import polygon
from board_setup import HOLE_KEEPOUT

# ---- hand-placed parts ---------------------------------------------------------
# ref: (x, y, rotation, side)
FIXED = {
    # Module: antenna flush with the right edge, where the stock antenna is.
    "U301": (19.15, 16.20, 270, "F"),
    # Stock connectors (see docs/layout/main-l-outline.json for the photo positions)
    "J1": (1.90, 11.45, 270, "F"),      # relay header, plug enters from the left edge, pin 1 at the top
    "J2": (12.60, 3.12, 180, "F"),      # KEY flex, mouth 0.1 mm from the top edge
    "J3": (3.72, 28.90, 270, "F"),      # DMIC flex, mouth 0.7 mm from the left edge
    "J4": (5.60, 30.90, 130, "B"),      # proximity FFC, parallel to the chamfer (see J4_NOTE)
    # Wire pads, left to right as in the photo. Which wire goes where is ASSUMED:
    # pads 1-2 carry the green/natural driver wires, 3-6 thin jack wires, 7-10 are under Kapton.
    "SP2": (7.20, 34.45, 0, "F"), "SP1": (9.35, 34.45, 0, "F"),
    "SP3": (11.50, 34.45, 0, "F"), "SP4": (13.60, 34.45, 0, "F"),
    "SP5": (15.75, 34.45, 0, "F"), "SP6": (17.90, 34.45, 0, "F"),
    "SP11": (20.05, 34.45, 0, "F"), "SP12": (22.20, 34.45, 0, "F"),
    "SP7": (24.30, 34.45, 0, "F"), "SP8": (26.45, 34.45, 0, "F"),
    "SP9": (25.15, 30.50, 0, "F"), "SP10": (27.30, 30.50, 0, "F"),   # FB mic, white cable
    # microSD on the bottom, card leaves over the top edge. Recessed 1.4 mm so its contact
    # row clears the module's thermal vias, and 2.5 mm away from the antenna keep-out.
    "J401": (15.20, 9.50, 0, "B"),
    # Codec on top, in the strip between the module and the wire pads:
    # digital balls (rows A, B) face the module, analog inputs face the mic pads on the right,
    # headphone outputs (column 1) face the driver pads on the left.
    "U504": (19.60, 29.20, 0, "F"),
    "U501": (22.00, 27.00, 0, "B"),     # 1.8 V LDO under the codec (the top strip is needed for the mic networks)
    # Level shifters on the bottom, between the module's I2S pins (29-32) and the codec
    "U503": (14.30, 22.60, 90, "B"),
    "U502": (18.75, 22.20, 0, "B"),
    # Buck-boost in the top-left corner of the bottom side, right under the VSYS pins of J1,
    # 20 mm from the codec and the mic inputs
    "U202": (3.60, 8.60, 0, "B"),
    "L201": (6.10, 8.60, 90, "B"),
    # Aux ADC on the bottom, under the jack wire pads
    "U701": (13.20, 30.60, 0, "B"),
    "U401": (23.30, 22.20, 0, "B"),     # SD power switch
    "U402": (16.60, 19.75, 90, "B"),    # SD ESD arrays, just below the socket contacts
    "U403": (11.20, 19.75, 90, "B"),
    "Y301": (20.10, 4.70, 0, "F"),      # 32.768 kHz crystal, 5 mm from module pins 8/9
}
J4_NOTE = ("J4 (JUSHUO AFC01, 7.5 mm wide body) is wider than the 4.5 mm chamfer it has to face, "
           "so it sits about 2.2 mm further into the board than the stock connector.")

# ---- parts that must sit next to one pad -----------------------------------------
ANCHOR = {
    # buck-boost hot loops
    "C201": "U202.10", "C202": "U202.10", "C205": "U202.6", "C206": "U202.6", "C204": "J1.1",
    # module supply
    "C301": "U301.2", "C302": "U301.2", "C303": "U301.2",
    # codec
    "C509": "U504.A5", "C510": "U504.D1", "C511": "U504.E7", "C513": "U504.F2", "C512": "U504.D1",
    "C514": "U504.A3", "C515": "U504.A3", "C518": "U504.F4", "C519": "U504.F4",
    "C516": "U504.D7", "C517": "U504.E6",
    "C502": "U501.5", "C501": "U501.1",
    "C504": "U503.14", "C505": "U503.13",
    "C711": "U701.1", "C712": "U701.5",
    "C401": "U401.1",
    "R208": "U202.4", "R209": "U202.4", "R210": "U202.4",        # feedback divider at the FB pin
    # mic inputs: 1 nF at the wire pad, series resistor, bias resistor and coupling capacitor at the codec
    "C601": "SP7.1", "C603": "SP9.1",
    "C602": "U504.F6", "C604": "U504.E5", "C606": "U504.F5", "C608": "U504.E4",
    "R601": "U504.F6", "R603": "U504.E5", "R605": "U504.F5", "R607": "U504.E4",
    # test pads without a signal net: where they are handy
    "TP203": (22.5, 1.5), "TP302": (24.0, 3.0), "TP205": (24.5, 1.2), "TP201": (6.0, 1.5),
    "TP204": (10.0, 27.5), "TP307": (9.0, 31.0), "TP702": (12.0, 31.5),
}
# ---- side restrictions (default: either side) --------------------------------------
SIDE = {
    "F": ["C509", "C511", "C514", "C515", "C516", "C517", "C519",      # codec decoupling, same side
          "R601", "R602", "R603", "R604", "C602", "C604", "C601", "C603",   # left mic inputs
          "R605", "R606", "R607", "R608", "C606", "C608",                    # right mic inputs
          "FB602", "FB603", "FB604", "FB605",
          "C307", "C308", "R306", "R307"],                                  # crystal load
    "B": ["C510", "C512", "C513", "C518",                                   # codec decoupling underneath
          "C201", "C202", "C205", "C206", "R208", "R209", "R210", "Y501", "C507", "C508", "R512", "R513"],
}
# Placement order of the automatic parts: decoupling and analog first, test pads last,
# spare-GPIO test pads at the very end (they are the first thing to drop).
FIRST = ["C201", "C202", "C205", "C206", "R208", "R209", "R210", "C514", "C515", "C509", "C511", "C519", "C516", "C517",
         "C510", "C513", "C512", "C518", "C501", "C502", "FB501", "C301", "C302", "C303",
         "C307", "C308", "R306", "R307",
         "C602", "C604", "C606", "C608", "C601", "C603", "R602", "R604", "R606", "R608",
         "R601", "R603", "R605", "R607",
         "FB602", "FB603", "FB604", "FB605", "R507", "R508", "R509", "R510", "C504", "C505",
         "R402", "C403", "C404", "C711", "C712", "C709", "C710", "C707", "C708"]
# Order when space runs out: decoupling and analog parts (FIRST), the six pads needed to flash a
# blank module (EN, BOOT, UART, GND, 3V3), the other fitted parts, not-fitted (DNP) options,
# the BOOT switch, and the remaining test pads.
ESSENTIAL_TP = ["TP301", "TP325", "TP305", "TP306", "TP302", "TP205"]
LAST = ["SW301", "TP201", "TP203", "TP303", "TP304",
        "TP207", "TP206", "TP202", "TP603", "TP604", "TP701", "TP703", "TP702", "TP326", "TP327",
        "TP601", "TP602", "TP204", "TP307",
        "TP324", "TP319", "TP320", "TP321", "TP322", "TP323"] + ["TP%d" % n for n in range(308, 319)]

GLOBAL_NETS = ("GND", "+3V3", "+1V8", "VSYS")   # ignored when looking for neighbours
GAP = 0.05          # mm between courtyards
EDGE = 0.25         # mm between a courtyard and the board edge
GRID = 0.1          # search step near the target
FAR_GRID = 0.2      # search step beyond NEAR_R
NEAR_R = 6.0
SEARCH_R = 45.0     # mm: the whole board. A part is only given up when no spot is left anywhere
BIN = 2.0
OTHER_SIDE_COST = 1.5   # mm, a via is worth this much distance
MODULE_BOX = (-9.75, -12.75, 9.75, 13.5)   # module body and pads (its courtyard also holds the keep-out)


# ---- geometry ------------------------------------------------------------------------
def xform(x, y, rot, back):
    """Footprint-local point -> offset from the footprint origin, KiCad convention."""
    a = math.radians(rot)
    c, s = math.cos(a), math.sin(a)
    if back:            # KiCad stores a flipped footprint mirrored top-to-bottom, then rotated
        y = -y
    return (x * c + y * s, -x * s + y * c)


class Lib:
    """Courtyard box and pad positions of a library footprint (front side, 0 degrees)."""
    cache = {}

    def __init__(self, fpid):
        fp = C.load_footprint(fpid)
        mm = pcbnew.ToMM
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        if bb.GetWidth() <= 0:
            bb = fp.GetBoundingBox(False)
        self.box = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        self.pads = [(p.GetNumber(), mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in fp.Pads()]

    @classmethod
    def get(cls, fpid):
        if fpid not in cls.cache:
            cls.cache[fpid] = Lib(fpid)
        return cls.cache[fpid]


def rect_poly(box, x, y, rot, back):
    x0, y0, x1, y1 = box
    return [(x + dx, y + dy) for dx, dy in (xform(px, py, rot, back) for px, py in
                                            ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))]


def aabb(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))


def poly_hits_box(poly, box):
    """Convex polygon against axis-aligned box (separating axis test)."""
    bx0, by0, bx1, by1 = box
    pb = aabb(poly)
    if pb[2] <= bx0 or pb[0] >= bx1 or pb[3] <= by0 or pb[1] >= by1:
        return False
    corners = ((bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1))
    n = len(poly)
    for i in range(n):
        ex, ey = poly[(i + 1) % n][0] - poly[i][0], poly[(i + 1) % n][1] - poly[i][1]
        nx, ny = -ey, ex
        pp = [p[0] * nx + p[1] * ny for p in poly]
        bp = [c[0] * nx + c[1] * ny for c in corners]
        if max(pp) <= min(bp) or max(bp) <= min(pp):
            return False
    return True


def inside(pt, poly):
    x, y = pt
    c = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def seg_dist(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


class Space:
    """What is already taken on each side."""

    def __init__(self, outline):
        self.board = polygon(outline["outline"], 10)
        self.holes = [(h["x"], h["y"], max(h.get("slot", [h["d"]])[0], h["d"]) / 2 + HOLE_KEEPOUT)
                      for h in outline["holes"]]
        self.taken = {"F": [], "B": []}      # (aabb, polygon or None, ref)
        self.antenna_x = None                # nothing but the module beyond this X
        self._edge = {}
        self.bins = {}

    def add(self, side, poly, ref, axis_aligned):
        box = aabb(poly)
        item = (box, None if axis_aligned else poly, ref)
        self.taken[side].append(item)
        for bx in range(int(box[0] // BIN) - 1, int(box[2] // BIN) + 2):      # 2 mm bins, for speed
            for by in range(int(box[1] // BIN) - 1, int(box[3] // BIN) + 2):
                self.bins.setdefault((side, bx, by), []).append(item)

    def near(self, side, box):
        seen, out = set(), []
        for bx in range(int(box[0] // BIN), int(box[2] // BIN) + 1):
            for by in range(int(box[1] // BIN), int(box[3] // BIN) + 1):
                for item in self.bins.get((side, bx, by), ()):
                    if id(item) not in seen:
                        seen.add(id(item))
                        out.append(item)
        return out

    def edge_ok(self, x, y):
        """Point is on the board and at least EDGE from the outline (cached on a 0.1 mm grid)."""
        key = (round(x * 10), round(y * 10))
        v = self._edge.get(key)
        if v is None:
            p = (key[0] / 10.0, key[1] / 10.0)
            v = inside(p, self.board) and all(
                seg_dist(p, self.board[i], self.board[(i + 1) % len(self.board)]) >= EDGE
                for i in range(len(self.board)))
            self._edge[key] = v
        return v

    def free(self, side, box):
        x0, y0, x1, y1 = box
        if self.antenna_x is not None and x1 > self.antenna_x:
            return False
        g = GAP
        for (a0, b0, a1, b1), poly, _ in self.near(side, box):
            if x0 - g < a1 and x1 + g > a0 and y0 - g < b1 and y1 + g > b0:
                if poly is None or poly_hits_box(poly, (x0 - g, y0 - g, x1 + g, y1 + g)):
                    return False
        for c in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            if not self.edge_ok(*c):
                return False
        for hx, hy, r in self.holes:
            nx, ny = max(x0, min(hx, x1)), max(y0, min(hy, y1))
            if math.hypot(nx - hx, ny - hy) < r:
                return False
        return True


def solve(comps, nets, outline):
    """-> (placed: ref -> (x, y, rot, side), unplaced refs)"""
    W, H = outline["size"]
    space = Space(outline)
    placed, pad_xy = {}, {}

    def register(ref, x, y, rot, side):
        lib = Lib.get(comps[ref].fpid)
        back = side == "B"
        poly = rect_poly(MODULE_BOX if ref == "U301" else lib.box, x, y, rot, back)
        space.add(side, poly, ref, rot % 90 == 0)
        placed[ref] = (x, y, rot, side)
        for num, px, py in lib.pads:
            dx, dy = xform(px, py, rot, back)
            pad_xy.setdefault((ref, num), []).append((x + dx, y + dy, side))

    for ref, (x, y, rot, side) in FIXED.items():
        if ref in comps and not comps[ref].no_board:
            register(ref, x, y, rot, side)
        elif ref not in comps:
            print(f"note: FIXED entry {ref} is not in the schematic")
    # Espressif keep-out: the module footprint carries a rule area around the antenna.
    # With the module rotated 270 it starts 6.75 mm right of the module centre and spans the board.
    if "U301" in placed:
        space.antenna_x = placed["U301"][0] + 6.75
        # the module's thermal vias come out on the bottom side
        tx, ty = placed["U301"][0] - 2.46, placed["U301"][1] - 1.5
        space.add("B", [(tx - 1.9, ty - 1.9), (tx + 1.9, ty - 1.9), (tx + 1.9, ty + 1.9), (tx - 1.9, ty + 1.9)],
                  "U301 vias", True)

    side_of = {r: s for s, refs in SIDE.items() for r in refs}
    todo = [r for r in comps if r not in placed and not comps[r].no_board]
    order = [r for r in FIRST if r in todo]
    special = set(FIRST) | set(LAST) | set(ESSENTIAL_TP)
    rest = [r for r in todo if r not in special and not comps[r].dnp]
    dnp = [r for r in todo if r not in special and comps[r].dnp]
    tail = [r for r in LAST if r in todo]

    def neighbours(ref):
        """Pads on already placed parts that share a signal net with this part, per pin."""
        out = {}
        for pin, (net, _, _) in comps[ref].pins.items():
            if net in GLOBAL_NETS or net.startswith("unconnected-("):
                continue
            pts = [p for (r, n) in nets.get(net, []) if r != ref and r in placed for p in pad_xy.get((r, n), [])]
            if pts:
                out[pin] = pts
        return out

    def target_of(ref):
        a = ANCHOR.get(ref)
        if isinstance(a, tuple):
            return {None: [(a[0], a[1], side_of.get(ref, "F"))]}
        nb = neighbours(ref)
        if a:
            r, n = a.split(".")
            if (r, n) in pad_xy:
                nb["anchor"] = pad_xy[(r, n)]
        return nb

    steps = int(NEAR_R / GRID)
    ring = [(math.hypot(ix, iy) * GRID, ix * GRID, iy * GRID)
            for iy in range(-steps, steps + 1) for ix in range(-steps, steps + 1)
            if math.hypot(ix, iy) * GRID <= NEAR_R]
    steps = int(SEARCH_R / FAR_GRID)
    ring += [(math.hypot(ix, iy) * FAR_GRID, ix * FAR_GRID, iy * FAR_GRID)
             for iy in range(-steps, steps + 1) for ix in range(-steps, steps + 1)
             if NEAR_R < math.hypot(ix, iy) * FAR_GRID <= SEARCH_R]
    ring.sort()
    full = []          # courtyard sizes that no longer fit anywhere: (w, h, sides)

    def place_one(ref):
        nb = target_of(ref)
        if not nb:
            return None
        lib = Lib.get(comps[ref].fpid)
        if "anchor" in nb:
            allpts = nb["anchor"]
        else:
            allpts = [p for pts in nb.values() for p in pts]
        cx = sum(p[0] for p in allpts) / len(allpts)
        cy = sum(p[1] for p in allpts) / len(allpts)
        sides = [side_of[ref]] if ref in side_of else ["F", "B"]
        rots = (0, 90, 180, 270)
        if len({p[0] for p in lib.pads}) <= 1:
            rots = (0,)
        boxes = {(side, rot): aabb(rect_poly(lib.box, 0, 0, rot, side == "B")) for side in sides for rot in rots}
        dims = sorted((lib.box[2] - lib.box[0], lib.box[3] - lib.box[1]))
        if any(dims[0] >= f[0] and dims[1] >= f[1] and set(sides) <= f[2] for f in full):
            return None    # something no bigger already failed to fit on these sides
        best, best_cost, found_r = None, 1e9, None
        gx, gy = round(cx / GRID) * GRID, round(cy / GRID) * GRID
        for d, dx, dy in ring:
            if found_r is not None and d > found_r + 1.0:
                break
            x, y = gx + dx, gy + dy
            if x < 0 or y < 0 or x > W or y > H:
                continue
            for (side, rot), b in boxes.items():
                if not space.free(side, (b[0] + x, b[1] + y, b[2] + x, b[3] + y)):
                    continue
                back = side == "B"
                cost = 0.0
                for pin, pts in nb.items():
                    if pin in (None, "anchor"):
                        px, py = x, y
                    else:
                        loc = [(lx, ly) for (num, lx, ly) in lib.pads if num == pin]
                        if not loc:
                            continue
                        ox, oy = xform(loc[0][0], loc[0][1], rot, back)
                        px, py = x + ox, y + oy
                    w = 3.0 if pin == "anchor" else 1.0
                    cost += w * min(math.hypot(px - q[0], py - q[1]) + (0 if q[2] == side else OTHER_SIDE_COST)
                                    for q in pts)
                if cost < best_cost:
                    best, best_cost = (round(x, 2), round(y, 2), rot, side), cost
                if found_r is None:
                    found_r = d
        if best is None:
            full.append((dims[0], dims[1], set(sides)))
        return best

    unplaced = []

    def run(refs):
        for ref in refs:
            pos = place_one(ref)
            if pos is None:
                unplaced.append(ref)
            else:
                register(ref, *pos)

    run(order)
    run([r for r in ESSENTIAL_TP if r in todo])
    pending = list(rest)          # next: always the part with the most pins tied to placed parts
    while pending:
        pending.sort(key=lambda r: (-len(neighbours(r)), r))
        run([pending.pop(0)])
    again, unplaced[:] = list(unplaced), []
    run(again)                    # second chance for parts whose neighbours came later
    run(dnp)
    run(tail)
    return placed, unplaced


def main():
    with open(C.OUTLINE_JSON, encoding="utf-8") as fh:
        outline = json.load(fh)
    W, H = outline["size"]
    xml = os.path.join(tempfile.mkdtemp(prefix="oh_net_"), "netlist.xml")
    comps, nets = C.read_netlist(C.export_netlist(xml))
    board = pcbnew.LoadBoard(C.PCB)
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    missing = [r for r in comps if r not in fps and not comps[r].no_board]
    if missing:
        sys.exit("run import_netlist.py first, footprints missing: " + " ".join(missing))
    # what-if: python place.py --without J401,U401,...   (those parts are parked, nothing is saved)
    without = []
    for a in sys.argv[1:]:
        if a.startswith("--without="):
            without = a.split("=", 1)[1].split(",")
    for r in without:
        comps[r].no_board = True
    # SUB R (references 8xx) has no outline yet: keep its parts out of the MAIN L placement
    sub_r = sorted((r for r in comps if not comps[r].no_board and re.fullmatch(r"[A-Z]+8\d\d", r)),
                   key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r))))
    for r in sub_r:
        comps[r].no_board = True
    placed, unplaced = solve(comps, nets, outline)
    if without:
        print("WHAT-IF without " + " ".join(without) + ": nothing saved")
        print(f"{len(placed)} placed, {len(unplaced)} without a free spot: " + " ".join(unplaced))
        C.quiet_exit(0)

    park, rows = 0, []
    for ref in sorted(comps, key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))):
        if comps[ref].no_board:
            continue
        fp = fps[ref]
        if ref in placed:
            x, y, rot, side = placed[ref]
            status = "fixed" if ref in FIXED else "auto"
        else:
            x, y, rot, side = W + 10 + (park % 6) * 9.0, (park // 6) * 6.5, 0, "F"
            park += 1
            status = "UNPLACED"
        rows.append((ref, comps[ref].value, comps[ref].fpid.split(":")[-1], "%.2f" % x, "%.2f" % y, rot, side,
                     status, "DNP" if comps[ref].dnp else ""))
        if fp.IsFlipped() != (side == "B"):
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pcbnew.VECTOR2I_MM(C.ORIGIN[0] + x, C.ORIGIN[1] + y))
        lib = Lib.get(comps[ref].fpid)      # check my geometry against KiCad's, first pad of each part
        for pad in fp.Pads():
            want = [(x + dx, y + dy) for dx, dy in (xform(px, py, rot, side == "B")
                                                    for n, px, py in lib.pads if n == pad.GetNumber())]
            got = (pcbnew.ToMM(pad.GetPosition().x) - C.ORIGIN[0], pcbnew.ToMM(pad.GetPosition().y) - C.ORIGIN[1])
            if min(math.hypot(got[0] - w[0], got[1] - w[1]) for w in want) > 0.02:
                sys.exit(f"geometry check failed on {ref} pad {pad.GetNumber()}: {got} not in {want[:3]}")
            break
    for i, ref in enumerate(sub_r):           # SUB R: a grid below MAIN L, top side, not a placement
        fp = fps[ref]
        if fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(0)
        fp.SetPosition(pcbnew.VECTOR2I_MM(C.ORIGIN[0] + (i % 10) * 14.0, C.ORIGIN[1] + H + 20 + (i // 10) * 11.0))
    pcbnew.SaveBoard(C.PCB, board)
    out = os.path.join(C.ROOT, "docs", "layout", "main-l-placement.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["ref", "value", "footprint", "x_mm", "y_mm", "rotation", "side", "status", "dnp"])
        w.writerows(rows)

    print(f"{len([r for r in FIXED if r in comps])} fixed, {len(placed) - len([r for r in FIXED if r in comps])} "
          f"placed automatically, {len(unplaced)} without a free spot; "
          f"{len(sub_r)} SUB R footprints set aside below the board")
    if unplaced:
        area = sum((lambda b: (b[2] - b[0]) * (b[3] - b[1]))(Lib.get(comps[r].fpid).box) for r in unplaced)
        print("UNPLACED (%.0f mm2 of courtyard): %s" % (area, " ".join(unplaced)))
    C.quiet_exit(0)


if __name__ == "__main__":
    main()
