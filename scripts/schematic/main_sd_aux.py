#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""MAIN L sheet 4 (microSD) and sheet 7 (aux input).

    python main_sd_aux.py [outdir]    preview: writes both sheets alone and runs check.py

build() returns [sd_sheet, aux_sheet]; nothing is written at import time.
Symbols: gen_syms_sd_aux.py (merged into the project library by gen_symbols.py).
"""
import sys

import common
from common import C0402, C0603, R0402, L0402, TP_FP, PAD_FP
import schgen  # noqa: F401
from schgen import Sheet, P

SOD882 = "Diode_SMD:D_SOD-882"
LCSC = dict(common.LCSC_R)
LCSC.update(common.LCSC_C)


def R(sch, fn, at, value, **kw):
    kw.setdefault("footprint", R0402)
    kw.setdefault("fields", {"LCSC": LCSC[value]})
    return getattr(sch, fn)("Device:R", at, value=value, **kw)


def C(sch, fn, at, value, key=None, **kw):
    kw.setdefault("footprint", C0402)
    kw.setdefault("fields", {"LCSC": LCSC[key or value]})
    return getattr(sch, fn)("Device:C", at, value=value, **kw)


def note(sch, x, ytop, s):
    """Free text whose TOP edge is at ytop (sch.text anchors the bottom of the block)."""
    sch.text(s, (x, ytop + 2.06 * (s.count("\n") + 1)))


# =============================================================================================
# Sheet 4: microSD
# =============================================================================================
def build_sd():
    sch = Sheet("microSD", paper="A4", project="OpenHeadphone", number=4, rev="A")
    sch.file = "main_sd.kicad_sch"

    # ------------------------------------------------------------------ card power switch
    sch.box("Card power switch", 15.24, 15.24, 104.14, 72.39)
    note(sch, 49.53, 16.51, "TPS22917 load switch: +3V3 -> +3V3_SD while\n"
                            "SD_PWR_EN is high. Off = card AND its\n"
                            "pull-ups unpowered (0 uA in sleep).")
    note(sch, 55.88, 60.96, "C402 on CT slows the turn-on (limits card\ninrush). QOD tied to VOUT discharges\nthe rail when off.")
    u8 = sch.place("openheadphone_jlc:TPS22917DBV", value="TPS22917DBVR", x=83.82, y=43.18,
                   footprint="Package_TO_SOT_SMD:SOT-23-6", fields={"LCSC": "C2681320"})
    vin, ct, on, vout, qod = (u8.pin(n) for n in ("VIN", "CT", "ON", "VOUT", "QOD"))
    y_rail_in = 33.02
    # +3V3 in, with its cap
    sch.wire(vin, vin.dx(-2.54), P(vin.x - 2.54, y_rail_in), P(35.56, y_rail_in))
    sch.power("+3V3", P(35.56, y_rail_in))
    C(sch, "shunt", P(45.72, y_rail_in), "1u")
    # CT cap goes to VIN (datasheet), drawn in line with the CT pin
    cct = C(sch, "series", ct, "1n", dir="left", lead=5.08)
    sch.wire(cct.pin("2"), P(58.42, ct.y), P(58.42, y_rail_in))
    # ON: from the ESP32, pulled down so the card is off while the ESP32 is in reset
    y_on = 55.88
    sch.wire(on, on.dx(-2.54), P(on.x - 2.54, y_on), P(30.48, y_on))
    sch.hlabel("SD_PWR_EN", P(30.48, y_on), "input", rot=180)
    R(sch, "shunt", P(45.72, y_on), "100k")
    sch.gnd(sch.stub(u8.pin("GND"), 2.54))
    # switched rail
    y_rail = vout.y
    x_vdd = 228.6
    sch.wire(vout, P(x_vdd, y_rail))
    sch.wire(qod, qod.dx(5.08), P(qod.x + 5.08, y_rail))
    sch.label("+3V3_SD", P(106.68, y_rail))

    # ------------------------------------------------------------------ socket
    xs, ys = 256.54, 121.92
    sch.box("microSD socket", 232.41, 96.52, 284.48, 152.4)
    note(sch, 259.08, 98.0, "push-push, with\ncard-detect switch")
    j = sch.place("Connector:Micro_SD_Card_Det_Hirose_DM3AT", value="DM3AT-SF-PEJM5", x=xs, y=ys,
                  footprint="Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5",
                  fields={"LCSC": "C114218"})
    px = j.pin("CLK").x                                  # x of the socket pins
    # bus on the left at 5.08 pitch, in socket pin order (no crossings in the fan-in)
    xl = 30.48
    rows = {"SD_D2": ys - 15.24, "SD_D3": ys - 10.16, "SD_CMD": ys - 5.08, "SD_CLK": ys,
            "SD_D0": ys + 5.08, "SD_D1": ys + 10.16, "SD_CD_N": ys + 30.48}
    pin_of = {"SD_D2": "DAT2", "SD_D3": "DAT3/CD", "SD_CMD": "CMD", "SD_CLK": "CLK",
              "SD_D0": "DAT0", "SD_D1": "DAT1", "SD_CD_N": "DET_B"}
    mid = {"SD_D2": px - 12.7, "SD_D3": px - 15.24, "SD_D1": px - 15.24, "SD_CD_N": px - 12.7}
    for net, y in rows.items():
        shape = {"SD_CLK": "input", "SD_CD_N": "output"}.get(net, "bidirectional")
        sch.hlabel(net, P(xl, y), shape, rot=180)
        start = P(xl, y)
        if net == "SD_CLK":
            r = R(sch, "series", start, "22R", dir="right", lead=7.62,
                  ref_at=(-0.762, -2.54, "right"), value_at=(0.762, -2.54, "left"))
            start = r.pin("2")
        pin = j.pin(pin_of[net])
        if net in mid:
            sch.wire(start, pin, via="hvh", mid=mid[net])
        else:
            sch.wire(start, pin)
    note(sch, 20.32, 92.71, "SDIO 4-bit, 3.3 V, to the ESP32-S31 (IO20..IO25, fixed SDIO pins).\n"
                            "Lines are drawn in socket pin order.\nR402 (CLK source termination): place at the module pad.")
    # VDD from the switched rail, decoupled where it enters the socket
    vdd = j.pin("VDD")
    sch.wire(P(x_vdd, y_rail), P(x_vdd, vdd.y), vdd)
    sch.wire(P(x_vdd, 73.66), P(x_vdd + 25.4, 73.66))
    C(sch, "shunt", P(x_vdd + 12.7, 73.66), "4.7u", key="4.7u/0603", footprint=C0603)
    C(sch, "shunt", P(x_vdd + 25.4, 73.66), "100n")
    sch.text("card supply decoupling,\nplace at J401 pin 4", (238.76, 69.85))
    # VSS and DET_A to ground
    xg = px - 7.62
    vss, deta = j.pin("VSS"), j.pin("DET_A")
    sch.wire(vss, P(xg, vss.y), P(xg, 142.24))
    sch.wire(deta, P(xg, deta.y))
    sch.gnd(P(xg, 142.24))
    sh = j.pin("SHIELD")
    sch.wire(sh, sh.dx(2.54), P(sh.x + 2.54, sh.y + 5.08))
    sch.gnd(P(sh.x + 2.54, sh.y + 5.08))
    note(sch, 236.22, 143.51, "DET switch closes to GND with a\ncard in: SD_CD_N low = card present.")

    # ------------------------------------------------------------------ pull-ups
    sch.box("Pull-ups on the switched rail", 116.84, 22.86, 172.72, 58.42)
    note(sch, 118.11, 27.94, "10k on CMD and DAT0..3 (SD spec). None on CLK.")
    for i, net in enumerate(("SD_D2", "SD_D3", "SD_CMD", "SD_D0", "SD_D1")):
        x = 121.92 + 10.16 * i
        r = R(sch, "series", P(x, y_rail), "10k", dir="down", lead=5.08)
        sch.wire(r.pin("2"), P(x, rows[net]))
    # card-detect pull-up is on the always-present +3V3 (card detect works with the card rail off)
    R(sch, "shunt", P(48.26, rows["SD_CD_N"]), "100k", to="+3V3", dir="up")
    note(sch, 55.88, 142.24, "Pull-up on +3V3 (not the switched rail):\ncard detect works while the card is off.")

    # ------------------------------------------------------------------ ESD
    esd = dict(value="TPD4E05U06DQAR", footprint="Package_SON:USON-10_2.5x1.0mm_P0.5mm",
               fields={"LCSC": "C138714"})
    esd.update(ref_at=(0, -15.24, "center"), value_at=(0, -12.7, "center"))
    sch.box("ESD, socket pins 1-5", 175.26, 55.88, 220.98, 102.87)
    u9 = sch.place("Power_Protection:TPD4E05U06DQA", x=198.12, y=81.28, **esd)
    for pn, dxo, net in (("1", -7.62, "SD_D2"), ("2", -5.08, "SD_D3"),
                         ("5", 2.54, "SD_CMD"), ("4", 5.08, "SD_CLK")):
        p = u9.pin(pn)
        sch.wire(p, p.dx(dxo), P(p.x + dxo, rows[net]))
    sch.gnd(sch.stub(u9.pin("3"), 2.54))
    sch.nc_rest(u9)

    sch.rect(121.92, 154.94, 172.72, 195.58)       # stays clear of the A4 frame (inner line at 198)
    sch.text("ESD, pins 7-9", (132.08, 159.385), size=2.0, bold=True)
    esd.update(ref_at=(5.08, 12.7, "left"), value_at=(5.08, 15.24, "left"))
    u10 = sch.place("Power_Protection:TPD4E05U06DQA", x=147.32, y=175.26, **esd)
    for pn, dxo, net in (("1", -5.08, "SD_D1"), ("2", -7.62, "SD_D0"), ("4", 2.54, "SD_CD_N")):
        p = u10.pin(pn)
        sch.wire(p, p.dx(dxo), P(p.x + dxo, rows[net]))
    sch.gnd(sch.stub(u10.pin("3"), 2.54))
    sch.nc_rest(u10)
    note(sch, 176.53, 156.21, "ESD arrays: place both within 5 mm of J401.\nPins 6, 7, 9, 10 are the same nets passing\nthrough the package (flow-through layout).")
    return sch


# =============================================================================================
# Sheet 7: aux input
# =============================================================================================
def build_aux():
    sch = Sheet("Aux input", paper="A3", project="OpenHeadphone", number=7, rev="A")
    sch.file = "main_aux.kicad_sch"

    x0, yM = 233.68, 137.16            # ADC origin; yM = the AUX_GND reference line
    yL, yR = yM - 15.24, yM + 15.24    # left and right signal lines
    PITCH = 15.24

    u = sch.place("openheadphone_jlc:ES7243E", x=x0, y=yM, fields={"LCSC": "C2929446"},
                  ref_at=(-10.795, -33.02, "left"), value_at=(-10.795, -30.48, "left"),
                  footprint="Package_DFN_QFN:WQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm")
    assert abs(u.pin("AINLP").y - yL) < 1e-6 and abs(u.pin("AINRP").y - yR) < 1e-6

    # ------------------------------------------------------------------ jack wire pads
    xp = 43.18
    sch.box("Jack wire pads + ESD", 20.32, 91.44, 88.9, 177.8)
    note(sch, 21.59, 96.52, "4 enamelled wires from the donor JACK L board.\n"
         "Pad functions ASSUMED (no source documents\nthem): verify on a real unit before layout.\n"
         "TVS: bidirectional, 5 V stand-off, so a ground-\ncentred 2 Vrms line signal passes untouched.")
    pad = {}
    for ref, val, y in (("SP3", "AUX_L (tip)", yL), ("SP5", "AUX_GND (sleeve)", yM),
                        ("SP4", "AUX_R (ring)", yR)):
        s = sch.place(common.SOLDER_PAD, ref=ref, value=val, x=xp + 3.81, y=y,
                      footprint=PAD_FP, fields={"LCSC": ""},
                      ref_at=(-7.62, -1.27, "right"), value_at=(-7.62, 1.27, "right"))
        pad[ref] = s.pin("1")
    x_end = 190.5                       # where the reference line splits to the two N inputs
    sch.wire(pad["SP5"], P(x_end, yM))
    sch.gnd(P(53.34, yM))
    tvs = dict(value="PESD5V0S1BL", footprint=SOD882, fields={"LCSC": "C84374"})
    sch.series("Device:D_TVS", P(66.04, yL), "down", lead=3.81, **tvs)
    # the lower parts sit 5.08 mm to the right of the upper ones: no 4-way junctions on AUX_GND
    sch.series("Device:D_TVS", P(71.12, yR), "up", lead=3.81, **tvs)
    sch.wire(P(66.04, yL + 11.43), P(66.04, yM))
    sch.wire(P(71.12, yM), P(71.12, yR - 11.43))
    note(sch, 21.59, 165.1, "AUX_GND is net GND: tied to the plane here at SP5,\nthen routed as its own trace to the divider\n"
         "and the AINxN caps (layout rule, same net).")

    # ------------------------------------------------------------------ bypass tap test pads
    sch.box("Bypass taps", 91.44, 91.44, 119.38, 177.8)
    note(sch, 92.71, 96.52, "Row of 3 pads next to\nthe SPK pads (sheet 6):\nhook for a future\nunpowered-bypass\ndaughterboard.\nNot used in rev A.")
    xt = 104.14
    tp = dict(footprint=TP_FP, fields={"LCSC": ""})
    sch.place_at_pin("Connector:TestPoint", "1", P(xt, yL), value="AUX_L", ref_at=(2.54, -5.08, "left"), value_at=(2.54, -2.54, "left"), **tp)
    sch.place_at_pin("Connector:TestPoint", "1", P(xt, yM), value="AUX_GND", ref_at=(2.54, -5.08, "left"), value_at=(2.54, -2.54, "left"), **tp)
    sch.place_at_pin("Connector:TestPoint", "1", P(xt, yR), value="AUX_R", rot=180, ref_at=(2.54, 2.54, "left"), value_at=(2.54, 5.08, "left"), **tp)

    # ------------------------------------------------------------------ attenuator + RF filter
    sch.box("Attenuator and RF low-pass", 121.92, 91.44, 172.72, 177.8)
    note(sch, 123.19, 96.52, "10k into 10k || 8k (ADC input) = about\n-10 dB: clips near 3.2 Vrms at the jack.\n"
         "1 nF: low-pass at about 50 kHz.\nThe 20k to ground also bleeds the tip.")
    xn = 147.32                         # divider node
    for y, side, d, xn in ((yL, "top", "down", xn), (yR, "bottom", "up", xn + 5.08)):
        sch.wire(pad["SP3" if y == yL else "SP4"], P(127.0, y))
        r = R(sch, "series", P(127.0, y), "10k", dir="right", lead=2.54, side=side)
        sch.wire(r.pin("2"), P(x_end - 7.62, y))
        rs = R(sch, "series", P(xn, y), "10k", dir=d, lead=3.81)
        cs = C(sch, "series", P(xn + 12.7, y), "1n", dir=d, lead=3.81)
        sch.wire(rs.pin("2"), P(xn, yM))
        sch.wire(cs.pin("2"), P(xn + 12.7, yM))

    # ------------------------------------------------------------------ ADC
    sch.box("Aux ADC (ES7243E): I2S slave on the ESP32's 2nd I2S port, I2C 0x10",
            175.26, 60.96, 335.28, 200.66)
    # AC coupling, 4 caps in one column
    xc = x_end - 7.62 + 10.16           # pin 1 of the coupling caps
    for y, pn, side in ((yL, "AINLP", "top"), (yM - 2.54, "AINLN", "top"),
                        (yM + 2.54, "AINRN", "bottom"), (yR, "AINRP", "bottom")):
        if pn in ("AINLN", "AINRN"):
            sch.wire(P(x_end, yM), P(x_end, y), P(xc, y))
        else:
            sch.wire(P(x_end - 7.62, y), P(xc, y))
        c = C(sch, "series", P(xc, y), "4.7u", dir="right", side=side)
        sch.wire(c.pin("2"), u.pin(pn))
    note(sch, 177.8, yM - 34.29, "4.7u AC coupling. AINxN return\nto the jack ground\n(pseudo-differential input).")
    # reference caps
    refp, refq = u.pin("REFP"), u.pin("REFQ")
    C(sch, "shunt", sch.wire(refp, refp.dx(-22.86)), "1u", side="left")
    C(sch, "shunt", sch.wire(refq, refq.dx(-10.16)), "1u", side="left")
    # analog supply: +3V3 -> ferrite -> +3.3VA, caps on the rail right at VDDA
    vdda = sch.stub(u.pin("VDDA"), 20.32)
    y_sup = vdda.y
    sch.power("+3.3VA", vdda)
    xa = vdda.x
    C(sch, "shunt", P(xa - 12.7, y_sup), "1u", side="left")
    C(sch, "shunt", P(xa - 27.94, y_sup), "10u", key="10u/0603", footprint=C0603, side="left")
    xf = xa - 40.64
    sch.wire(vdda, P(xf, y_sup))
    fb = sch.series("Device:FerriteBead_Small", P(xf, y_sup), "up", value="BLM15AG601SN1D",
                    footprint=L0402, fields={"LCSC": "C76884", "MPN": "BLM15AG601SN1D"},
                    ref_at=(3.0, -1.27, "left"), value_at=(3.0, -3.81, "left"))
    sch.pwr_flag(P(xa - 20.32, y_sup))
    sch.power("+3V3", sch.stub(fb.pin("2"), 2.54))
    note(sch, 177.8, 67.31, "Analog supply: +3V3 through a 600R ferrite,\n10u + 1u at VDDA (about 8 mA).")
    # digital supplies, one 100n at each pin
    for pn in ("VDDD", "VDDP"):
        top = sch.stub(u.pin(pn), 20.32)
        sch.power("+3V3", top)
        sch.decouple(top, "100n", side="right", dist=5.08, fields={"LCSC": LCSC["100n"]})
    note(sch, 265.43, y_sup - 1.27, "100n at each pin.\nVDDD must be 3.3 V\nfor fs above 24 kHz.")
    for pn in ("GNDA", "GNDD", "PGND"):
        sch.gnd(sch.stub(u.pin(pn), 2.54))

    # digital side: ports on the right edge of the group
    xh = 312.42
    for pn, net, shape in (("CCLK", "I2C_SCL", "bidirectional"), ("CDATA", "I2C_SDA", "bidirectional"),
                           ("MCLK", "I2S1_MCLK", "input"), ("SCLK", "I2S1_BCLK", "input"),
                           ("LRCK", "I2S1_WS", "input")):
        p = u.pin(pn)
        sch.wire(p, P(xh, p.y))
        sch.hlabel(net, P(xh, p.y), shape, rot=0)
    sdo = u.pin("SDOUT/AD2")
    R(sch, "shunt", sdo.dx(27.94), "100k", lead=2.54)
    rs = R(sch, "series", sdo, "33R", dir="right", lead=38.1,
           ref_at=(-0.762, -2.54, "right"), value_at=(0.762, -2.54, "left"))
    sch.wire(rs.pin("2"), P(xh, sdo.y))
    sch.hlabel("I2S1_DIN", P(xh, sdo.y), "output", rot=0)
    tdm = u.pin("TDMIN")
    sch.wire(tdm, tdm.dx(12.7))
    R(sch, "shunt", tdm.dx(12.7), "100k", lead=2.54)
    ad0, ad1 = u.pin("AD0"), u.pin("AD1")
    sch.wire(ad0, ad0.dx(5.08), P(ad0.x + 5.08, ad1.y + 7.62))
    sch.wire(ad1, ad1.dx(5.08))
    sch.gnd(P(ad0.x + 5.08, ad1.y + 7.62))
    sch.text("I2C at 3.3 V (pull-ups on the MCU sheet)", (264.16, yM - 17.78))
    sch.text("MCLK 12.288 MHz = 256 fs at 48 kHz", (264.16, yM - 7.62))
    note(sch, 276.86, yM + 24.13, "SDOUT doubles as address strap AD2: R705 keeps\nit low at power-up (strap timing is not in the\n"
         "datasheet, UNVERIFIED). AD2 = AD1 = AD0 = 0\ngives I2C address 0x10. R706 damps the edge.\nTDMIN unused: R707 holds it low.")

    # ------------------------------------------------------------------ jack detect
    yd = 220.98
    sch.box("Jack detect", 20.32, 185.42, 172.72, 241.3)
    note(sch, 21.59, 190.5, "Switch type and polarity ASSUMED (a contact that shorts to AUX_GND in one state): verify on a real unit.\n"
         "Polarity is handled in firmware. 100k pull-up, then 10k + 100n: ESD current limit and 1 ms debounce.")
    s6 = sch.place(common.SOLDER_PAD, ref="SP6", value="JACK_DET (switch)", x=xp + 3.81, y=yd,
                   footprint=PAD_FP, fields={"LCSC": ""},
                   ref_at=(-7.62, -1.27, "right"), value_at=(-7.62, 1.27, "right")).pin("1")
    sch.series("Device:D_TVS", P(66.04, yd), "down", lead=2.54, **tvs)
    sch.gnd(P(66.04, yd + 10.16))
    R(sch, "shunt", P(83.82, yd), "100k", to="+3V3", dir="up", lead=2.54)
    r = R(sch, "series", P(96.52, yd), "10k", dir="right")
    sch.wire(s6, r.pin("1"))
    C(sch, "shunt", P(119.38, yd), "100n", lead=2.54)
    sch.wire(r.pin("2"), P(149.86, yd))
    sch.hlabel("JACK_DET", P(149.86, yd), "output", rot=0)
    return sch


def build():
    return [build_sd(), build_aux()]


if __name__ == "__main__":
    common.preview(build(), sys.argv[1] if len(sys.argv) > 1 else None)
