#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Board-level setup for MAIN L: layers, stack-up, rules, net classes, outline.

Re-runnable. It rewrites, and only rewrites:
  - the copper layer count (6), board thickness and stack-up table
  - the design-rule minimums and net classes in OpenHeadphone.kicad_pro
  - every board-level drawing (Edge.Cuts outline and holes, notes on
    Cmts.User / Dwgs.User) from docs/layout/main-l-outline.json and, for the
    right-cup board, docs/layout/sub-r-outline.json
Footprints, tracks and zones are left alone.

Usage (KiCad's Python):  python scripts/layout/board_setup.py [--drawings-only]
--drawings-only redraws the outlines and notes and touches nothing else (not the
project file, not the stack-up): use it while the project is open in KiCad.
"""
import json
import os
import re
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from outline_from_photo import rounded_path
from sub_r_outline_from_photo import path as sub_r_path

THICKNESS = 0.8
# Nominal 6-layer 0.8 mm build (1 oz outer, 0.5 oz inner, 3313 prepreg next to the
# outer layers). Replace with the fab's own table when ordering: track widths for
# 90 ohm USB depend on it.
STACKUP = [
    ("F.Cu", "copper", 0.035, None),
    ("dielectric 1", "prepreg", 0.0994, 4.1),
    ("In1.Cu", "copper", 0.0152, None),
    ("dielectric 2", "core", 0.15, 4.6),
    ("In2.Cu", "copper", 0.0152, None),
    ("dielectric 3", "prepreg", 0.1704, 4.4),
    ("In3.Cu", "copper", 0.0152, None),
    ("dielectric 4", "core", 0.15, 4.6),
    ("In4.Cu", "copper", 0.0152, None),
    ("dielectric 5", "prepreg", 0.0994, 4.1),
    ("B.Cu", "copper", 0.035, None),
]
LAYER_USE = [
    ("F.Cu", "signal", "parts (module, connectors, wire pads), short signals, codec fan-out"),
    ("In1.Cu", "power", "solid GND, reference for F.Cu"),
    ("In2.Cu", "signal", "signals: I2S, SDIO, USB under the module"),
    ("In3.Cu", "mixed", "power: VSYS, +3V3, +1V8 islands, slow signals"),
    ("In4.Cu", "power", "solid GND, reference for B.Cu"),
    ("B.Cu", "signal", "parts (codec, power, SD socket), short signals"),
]

RULES = {                       # board minimums = JLCPCB multilayer limits
    "min_clearance": 0.09,
    "min_track_width": 0.09,
    "min_via_diameter": 0.25,
    "min_through_hole_diameter": 0.15,
    "min_via_annular_width": 0.05,
    "min_hole_clearance": 0.2,
    "min_hole_to_hole": 0.2,
    "min_copper_edge_clearance": 0.2,
    "min_connection": 0.09,
}


def netclass(name, prio, track, clearance, via=(0.45, 0.2), dp=(0.2, 0.25), color="rgba(0, 0, 0, 0.000)"):
    return {
        "bus_width": 12, "clearance": clearance, "diff_pair_gap": dp[1], "diff_pair_via_gap": 0.25,
        "diff_pair_width": dp[0], "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
        "name": name, "pcb_color": color, "priority": prio, "schematic_color": "rgba(0, 0, 0, 0.000)",
        "track_width": track, "tuning_profile": "", "via_diameter": via[0], "via_drill": via[1],
        "wire_width": 2,
    }


NETCLASSES = [
    netclass("Default", 2147483647, 0.127, 0.127),
    # 90 ohm pair: 0.13 / 0.15 over 0.1 mm prepreg is a starting value, recompute with the fab's stack-up
    netclass("USB", 0, 0.13, 0.127, dp=(0.13, 0.15), color="rgba(0, 160, 255, 0.800)"),
    netclass("Power", 1, 0.3, 0.127, via=(0.5, 0.25), color="rgba(255, 60, 60, 0.800)"),
    netclass("Switcher", 2, 0.5, 0.15, via=(0.5, 0.25), color="rgba(255, 140, 0, 0.800)"),
    netclass("Analog", 3, 0.15, 0.15, color="rgba(60, 200, 90, 0.800)"),
]
NETCLASS_PATTERNS = [
    ("USB", "*USB_D*"), ("USB", "*RLY_USB*"), ("USB", "*USB_FS_D*"),
    ("Switcher", "Net-(U202-L?)"),
    ("Power", "VSYS"), ("Power", "+3V3"), ("Power", "+1V8"), ("Power", "+3.3VA"),
    ("Power", "*+3V3_SD"), ("Power", "*DVDD_0V9"), ("Power", "Net-(U501-IN)"),
    ("Analog", "*/AIN?"), ("Analog", "*/HP?_?"), ("Analog", "*/SPK_?_?"), ("Analog", "*/FF_?*"),
    ("Analog", "*/FB_?*"), ("Analog", "*/MICBIAS_?"), ("Analog", "*/CM"), ("Analog", "*MIC_AGND*"),
    ("Analog", "Net-(U701-AIN*"), ("Analog", "Net-(U701-REF*"), ("Analog", "Net-(D70?-A1)"),
]


def schematic_sheets():
    """[[uuid, name], ...] as KiCad keeps it in the project file: the root sheet
    (UUID read from the root schematic) and then each sub-sheet symbol."""
    txt = open(C.SCH, encoding="utf-8").read()
    root = re.search(r'^\t\(uuid "([0-9a-f-]+)"\)', txt, re.M).group(1)
    sheets = [[root, "Root"]]
    for m in re.finditer(r'^\t\(sheet\b(.*?)^\t\)', txt, re.M | re.S):
        body = m.group(1)
        uuid = re.search(r'^\t\t\(uuid "([0-9a-f-]+)"\)', body, re.M)
        name = re.search(r'\(property "Sheetname" "([^"]*)"', body)
        if uuid and name:
            sheets.append([uuid.group(1), name.group(1)])
    return sheets


def patch_project():
    with open(C.PRO, encoding="utf-8") as fh:
        pro = json.load(fh)
    ds = pro["board"]["design_settings"]
    ds["rules"].update(RULES)
    ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.45, "drill": 0.2},
                            {"diameter": 0.25, "drill": 0.15}]
    ds["track_widths"] = [0.0, 0.09, 0.127, 0.2, 0.3, 0.5]
    ns = pro["net_settings"]
    ns["classes"] = NETCLASSES
    ns["netclass_patterns"] = [{"netclass": c, "pattern": p} for c, p in NETCLASS_PATTERNS]
    pro["sheets"] = schematic_sheets()
    with open(C.PRO, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(pro, fh, indent=2)
        fh.write("\n")


def stackup_sexpr():
    rows = ['\t\t(stackup',
            '\t\t\t(layer "F.SilkS"\n\t\t\t\t(type "Top Silk Screen")\n\t\t\t)',
            '\t\t\t(layer "F.Paste"\n\t\t\t\t(type "Top Solder Paste")\n\t\t\t)',
            '\t\t\t(layer "F.Mask"\n\t\t\t\t(type "Top Solder Mask")\n\t\t\t\t(thickness 0.01)\n\t\t\t)']
    for name, kind, th, er in STACKUP:
        if kind == "copper":
            rows.append(f'\t\t\t(layer "{name}"\n\t\t\t\t(type "copper")\n\t\t\t\t(thickness {th})\n\t\t\t)')
        else:
            rows.append(f'\t\t\t(layer "{name}"\n\t\t\t\t(type "{kind}")\n\t\t\t\t(thickness {th})\n'
                        f'\t\t\t\t(material "FR4")\n\t\t\t\t(epsilon_r {er})\n\t\t\t\t(loss_tangent 0.02)\n\t\t\t)')
    rows += ['\t\t\t(layer "B.Mask"\n\t\t\t\t(type "Bottom Solder Mask")\n\t\t\t\t(thickness 0.01)\n\t\t\t)',
             '\t\t\t(layer "B.Paste"\n\t\t\t\t(type "Bottom Solder Paste")\n\t\t\t)',
             '\t\t\t(layer "B.SilkS"\n\t\t\t\t(type "Bottom Silk Screen")\n\t\t\t)',
             '\t\t\t(copper_finish "ENIG")', '\t\t\t(dielectric_constraints no)', '\t\t)']
    return "\n".join(rows) + "\n"


def patch_stackup(path):
    """The stack-up table is not reachable from the Python API: edit the file."""
    txt = open(path, encoding="utf-8").read()
    start = txt.find("\t\t(stackup")
    if start >= 0:                       # drop the old table (balanced parentheses)
        depth, i = 0, start + 2
        while True:
            if txt[i] == "(":
                depth += 1
            elif txt[i] == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        end = txt.index("\n", i) + 1
        txt = txt[:start] + txt[end:]
    for key, val in TITLE.items():      # the title block is not in the Python API either
        txt = re.sub(r'(\t\t\(%s )"[^"]*"' % re.escape(key), lambda m: m.group(1) + '"' + val + '"', txt, count=1)
    m = re.search(r"^\t\(setup\n", txt, re.M)
    txt = txt[:m.end()] + stackup_sexpr() + txt[m.end():]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(txt)


_ORG = C.ORIGIN      # page position of the board being drawn


def mm(x, y):
    return pcbnew.VECTOR2I_MM(_ORG[0] + x, _ORG[1] + y)


def add_line(board, layer, x0, y0, x1, y1, width=0.05):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(mm(x0, y0)); s.SetEnd(mm(x1, y1))
    s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(width))
    board.Add(s)


def add_arc(board, layer, x0, y0, xm, ym, x1, y1, width=0.05):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(mm(x0, y0), mm(xm, ym), mm(x1, y1))
    s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(width))
    board.Add(s)


def add_circle(board, layer, x, y, d, width=0.05):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(mm(x, y)); s.SetEnd(mm(x + d / 2, y))
    s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(width))
    board.Add(s)


def add_text(board, layer, x, y, text, size=0.8, justify=pcbnew.GR_TEXT_H_ALIGN_LEFT):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text); t.SetLayer(layer); t.SetPosition(mm(x, y))
    t.SetTextSize(pcbnew.VECTOR2I_MM(size, size)); t.SetTextThickness(pcbnew.FromMM(size * 0.15))
    t.SetHorizJustify(justify)
    board.Add(t)


def add_slot(board, layer, x, y, length, width, angle_deg):
    """Oval cut-out: two half circles joined by two lines."""
    import math
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    h, r = (length - width) / 2, width / 2
    p = lambda s, t: (x + ux * s + vx * t, y + uy * s + vy * t)
    add_line(board, layer, *p(-h, r), *p(h, r))
    add_line(board, layer, *p(-h, -r), *p(h, -r))
    add_arc(board, layer, *p(h, r), *p(h + r, 0), *p(h, -r))
    add_arc(board, layer, *p(-h, -r), *p(-h - r, 0), *p(-h, r))


def draw_sub_r(board):
    """SUB R outline, holes and notes, at C.SUB_R_ORIGIN. Returns a summary line."""
    global _ORG
    if not os.path.exists(C.SUB_R_OUTLINE_JSON):
        return "SUB R: no outline file"
    with open(C.SUB_R_OUTLINE_JSON, encoding="utf-8") as fh:
        o = json.load(fh)
    _ORG = C.SUB_R_ORIGIN
    edge, cmts, dwgs = pcbnew.Edge_Cuts, pcbnew.Cmts_User, pcbnew.Dwgs_User
    for seg in sub_r_path(o["outline"]):
        if seg[0] == "line":
            add_line(board, edge, *seg[1:])
        else:
            add_arc(board, edge, *seg[1:])
    for h in o["holes"]:
        add_circle(board, edge, h["x"], h["y"], h["d"])
        add_circle(board, dwgs, h["x"], h["y"], h["d"] + 2 * HOLE_KEEPOUT, 0.1)
        add_text(board, dwgs, h["x"], h["y"] - h["d"] / 2 - HOLE_KEEPOUT - 0.5, h["name"], 0.6,
                 pcbnew.GR_TEXT_H_ALIGN_CENTER)
    W, H = o["size"]
    notes = [
        "OpenHeadphone SUB R, drop-in for the Sony right-cup board. COMPONENT SIDE as in the photo.",
        f"OUTLINE IS A PHOTO ESTIMATE FROM AN XM3 BOARD: {W} x {H} mm, +-{o['uncertainty_mm']['overall_size']} mm.",
        "The scale is a guess (+-10 %). Do not order before a real XM4 board is measured.",
        "The 45 SUB R footprints are not placed: they are parked in the grid below.",
    ]
    for i, line in enumerate(notes):
        add_text(board, cmts, 0.0, H + 3.0 + i * 1.3, line, 0.8)
    _ORG = C.ORIGIN
    return f"SUB R outline {W} x {H} mm, {len(o['holes'])} holes"


def main():
    drawings_only = "--drawings-only" in sys.argv[1:]
    with open(C.OUTLINE_JSON, encoding="utf-8") as fh:
        o = json.load(fh)
    if not drawings_only:
        patch_project()
    board = pcbnew.LoadBoard(C.PCB)
    board.SetCopperLayerCount(6)
    kinds = {"signal": pcbnew.LT_SIGNAL, "power": pcbnew.LT_POWER, "mixed": pcbnew.LT_MIXED}
    for name, kind, _ in LAYER_USE:
        board.SetLayerType(board.GetLayerID(name), kinds[kind])
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(pcbnew.FromMM(THICKNESS))
    ds.m_HasStackup = True
    ds.m_MinClearance = pcbnew.FromMM(RULES["min_clearance"])
    ds.m_TrackMinWidth = pcbnew.FromMM(RULES["min_track_width"])
    ds.m_ViasMinSize = pcbnew.FromMM(RULES["min_via_diameter"])
    ds.m_MinThroughDrill = pcbnew.FromMM(RULES["min_through_hole_diameter"])
    ds.m_ViasMinAnnularWidth = pcbnew.FromMM(RULES["min_via_annular_width"])
    ds.m_HoleClearance = pcbnew.FromMM(RULES["min_hole_clearance"])
    ds.m_HoleToHoleMin = pcbnew.FromMM(RULES["min_hole_to_hole"])
    ds.m_CopperEdgeClearance = pcbnew.FromMM(RULES["min_copper_edge_clearance"])
    # 6-layer boards at JLCPCB: every via is epoxy filled and capped (via-in-pad)
    ds.m_FillVias = True
    ds.m_CapVias = True

    for d in list(board.GetDrawings()):
        board.Remove(d)

    edge, cmts, dwgs = pcbnew.Edge_Cuts, pcbnew.Cmts_User, pcbnew.Dwgs_User
    for seg in rounded_path(o["outline"]):
        if seg[0] == "line":
            add_line(board, edge, *seg[1:])
        else:
            add_arc(board, edge, *seg[1:])
    for h in o["holes"]:
        if "slot" in h:
            add_slot(board, edge, h["x"], h["y"], h["slot"][0], h["slot"][1], h["slot_angle_deg"])
        else:
            add_circle(board, edge, h["x"], h["y"], h["d"])
        # screw head / boss shoulder allowance, for humans (parts stay outside it)
        add_circle(board, dwgs, h["x"], h["y"], h["d"] + 2 * HOLE_KEEPOUT, 0.1)
        add_text(board, dwgs, h["x"], h["y"] - h["d"] / 2 - HOLE_KEEPOUT - 0.5, h["name"], 0.6,
                 pcbnew.GR_TEXT_H_ALIGN_CENTER)
    W, H = o["size"]
    k = o["stock_features"]["antenna_keepout"]
    for a, b in (((k["x0"], k["y0"]), (k["x1"], k["y0"])), ((k["x1"], k["y0"]), (k["x1"], k["y1"])),
                 ((k["x1"], k["y1"]), (k["x0"], k["y1"])), ((k["x0"], k["y1"]), (k["x0"], k["y0"]))):
        add_line(board, cmts, *a, *b, 0.1)
    add_text(board, cmts, k["x0"] + 0.2, k["y0"] + 0.6, "stock antenna\nkeep-out", 0.5)
    notes = [
        "OpenHeadphone MAIN L, drop-in for Sony WH-1000XM4 MAIN L. TOP VIEW (module side).",
        f"OUTLINE IS A PHOTO ESTIMATE: {W} x {H} mm, +-{o['uncertainty_mm']['overall_size']} mm.",
        "Do not order before a real board is measured. See docs/layout/main-l-layout.md",
        f"6 layers, {THICKNESS} mm, ENIG, filled and capped vias (via-in-pad), no blind/buried vias.",
    ] + [f"{n}: {u}" for n, _, u in LAYER_USE]
    for i, line in enumerate(notes):
        add_text(board, cmts, 0.0, H + 3.0 + i * 1.3, line, 0.8)

    sub_r = draw_sub_r(board)

    pcbnew.SaveBoard(C.PCB, board)
    if not drawings_only:
        patch_stackup(C.PCB)
    print(sub_r)
    print(f"outline {W} x {H} mm, {len(o['holes'])} holes, 6 layers, {THICKNESS} mm")
    C.quiet_exit(0)


TITLE = {
    "title": "OpenHeadphone MAIN L",
    "rev": "A (placement study)",
    "comment 1": "Drop-in for Sony WH-1000XM4 MAIN L. Outline from photos: NOT MEASURED",
    "comment 2": "Licence: CERN-OHL-S-2.0, see LICENSE and NOTICE",
}
HOLE_KEEPOUT = 0.9   # mm of clear ring around each hole (screw head / boss shoulder)

if __name__ == "__main__":
    main()
