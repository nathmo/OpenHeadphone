#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""MAIN L sheets 5 (ANC codec) and 6 (mics and headphone outputs).

    python main_codec_audio.py [outdir]   preview: writes both sheets alone and runs check.py

build() -> [Sheet(main_codec.kicad_sch), Sheet(main_audio_io.kicad_sch)]
Symbols: gen_syms_codec_audio.py (merged into the project library by gen_symbols.py).
"""
import sys

import common
from common import C0402, C0603, R0402, L0402, PROJECT, FB_PWR, FB_SIG
import schgen  # noqa: F401
from schgen import Sheet, P

G = 2.54
PAD = common.PAD_FP
TPAD = common.TP_FP
FPC10 = common.ffc(10)

CAP = dict(common.CAPS)
CAP["10u 0603"] = CAP["10u/0603"]
RES = common.LCSC_R


def n(*v):
    """grid units (2.54 mm) -> mm"""
    r = tuple(round(x * G, 4) for x in v)
    return r[0] if len(r) == 1 else r


def _row_text(part, dy):
    """Reference and Value side by side on one row above a horizontal 2-pin part."""
    part.set_field_pos("Reference", -0.6, dy, "right")
    part.set_field_pos("Value", 0.6, dy, "left")
    return part


def res(s, at, val, dir="right", lead=0.0, to=None, dnp=False, side=None):
    kw = dict(footprint=R0402, fields={"LCSC": RES[val]}, dnp=dnp)
    if side:
        kw["side"] = side
    if to:
        return s.shunt("Device:R", at, val, to=to, dir=dir, lead=lead, **kw)
    p = s.series("Device:R", at, dir, lead=lead, value=val, **kw)
    if dir in ("left", "right"):
        _row_text(p, -2.3)
    return p


def cap(s, at, val, dir="down", lead=0.0, to="GND", dnp=False, side=None):
    fp, lcsc = CAP[val]
    v = val.split()[0]
    kw = dict(footprint=fp, fields={"LCSC": lcsc}, dnp=dnp)
    if side:
        kw["side"] = side
    if to:
        return s.shunt("Device:C", at, v, to=to, dir=dir, lead=lead, **kw)
    p = s.series("Device:C", at, dir, lead=lead, value=v, **kw)
    if dir in ("left", "right"):
        _row_text(p, -3.3)
    return p


def bead(s, at, kind, dir="right", lead=0.0):
    p = s.series("Device:FerriteBead", at, dir, lead=lead, value=kind[0], footprint=L0402,
                 fields={"LCSC": kind[1]}, ref="FB?")
    p.set_field_pos("Reference", 0, -6.6, "center")
    p.set_field_pos("Value", 0, -4.6, "center")
    return p


def box2(s, title, x1, y1, x2, y2, tx):
    """Group frame whose title starts at x = tx (keeps the title clear of a wire)."""
    s.rect(x1, y1, x2, y2, "dash")
    s.text(title, (tx, y1 + 1.27 + 2.0), size=2.0, bold=True)


def note(s, at, lines, size=1.27, bold=False):
    x, y = at
    for i, ln in enumerate(lines):
        s.text(ln, (x, y + i * (size * 1.7)), size=size, bold=bold)


# ==========================================================================
# Sheet 5: ANC codec
# ==========================================================================
def build_codec():
    s = Sheet("ANC codec", paper="A3", project=PROJECT, number=5, rev="A",
              comments={1: "ADAU1787 core, 1.8 V LDO, I2S and I2C level shifters, DNP crystal option"})
    s.file = "main_codec.kicad_sch"
    XL = n(13)                     # x of the hierarchical labels on the left edge

    # ---------------- 1.8 V LDO ------------------------------------------
    s.box("1.8 V audio rail (the only 1V8 on the board)", n(5), n(6), n(60), n(27))
    note(s, (n(6), n(9)), [
        "+3V3 -> ferrite -> TPS7A20 (300 mA, 7 uVrms) -> +1V8: codec AVDD/HPVDD/IOVDD, shifter B sides, voice mics.",
        "AUD_1V8_EN low = codec off and reset (LDO has a 500k pull-down and discharges the rail). Peak load ~150 mA.",
    ])
    reg = s.place("openheadphone_jlc:TPS7A2018PDBV", value="TPS7A2018PDBVR", x=n(38), y=n(18),
                  fields={"LCSC": "C963430"})
    vin, en, vout = reg.pin("IN"), reg.pin("EN"), reg.pin("OUT")
    a = P(n(13), vin.y)
    s.power("+3V3", a.dy(-G))
    s.wire(a.dy(-G), a)
    fb = bead(s, a, FB_PWR, lead=4 * G)
    s.wire(fb.pin("2"), vin)
    cap(s, P(n(26), vin.y), "1u")
    s.pwr_flag(P(n(30), vin.y))
    eny = n(24)
    s.wire(en, P(en.x - 2 * G, en.y), P(en.x - 2 * G, eny), P(XL, eny))
    s.hlabel("AUD_1V8_EN", P(XL, eny), "input", rot=180)
    o = P(n(52), vout.y)
    s.wire(vout, o, o.dy(-G))
    s.power("+1V8", o.dy(-G))
    cap(s, P(n(47), vout.y), "1u")
    s.gnd(s.stub(reg.pin("GND"), G))
    s.no_connect(reg.pin("NC"))

    # ---------------- I2C level shifter -----------------------------------
    box2(s, "I2C level shifter 3V3 <-> 1V8 (PCA9306)", n(5), n(29), n(60), n(57), n(21))
    note(s, (n(21), n(32)), [
        "Switch bias (EN + VREF2) comes from AUD_1V8_EN, not +3V3: with the codec rail off the",
        "shifter is open and cannot drag the 3V3 bus low. 3V3 pull-ups are on the MCU sheet.",
        "1.8 V side: codec and the proximity sensor (J4, sheet 3).",
    ])
    pca = s.place("Interface:PCA9306", value="PCA9306DCUR", footprint="Package_SO:VSSOP-8_2.3x2mm_P0.5mm",
                  x=n(38), y=n(47), mirror="y", fields={"LCSC": "C33196"},
                  ref_at=(5.08, 11.43, "left"), value_at=(5.08, 13.97, "left"))
    scl2, sda2, pen = pca.pin("SCL2"), pca.pin("SDA2"), pca.pin("EN")
    scl1, sda1 = pca.pin("SCL1"), pca.pin("SDA1")
    v1, v2 = pca.pin("VREF1"), pca.pin("VREF2")
    s.wire(P(XL, scl2.y), scl2)
    s.hlabel("I2C_SCL", P(XL, scl2.y), "bidirectional", rot=180)
    s.wire(P(XL, sda2.y), sda2)
    s.hlabel("I2C_SDA", P(XL, sda2.y), "bidirectional", rot=180)
    yn = n(39)                                   # bias node line (I2C_LS_EN)
    xb = n(19)                                   # AUD_1V8_EN drop from the LDO box
    s.wire(pen, P(n(31), pen.y), P(n(31), yn), P(v2.x, yn), v2)
    s.wire(P(n(31), yn), P(xb, yn))
    r226 = s.series("Device:R", P(xb, yn), "up", value="200k", footprint=R0402, fields={"LCSC": RES["200k"]})
    s.wire(r226.pin("2"), P(xb, eny))
    cap(s, P(n(24), yn), "100n")
    s.pwr_flag(P(n(28), yn))
    s.label("I2C_LS_EN", P(n(31) + 1.27, yn))
    s.power("+1V8", s.stub(v1, G))
    s.gnd(s.stub(pca.pin("GND"), G))
    # 1.8 V side: pull-ups at the shifter, then up/right to the codec
    res(s, P(n(46), scl1.y), "2k", dir="up", to="+1V8")
    res(s, P(n(55), sda1.y), "2k", dir="up", to="+1V8")
    yscl_hi = n(39)
    xa, xbv = n(71), n(69)

    # ---------------- I2S level shifter -----------------------------------
    s.box("I2S0 level shifter 3V3 <-> 1V8 (SN74AVC4T774)", n(5), n(61), n(52), n(98))
    note(s, (n(6), n(64)), [
        "A = ESP32 (3V3), B = codec (1V8). 3 bits out, 1 bit back.",
        "Hi-Z when either supply is off: an unpowered codec is never driven.",
    ])
    u22 = s.place("openheadphone_jlc:SN74AVC4T774RSV", value="SN74AVC4T774RSVR", x=n(38), y=n(81),
                  fields={"LCSC": "C779392"}, ref_at=(15.24, 15.24, "left"), value_at=(15.24, 17.78, "left"))
    for name, pinid, shape in (("I2S0_BCLK", "A1", "input"), ("I2S0_WS", "A2", "input"),
                               ("I2S0_DOUT", "A3", "input")):
        p = u22.pin(pinid)
        s.wire(P(XL, p.y), p)
        s.hlabel(name, P(XL, p.y), shape, rot=180)
    a4 = u22.pin("A4")
    r221 = res(s, P(XL, a4.y), "33R", lead=5 * G)
    s.wire(r221.pin("2"), a4)
    s.hlabel("I2S0_DIN", P(XL, a4.y), "output", rot=180)
    # supplies with their decoupling
    ra = s.stub(u22.pin("VCCA"), 5 * G)
    s.power("+3V3", ra)
    s.wire(ra, ra.dx(-5 * G))
    cap(s, ra.dx(-5 * G), "100n")
    rb = s.stub(u22.pin("VCCB"), 5 * G)
    s.power("+1V8", rb)
    s.wire(rb, rb.dx(4 * G))
    cap(s, rb.dx(4 * G), "100n")
    # direction straps
    d3 = u22.pin("DIR3")
    s.wire(d3, d3.dx(-3 * G))
    s.power("+3V3", d3.dx(-3 * G))
    d1, d2 = u22.pin("DIR1"), u22.pin("DIR2")
    s.wire(d1, P(d1.x - 2 * G, d1.y), P(d2.x - 2 * G, d2.y))
    nd = P(n(23), d2.y)
    s.wire(d2, nd)
    res(s, P(n(27), d2.y), "0R", dir="down", to="GND", dnp=True)
    r224 = res(s, nd, "10k", dir="left")
    e = r224.pin("2")
    s.wire(e, e.dx(-2 * G), e.off(-2 * G, -G))
    s.power("+3V3", e.off(-2 * G, -G))
    note(s, (n(6), n(95.5)), [
        "DIR1/DIR2 high (R with 10k fitted): ESP32 drives BCLK and WS (default).",
        "Codec-master option (crystal fitted): fit the DNP 0R, remove the 10k.",
    ])
    d4, oe, g = u22.pin("DIR4"), u22.pin("~{OE}"), u22.pin("GND")
    for p in (d4, oe, g):
        s.wire(p, p.dy(G))
    s.wire(d4.dy(G), g.dy(G), g.dy(2 * G))
    s.gnd(g.dy(2 * G))

    # ---------------- codec, digital unit ---------------------------------
    box2(s, "ADAU1787 digital: serial port, control, straps, clock", n(63), n(66), n(117), n(105), n(73))
    cod = s.place("openheadphone_jlc:ADAU1787", value="ADAU1787BCBZRL", x=n(85), y=n(84),
                  fields={"LCSC": "C654422"}, ref_at=(-7.62, -39.37, "left"), value_at=(2.54, -39.37, "left"))
    # I2S: B side -> 33R at the driver -> codec
    for i, (b, c, lab) in enumerate((("B1", "A2", "BCLK_1V8"), ("B2", "B2", "FSYNC_1V8"), ("B3", "B1", "SDI_1V8"))):
        r = res(s, u22.pin(b), "33R", lead=2 * G)
        s.wire(r.pin("2"), cod.pin(c))
        s.label(lab, P(n(54), cod.pin(c).y))
    sdo = cod.pin("A1")
    r220 = res(s, P(n(70), sdo.y), "33R")
    s.wire(u22.pin("B4"), r220.pin("1"))
    s.wire(r220.pin("2"), sdo)
    s.label("SDO_1V8", P(n(54), sdo.y))
    # I2C
    cscl, csda = cod.pin("B7"), cod.pin("B6")
    s.wire(scl1, P(n(50), scl1.y), P(n(50), yscl_hi), P(xa, yscl_hi), P(xa, cscl.y), cscl)
    s.wire(sda1, P(xbv, sda1.y), P(xbv, csda.y), csda)
    s.text("SCL, 1.8 V", P(n(61), yscl_hi - 0.8))
    s.text("SDA, 1.8 V", P(n(61), sda1.y - 0.8))
    # the same 1.8 V bus leaves for the proximity sensor on the MCU sheet (J4)
    xp18 = n(84)
    s.hlabel("I2C_1V8_SCL", s.wire(P(xa, n(58)), P(xp18, n(58))), "bidirectional", rot=0)
    s.hlabel("I2C_1V8_SDA", s.wire(P(xbv, n(60)), P(xp18, n(60))), "bidirectional", rot=0)
    note(s, (n(73), n(62)), [
        "1.8 V I2C branch to the proximity sensor",
        "(sheet 3, J4). Pull-ups: the two 2k above.",
    ])
    # power-down pin: RC so that PD releases about 1 ms after the rail
    pd = cod.pin("D4")
    s.wire(pd, P(n(69), pd.y))
    res(s, P(n(73), pd.y), "10k", dir="up", to="+1V8", side="left")
    cap(s, P(n(69), pd.y), "100n", side="left")
    # straps to ground
    xs = n(74)
    last = None
    for b in ("C6", "C7", "D6", "D3"):
        p = cod.pin(b)
        s.wire(p, P(xs, p.y))
        last = p
    s.wire(P(xs, cod.pin("C6").y), P(xs, last.y + 2 * G))
    s.gnd(P(xs, last.y + 2 * G))
    s.label("CODEC_PD_N", P(n(64), pd.y - 2 * G))
    s.wire(P(n(69), pd.y), P(n(69), pd.y - 2 * G), P(n(64), pd.y - 2 * G))
    note(s, (n(76), n(99.2)), [
        "Straps: I2C address 0x28 (ADDR1 = ADDR0 = 0), SELFBOOT = 0 (no EEPROM boot), SW_EN = 0:",
        "all four tied straight to ground as the datasheet asks (table 12, table 29).",
        "FIRMWARE MUST NEVER select the MP11 / MP12 output function on the SELFBOOT and SW_EN",
        "balls: they are shorted to ground. PD: 10k + 100n release the codec about 1 ms after",
        "the rail is up. Port 1 unused: set its pull-downs by register.",
    ])
    # unused second serial port
    for b in ("C5", "D5", "C4", "C3"):
        s.no_connect(cod.pin(b))
    # digital microphones -> sheet 6
    xh = n(103)
    for b, name, shape in (("B4", "DMIC_CLK0", "output"), ("B5", "DMIC_DAT01", "input"),
                           ("C2", "DMIC_CLK1", "output"), ("B3", "DMIC_DAT23", "input")):
        p = cod.pin(b)
        s.wire(p, P(xh, p.y))
        s.hlabel(name, P(xh, p.y), shape, rot=0)
    # crystal option (all DNP), default: XTALI tied low through 0R
    xo, xi = cod.pin("A6"), cod.pin("A7")
    xy = n(107)
    r216 = res(s, xo, "1k", lead=2 * G, dnp=True)
    s.wire(r216.pin("2"), P(n(113), xo.y))
    cap(s, P(n(113), xo.y), "18p", dnp=True)
    y20 = s.place_at_pin("Device:Crystal_GND24", pin="3", at=P(xy, xo.y + G), rot=90, value="24.576MHz",
                         footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", fields={"LCSC": "C70568"},
                         dnp=True, ref="Y?", ref_at=(-4.4, -1.27, "right"), value_at=(-4.4, 1.27, "right"))
    s.wire(P(xy, xo.y), y20.pin("3"))
    s.wire(y20.pin("1"), P(xy, xi.y))
    s.wire(xi, P(xy, xi.y))
    gp = y20.pin("2")
    s.wire(gp, gp.dx(G))
    s.gnd(gp.dx(G))
    res(s, P(n(97), xi.y), "0R", dir="down", to="GND")
    cap(s, P(n(102), xi.y), "18p", dnp=True)
    note(s, (n(99), n(85.5)), [
        "Default: no crystal. The 0R ties XTALI",
        "low, the PLL locks to BCLK_0 (ESP32 is",
        "I2S master). Crystal option: fit Y, 1k",
        "and 2x 18p, remove the 0R.",
    ])

    # ---------------- codec supplies ---------------------------------------
    s.box("ADAU1787 supplies: one decoupling capacitor at every ball", n(66), n(6), n(160), n(31))
    sup = s.place_unit(cod, 3, x=n(103), y=n(23), ref_at=(-52.07, -1.27, "right"),
                       value_at=(-52.07, 1.27, "right"))

    def supply(ball, caps, rail="+1V8", up=7):
        tip = sup.pin(ball)
        top = s.stub(tip, up * G)
        if rail:
            s.power(rail, top)
        b = tip.dy(-6 * G)
        prev = b
        for i, v in enumerate(caps):
            c = P(b.x + 3 * G + i * 5 * G, b.y)
            s.wire(prev, c)
            cap(s, c, v)
            prev = c
        return b

    f2 = sup.pin("F2")
    e3 = sup.pin("E3")
    supply("F2", ["100n"])
    s.wire(e3, e3.dy(-2 * G), P(f2.x, e3.y - 2 * G))
    supply("E7", ["100n"])
    supply("D1", ["100n", "10u 0603"])
    supply("A5", ["100n"])
    dv = supply("A3", ["100n", "1u"], rail=None, up=6)
    s.label("DVDD_0V9", P(dv.x + 3 * G + 1.27, dv.y))
    for b in ("F3", "F7", "E1", "A4"):
        s.gnd(s.stub(sup.pin(b), G))
    note(s, (n(137), n(10)), [
        "All four supply balls on +1V8. AVDD and HPVDD",
        "must rise before or with IOVDD: one rail, so the",
        "sequencing rule holds.",
        "REG_EN = AVDD: internal 0.9 V DVDD regulator on.",
        "HPVDD carries the driver current: wide track,",
        "10u bulk next to it.",
        "AGND / DGND / HPGND: one solid ground plane.",
        "WLCSP-42, 0.35 mm pitch: inner balls need",
        "via-in-pad (see the footprint notes).",
    ])

    # ---------------- codec analog unit -------------------------------------
    s.box("ADAU1787 analog: mic inputs, bias, headphone drivers", n(118), n(36), n(160), n(84))
    ana = s.place_unit(cod, 2, x=n(137), y=n(57), ref_at=(-15.24, -29.21, "left"),
                       value_at=(-5.08, -29.21, "left"))
    xin, xout = n(124), n(154)
    for b, name in (("F6", "AIN0"), ("E5", "AIN1"), ("F5", "AIN2"), ("E4", "AIN3")):
        p = ana.pin(b)
        s.wire(P(xin, p.y), p)
        s.hlabel(name, P(xin, p.y), "input", rot=180)
    for b, name in (("E2", "HPL_P"), ("F1", "HPL_N"), ("C1", "HPR_P"), ("D2", "HPR_N")):
        p = ana.pin(b)
        s.wire(p, P(xout, p.y))
        s.hlabel(name, P(xout, p.y), "output", rot=0)
    for b, name in (("D7", "MICBIAS_L"), ("E6", "MICBIAS_R")):
        p = ana.pin(b)
        s.wire(p, P(xout, p.y))
        cap(s, P(n(148), p.y), "1u")
        s.hlabel(name, P(xout, p.y), "output", rot=0)
    cm = ana.pin("F4")
    s.wire(cm, P(n(153), cm.y))
    cap(s, P(n(148), cm.y), "10u")
    cap(s, P(n(153), cm.y), "100n")
    s.label("CM", P(cm.x + 1.27, cm.y))
    note(s, (n(119), n(79)), [
        "AIN0 = FF left, AIN1 = FB left, AIN2 = FF right, AIN3 = FB right",
        "(bias and AC coupling are on the next sheet).",
        "MICBIAS: 1.63 V (0.9 x AVDD setting), 2 mA max each, 1u at the ball.",
        "CM: 0.85 V reference, 10u + 100n, nothing else on this net.",
    ])
    note(s, (n(119), n(39)), [
        "HP outputs are differential (BTL), DC-coupled, 50 mW into 16 ohm. Neither leg is ground.",
    ])

    # ---------------- firmware notes ---------------------------------------
    note(s, (n(76), n(37)), ["Bring-up notes (ADAU1787 datasheet Rev. A)"], bold=True)
    note(s, (n(76), n(39)), [
        "- I2C 0x28, 16-bit sub-address. The codec sits behind the PCA9306: it only",
        "  answers while AUD_1V8_EN is high.",
        "- Start: rail up, 20 ms, POWER_EN, 35 ms, CM_STARTUP_OVER, PLL from BCLK_0",
        "  (12.288 MHz, integer mode), wait for lock, load FastDSP program and",
        "  filter banks, MASTER_BLOCK_EN, FDSP_RUN. About 80 ms in total.",
        "- BCLK_0 is the PLL reference: keep I2S0 clocking whenever ANC is on.",
        "- Serial port: TDM 8 x 32 bit, 48 kHz, codec slave. Music in on slots 0-1,",
        "  voice mics and FF/FB taps back to the ESP32 on SDATAO_0.",
        "- HP_CTRL: headphone mode (reset default is line-out).",
        "- Unused MP3..MP6 and the DMIC data pins: enable the weak pull-downs.",
        "- ANC filters: biquad coefficients written over I2C (3 banks, safeload).",
    ])
    s.nc_rest(cod)
    return s


# ==========================================================================
# Sheet 6: mics and headphone outputs
# ==========================================================================
def build_audio_io():
    s = Sheet("Mics and headphone outputs", paper="A3", project=PROJECT, number=6, rev="A",
              comments={1: "4 electret ANC mic inputs, headphone output networks, J3 voice-mic flex"})
    s.file = "main_audio_io.kicad_sch"

    XL, XF, XP = n(13), n(15), n(21)       # MICBIAS label, bias feeder, signal entry
    XCRF, XN, XOUT = n(27), n(40), n(57)

    def chain(y, ain, rail_pt):
        """RF cap -> 100R -> bias node -> 10u -> AINx.  Returns nothing; starts at (XP, y)."""
        cap(s, P(XCRF, y), "1n")
        rs = res(s, P(XCRF, y), "100R", lead=4 * G)
        s.wire(P(XP, y), rs.pin("1"))
        rb = s.series("Device:R", P(XN, y), "up", value="2.2k", footprint=R0402,
                      fields={"LCSC": RES["2.2k"]})
        s.wire(rb.pin("2"), rail_pt)
        cc = cap(s, P(XN, y), "10u", dir="right", lead=6 * G, to=None)
        s.wire(rs.pin("2"), cc.pin("1"))
        s.wire(cc.pin("2"), P(XOUT, y))
        s.hlabel(ain, P(XOUT, y), "output", rot=0)

    def pad(at, ref, value, rot):
        if rot == 90:      # pad on the left of the wire end
            return s.place_at_pin("openheadphone_jlc:SolderPad", pin="1", at=at, ref=ref, value=value,
                                  footprint=PAD, fields={"LCSC": ""}, ref_at=(-4.445, -2.6, "center"),
                                  value_at=(-4.445, 2.8, "center"))
        return s.place_at_pin("openheadphone_jlc:SolderPad", pin="1", at=at, mirror="y", ref=ref, value=value,
                              footprint=PAD, fields={"LCSC": ""}, ref_at=(4.445, -2.6, "center"),
                              value_at=(4.445, 2.8, "center"))

    # ---------------- left-cup ANC mics ------------------------------------
    s.box("Left-cup ANC mics: electret capsules on soldered shielded cable", n(5), n(6), n(76), n(46))
    note(s, (n(22), n(9)), [
        "pad -> 1n RF shunt -> 100R -> 2.2k bias from MICBIAS (1.63 V) -> 10u -> codec PGA input.",
        "High-pass 0.8 Hz at 0 dB gain. Keep all four channels identical (ANC matching).",
    ])
    yr = n(14)
    s.hlabel("MICBIAS_L", P(XL, yr), "input", rot=180)
    y1, y2 = n(22), n(37)
    s.wire(P(XL, yr), P(XN, yr), P(XN, y1 - 3 * G))
    s.wire(P(XF, yr), P(XF, y2 - 8 * G), P(XN, y2 - 8 * G), P(XN, y2 - 3 * G))
    for y, ain, sp, spg, nm in ((y1, "AIN0", "SP7", "SP8", "FF_L"), (y2, "AIN1", "SP9", "SP10", "FB_L")):
        chain(y, ain, P(XN, y - 3 * G))
        pad(P(XP, y), sp, nm, 90)
        s.label(nm + "_SIG", P(XP + 1.27, y))
        pad(P(XP, y + 4 * G), spg, nm + "_SHLD", 90)
        s.wire(P(XP, y + 4 * G), P(XP + 2 * G, y + 4 * G))
        s.gnd(P(XP + 2 * G, y + 4 * G))
    note(s, (n(46), n(27)), [
        "SP7/SP8: feed-forward mic, black cable.",
        "SP9/SP10: feedback mic, white cable.",
        "Pad order on the donor row is NOT",
        "documented: ASSUMED, verify on a real unit.",
        "Shields join the ground plane next to",
        "the codec and nowhere else.",
    ])

    # ---------------- right-cup ANC mics -----------------------------------
    s.box("Right-cup ANC mics: arrive on the relay cable (sheet 2, J1 pins 12-14)", n(5), n(48), n(76), n(92))
    note(s, (n(22), n(51)), [
        "Same network as the left cup. The capsules are biased from here through ~40 cm of cable.",
    ])
    yr = n(56)
    s.hlabel("MICBIAS_R", P(XL, yr), "input", rot=180)
    y1, y2 = n(64), n(79)
    s.wire(P(XL, yr), P(XN, yr), P(XN, y1 - 3 * G))
    s.wire(P(XF, yr), P(XF, y2 - 8 * G), P(XN, y2 - 8 * G), P(XN, y2 - 3 * G))
    for y, ain, nm in ((y1, "AIN2", "FF_R"), (y2, "AIN3", "FB_R")):
        chain(y, ain, P(XN, y - 3 * G))
        s.hlabel(nm, P(XP, y), "passive", rot=180)
    yg = n(87)
    s.hlabel("MIC_AGND_R", P(XP, yg), "passive", rot=180)
    rg = res(s, P(XP, yg), "0R", lead=4 * G)
    e = s.wire(rg.pin("2"), P(n(40), yg))
    s.gnd(e)
    note(s, (n(43), n(84)), [
        "MIC_AGND_R: return of both right mics (relay pin 14).",
        "The 0R is the single star point: place it next to the",
        "codec. Nothing else in the right cup may ground it.",
    ])
    note(s, (n(46), n(69)), [
        "FF_R / FB_R run beside USB and I2C in",
        "the headband bundle: crosstalk risk,",
        "keep them next to MIC_AGND_R.",
    ])

    # ---------------- voice mics on the DMIC flex --------------------------
    s.box("Voice mics: 3 PDM MEMS on the donor DMIC flex, J3 (PINOUT ASSUMED)", n(80), n(6), n(160), n(61))
    note(s, (n(81), n(9)), [
        "J3 pinout is a GUESS from photos: verify on a real unit before layout.",
        "Every pin has a series part, so any pin can be isolated or re-pointed:",
        " - clock/data swapped inside a pair: move the two resistors to",
        "   the DNP positions (33R = clock, 100R = data).",
        " - which pair is which, and one or two clocks: firmware only",
        "   (CLK0/CLK1 and DAT01/DAT23 are interchangeable).",
        " - a 'GND' pin that is not ground: remove its 0R.",
        "Mics must be 1.8 V PDM parts (codec inputs max 2.1 V).",
    ])
    j3 = s.place("openheadphone_jlc:FFC_01x10_MountingPin", ref="J3", value=common.FFC_MPN[10],
                 footprint=FPC10, x=n(147), y=n(38), fields={"LCSC": common.FFC_LCSC[10]},
                 ref_at=(-1.27, -17.78, "left"), value_at=(-1.27, -15.24, "left"))
    s.gnd(s.stub(j3.pin("MP"), G))
    note(s, (n(150), n(34)), ["10-pin 0.5 mm FPC,", "donor DMIC flex.", "PINOUT ASSUMED,", "verify on a",
                               "real unit."])
    rows = {1: n(16), 2: n(21), 3: n(28), 4: n(34), 5: n(38), 6: n(42), 7: n(48), 8: n(52), 9: n(55), 10: n(58)}
    cols = {1: n(138), 2: n(137), 3: n(136), 4: n(135), 5: n(135),
            10: n(138), 9: n(137), 8: n(136), 7: n(135), 6: n(134)}
    names = {1: "J3_1_GND", 2: "VMIC_VDD", 3: "J3_3_CLK_A", 4: "J3_4_DAT_A", 5: "J3_5_GND",
             6: "J3_6_CLK_B", 7: "J3_7_DAT_B", 8: "J3_8_GND", 9: "J3_9_NC", 10: "J3_10_NC"}
    xr = n(120)        # right end of the series parts of the signal rows
    xg = n(133)        # right end of the ground links
    ends = {1: xg, 5: xg, 8: xg, 2: n(137), 3: xr, 4: xr, 6: xr, 7: xr, 9: n(130), 10: n(127)}
    for k in range(1, 11):
        p = j3.pin(str(k))
        s.wire(p, P(cols[k], p.y), P(cols[k], rows[k]), P(ends[k], rows[k]))
        s.label(names[k], P(n(139), p.y))
    # ground links
    for k in (1, 5, 8):
        r = res(s, P(xg, rows[k]), "0R", dir="left")
        e = s.wire(r.pin("2"), P(n(126), rows[k]))
        s.gnd(e)
    # spare pins on test pads
    for k in (9, 10):
        s.place_at_pin("Connector:TestPoint", pin="1", at=P(ends[k], rows[k]), ref="TP?", value="J3_%d" % k,
                       footprint=TPAD, fields={"LCSC": ""}, ref_at=(1.6, -4.4, "left"),
                       value_at=(1.6, -2.5, "left"))
    # supply
    y = rows[2]
    a = P(n(103), y)
    s.power("+1V8", a.dy(-G))
    s.wire(a.dy(-G), a)
    fb = bead(s, a, FB_SIG, lead=3 * G)
    s.wire(fb.pin("2"), P(ends[2], y))
    cap(s, P(n(114), y), "1u")
    cap(s, P(n(119), y), "100n")

    def pair(k_clk, k_dat, clk, dat):
        yc, yd = rows[k_clk], rows[k_dat]
        xh, xt = n(88), n(94)
        s.hlabel(clk, P(xh, yc), "input", rot=180)
        s.hlabel(dat, P(xh, yd), "output", rot=180)
        rc = res(s, P(xr - 3 * G, yc), "33R")
        s.wire(P(xh, yc), rc.pin("1"))
        rd = res(s, P(xr - 3 * G, yd), "100R")
        s.wire(P(xh, yd), rd.pin("1"))
        # alternates: clock net to the data pin, data net to the clock pin
        ra = res(s, P(n(98), yc + 2 * G), "33R", dnp=True)
        s.wire(P(xt, yc), P(xt, yc + 2 * G), ra.pin("1"))
        s.wire(ra.pin("2"), P(n(125), yc + 2 * G), P(n(125), yd))
        rb = res(s, P(n(105), yd - 2 * G), "100R", dnp=True)
        s.wire(P(xt, yd), P(xt, yd - 2 * G), rb.pin("1"))
        s.wire(rb.pin("2"), P(n(123), yd - 2 * G), P(n(123), yc))

    pair(3, 4, "DMIC_CLK0", "DMIC_DAT01")
    pair(6, 7, "DMIC_CLK1", "DMIC_DAT23")

    # ---------------- headphone outputs -------------------------------------
    s.box("Headphone outputs: differential, DC-coupled, straight to the 16 ohm drivers", n(80), n(64), n(160), n(95))
    xh = n(88)
    hp_rows = (("HPL_P", n(69), "SP1", "SPK_L+", "SPK_L_P"), ("HPL_N", n(76), "SP2", "SPK_L-", "SPK_L_N"),
               ("HPR_P", n(83), None, None, "SPK_R_P"), ("HPR_N", n(90), None, None, "SPK_R_N"))
    for name, y, sp, spv, net in hp_rows:
        s.hlabel(name, P(xh, y), "input", rot=180)
        fb = bead(s, P(xh, y), FB_PWR, lead=3 * G)
        cap(s, P(n(100), y), "100p")
        if sp:
            e = s.wire(fb.pin("2"), P(n(115), y))
            pad(e, sp, spv, 270)
            s.label(net, P(n(103), y))
        else:
            e = s.wire(fb.pin("2"), P(n(120), y))
            s.hlabel(net, e, "passive", rot=0)
            s.place_at_pin("Connector:TestPoint", pin="1", at=P(n(110), y), ref="TP?", value=net,
                           footprint=TPAD, fields={"LCSC": ""}, ref_at=(1.6, -4.4, "left"),
                           value_at=(1.6, -2.5, "left"))
    note(s, (n(128), n(68)), [
        "No output capacitors, no relays in rev A.",
        "Both legs of each driver are live amplifier",
        "outputs: SPK_x- is NOT ground, nothing may",
        "connect it to ground in either cup.",
        "",
        "SP1/SP2: left driver wires (donor: natural",
        "and green enamelled wire, polarity ASSUMED:",
        "check, swapping both sides only flips phase).",
        "SPK_R_P/N go to the right cup on relay",
        "pins 10/11; test pads here for a future",
        "bypass daughterboard.",
        "",
        "Ferrite 120R@100MHz + 100p: keeps 2.4 GHz",
        "out of the amplifier. Check stability with",
        "the 100p on the bench (not in the datasheet).",
    ])
    return s


def build():
    return [build_codec(), build_audio_io()]


if __name__ == "__main__":
    common.preview(build(), sys.argv[1] if len(sys.argv) > 1 else None)
