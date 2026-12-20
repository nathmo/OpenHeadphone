#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""MAIN L sheet 2, main_power.kicad_sch: "Power, relay cable, buttons".

    python main_power.py [outdir]     preview: writes the sheet alone and runs check.py

build() returns [Sheet]; nothing is written at import time.
Symbols: gen_syms_power.py (merged into the project library by gen_symbols.py).
"""
import sys

import common
from common import C0402, C0603, R0402, SOT23, CAPS, LCSC_R as R_LCSC
import schgen  # noqa: F401
from schgen import Sheet, P
from gen_syms_power import RELAY_OFF

TPAD = common.TP_FP
VSYS = "openheadphone_jlc:VSYS"
C_PART = CAPS


def g(n):
    """n x 2.54 mm"""
    return round(2.54 * n, 4)


def build():
    sch = Sheet("Power, relay cable, buttons", paper="A3", project="OpenHeadphone", number=2,
                rev="A", company="OpenHeadphone",
                comments={1: "MAIN L (left cup) sheet 2 of 7",
                          2: "Donor connector pinouts are ASSUMED: verify on a real unit"})
    sch.file = "main_power.kicad_sch"

    # ------------------------------------------------------------ helpers
    def R(kind, at, val, **kw):
        kw.setdefault("footprint", R0402)
        kw.setdefault("fields", {"LCSC": R_LCSC[val]})
        return getattr(sch, kind)("Device:R", at, value=val, **kw)

    def C(at, val, **kw):
        fp, lcsc = C_PART[val]
        kw.setdefault("footprint", fp)
        kw.setdefault("fields", {"LCSC": lcsc})
        kw.setdefault("to", "GND")
        return sch.shunt("Device:C", at, val.split("/")[0], **kw)

    def TP(at, name, **kw):
        kw.setdefault("ref_at", (0, -7.62, "center"))
        kw.setdefault("value_at", (0, -5.588, "center"))
        return sch.place_at_pin("Connector:TestPoint", pin="1", at=at, ref="TP?", value=name,
                                footprint=TPAD, fields={"LCSC": ""}, **kw)

    def note(x, y, lines, pitch=2.54, **kw):
        for i, s in enumerate(lines):
            sch.text(s, (x, y + i * pitch), **kw)

    # =====================================================================
    # 1. J1 relay cable (row 1, left)
    # =====================================================================
    sch.box("Relay cable entry (J1 is on the root sheet)", 13.97, 13.97, 129.54, 165.1)
    note(15.24, 21.59, [
        "VSYS (3.0-4.6 V, always live), USB, I2C and the wake line arrive from SUB R on J1.",
        "The ports on the left are J1's board-side pins; J1 and the cable are drawn on sheet 1.",
    ])
    px, y1 = g(18), g(14)
    xh = g(44)                                   # column of the ports on the right

    def row(n):
        """Entry point of relay wire n (where J1's pin used to be drawn)."""
        return P(px, y1 + RELAY_OFF[n - 1])

    # --- VSYS entry (J1 pins 1-2, joined on the root sheet): bulk caps right at the connector
    end = sch.wire((g(24), y1), (g(42), y1))
    sch.text("VSYS: from J1 pins 1-2", (g(13), y1 + 0.5), size=1.0)
    C((g(24), y1), "22u")
    C((g(29), y1), "22u")
    TP((g(34), y1), "VSYS")
    sch.pwr_flag((g(38), y1))
    sch.power(VSYS, end)
    # --- USB pair: optional ESD array on the cable side, 0R series provision
    dp, dm = row(5), row(6)
    u11 = sch.place("Power_Protection:TPD4E05U06DQA", ref="U?", value="TPD4E05U06DQAR", x=g(30), y=g(32),
                    footprint="Package_SON:USON-10_2.5x1.0mm_P0.5mm", fields={"LCSC": "C138714"},
                    dnp=True, value_at=(3.81, 12.7, "left"))
    sch.wire((g(23), dp.y), (g(23), u11.pin("1").y), u11.pin("1"))
    sch.wire((g(22), dm.y), (g(22), u11.pin("2").y), u11.pin("2"))
    sch.gnd(sch.stub(u11.pin("3"), 2.54))
    esd_ref = u11.ref
    sch.nc_rest(u11)
    sch.hlabel("RLY_USB_DP", dp, "bidirectional", rot=180)
    sch.hlabel("RLY_USB_DM", dm, "bidirectional", rot=180)
    r = R("series", (g(34), dp.y), "0R", dir="right", side="top")
    sch.wire(dp, r.pin("1"))
    sch.hlabel("USB_DP", sch.wire(r.pin("2"), (xh, dp.y)), "bidirectional", rot=0)
    r = R("series", (g(39), dm.y), "0R", dir="right", side="bottom")
    sch.wire(dm, r.pin("1"))
    sch.hlabel("USB_DM", sch.wire(r.pin("2"), (xh, dm.y)), "bidirectional", rot=0)
    note(g(37), g(29.5), [
        "%s optional (DNP): the USB-C port" % esd_ref,
        "ESD array sits on SUB R. 0R = place",
        "for 22R or a common-mode choke.",
        "A second 0R per line sits at the module",
        "(sheet 3, PHY select): two in series",
        "per line, on purpose.",
        "Full-Speed only over this cable.",
    ], size=1.0, pitch=2.2)
    # --- I2C: 100R series at the cable entry (pull-ups are on the MCU sheet)
    sda, scl = row(7), row(8)
    sch.hlabel("RLY_SDA", sda, "bidirectional", rot=180)
    sch.hlabel("RLY_SCL", scl, "bidirectional", rot=180)
    r = R("series", (g(35), sda.y), "100R", dir="right", side="top")
    sch.wire(sda, r.pin("1"))
    sch.hlabel("I2C_SDA", sch.wire(r.pin("2"), (xh, sda.y)), "bidirectional", rot=0)
    r = R("series", (g(27), scl.y), "100R", dir="right", side="bottom")
    sch.wire(scl, r.pin("1"))
    sch.hlabel("I2C_SCL", sch.wire(r.pin("2"), (xh, scl.y)), "bidirectional", rot=0)
    # --- wake / interrupt line (to the power latch)
    p9 = row(9)
    sch.hlabel("SUB_INT_N", p9, "input", rot=180)
    sch.label("SUB_INT_N", sch.wire(p9, (xh, p9.y)), rot=0)
    TP((g(36), p9.y), "SUB_INT_N", ref_at=(-2.54, -3.302, "right"), value_at=(2.54, -3.302, "left"))
    note(g(19), 123.3, ["Relay wires 10-14 (right driver, right ANC mics) do not pass through this",
                        "sheet: they go from J1 straight to the audio IO sheet."],
         size=1.0, pitch=2.2)
    # --- ground test pads, GND flag (J1 pins 3-4 and its mounting pins are grounded on sheet 1)
    e = P(g(18), y1 + 111.76)
    sch.gnd(e)
    sch.wire(e, (g(31), e.y))
    TP((g(20), e.y), "GND", ref_at=(-1.27, -3.302, "right"), value_at=(1.524, -3.302, "left"))
    TP((g(26), e.y), "GND", ref_at=(-1.27, -3.302, "right"), value_at=(1.524, -3.302, "left"))
    sch.pwr_flag((g(31), e.y), rot=270)
    note(15.24, 158.75, [
        "Connector family (JST SUR 0.8 mm) and 1:1 cable wiring are ASSUMED from photos: verify on a real unit.",
        "Pin 1 = blue wire / 'B' mark end. Bulk on VSYS: 2 x 22 uF here (keep VSYS total under 100 uF, BQ25180).",
    ], size=1.0, pitch=2.2)

    # =====================================================================
    # 2. VSYS ADC divider (row 1, middle)
    # =====================================================================
    sch.box("VSYS voltage sense (option)", 133.35, 13.97, 187.96, 96.52)
    note(134.62, 21.59, ["Fallback battery reading:", "VSYS_ADC = VSYS / 2.",
                         "All three DNP: the divider",
                         "drains 2 uA even when off",
                         "and the MAX17048 gauge on",
                         "SUB R is the normal path."], pitch=2.3)
    n = P(g(57), g(26))
    R("shunt", n, "1M", to=VSYS, dir="up", lead=2.54, dnp=True)
    R("shunt", n, "1M", to="GND", dir="down", lead=2.54, dnp=True)
    sch.wire(n, (g(62), n.y))
    C((g(62), n.y), "100n", lead=2.54, dnp=True)
    sch.hlabel("VSYS_ADC", sch.wire((g(62), n.y), (g(67), n.y)), "output", rot=0)

    # =====================================================================
    # 3. 3V3 buck-boost (row 1, right)
    # =====================================================================
    sch.box("3V3 buck-boost: TPS63802, VSYS 3.0-4.6 V in, 3.31 V out, 2 A", 191.77, 13.97, 388.62, 119.38)
    xc, yc = g(105), g(33)
    u2 = sch.place("openheadphone_jlc:TPS63802DLA", ref="U?", value="TPS63802DLAR", x=xc, y=yc,
                   footprint="openheadphone_jlc:Texas_VSON-HR-10_DLA_2x3mm_P0.5mm",
                   fields={"LCSC": "C2845237"},
                   ref_at=(6.35, 13.97, "left"), value_at=(6.35, 16.51, "left"))
    # input: VSYS rail drawn above so the input cap hangs clear of MODE / EN
    vin = u2.pin("VIN")
    yv = g(22)
    sch.wire(vin, vin.dx(-5.08), (vin.x - 5.08, yv), (g(84), yv))
    sch.power(VSYS, (g(84), yv))
    cin = C((g(91), yv), "10u")
    # MODE from the MCU, default low
    mode = u2.pin("MODE")
    sch.wire(sch.hlabel("BB_MODE", (g(82), mode.y), "input", rot=180), mode)
    R("shunt", (g(88), mode.y), "100k", to="GND", dir="down", lead=2.54)
    # EN comes up from the latch (wire continues into the latch box)
    en = u2.pin("EN")
    x_riser = g(96)
    # inductor across L1 / L2, above the IC
    l1p, l2p = u2.pin("L1"), u2.pin("L2")
    yl = l1p.y - 7.62
    ind = sch.series("Device:L", (l1p.x, yl), "right", lead=1.27, value="470nH",
                     footprint="Inductor_SMD:L_0805_2012Metric", fields={"LCSC": "C5623625",
                     "MPN": "DFE201210U-R47M=P2"}, side="top")
    sch.wire(l1p, (l1p.x, yl))
    sch.wire(ind.pin("2"), (l2p.x, yl), l2p)
    # grounds
    ag, pg_ = u2.pin("AGND"), u2.pin("GND")
    sch.wire(ag, ag.dy(2.54), pg_.dy(2.54), pg_)
    sch.wire((xc, ag.y + 2.54), (xc, ag.y + 5.08))
    sch.gnd((xc, ag.y + 5.08))
    # output rail
    vout, fb, pg = u2.pin("VOUT"), u2.pin("FB"), u2.pin("PG")
    xo = vout.x
    end = sch.wire(vout, (xo + g(37), vout.y))
    sch.power("+3V3", end)
    # feedback divider (closest to the IC)
    xr7 = xo + g(6)
    r7 = R("shunt", (xr7, vout.y), "510k", to=None, dir="down")
    nfb = P(xr7, r7.pin("2").y + 2.54)
    sch.wire(r7.pin("2"), nfb)
    sch.wire(fb, fb.dx(5.08), (fb.x + 5.08, nfb.y), nfb)
    sch.label("BB_FB", (fb.x + 6.35, nfb.y))
    sch.wire(nfb, (xr7 + g(10), nfb.y))
    R("shunt", (xr7 + g(5), nfb.y), "100k", to="GND", dir="down", lead=2.54)
    R("shunt", (xr7 + g(10), nfb.y), "1M", to="GND", dir="down", lead=2.54)
    # output caps, test pad
    co1 = C((xo + g(23), vout.y), "22u")
    co2 = C((xo + g(28), vout.y), "22u")
    TP((xo + g(33), vout.y), "+3V3")
    # power good: pull-up + test pad only
    R("shunt", (pg.x + g(4), pg.y), "100k", to="+3V3", dir="up", side="left")
    sch.wire(pg, (pg.x + g(10), pg.y))
    TP((pg.x + g(10), pg.y), "BB_PG")
    sch.label("BB_PG", (pg.x + g(5), pg.y))
    note(193.04, 21.59, [
        "Runs while PWR_EN (from the power latch below) is high. VOUT = 0.5 V x (1 + 510k / (100k || 1M)) = 3.31 V. PG: test pad only.",
        "BB_MODE low = power-save (PFM at light load), high = forced PWM (firmware sets it while ANC runs, to keep ripple out of the audio band).",
        "Inductor 0.37-0.57 uH effective. Layout: %s at the VIN / GND pins, %s and %s at the VOUT / GND pins, AGND and GND joined at the pad."
        % (cin.ref, co1.ref, co2.ref),
        "Place this block away from the codec and the antenna.",
    ], size=1.0, pitch=2.2)

    # =====================================================================
    # 4. J2 KEY flex (row 2, left)
    # =====================================================================
    sch.box("J2: KEY flex (power + CUSTOM buttons, status LEDs)", 13.97, 168.91, 129.54, 284.48)
    y1 = g(71)
    j2 = sch.place_at_pin("openheadphone_jlc:XM4_KEY_FPC_10", pin="1", at=(px, y1), ref="J2",
                          value=common.FFC_MPN[10], footprint=common.ffc(10),
                          fields={"LCSC": common.FFC_LCSC[10]})
    q = j2.pin("1")
    sch.wire(q, q.dx(5.08), q.off(5.08, 5.08))
    sch.gnd(q.off(5.08, 5.08))
    # power button -> latch
    q = j2.pin("2")
    sch.label("PWR_BTN_N", sch.wire(q, (xh, q.y)), rot=0)
    C((g(27), q.y), "100n")
    sch.text("to the power latch", (g(34), q.y + 3.0))
    # CUSTOM button -> MCU
    q = j2.pin("3")
    sch.hlabel("BTN_CUSTOM_N", sch.wire(q, (xh, q.y)), "output", rot=0)
    C((g(27), q.y), "100n")
    R("shunt", (g(36), q.y), "100k", to="+3V3", dir="up")
    # LEDs
    q = j2.pin("4")
    r = R("series", (g(27), q.y), "100R", dir="right", side="top")
    sch.wire(q, r.pin("1"))
    sch.hlabel("LED_BLUE", sch.wire(r.pin("2"), (xh, q.y)), "input", rot=0)
    q = j2.pin("5")
    r = R("series", (g(34), q.y), "470R", dir="right", side="bottom")
    sch.wire(q, r.pin("1"))
    sch.hlabel("LED_RED", sch.wire(r.pin("2"), (xh, q.y)), "input", rot=0)
    q = j2.pin("6")
    sch.wire(q, q.dx(7.62), q.off(7.62, 2.54))
    sch.gnd(q.off(7.62, 2.54))
    for k in ("7", "8", "9", "10"):
        sch.no_connect(j2.pin(k))
    e = sch.stub(j2.pin("MP"), 2.54)
    sch.gnd(e)
    note(g(25), g(100.5), [
        "On the donor KEY flex (not on this board):",
        "power switch pin 2 to GND, CUSTOM switch pin 3 to GND,",
        "blue LED pin 4 (A), red LED pin 5 (A), cathodes pin 6.",
        "PINOUT ASSUMED from photos: buzz out the flex first.",
        "FPC contact side and lock type unverified.",
        "LED current about (3.3 V - Vf) / R: blue 3-5 mA, red 3 mA.",
    ], size=1.0, pitch=2.2)

    # =====================================================================
    # 5. Soft power latch (row 2, middle)
    # =====================================================================
    sch.box("Soft power latch", 133.35, 168.91, 288.29, 284.48)
    sch.text("Button or SUB_INT_N starts the 3V3 rail, PWR_HOLD keeps it on. Off: leakage only, no DC path.",
             (134.62, 176.53), size=1.0)
    xl = g(63)                       # ports on the left edge
    xd = g(75)                       # diode column
    ys1, yb, yk, yi, ys2, yh = g(76), g(81), g(86), g(91), g(98), g(103)
    yen = g(90)
    # D1: power button.  common cathode = button line, A1 -> KICK_N, A2 -> MCU sense
    d1 = sch.place_at_pin("Diode:BAT54C", pin="3", at=(xd - 5.08, yb), rot=270, mirror="x", ref="D?",
                          value="BAT54C", footprint=SOT23, fields={"LCSC": "C14308"}, side="right")
    assert d1.pin("2").y < d1.pin("1").y and abs(d1.pin("1").x - xd) < 1e-6
    sch.label("PWR_BTN_N", sch.wire(d1.pin("3"), (xl, yb)), rot=180)
    sch.hlabel("BTN_PWR_SENSE", sch.wire(d1.pin("2"), (xd, ys1), (xl, ys1)), "output", rot=180)
    R("shunt", (g(70), ys1), "100k", to="+3V3", dir="up")
    # D2: SUB R wake / interrupt
    d2 = sch.place_at_pin("Diode:BAT54C", pin="3", at=(xd - 5.08, yi), rot=270, ref="D?",
                          value="BAT54C", footprint=SOT23, fields={"LCSC": "C14308"}, side="right")
    assert d2.pin("1").y < d2.pin("2").y
    sch.label("SUB_INT_N", sch.wire(d2.pin("3"), (xl, yi)), rot=180)
    C((g(68), yi), "1n", dnp=True)
    sch.hlabel("SUB_INT_SENSE", sch.wire(d2.pin("2"), (xd, ys2), (xl, ys2)), "output", rot=180)
    sch.wire((xd, ys2), (g(81), ys2))
    R("shunt", (g(81), ys2), "100k", to="+3V3", dir="up")
    # KICK_N: either source pulls the P-FET gate low
    sch.wire(d1.pin("1"), d2.pin("1"))
    q1 = sch.place("Transistor_FET:AO3401A", ref="Q?", value="AO3401A", x=g(91), y=yk, mirror="x",
                   footprint=SOT23, fields={"LCSC": "C15127"},
                   ref_at=(-1.27, 4.445, "right"), value_at=(-1.27, 6.985, "right"))
    gate, src, drn = q1.pin("G"), q1.pin("S"), q1.pin("D")
    assert src.y < drn.y
    sch.wire((xd, yk), gate)
    sch.label("KICK_N", (g(77), yk))
    r1 = R("series", (g(84), yk), "100k", dir="up")
    top = sch.wire(src, (src.x, r1.pin("2").y))
    sch.wire(r1.pin("2"), top)
    sch.power(VSYS, sch.wire(top, top.dy(-2.54)))
    # PWR_EN node: Q1 from above, PWR_HOLD diode from below
    node = P(drn.x, yen)
    sch.wire(drn, node)
    d3 = sch.series("Device:D_Schottky", node, "down", lead=2.54, value="BAT54WS",
                    footprint="Diode_SMD:D_SOD-323", fields={"LCSC": "C3040452"}, ref="D?")
    assert d3.pin("K").y < d3.pin("A").y
    r5 = R("series", (g(70), yh), "1k", dir="right", side="top")
    sch.wire(d3.pin("A"), (node.x, yh), r5.pin("2"))
    sch.wire(sch.hlabel("PWR_HOLD", (xl, yh), "input", rot=180), r5.pin("1"))
    xe = node.x + g(19)
    sch.wire(node, (xe, yen))
    sch.label("PWR_EN", (node.x + 1.27, yen))
    rpd = R("shunt", (node.x + g(9), yen), "100k", to="GND", dir="down")
    cen = C((node.x + g(14), yen), "10u/0603")
    TP((xe, yen), "PWR_EN")
    # riser to the buck-boost EN pin
    sch.wire((x_riser, yen), (x_riser, en.y), en)
    sch.text("PWR_EN to %s EN" % u2.ref, (x_riser + 1.0, 150.0))
    note(134.62, 269.5, [
        "Off: KICK_N sits at VSYS through %s (100k), %s off, PWR_EN held low by %s (100k). No DC path: only leakage flows (Schottkys into the dead 3V3 rail, FETs), well under" % (r1.ref, q1.ref, rpd.ref),
        "1 uA typ at 25 C. 100k, not 1M, on purpose: the board must not start itself when hot. It takes about 5 uA of leakage on KICK_N (or 4 uA through %s) to do that." % q1.ref,
        "Start: power button (J2) or SUB_INT_N low (USB plugged in on SUB R: 1 s pulse) pulls KICK_N low through a Schottky; %s charges %s, PWR_EN = VSYS, 3V3 starts." % (q1.ref, cen.ref),
        "First connection of VSYS also starts the board once (the 100n on the button line charges through %s): firmware then powers off if no button / USB is seen." % r1.ref,
        "Hold: firmware must drive PWR_HOLD high within 0.3 s of start (%s x %s = 0.5 to 1 s, EN threshold about 1.0 V), so do it first thing. The *_SENSE lines let the" % (cen.ref, rpd.ref),
        "MCU read the same two sources (low = active, about 0.3 V). Off: firmware waits for button release, drives PWR_HOLD low; PWR_EN decays in about 0.5 s. While the button",
        "or SUB_INT_N is low the board cannot switch off. No hardware long-press reset: a hung firmware with PWR_HOLD high is only cleared by the charger watchdog (40 s).",
    ], size=1.0, pitch=2.2)

    # =====================================================================
    # 6. notes (row 2, right)
    # =====================================================================
    sch.box("Notes", 292.1, 168.91, 406.4, 238.76)
    note(293.37, 176.53, [
        "Power tree: battery + charger (BQ25180 power path) are on SUB R.",
        "VSYS arrives on J1 pins 1-2, is always live, and feeds only the buck-boost",
        "(shutdown 45 nA typ) and the latch on this board.",
        "+3V3 feeds the ESP32-S31 module, microSD switch, LEDs,",
        "I2C pull-ups, the ES7243E and the 1.8 V audio LDO (codec sheet).",
        "",
        "Sequence: PWR_EN high -> +3V3 soft start -> module EN RC (MCU",
        "sheet) -> firmware raises PWR_HOLD, then AUD_1V8_EN.",
        "",
        "Rails with their PWR_FLAG on this sheet: VSYS, GND (fed by J1, sheet 1).",
        "+3V3 is driven by the TPS63802 VOUT (power output): no flag needed.",
        "",
        "Test pads: VSYS, GND x2, +3V3, PWR_EN, SUB_INT_N, BB_PG.",
        "Relay cable loop resistance is unknown (0.2-0.5 ohm expected):",
        "a 0.9 A burst drops up to 0.45 V, hence buck-boost + local bulk.",
    ], pitch=2.54)
    return [sch]


if __name__ == "__main__":
    common.preview(build(), sys.argv[1] if len(sys.argv) > 1 else None)
