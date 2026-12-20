#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""MAIN L sheet 3, main_mcu.kicad_sch: "ESP32-S31 module".

    python main_mcu.py [outdir]       preview: writes the sheet alone and runs check.py

build() returns [mcu_sheet]; nothing is written at import time.

Page plan (A3): module in the middle.  Left pins fan out to: EN/reset, USB, UART pads,
32 kHz crystal (above the pin rows, in pin order so nothing crosses), the sheet-2 ports,
the I2C bus with its pull-ups, the proximity flex J4 (1.8 V I2C from sheet 5) and the
spare pad array.
Right pins go straight (SD) or through one staircase to four boxes of hierarchical
labels, one per destination sheet.
"""
import sys

import common
from common import C0402, C0603, R0402, TP_FP, PAD_FP
import schgen  # noqa: F401
from schgen import Sheet, P

FFC6_FP = common.ffc(6)
LCSC = dict(common.LCSC_R)
LCSC.update(common.LCSC_C)

G = 2.54


def R(sch, fn, at, value, **kw):
    kw.setdefault("footprint", R0402)
    kw.setdefault("fields", {"LCSC": LCSC.get(value, "")})
    return getattr(sch, fn)("Device:R", at, value=value, **kw)


def C(sch, fn, at, value, lcsc=None, **kw):
    kw.setdefault("footprint", C0402)
    kw.setdefault("fields", {"LCSC": LCSC.get(value, "") if lcsc is None else lcsc})
    return getattr(sch, fn)("Device:C", at, value=value, **kw)


_TP_ROT = {}


def tp(sch, at, value, body="left", stack=False, ref="TP?", footprint=TP_FP):
    """Test pad whose pin sits on `at`.  body: where the pad symbol lies relative to
    the pin (left | right | up).  Reference and net name are written on one line
    beside the pad (or stacked when stack=True)."""
    want = {"left": (1, 0), "right": (-1, 0), "up": (0, 1), "down": (0, -1)}[body]
    if body not in _TP_ROT:
        for rot in (0, 90, 180, 270):
            probe = sch.place("Connector:TestPoint", ref="TPX", x=0, y=0, rot=rot)
            d = probe.pin("1").dir
            sch.parts.remove(probe)
            if (int(d[0]), int(d[1])) == want:
                _TP_ROT[body] = rot
                break
    t = sch.place_at_pin("Connector:TestPoint", "1", at, rot=_TP_ROT[body], ref=ref,
                         value=value, footprint=footprint, fields={"LCSC": ""})
    ox, oy = at[0] - t.x, at[1] - t.y
    if body == "up":
        t.set_field_pos("Value", ox + 2.0, oy - 4.4, "left")
        t.set_field_pos("Reference", ox + 2.0, oy - 2.4, "left")
        return t
    if body == "down":
        t.set_field_pos("Reference", ox + 2.0, oy + 2.4, "left")
        t.set_field_pos("Value", ox + 2.0, oy + 4.4, "left")
        return t
    s = -1 if body == "left" else 1
    just = "right" if body == "left" else "left"
    x0 = s * 4.2
    if stack:
        t.set_field_pos("Value", ox + x0, oy - 1.1, just)
        t.set_field_pos("Reference", ox + x0, oy + 1.1, just)
    else:
        t.set_field_pos("Value", ox + x0, oy, just)
        t.set_field_pos("Reference", ox + x0 + s * (len(value) * 1.2 + 1.6), oy, just)
    return t


def notes(sch, x, y, lines, pitch=2.3):
    for i, s in enumerate(lines):
        sch.text(s, (x, y + i * pitch))


def build_mcu():
    sch = Sheet("ESP32-S31 module", paper="A3", project="OpenHeadphone", number=3, rev="A")
    sch.file = "main_mcu.kicad_sch"
    W = sch.wire

    X0, Y0 = 231.14, 165.1
    u = sch.place("openheadphone_jlc:ESP32-S31-WROOM-1", ref="U?", x=X0, y=Y0,
                  fields={"LCSC": ""})
    pin = u.pin
    XL = pin("EN").x          # 213.36, left pin column
    XP = pin("IO20").x        # 248.92, right pin column

    # =====================================================================
    # Supply: decoupling right at pad 2, ground
    # =====================================================================
    sch.box("3V3 supply (pad 2)", 222.25, 81.28, 287.02, 118.11)
    notes(sch, 223.52, 89.3, ["Caps at the pad. Peak 375 mA (Wi-Fi TX),",
                             "rail must be up >= 1 ms before EN rises."])
    rail = sch.stub(pin("3V3"), 15.24)
    sch.power("+3V3", rail)
    sch.decouple(rail, [("100n", C0402, {"LCSC": LCSC["100n"]}),
                        ("22u", C0603, {"LCSC": LCSC["22u"]}),
                        ("10u", C0402, {"LCSC": LCSC["10u"]})],
                 side="right", dist=12.7, pitch=12.7)
    sch.gnd(sch.stub(pin("GND"), G))

    # =====================================================================
    # LEFT SIDE, upper pins leave upwards in pin order (staircase)
    # =====================================================================
    # ---- EN: RC delay + reset pads --------------------------------------
    sch.box("EN: reset RC + pads", 132.08, 25.4, 190.5, 73.66)
    notes(sch, 133.35, 33.4, ["10k x 1u = 10 ms. Short TP_EN to the GND",
                             "pad to reset. Values UNVERIFIED (DS: TBD)."])
    yEN = 55.88
    W(pin("EN"), P(XL - 2 * G, pin("EN").y), P(XL - 2 * G, yEN), P(152.4, yEN))
    R(sch, "shunt", P(177.8, yEN), "10k", to="+3V3", dir="up", side="right")
    C(sch, "shunt", P(165.1, yEN), "1u", side="right")
    tp(sch, P(152.4, yEN), "EN")
    g = tp(sch, P(152.4, 66.04), "GND")
    sch.gnd(W(g.pin("1"), P(157.48, 66.04)))

    # ---- USB: HS pair to the relay cable, FS PHY as option --------------
    sch.box("To sheet 2: USB pair of the relay cable", 15.24, 27.94, 124.46, 111.76)
    HXL = 38.1
    yDP, yDM, yFDP, yFDM = 63.5, 88.9, 50.8, 106.68
    xN, xR = 60.96, 81.28
    # module -> lanes -> fan apart
    W(pin("USB_D+"), P(XL - 3 * G, pin("USB_D+").y), P(XL - 3 * G, 76.2),
      P(119.38, 76.2), P(119.38, yDP), P(xR + 7.62, yDP))
    W(pin("USB_D-"), P(XL - 4 * G, pin("USB_D-").y), P(XL - 4 * G, 78.74),
      P(116.84, 78.74), P(116.84, yDM), P(xR + 7.62, yDM))
    hs, fsr = [], []
    for y, yf, hl, fs, io in ((yDP, yFDP, "USB_DP", "USB_FS_DP", "IO34"),
                              (yDM, yFDM, "USB_DM", "USB_FS_DM", "IO33")):
        r = R(sch, "series", P(xR + 7.62, y), "0R", dir="left")
        W(r.pin("2"), P(HXL, y))
        sch.hlabel(hl, P(HXL, y), "bidirectional", rot=180)
        hs.append(r.ref)
        C(sch, "shunt", P(104.14, y), "TBD", lcsc="", dnp=True, side="right")
        rf = R(sch, "series", P(xR, yf), "0R", dir="right", dnp=True)
        fsr.append(rf.ref)
        W(P(xN, y), P(xN, yf), rf.pin("1"))
        end = W(rf.pin("2"), P(109.22, yf))
        sch.label(fs, P(xR + 10.16, yf))
        tp(sch, end, io, body="up")
    sch.text("HS", (xR + 9.5, yDP - 1.0))
    sch.text("HS", (xR + 9.5, yDM - 1.0))
    notes(sch, 16.51, 36.0, [
        "Default: %s/%s fitted = High-Speed OTG PHY (pads 55/54) drives the cable." % tuple(hs),
        "Option: move the two 0R to %s/%s = Full-Speed USB-Serial-JTAG PHY" % tuple(fsr),
        "(IO34/IO33). Never fit all four. Keep the four parts within 3 mm.",
        "Sheet 2 has one more 0R per line at the relay connector (place for 22R or a",
        "choke): two 0R in series per line, on purpose.",
    ])

    # ---- UART0 pads -------------------------------------------------------
    sch.box("UART0 pads", 144.78, 81.28, 190.5, 109.22)
    notes(sch, 146.05, 89.3, ["Boot log + fallback flashing"])
    yRX, yTX = 93.98, 99.06
    W(pin("RXD0"), P(XL - 5 * G, pin("RXD0").y), P(XL - 5 * G, yRX), P(172.72, yRX))
    W(pin("TXD0"), P(XL - 6 * G, pin("TXD0").y), P(XL - 6 * G, yTX), P(172.72, yTX))
    tp(sch, P(172.72, yRX), "RX0 (in)")
    tp(sch, P(172.72, yTX), "TX0 (out)")
    g = tp(sch, P(172.72, 104.14), "GND")
    sch.gnd(W(g.pin("1"), P(180.34, 104.14)))

    # ---- 32.768 kHz crystal ----------------------------------------------
    sch.box("32.768 kHz crystal (LP clock)", 127.0, 111.76, 190.5, 144.78)
    notes(sch, 128.27, 119.8, ["CL 12.5 pF, 2 x 15 pF; 0R links isolate IO0/IO1"])
    yT, yU = 129.54, 142.24
    xA, xB = 172.72, 152.4
    r33 = R(sch, "series", P(185.42, yT), "0R", dir="left")
    W(pin("IO0"), P(XL - 7 * G, pin("IO0").y), P(XL - 7 * G, yT), r33.pin("1"))
    y1 = sch.place_at_pin("Device:Crystal", "1", P(158.75, yT), ref="Y?", value="32.768kHz",
                          footprint="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
                          fields={"LCSC": "C32346"})
    W(r33.pin("2"), y1.pin("2"))
    r34 = R(sch, "series", P(137.16, yT), "0R", dir="right")
    W(r34.pin("2"), y1.pin("1"))
    W(pin("IO1"), P(XL - 8 * G, pin("IO1").y), P(XL - 8 * G, yU), P(132.08, yU),
      P(132.08, yT), r34.pin("1"))
    C(sch, "shunt", P(xA, yT), "15p", side="right")
    C(sch, "shunt", P(xB, yT), "15p", side="left")

    # =====================================================================
    # LEFT SIDE, straight lanes: sheet-2 ports, I2C, proximity interrupt
    # =====================================================================
    sch.box("To sheet 2: latch + buttons", 15.24, 137.16, 68.58, 160.02)
    notes(sch, 16.51, 145.2, ["LP pads: wake from deep sleep"])
    for name, io, shape in (("BTN_PWR_SENSE", "IO2", "input"), ("BTN_CUSTOM_N", "IO3", "input"),
                            ("SUB_INT_SENSE", "IO4", "input"), ("PWR_HOLD", "IO5", "output")):
        W(pin(io), P(HXL, pin(io).y))
        sch.hlabel(name, P(HXL, pin(io).y), shape, rot=180)

    # ---- I2C bus ----------------------------------------------------------
    sch.box("I2C bus (sheets 2, 5, 7): pull-ups", 15.24, 167.64, 101.6, 200.66)
    notes(sch, 16.51, 175.7, ["The only pull-ups on the bus:", "2.2k to +3V3, 100 kHz.",
                             "IO6/IO7 = LP_I2C pads."])
    ySCL, ySDA = 190.5, 195.58
    xINT = 147.32                                    # IO8 lane down to the J4 level shifter
    W(pin("IO6"), P(93.98, pin("IO6").y), P(93.98, ySCL), P(HXL, ySCL))
    W(pin("IO7"), P(96.52, pin("IO7").y), P(96.52, ySDA), P(HXL, ySDA))
    sch.hlabel("I2C_SCL", P(HXL, ySCL), "bidirectional", rot=180)
    sch.hlabel("I2C_SDA", P(HXL, ySDA), "bidirectional", rot=180)
    R(sch, "shunt", P(78.74, ySCL), "2.2k", to="+3V3", dir="up", lead=2.54, side="right")
    R(sch, "shunt", P(63.5, ySDA), "2.2k", to="+3V3", dir="up", lead=7.62, side="left")
    sch.text("SCL", (139.7, pin("IO6").y - 0.5))
    sch.text("SDA", (147.32, pin("IO7").y - 0.5))
    sch.label("PROX_INT_N", P(149.86, pin("IO8").y))

    # ---- J4 proximity sensor flex ----------------------------------------
    sch.box("J4: proximity sensor flex (6-pin FFC), 1.8 V", 15.24, 203.2, 149.86, 281.94)
    y0 = 241.3                                  # J4 pin 1 row
    T1, T3, T4, T5, T6 = 231.14, 256.54, 264.16, 271.78, 279.4
    j4 = sch.place("openheadphone_jlc:FFC_01x06_MountingPin", ref="J4",
                   value=common.FFC_MPN[6], footprint=FFC6_FP, x=25.4, y=y0 + 2 * G,
                   mirror="y", fields={"LCSC": common.FFC_LCSC[6]},
                   ref_at=(-2.5, -11.4, "left"), value_at=(-8.9, 22.1, "left"))
    sch.gnd(sch.stub(j4.pin("MP"), G))
    # pin 1 VDD: up to the supply row, caps at the pin, 0R to +1V8 (fitted) or +3V3 (DNP)
    W(j4.pin("1"), P(35.56, y0), P(35.56, T1), P(96.52, T1))
    sch.label("PROX_VDD", P(66.04, T1))
    C(sch, "shunt", P(48.26, T1), "100n", side="right")
    C(sch, "shunt", P(60.96, T1), "1u", side="right")
    rv18 = R(sch, "shunt", P(83.82, T1), "0R", to="+1V8", dir="up", side="right")
    rv33 = R(sch, "shunt", P(96.52, T1), "0R", to="+3V3", dir="up", side="right", dnp=True)
    # pin 2 GND
    sch.gnd(W(j4.pin("2"), P(48.26, j4.pin("2").y)))
    # pin 3 SDA, pin 4 SCL through removable 0R links to the 1.8 V side of the level
    # shifter on sheet 5 (same bus as the codec)
    links = []
    for p, ch, T, name, port in (("3", 43.18, T3, "PROX_SDA", "I2C_1V8_SDA"),
                                 ("4", 40.64, T4, "PROX_SCL", "I2C_1V8_SCL")):
        r = R(sch, "series", P(76.2, T), "0R", dir="left")
        links.append(r.ref)
        sch.hlabel(port, W(r.pin("1"), P(81.28, T)), "bidirectional", rot=0)
        W(r.pin("2"), P(ch, T), P(ch, j4.pin(p).y), j4.pin(p))
        sch.label(name, P(45.72, T))
    # pin 5 interrupt, open drain, 1.8 V -> 3.3 V through one N-FET (gate on +1V8)
    q = sch.place("Transistor_FET:2N7002", ref="Q?", value="2N7002", x=119.38, y=T5 - 5.08, rot=270,
                  footprint=common.SOT23, fields={"LCSC": "C8545"},
                  ref_at=(-3.81, -6.35, "right"), value_at=(-3.81, -3.81, "right"))
    qs, qd, qg = q.pin("S"), q.pin("D"), q.pin("G")
    assert qs.x < qd.x and abs(qs.y - qd.y) < 1e-6 and qg.y < qs.y, (qs, qd, qg)
    T5 = qs.y
    W(j4.pin("5"), P(38.1, j4.pin("5").y), P(38.1, T5), qs)
    sch.label("PROX_INT_1V8_N", P(45.72, T5))
    R(sch, "shunt", P(104.14, T5), "10k", to="+1V8", dir="up", lead=2.54, side="left")
    sch.power("+1V8", sch.stub(qg, G))
    W(qd, P(xINT, T5))
    W(pin("IO8"), P(xINT, pin("IO8").y), P(xINT, T5))
    rpu = R(sch, "shunt", P(129.54, T5), "100k", to="+3V3", dir="up", lead=2.54, side="left")
    # pin 6 LED supply
    r45 = R(sch, "series", P(78.74, T6), "0R", dir="right")
    W(j4.pin("6"), P(35.56, j4.pin("6").y), P(35.56, T6), r45.pin("1"))
    sch.label("PROX_VLED", P(45.72, T6))
    sch.power("+3V3", W(r45.pin("2"), P(93.98, T6), P(93.98, T6 - 2.54)))
    notes(sch, 16.51, 211.2, [
        "PINOUT AND SENSOR TYPE ASSUMED: verify on a",
        "real unit. Supply and I2C are 1.8 V: codec rail",
        "and the 1.8 V side of the level shifter (sheet",
        "5). THE SENSOR WORKS ONLY WHILE AUD_1V8_EN",
        "IS HIGH. It shares the codec's bus segment.",
        "%s (DNP): fit only if the sensor is a 3.3 V" % rv33.ref,
        "part (remove %s), then also move I2C" % rv18.ref,
        "(%s/%s) to the 3.3 V bus." % tuple(links),
    ])
    notes(sch, 71.12, 246.4, [
        "1 VDD  2 GND  3 SDA  4 SCL  5 INT_N  6 VLED (+3V3)"])
    notes(sch, 107.95, 211.2, [
        "INT_N: %s shifts the sensor's" % q.ref,
        "open drain (10k to +1V8) up to",
        "IO8 (%s to +3V3). 2N7002 at" % rpu.ref,
        "Vgs 1.8 V may not turn on: its",
        "body diode still gives a low of",
        "about 0.5 V (VIL 0.83 V).",
        "+1V8 off: IO8 reads LOW, ignore.",
    ])

    # ---- spare GPIO pad array ----------------------------------------------
    sch.rect(160.02, 166.37, 210.82, 204.47)
    sch.text("Spare GPIO pad array", (161.29, 203.2), size=2.0, bold=True)
    sch.text("IO9..IO19 = pads 43..53 (under the module),", (161.29, 197.0))
    sch.text("touch-capable. One row of 1 mm pads.", (161.29, 199.3))
    for n in range(9, 20):
        p = pin("IO%d" % n)
        tp(sch, W(p, P(XL - 3 * G, p.y)), "IO%d" % n)

    # =====================================================================
    # RIGHT SIDE: ports grouped by destination sheet
    # =====================================================================
    HX = 345.44
    BX1, BX2 = 337.82, 401.32
    XN = 368.3                                     # notes inside the port boxes

    def port(io, name, shape, y=None, ch=None):
        p = pin(io)
        if y is None or abs(y - p.y) < 0.01:
            W(p, P(HX, p.y))
            y = p.y
        else:
            W(p, P(ch, p.y), P(ch, y), P(HX, y))
        sch.hlabel(name, P(HX, y), shape, rot=0)

    def hop(io, name, shape, y):
        """Long hop: local label at the pin, same label at the port."""
        sch.stub(pin(io), G, label=name)
        a = P(HX - 22.86, y)
        sch.label(name, a)
        W(a, P(HX, y))
        sch.hlabel(name, P(HX, y), shape, rot=0)

    CH0 = XP + 35.56                                # first staircase channel

    # ---- sheet 4 microSD ---------------------------------------------------
    sch.box("To sheet 4: microSD", BX1, 114.3, BX2, 146.05)
    notes(sch, XN, 123.5, ["SDIO host, fixed pads", "IO20..IO25, 3.3 V.", "CD low = card in.",
                          "PWR_EN high = card", "rail on."])
    for io, name, shape in (("IO20", "SD_D0", "bidirectional"), ("IO21", "SD_D1", "bidirectional"),
                            ("IO22", "SD_D2", "bidirectional"), ("IO23", "SD_D3", "bidirectional"),
                            ("IO24", "SD_CLK", "output"), ("IO25", "SD_CMD", "bidirectional")):
        port(io, name, shape)
    port("IO35", "SD_CD_N", "input", y=139.7, ch=CH0 + 9 * G)
    hop("IO54/MTDO", "SD_PWR_EN", "output", 142.24)

    # ---- USB FS pins: labels to the option resistors in the USB box --------
    sch.stub(pin("IO33"), G, label="USB_FS_DM")
    sch.stub(pin("IO34"), G, label="USB_FS_DP")
    sch.text("FS PHY, see USB box", (XP + 16.5, pin("IO33").y + 1.9))

    # ---- staircase: bottom wire turns first --------------------------------
    stair = [  # (pin, net, shape, row)  listed bottom-up = nearest channel first
        ("IO53", "LED_BLUE", "output", 210.82), ("IO52", "LED_RED", "output", 208.28),
        ("IO50", "BB_MODE", "output", 205.74), ("IO49", "VSYS_ADC", "input", 203.2),
        ("IO48", "AUD_1V8_EN", "output", 190.5),
        ("IO46", "I2S0_DIN", "input", 187.96), ("IO45", "I2S0_DOUT", "output", 185.42),
        ("IO44", "I2S0_WS", "output", 182.88), ("IO43", "I2S0_BCLK", "output", 180.34),
        ("IO42", "I2S1_MCLK", "output", 165.1), ("IO40", "I2S1_DIN", "input", 162.56),
        ("IO39", "I2S1_WS", "output", 160.02), ("IO38", "I2S1_BCLK", "output", 157.48),
    ]
    for i, (io, name, shape, y) in enumerate(stair):
        port(io, name, shape, y=y, ch=CH0 + i * G)

    sch.box("To sheet 7: aux ADC (I2S1)", BX1, 149.86, BX2, 171.45)
    notes(sch, XN, 158.2, ["ES7243E, ESP32 is", "I2S master.", "DIN = ADC data in."])
    hop("IO56/MTDI", "JACK_DET", "input", 167.64)

    sch.box("To sheet 5: ANC codec (I2S0)", BX1, 175.26, BX2, 194.31)
    notes(sch, XN, 183.6, ["3.3 V here, shifted", "to 1.8 V on sheet 5.",
                          "DOUT = ESP32 -> codec.", "EN = +1V8 LDO on."])

    sch.box("To sheet 2: power + LEDs", BX1, 198.12, BX2, 214.63)
    notes(sch, XN, 206.4, ["ADC = VSYS / 2 (DNP).", "BB_MODE high =", "forced PWM."])

    # ---- local pads on the right side ---------------------------------------
    sch.no_connect(pin("IO36"))
    sch.text("IO36: VDD_SPI strap, leave open", (XP + 3.2, pin("IO36").y + 0.6))
    for io, val in (("IO37", "IO37"), ("IO47", "IO47"), ("IO51", "IO51"),
                    ("IO55/MTCK", "IO55"), ("IO57/MTMS", "IO57")):
        p = pin(io)
        tp(sch, W(p, P(XP + 6 * G, p.y)), val, body="right")

    # ---- boot straps -----------------------------------------------------------
    sch.box("Boot straps", 259.08, 218.44, 289.56, 266.7)
    notes(sch, 260.35, 226.6, ["BOOT held at reset:", "download mode"])
    yA, yB = 243.84, 259.08
    W(pin("IO60"), P(XP + 3 * G, pin("IO60").y), P(XP + 3 * G, yA), P(279.4, yA))
    R(sch, "shunt", P(266.7, yA), "10k", to="+3V3", dir="up", side="right", dnp=True)
    tp(sch, P(279.4, yA), "IO60", body="up")
    W(pin("IO61"), P(XP + 2 * G, pin("IO61").y), P(XP + 2 * G, yB), P(269.24, yB))
    tp(sch, P(264.16, yB), "BOOT", body="down")
    sw = sch.place_at_pin("Switch:SW_Push", "1", P(269.24, yB), ref="SW?", value="BOOT",
                          footprint="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
                          fields={"LCSC": "C318884"})
    sch.gnd(W(sw.pin("2"), P(284.48, yB)))

    # ---- NFC pads ---------------------------------------------------------------
    sch.box("NFC wires: pads + test points only", 157.48, 236.22, 231.14, 271.78)
    notes(sch, 158.75, 242.9, ["Function of the two donor wires is UNKNOWN",
                              "(guess: field-detect + GND). Not used in rev A."])
    for ref, val, y in (("SP11", "NFC_A", 256.54), ("SP12", "NFC_B", 264.16)):
        a = sch.place_at_pin(common.SOLDER_PAD, "1", P(180.34, y),
                             ref=ref, value=val, footprint=PAD_FP, fields={"LCSC": ""},
                             ref_at=(-7.62, -1.27, "right"), value_at=(-7.62, 1.27, "right"))
        b = tp(sch, P(205.74, y), val, body="right")
        W(a.pin("1"), b.pin("1"))

    # ---- notes ----------------------------------------------------------------
    sch.box("Notes: module pins and boot straps", 297.18, 25.4, 401.32, 81.28)
    notes(sch, 298.45, 33.0, [
        "All module IO is 3.3 V: VIH = 0.75 x VDD = 2.48 V, VIL = 0.83 V.",
        "IO61 (BOOT, internal pull-up): high = SPI boot, low at reset = download",
        "  over USB or UART0. IO60 must then be high (IO60 = IO61 = low is invalid).",
        "IO36: VDD_SPI strap, pulled up inside the module. Leave open.",
        "IO37: JTAG-source strap, no internal pull. Test pad only.",
        "No LED, pull-down or other load on IO36, IO37, IO60, IO61.",
        "IO2..IO7 are the LP-domain pads: wake sources, PWR_HOLD, LP_I2C.",
        "Pads 42..61 (IO8..IO19, IO48..IO53, USB) are under the module:",
        "  joints can only be inspected by X-ray.",
        "Module datasheet is v0.5 preliminary: EN RC values, USB series parts",
        "  and the ADC pad of the IO48/IO49 pair are UNVERIFIED.",
        "Test pads: IO37 (strap), IO60 (strap), IO47/IO51/IO55/IO57 and",
        "  IO9..IO19 (spare), IO33/IO34 (FS USB), EN, BOOT, UART0.",
        "Antenna end of the module needs its keep-out at the board edge.",
    ], pitch=3.3)

    sch.nc_rest(u)
    return sch


def build():
    return [build_mcu()]


if __name__ == "__main__":
    common.preview(build(), sys.argv[1] if len(sys.argv) > 1 else None)
