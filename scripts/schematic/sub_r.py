#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""SUB R board (right ear cup): sheet 8 of the OpenHeadphone project.

    python sub_r.py [outdir]          same as build.py

build() -> [Sheet]

  8  sub_r.kicad_sch   battery, BQ25180 charger with power path, MAX17048 gauge, USB
                       daughterboard FFC, thermistor flex, USB-plug wake FET, pads for the
                       right driver and the right ANC mics, ports to the relay cable

The relay connector of this board (J801) is drawn on the root sheet next to the cable.
Ground and the system rail are GND_R and VSYS_R here: separate nets from MAIN L's GND
and VSYS, joined only by the relay cable (see gen_syms_link.py).
There is no touch controller: the donor's touch panel is left unconnected (decision D7).

Symbols: gen_syms_sub_r.py (merged into the project library by gen_symbols.py).
Part numbers for generic values come from common.py, shared with MAIN L.
"""
import common
from common import C0402, R0402, SOT23
import schgen  # noqa: F401
from schgen import Sheet, P
from gen_syms_sub_r import RELAY_OFF

PROJECT = common.PROJECT
REV = "A"
COMPANY = "OpenHeadphone"

# ---------------------------------------------------------------- parts
R = "Device:R"
C = "Device:C"
TP = "Connector:TestPoint"
VSYS = "openheadphone_jlc:VSYS_R"     # this board's system rail (charger SYS)
GND = "openheadphone_jlc:GND_R"       # this board's ground

F_R = R0402
F_C = C0402
F_TP = common.TP_FP
F_BAT = common.PAD_BIG_FP        # battery leads: thick wire, charge current
F_SOT23 = SOT23

LCSC_R = common.LCSC_R
# value on this board -> key in common.CAPS (footprint, LCSC)
CAPS = {"100p": "100p", "100n": "100n", "1u": "1u", "10u": "10u",
        "4.7u": "4.7u/0603",          # X5R 16 V 0603, at the BAT ball
        "10u 25V": "10u/0805"}        # X5R 25 V 0805, on VSYS


def res(sch, at, value, dir="right", lead=0.0, **kw):
    """Series resistor, 0402, LCSC number from the table."""
    kw.setdefault("footprint", F_R)
    return sch.series(R, at, dir, lead=lead, value=value, fields={"LCSC": LCSC_R[value]}, **kw)


def rshunt(sch, at, value, to=GND, dir="down", lead=0.0, **kw):
    kw.setdefault("footprint", F_R)
    return sch.shunt(R, at, value, to=to, dir=dir, lead=lead, fields={"LCSC": LCSC_R[value]}, **kw)


def cshunt(sch, at, value, lead=0.0, **kw):
    fp, lcsc = common.CAPS[CAPS[value]]
    return sch.shunt(C, at, value, to=GND, dir="down", lead=lead, footprint=fp,
                     fields={"LCSC": lcsc}, **kw)


def gnd(sch, at, rot=0):
    return sch.power(GND, at, rot)


def pad(sch, at, name, body="left", footprint=F_TP, text=None):
    """Test / solder pad on the point `at`; `body` = side on which the pad circle is drawn."""
    rot = {"up": 0, "left": 90, "down": 180, "right": 270}[body]
    tp = sch.place_at_pin(TP, pin="1", at=at, rot=rot, ref="TP?", value=name, footprint=footprint,
                          fields={"LCSC": ""}, hide_ref=True)
    x, y = P(at)
    off = {"up": (0, -5.6, "center"), "down": (0, 5.6, "center"),
           "left": (-5.0, 0, "right"), "right": (5.0, 0, "left")}[body]
    if text:
        off = text
    tp.set_field_pos("Value", x + off[0] - tp.x, y + off[1] - tp.y, off[2])
    return tp


def wire_pad(sch, at, ref, name):
    """Solder pad for a hand-soldered donor wire (project 1.2 x 1.8 mm pad), drawn left of `at`."""
    return sch.place_at_pin(common.SOLDER_PAD, "1", at, ref=ref, value=name, footprint=common.PAD_FP,
                            fields={"LCSC": ""}, ref_at=(-7.62, -1.27, "right"),
                            value_at=(-7.62, 1.27, "right"))


def setf(part, name, x, y, just="center"):
    """Put a field at absolute sheet coordinates."""
    part.set_field_pos(name, x - part.x, y - part.y, just)


def note(sch, x, y, lines, size=1.27, bold=False):
    """Multi-line note; one text item per line so each stays on the grid."""
    for i, s in enumerate(lines):
        if s:
            sch.text(s, (x, y + i * (size * 1.7)), size=size, bold=bold)


# =======================================================================
# Sheet 2: power, USB, relay cable
# =======================================================================
def build_power():
    sch = Sheet("SUB R: battery, charger, USB", paper="A3", project=PROJECT, number=8, rev=REV,
                company=COMPANY, comments={1: "Battery, charger, fuel gauge, USB daughterboard, relay cable to MAIN L"})
    sch.file = "sub_r.kicad_sch"

    # ------------------------------------------------------------------
    # USB-C daughterboard flat cable
    # ------------------------------------------------------------------
    sch.box("J809: flat cable to the donor USB-C daughterboard (USB R)", 15.24, 20.32, 146.05, 163.83)
    note(sch, 48.26, 27.94, [
        "Pinout ASSUMED (never measured): trace the daughterboard and renumber before layout.",
        "The donor board carries the receptacle, its own OVP IC and the red charge LED.",
    ])
    j9 = sch.place_at_pin("openheadphone_jlc:XM4_USB_FFC_14", pin="1", at=(33.02, 40.64), ref="J809",
                          value=common.FFC_MPN[14], footprint=common.ffc(14),
                          fields={"LCSC": common.FFC_LCSC[14]})
    pj = lambda n: j9.pin(str(n))  # noqa: E731

    # VBUS: three contacts -> fuse -> ferrite -> VBUS rail (continues to the charger)
    sch.wire(pj(3), pj(3).dx(5.08), pj(1).dx(5.08))
    sch.wire(pj(2), pj(2).dx(5.08))
    yv = pj(1).y
    sch.wire(pj(1), (43.18, yv))
    sch.label("VBUS_RAW", (39.37, yv))
    f1 = sch.series("Device:Fuse", (43.18, yv), "right", lead=11.43, value="2A",
                    footprint="Fuse:Fuse_0603_1608Metric", fields={"LCSC": "C136331"})
    fb1 = sch.series("Device:FerriteBead_Small", f1.pin("2"), "right", lead=7.62, value="120R 2A",
                     footprint="Inductor_SMD:L_0603_1608Metric", fields={"LCSC": "C14709"})
    vb = sch.wire(fb1.pin("2"), (139.7, yv))
    tvs = sch.shunt("Device:D_TVS", (88.9, yv), "SMF15A", to=GND, dir="down", lead=2.54, dnp=True,
                    footprint="Diode_SMD:D_SOD-123F", fields={"LCSC": "C2943843"}, side="right")
    pad(sch, (101.6, yv), "TP_VBUS", "up")
    sch.power("VBUS", (114.3, yv))
    sch.pwr_flag((127.0, yv))
    note(sch, 101.6, 50.8, ["%s may be 0R." % f1.ref, "%s not fitted: the donor" % tvs.ref,
                            "board has its own OVP."])

    # ground contacts
    sch.wire(pj(4), pj(4).dx(5.08), pj(6).dx(5.08), pj(6))
    sch.wire(pj(5), pj(5).dx(5.08))
    gnd(sch, sch.wire(pj(6).dx(5.08), pj(6).off(5.08, 2.54)))
    gb = P(38.1, pj(14).y + 10.16)
    sch.wire(pj(12), pj(12).dx(5.08), gb)
    sch.wire(pj(13), pj(13).dx(5.08))
    sch.wire(pj(14), pj(14).dx(5.08))
    mp = j9.pin("MP")
    sch.wire(mp, (mp.x, gb.y), gb)
    gnd(sch, gb)

    # USB data and CC lines wrap around the ESD array without crossing each other
    esd = sch.place("Power_Protection:TPD4E05U06DQA", x=104.14, y=91.44, fields={"LCSC": "C138714"},
                    value="TPD4E05U06DQAR", ref="U805")
    setf(esd, "Reference", 104.14, 78.74)
    setf(esd, "Value", 104.14, 81.28)
    ydp, ydm, ycc1, ycc2 = pj(7).y, pj(8).y, pj(9).y, pj(10).y
    # D+ : over the top to the upper right channel, then out to the relay through R202
    sch.wire(pj(7), (124.46, ydp), (124.46, esd.pin("4").y), esd.pin("4"))
    sch.label("USB_DP_C", (39.37, ydp))
    r_dp = res(sch, (109.22, ydp - 7.62), "0R", "right", lead=5.08)
    sch.wire((109.22, ydp), (109.22, ydp - 7.62))
    sch.label("RLY_USB_DP", sch.wire(r_dp.pin("2"), r_dp.pin("2").dx(2.54)))
    # D- : straight into the upper left channel; leaves through R203 in the pocket above it
    sch.wire(pj(8), esd.pin("1"))
    sch.label("USB_DM_C", (39.37, ydm))
    r_dm = res(sch, (55.88, ydm - 7.62), "0R", "right", lead=5.08)
    sch.wire((55.88, ydm), (55.88, ydm - 7.62))
    sch.label("RLY_USB_DM", sch.wire(r_dm.pin("2"), r_dm.pin("2").dx(2.54)))
    # CC1 : straight into the lower left channel
    sch.wire(pj(9), esd.pin("2"))
    sch.label("CC1", (39.37, ycc1))
    rcc1 = rshunt(sch, (73.66, ycc1), "5.1k", dnp=True)
    # CC2 : under the array to the lower right channel
    sch.wire(pj(10), (121.92, ycc2), (121.92, esd.pin("5").y), esd.pin("5"))
    sch.label("CC2", (39.37, ycc2))
    rcc2 = rshunt(sch, (73.66, ycc2), "5.1k", dnp=True)
    gnd(sch, sch.stub(esd.pin("3"), 2.54))
    sch.no_connect(esd.pin("6"), esd.pin("7"), esd.pin("9"), esd.pin("10"))
    sch.text("%s, %s: fit ONLY if CC1/CC2 measure open" % (rcc1.ref, rcc2.ref), (83.82, 123.19))
    sch.text("to GND on the donor board (two 5.1k in", (83.82, 125.35))
    sch.text("parallel = no valid sink).", (83.82, 127.51))
    # charge LED
    yl = pj(11).y
    r_led = res(sch, pj(11), "470R", "right", lead=22.86)
    sch.label("LED_CHG_A", (39.37, yl))
    sch.power("VBUS", sch.wire(r_led.pin("2"), (124.46, yl)))
    sch.text("red LED on the USB board: anode on the flex, cathode to GND (ASSUMED).", (63.5, yl + 4.445))
    sch.text("Lit while USB power is present; charge state is shown by the MAIN L LEDs.", (63.5, yl + 6.605))

    # ------------------------------------------------------------------
    # Charger with power path
    # ------------------------------------------------------------------
    sch.box("U801: BQ25180 linear charger with power path (I2C 0x6A)", 149.86, 20.32, 288.29, 133.35)
    note(sch, 152.4, 27.94, [
        "No switching noise beside the ANC mics. Reset default is only 10 mA: the ESP32 writes ICHG = 400 mA,",
        "battery OCP 1.5 A and the watchdog at every boot. /INT and gauge ALRT: test pads only (polled over I2C).",
    ])
    u1 = sch.place("openheadphone_jlc:BQ25180YBG", x=200.66, y=50.8, value="BQ25180YBGR", ref="U801",
                   fields={"LCSC": "C3682423"})
    vin, sys_, bat = u1.pin("IN"), u1.pin("SYS"), u1.pin("BAT")
    sch.wire(vb, vin)
    cshunt(sch, (162.56, yv), "1u")
    cshunt(sch, (175.26, yv), "1u")
    # SYS -> VSYS
    sch.wire(sys_, (236.22, sys_.y))
    sch.power(VSYS, (218.44, sys_.y))
    cshunt(sch, (226.06, sys_.y), "10u 25V", value_at=None)
    pad(sch, (236.22, sys_.y), "TP_VSYS", "up")
    # /INT with pull-up
    pint = u1.pin("A1")
    pad(sch, sch.wire(pint, (246.38, pint.y)), "CHG_INT_N", "right")
    # I2C trunk (SDA outer, SCL inner), runs down to the gauge
    XSCL, XSDA = 254.0, 256.54
    sda1, scl1 = u1.pin("SDA"), u1.pin("SCL")
    # thermistor input
    ts = u1.pin("D1")
    xts = 180.34
    sch.wire(ts, (xts, ts.y), (xts, 78.74), (157.48, 78.74))
    sch.label("CHG_TS", (160.02, 78.74))
    rt = sch.shunt("Device:Thermistor_NTC", (157.48, 78.74), "10k NTC", to=GND, dir="down", dnp=True,
              ref="RT?", footprint=F_R, fields={"LCSC": "C77131"}, side="right")
    rts = rshunt(sch, (170.18, 78.74), "10k", dnp=True)
    j7 = sch.place_at_pin("openheadphone_jlc:XM4_THM_FPC_4", pin="1", at=(172.72, 101.6), ref="J807",
                          value=common.FFC_MPN[4], footprint=common.ffc(4),
                          fields={"LCSC": common.FFC_LCSC[4]})
    sch.wire((xts, 78.74), (xts, j7.pin("1").y), j7.pin("1"))
    gnd(sch, sch.wire(j7.pin("2"), j7.pin("2").dx(5.08)), rot=90)
    pad(sch, j7.pin("3").dx(5.08), "THM3", "right")
    sch.wire(j7.pin("3"), j7.pin("3").dx(5.08))
    pad(sch, j7.pin("4").dx(5.08), "THM4", "right")
    sch.wire(j7.pin("4"), j7.pin("4").dx(5.08))
    gnd(sch, sch.stub(j7.pin("MP"), 2.54))
    note(sch, 152.4, 62.23, [
        "TS: donor battery NTC",
        "via J807 (THM R flex;",
        "pinout and 10k value",
        "ASSUMED). %s: NTC" % rt.ref,
        "on board. %s: no" % rts.ref,
        "temperature check.",
        "Use ONE of the three.",
    ])
    # ground and battery pins
    gnd(sch, sch.stub(u1.pin("GND"), 2.54))
    ybat = 213.36
    sch.wire(bat, (bat.x, 86.36), (205.74, 86.36))
    cshunt(sch, (205.74, 86.36), "4.7u")
    note(sch, 199.39, 105.41, ["Capacitors right at the balls. NTC return",
                              "goes to GND at ball D2."])

    # ------------------------------------------------------------------
    # Fuel gauge
    # ------------------------------------------------------------------
    sch.box("U802: MAX17048 fuel gauge", 198.12, 138.43, 288.29, 198.12)
    note(sch, 200.66, 146.05, [
        "I2C 0x36. Voltage-model gauge, no sense",
        "resistor. VDD is the sense input: route",
        "VDD/CELL as their own trace from the BAT",
        "capacitor pad.",
    ])
    u2 = sch.place("openheadphone_jlc:MAX17048", x=231.14, y=167.64, value="MAX17048G+T10", ref="U802",
                   fields={"LCSC": "C2682616"})
    vdd = u2.pin("VDD")
    sch.wire((bat.x, vdd.y), vdd)
    cshunt(sch, (203.2, vdd.y), "100n")
    cell, qs = u2.pin("CELL"), u2.pin("QSTRT")
    sch.wire(cell, (213.36, cell.y), (213.36, vdd.y))
    gb2 = P(u2.pin("GND").x, u2.pin("GND").y + 2.54)
    sch.wire(qs, (210.82, qs.y), (210.82, gb2.y), gb2)
    sch.wire(u2.pin("CTG"), (u2.pin("CTG").x, gb2.y), gb2)
    sch.wire(u2.pin("EP"), (u2.pin("EP").x, gb2.y), gb2)
    sch.wire(u2.pin("GND"), gb2)
    gnd(sch, sch.wire((u2.pin("EP").x, gb2.y), (u2.pin("EP").x + 5.08, gb2.y)))
    alrt = u2.pin("5")
    pad(sch, sch.wire(alrt, (264.16, alrt.y)), "FG_ALRT_N", "right")
    # I2C trunk ends in the gauge
    sch.wire(scl1, (XSCL, scl1.y), (XSCL, u2.pin("SCL").y), u2.pin("SCL"))
    sch.wire(sda1, (XSDA, sda1.y), (XSDA, u2.pin("SDA").y), u2.pin("SDA"))

    # ------------------------------------------------------------------
    # Battery input
    # ------------------------------------------------------------------
    sch.box("Battery input: fuse and reverse-polarity FET", 15.24, 170.18, 146.05, 251.46)
    note(sch, 17.78, 177.8, [
        "Donor cell LIS1662HNPC, 1S 1100 mAh, own protection PCM, red + / black - .",
        "Donor plug type NOT identified: J806 footprint is a placeholder (not fitted);",
        "solder the two leads to the BAT+ / BAT- pads until the plug is measured.",
    ])
    j6 = sch.place("Connector_Generic_MountingPin:Conn_01x02_MountingPin", ref="J806", value="BAT (plug TBD)", x=27.94, y=ybat,
                   mirror="y", dnp=True,
                   footprint="Connector_JST:JST_ACH_BM02B-ACHSS-GAN-ETF_1x02-1MP_P1.20mm_Vertical",
                   fields={"LCSC": ""})
    setf(j6, "Reference", 27.94, 204.47)
    setf(j6, "Value", 27.94, 207.01)
    bp, bn = j6.pin("1"), j6.pin("2")
    pad(sch, (40.64, ybat), "BAT+", "up", footprint=F_BAT)
    f2 = sch.series("Device:Fuse", bp, "right", lead=17.78, value="2A",
                    footprint="Fuse:Fuse_0603_1608Metric", fields={"LCSC": "C136331"})
    q3 = sch.place_at_pin("Transistor_FET:AO3401A", pin="D", at=(81.28, ybat), rot=90,
                          footprint=F_SOT23, fields={"LCSC": "C15127"})
    setf(q3, "Reference", 90.17, 219.71, "left")
    setf(q3, "Value", 90.17, 222.25, "left")
    sch.wire(f2.pin("2"), q3.pin("D"))
    gnd(sch, sch.stub(q3.pin("G"), 5.08))
    src = q3.pin("S")
    sch.wire(src, (bat.x, ybat), (bat.x, 86.36))
    # DNP bypass of the FET
    xa, xb = 68.58, 101.6
    rb = res(sch, (xa, ybat - 12.7), "0R", "right", lead=12.7, dnp=True)
    sch.wire((xa, ybat), (xa, ybat - 12.7))
    sch.wire(rb.pin("2"), (xb, ybat - 12.7), (xb, ybat))
    sch.power("+BATT", (111.76, ybat))
    sch.pwr_flag((121.92, ybat))
    pad(sch, (132.08, ybat), "TP_VBAT", "up")
    # battery minus
    sch.wire(bn, (55.88, bn.y))
    pad(sch, (55.88, bn.y), "BAT-", "right", footprint=F_BAT)
    gnd(sch, sch.wire((48.26, bn.y), (48.26, bn.y + 7.62)))
    sch.pwr_flag((40.64, bn.y), rot=180)
    gnd(sch, sch.stub(j6.pin("MP"), 2.54))
    note(sch, 60.96, 237.49, [
        "%s: body diode conducts first, then the channel (gate at GND);" % q3.ref,
        "a reversed pack leaves it off. Adds about 50 mOhm. %s may be 0R." % f2.ref,
        "%s (not fitted): bypass if lower loss is preferred over protection." % rb.ref,
    ])

    # ------------------------------------------------------------------
    # Relay cable
    # ------------------------------------------------------------------
    sch.box("Relay cable entry (J801 is on the root sheet)", 295.91, 20.32, 405.13, 151.13)

    def pr(n):
        """Entry point of relay wire n (J801's board-side pin n on the root sheet)."""
        return P(375.92, 40.64 + RELAY_OFF[n - 1])

    note(sch, 298.45, 27.94, [
        "The ports on the right are J801's board-side pins; J801, the cable and",
        "MAIN L's J1 are drawn on sheet 1. Wire order of the donor cable",
        "(1:1 or reversed) UNVERIFIED: buzz it out first.",
    ])
    note(sch, 298.45, 40.64, [
        "VSYS_R (3.0-4.6 V, always live) leaves on J801 pins 1-2,",
        "GND_R on pins 3-4: both are joined to the pins on sheet 1.",
    ])
    note(sch, 298.45, 58.42, [
        "I2C: 100R series here, no pull-ups on SUB R",
        "(they are on MAIN L, 2.2k to +3V3).",
    ])
    # USB pair
    sch.label("RLY_USB_DP", sch.wire(pr(5), (353.06, pr(5).y)))
    sch.label("RLY_USB_DM", sch.wire(pr(6), (353.06, pr(6).y)))
    sch.hlabel("RLY_USB_DP", pr(5), "bidirectional", rot=0)
    sch.hlabel("RLY_USB_DM", pr(6), "bidirectional", rot=0)
    sch.text("from J809 (Full-Speed only", (322.58, pr(5).y))
    sch.text("on this unshielded pair)", (322.58, pr(6).y))
    # I2C with 100R series, no pull-ups on this board
    ysda, yscl = pr(7).y, pr(8).y
    r_sda = res(sch, pr(7), "100R", "left", lead=27.94)
    r_scl = res(sch, pr(8), "100R", "left", lead=27.94)
    sch.hlabel("RLY_SDA", pr(7), "bidirectional", rot=0)
    sch.hlabel("RLY_SCL", pr(8), "bidirectional", rot=0)
    sch.wire(r_sda.pin("2"), (XSDA, ysda))
    sch.wire(r_scl.pin("2"), (XSCL, yscl))
    # wake line: driven by the USB-plug FET below
    yint = pr(9).y
    sch.hlabel("SUB_INT_N", pr(9), "output", rot=0)
    sch.text("open drain, low = wake", (325.12, yint - 1.27))
    # audio pass-through
    names = {10: "SPK_R_P", 11: "SPK_R_N", 12: "FF_R", 13: "FB_R", 14: "MIC_AGND_R"}
    pads = {10: ("SP801", "SPK+ (red)"), 11: ("SP802", "SPK- (natural)"), 12: ("SP803", "FF core (black)"),
            13: ("SP804", "FB core (white)"), 14: ("SP805", "FF shield")}
    xp = 350.52
    for n in range(10, 15):
        sch.wire(pr(n), (xp, pr(n).y))
        sch.hlabel(names[n], pr(n), "passive", rot=0)
        wire_pad(sch, (xp, pr(n).y), *pads[n])
    y6 = pr(14).y + 5.08
    sch.wire((370.84, pr(14).y), (370.84, y6), (xp, y6))
    wire_pad(sch, (xp, y6), "SP806", "FB shield")
    sch.rect(325.12, pr(10).y - 6.35, 373.38, y6 + 10.16)
    sch.text("Audio straight through, no parts", (326.39, pr(10).y - 3.81))
    sch.text("solder pads for the right driver and", (326.39, y6 + 6.35))
    sch.text("ANC mics; codec + bias are on MAIN L", (326.39, y6 + 8.51))

    # ------------------------------------------------------------------
    # USB-plug wake
    # ------------------------------------------------------------------
    sch.box("USB plug wake", 295.91, 176.53, 405.13, 236.22)
    yw, xg = 213.36, 350.52
    qk = sch.place_at_pin("Transistor_FET:2N7002", pin="G", at=(xg, yw),
                          footprint=F_SOT23, fields={"LCSC": "C8545"})
    ck = sch.series(C, (xg - 22.86, yw), "right", lead=2.54, value="1u", footprint=F_C,
                    fields={"LCSC": common.LCSC_C["1u"]})
    sch.power("VBUS", (xg - 22.86, yw))
    sch.wire(ck.pin("2"), qk.pin("G"))
    rk = rshunt(sch, (xg - 7.62, yw), "1M", side="left")
    gnd(sch, sch.stub(qk.pin("S"), 2.54))
    dk = qk.pin("D")
    sch.wire(pr(9), (322.58, yint), (322.58, 157.48), (340.36, 157.48), (340.36, 195.58), (dk.x, 195.58), dk)
    note(sch, 368.3, 184.15, [
        "Plugging USB puts a pulse of",
        "about 1 s on the gate (%s x %s)" % (ck.ref, rk.ref),
        "and pulls SUB_INT_N low: the",
        "power latch on MAIN L starts",
        "the 3V3 rail with no firmware",
        "running anywhere.",
        "",
        "Open drain: SUB_INT_N is pulled",
        "up to VSYS on MAIN L. The gate",
        "sees the full VBUS step (2N7002",
        "gate rating 20 V; the donor USB",
        "board has its own OVP).",
    ], size=1.1)

    # ------------------------------------------------------------------
    # notes
    # ------------------------------------------------------------------
    note(sch, 152.4, 229.87, ["Power path"], size=1.8, bold=True)
    note(sch, 152.4, 234.95, [
        "USB 5 V -> J809 -> %s -> %s -> VBUS -> BQ25180 IN (25 V tolerant, OVP 5.7 V)." % (f1.ref, fb1.ref),
        "Battery -> %s -> %s -> +BATT -> BQ25180 BAT. SYS = VSYS: battery minus 55 mOhm," % (f2.ref, q3.ref),
        "or 4.5 V regulated when USB is present (input limit 500 mA, battery supplements).",
        "VSYS_R feeds relay pins 1-2 (MAIN L buck-boost) and nothing else. Keep total capacitance on",
        "VSYS, both boards, below 100 uF (BQ25180 limit): 10 uF here, 54 uF on MAIN L.",
        "Off-state drain of this board: about 7 uA (charger 4, gauge 3).",
        "Not fitted by default: %s." % ", ".join(p.ref for p in sch.parts if p.dnp),
    ])
    note(sch, 152.4, 257.81, ["Verify on a real unit before layout"], size=1.8, bold=True)
    note(sch, 152.4, 262.89, [
        "- J809 USB board FFC pinout, and CC1 / CC2 resistance to GND",
        "  (fit %s / %s only if open)" % (rcc1.ref, rcc2.ref),
        "- J807 thermistor flex pinout and NTC value (10k assumed)",
        "- battery plug type (J806 is a placeholder footprint)",
        "- relay cable wire order, loop resistance of wires 1+2 / 3+4",
        "- FFC pitch (0.5 mm assumed) and contact side of every flex",
    ])
    note(sch, 228.6, 257.81, ["Firmware the hardware depends on"], size=1.8, bold=True)
    note(sch, 228.6, 262.89, [
        "- ESP32 writes the BQ25180 at every boot: ICHG 400 mA (reset",
        "  default is 10 mA), battery OCP 1.5 A, watchdog 40 s while",
        "  running, watchdog off just before power-off",
        "- keep I2C polling of this board to about 1 Hz while ANC runs",
        "  (SDA / SCL share the cable with the right audio wires)",
        "- no touch panel: play / pause, volume and skip are multi-press",
        "  gestures on the two buttons of the left cup",
    ])
    return sch


def build():
    return [build_power()]


if __name__ == "__main__":
    import sys
    import build
    sys.exit(build.main(sys.argv[1:]))
