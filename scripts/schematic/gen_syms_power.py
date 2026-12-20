#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Symbols of MAIN L sheet 2 (power): TPS63802DLA, VSYS (power symbol),
XM4_KEY_FPC_10 (J2).  RELAY_OFF / RELAY_NAMES describe
the relay cable entry of the sheet (the connector itself, J1, is on the root sheet:
gen_syms_link.py).

library_text() returns them as a kicad_symbol_lib; gen_symbols.py merges that
into lib/openheadphone_jlc.kicad_sym.
"""

FONT = "(effects (font (size 1.27 1.27))%s)"


def prop(name, value, x, y, hide=False, just=None):
    j = " (justify %s)" % just if just else ""
    h = " (hide yes)" if hide else ""
    return '\t\t(property "%s" "%s" (at %s %s 0) (show_name no) (do_not_autoplace no)%s %s)\n' % (
        name, value.replace('"', '\\"'), fmt(x), fmt(y), h, FONT % j)


def fmt(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def pin(etype, x, y, ang, name, num, length=2.54):
    return ('\t\t\t(pin %s line (at %s %s %d) (length %s) (name "%s" %s) (number "%s" %s))\n'
            % (etype, fmt(x), fmt(y), ang, fmt(length), name, FONT % "", num, FONT % ""))


def rect(x1, y1, x2, y2):
    return ('\t\t\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type default)) '
            '(fill (type background)))\n' % (fmt(x1), fmt(y1), fmt(x2), fmt(y2)))


def symbol(name, ref, footprint, datasheet, descr, keywords, body, pins, ref_at, val_at,
           fp_filter=None, pin_name_offset=1.016, extra=""):
    s = '\t(symbol "%s"\n' % name
    s += "\t\t(pin_names (offset %s))\n" % fmt(pin_name_offset)
    s += "\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n"
    s += "\t\t(duplicate_pin_numbers_are_jumpers no)\n"
    s += prop("Reference", ref, ref_at[0], ref_at[1], just=ref_at[2] if len(ref_at) > 2 else None)
    s += prop("Value", name, val_at[0], val_at[1], just=val_at[2] if len(val_at) > 2 else None)
    s += prop("Footprint", footprint, 0, 0, hide=True)
    s += prop("Datasheet", datasheet, 0, 0, hide=True)
    s += prop("Description", descr, 0, 0, hide=True)
    s += prop("ki_keywords", keywords, 0, 0, hide=True)
    if fp_filter:
        s += prop("ki_fp_filters", fp_filter, 0, 0, hide=True)
    s += '\t\t(symbol "%s_0_1"\n%s%s\t\t)\n' % (name, rect(*body), extra)
    s += '\t\t(symbol "%s_1_1"\n%s\t\t)\n' % (name, "".join(pins))
    s += "\t\t(embedded_fonts no)\n\t)\n"
    return s


def tps63802():
    # body 20.32 x 20.32, inputs left, outputs right, inductor on top, grounds at the bottom
    p = [
        pin("power_in", -12.7, 5.08, 0, "VIN", "10"),
        pin("input", -12.7, 0, 0, "MODE", "2"),
        pin("input", -12.7, -5.08, 0, "EN", "1"),
        pin("open_collector", 12.7, 5.08, 180, "PG", "5"),
        pin("power_out", 12.7, 0, 180, "VOUT", "6"),
        pin("input", 12.7, -5.08, 180, "FB", "4"),
        pin("passive", -5.08, 12.7, 270, "L1", "9"),
        pin("passive", 5.08, 12.7, 270, "L2", "7"),
        pin("power_in", -2.54, -12.7, 90, "AGND", "3"),
        pin("power_in", 2.54, -12.7, 90, "GND", "8"),
    ]
    return symbol(
        "TPS63802DLA", "U", "openheadphone_jlc:Texas_VSON-HR-10_DLA_2x3mm_P0.5mm",
        "https://www.ti.com/lit/ds/symlink/tps63802.pdf",
        "2 A buck-boost converter, VIN 1.3-5.5 V, adjustable VOUT 1.8-5.2 V, 11 uA Iq, "
        "PFM / forced PWM select, VSON-HR-10 2x3 mm (DLA)",
        "buck-boost DC-DC switching regulator TI", (-10.16, 10.16, 10.16, -10.16), p,
        (-10.16, 13.97, "right"), (10.16, 13.97, "left"), fp_filter="*VSON*HR*10*DLA*")


def connector(name, offsets, names, descr, footprint, fp_filter, body_w):
    """Single-row connector, pins on the RIGHT, named by function.  offsets: mm below pin 1."""
    xr = 7.62                      # body right edge
    xl = xr - body_w
    last = offsets[-1]
    p = []
    for i, (off, nm) in enumerate(zip(offsets, names)):
        p.append(pin("passive", xr + 2.54, -off, 180, nm, str(i + 1)))
    ybot = -(last + 5.08)
    p.append(pin("passive", 0, ybot - 2.54, 90, "MP", "MP"))
    return symbol(name, "J", footprint, "", descr, "connector", (xl, 2.54, xr, ybot), p,
                  (xl, 6.35, "left"), (xl, 3.81, "left"), fp_filter=fp_filter)


def vsys():
    s = '\t(symbol "VSYS"\n\t\t(power global)\n\t\t(pin_numbers (hide yes))\n'
    s += "\t\t(pin_names (offset 0) (hide yes))\n"
    s += "\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n"
    s += "\t\t(duplicate_pin_numbers_are_jumpers no)\n"
    s += prop("Reference", "#PWR", 0, -3.81, hide=True)
    s += prop("Value", "VSYS", 0, 3.556)
    s += prop("Footprint", "", 0, 0, hide=True)
    s += prop("Datasheet", "", 0, 0, hide=True)
    s += prop("Description", 'Power symbol creates a global label with name VSYS '
              "(system rail from the charger power path, 3.0-4.6 V, always live)", 0, 0, hide=True)
    s += prop("ki_keywords", "global power", 0, 0, hide=True)
    ln = ("\t\t\t(polyline (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) "
          "(fill (type none)))\n")
    s += '\t\t(symbol "VSYS_0_1"\n'
    s += ln % ("-0.762", "1.27", "0", "2.54")
    s += ln % ("0", "2.54", "0.762", "1.27")
    s += ln % ("0", "0", "0", "2.54")
    s += "\t\t)\n"
    s += '\t\t(symbol "VSYS_1_1"\n'
    s += ('\t\t\t(pin power_in line (at 0 0 90) (length 0) (name "" %s) (number "1" %s))\n'
          % (FONT % "", FONT % ""))
    s += "\t\t)\n\t\t(embedded_fonts no)\n\t)\n"
    return s


# relay cable entry on the power sheet: row offsets (mm below row 1) of the 14 wires,
# grouped by function with gaps so that the entry parts of each group fit at the port
RELAY_OFF = [0, 2.54, 10.16, 12.7, 22.86, 27.94, 71.12, 76.2, 83.82, 91.44, 93.98, 96.52, 99.06, 101.6]
RELAY_NAMES = ["VSYS", "VSYS", "GND", "GND", "USB_DP", "USB_DM", "I2C_SDA", "I2C_SCL",
               "SUB_INT_N", "SPK_R+", "SPK_R-", "FF_R", "FB_R", "MIC_AGND_R"]
KEY_OFF = [0, 15.24, 35.56, 55.88, 63.5, 71.12, 73.66, 76.2, 78.74, 81.28]
KEY_NAMES = ["GND", "PWR_BTN_N", "BTN_CUSTOM_N", "LED_BLUE_A", "LED_RED_A", "LED_K",
             "NC7", "NC8", "NC9", "NC10"]


def library_text():
    out = "(kicad_symbol_lib\n\t(version 20251024)\n\t(generator \"kicad_symbol_editor\")\n"
    out += "\t(generator_version \"10.0\")\n"
    out += tps63802()
    out += vsys()
    out += connector(
        "XM4_KEY_FPC_10", KEY_OFF, KEY_NAMES,
        "Sony WH-1000XM4 KEY flex (power + CUSTOM buttons, 2 LEDs), 10 pin 0.5 mm FPC. "
        "Pin functions ASSUMED, verify on a real unit",
        "openheadphone_jlc:JUSHUO_AFC01-S10FCA-00_1x10-1MP_P0.50mm_Horizontal",
        "*_1x10-1MP*", 20.32)
    out += ")\n"
    return out
