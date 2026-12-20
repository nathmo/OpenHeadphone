#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Symbols that tie the two boards together on the root sheet:

  XM4_Relay_14_Mated   relay connector drawn with BOTH sides of every contact: the board
                       side (pins on the right, named B1..B14) and the mating side
                       (pins on the left, named M1..M14).  Both pins of a contact carry
                       the same number and the symbol sets duplicate_pin_numbers_are_jumpers,
                       so KiCad treats them as one node: the cable symbol plugs into the
                       mating side without a T-junction on every wire.  Used for J1
                       (MAIN L) and, mirrored, for J801 (SUB R).
  XM4_Relay_Cable_14   the donor's 14-wire headband cable, W1.  Not on any board and not
                       in the BOM; pins M1..M14 = MAIN L end, S1..S14 = SUB R end.  It is
                       the only thing that joins the nets of the two boards.
  GND_R, VSYS_R        power symbols of the right-cup board.  Ground and the system rail
                       are separate nets on each board (they meet only through W1), so the
                       two boards can share one PCB file without a ratsnest between them.

library_text() returns them as a kicad_symbol_lib; gen_symbols.py merges that
into lib/openheadphone_jlc.kicad_sym.
"""
from gen_syms_power import FONT, prop, pin, symbol, vsys, fmt, RELAY_NAMES

G = 2.54
NOTES = ["system rail, 3.0-4.6 V", "(two wires in parallel)", "", "",
         "USB 2.0 D+, Full-Speed", "USB 2.0 D-", "3.3 V, pull-ups on MAIN", "100 kHz",
         "open drain, low = wake", "right driver, BTL pair", "",
         "right feed-forward mic", "right feedback mic", "return of both mics"]


def relay_mated():
    name = "XM4_Relay_14_Mated"
    p = []
    for i in range(14):
        p.append(pin("passive", 2 * G, -i * G, 180, "B%d" % (i + 1), str(i + 1)))
    for i in range(14):
        p.append(pin("passive", -2 * G, -i * G, 0, "M%d" % (i + 1), str(i + 1)))
    p.append(pin("passive", 2 * G, -14 * G, 180, "MP", "MP"))
    s = symbol(
        name, "J", "Connector_JST:JST_SUR_SM14B-SURS-TF_1x14-1MP_P0.80mm_Horizontal", "",
        "OpenHeadphone relay connector (14 wires through the headband), JST SUR 0.8 mm side "
        "entry. Right pins: board side. Left pins: mating side of the same contacts (same "
        "pin numbers, joined inside the symbol)",
        "connector relay cable", (-G, G / 2, G, -14.5 * G), p,
        (0, 2.54), (0, -39.37), fp_filter="*_1x14-1MP*")
    s = s.replace("(duplicate_pin_numbers_are_jumpers no)", "(duplicate_pin_numbers_are_jumpers yes)")
    return s.replace("(pin_names (offset 1.016))", "(pin_names (offset 1.016) (hide yes))")


def relay_cable():
    name = "XM4_Relay_Cable_14"
    xb = 7 * G                     # half body width
    p, extra = [], ""
    txt = ('\t\t\t(text "%s" (at %s %s 0) (effects (font (size 1 1)) (justify left)))\n')
    for i, nm in enumerate(RELAY_NAMES):
        y = -i * G
        p.append(pin("passive", -xb - G, y, 0, nm, "S%d" % (i + 1)))
        p.append(pin("passive", xb + G, y, 180, nm, "M%d" % (i + 1)))
        extra += txt % (str(i + 1), fmt(-xb + 1.0), fmt(y))
        extra += txt % (nm, fmt(-xb + 4.0), fmt(y))
        if NOTES[i]:
            extra += txt % (NOTES[i], fmt(-xb + 14.0), fmt(y))
    s = symbol(
        name, "W", "", "",
        "Sony WH-1000XM4 relay cable: the donor's 14-wire harness through the headband, "
        "MAIN L (pins M) to SUB R (pins S), wire n to wire n. Donor part: not on a board, "
        "not in the BOM. 1:1 wiring ASSUMED, verify on a real unit",
        "cable harness headband", (-xb, G / 2, xb, -13.5 * G), p,
        (-xb, 4.445, "left"), (-xb, 2.54, "left"), extra=extra)
    s = s.replace("(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)",
                  "(in_bom no)\n\t\t(on_board no)\n\t\t(in_pos_files no)")
    return s.replace("(pin_names (offset 1.016))", "(pin_numbers (hide yes))\n\t\t(pin_names (offset 1.016) (hide yes))")


def gnd_r():
    name = "GND_R"
    s = '\t(symbol "%s"\n\t\t(power global)\n\t\t(pin_numbers (hide yes))\n' % name
    s += "\t\t(pin_names (offset 0) (hide yes))\n"
    s += "\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n"
    s += "\t\t(duplicate_pin_numbers_are_jumpers no)\n"
    s += prop("Reference", "#PWR", 0, -6.35, hide=True)
    s += prop("Value", name, 0, -3.81)
    s += prop("Footprint", "", 0, 0, hide=True)
    s += prop("Datasheet", "", 0, 0, hide=True)
    s += prop("Description", "Power symbol creates a global label with name GND_R (ground of the "
              "SUB R board; meets MAIN L's GND only through relay cable wires 3-4)", 0, 0, hide=True)
    s += prop("ki_keywords", "global power", 0, 0, hide=True)
    s += '\t\t(symbol "%s_0_1"\n' % name
    s += ("\t\t\t(polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) "
          "(xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))\n")
    s += "\t\t)\n"
    s += '\t\t(symbol "%s_1_1"\n' % name
    s += ('\t\t\t(pin power_in line (at 0 0 270) (length 0) (name "" %s) (number "1" %s))\n'
          % (FONT % "", FONT % ""))
    s += "\t\t)\n\t\t(embedded_fonts no)\n\t)\n"
    return s


def vsys_r():
    s = vsys().replace('"VSYS', '"VSYS_R')
    return s.replace("name VSYS (system rail from the charger power path",
                     "name VSYS_R (system rail on the SUB R board, at the charger output; reaches "
                     "MAIN L's VSYS through relay cable wires 1-2")


def library_text():
    out = "(kicad_symbol_lib\n\t(version 20251024)\n\t(generator \"kicad_symbol_editor\")\n"
    out += "\t(generator_version \"10.0\")\n"
    out += relay_mated() + relay_cable() + gnd_r() + vsys_r()
    out += ")\n"
    return out
