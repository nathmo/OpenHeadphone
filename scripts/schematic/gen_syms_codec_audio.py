#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Symbols of MAIN L sheets 5 and 6 (codec, audio IO): ADAU1787 (3 units:
digital, analog, supplies), SN74AVC4T774RSV, TPS7A2018PDBV, and SolderPad (the
one wire-pad symbol used by every sheet).  Library coordinates: Y up, 2.54 mm
pin length.

library_text() returns them as a kicad_symbol_lib; gen_symbols.py merges that
into lib/openheadphone_jlc.kicad_sym.

Ball/pin numbers checked against:
  ADAU1787 Rev. A p17-19 (Figure 9 + Table 12)
  SN74AVC4T774 SCES693I p5 Table 4-1, RSV column
  TPS7A20 p4 Figure 4-4 (DBV)
"""
ANG = {"left": 0, "right": 180, "top": 270, "bottom": 90}


def prop(name, value, x=0, y=0, hide=True, just=None):
    j = "\n\t\t\t\t(justify %s)" % just if just else ""
    return (
        '\t\t(property "%s" "%s"\n\t\t\t(at %s %s 0)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n%s'
        "\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)%s\n\t\t\t)\n\t\t)\n"
        % (name, value, x, y, "\t\t\t(hide yes)\n" if hide else "", j))


def pin(etype, x, y, side, name, number):
    return (
        "\t\t\t(pin %s line\n\t\t\t\t(at %s %s %d)\n\t\t\t\t(length 2.54)\n"
        '\t\t\t\t(name "%s"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
        '\t\t\t\t(number "%s"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n'
        % (etype, x, y, ANG[side], name, number))


def rect(x1, y1, x2, y2):
    return (
        "\t\t\t(rectangle\n\t\t\t\t(start %s %s)\n\t\t\t\t(end %s %s)\n"
        "\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n"
        "\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)\n" % (x1, y1, x2, y2))


def text(s, x, y):
    return (
        '\t\t\t(text "%s"\n\t\t\t\t(at %s %s 0)\n\t\t\t\t(effects\n\t\t\t\t\t(font\n\t\t\t\t\t\t(size 1.27 1.27)\n'
        "\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n" % (s, x, y))


def symbol(name, ref, footprint, datasheet, descr, lcsc, units, ref_at, val_at, unit_names=None):
    """units: list of dict(box=(x1,y1,x2,y2), pins=[(etype,x,y,side,name,number)], texts=[(s,x,y)])"""
    o = '\t(symbol "%s"\n' % name
    o += "\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n"
    o += "\t\t(duplicate_pin_numbers_are_jumpers no)\n"
    o += prop("Reference", ref, ref_at[0], ref_at[1], hide=False, just="left")
    o += prop("Value", name, val_at[0], val_at[1], hide=False, just="left")
    o += prop("Footprint", footprint)
    o += prop("Datasheet", datasheet)
    o += prop("Description", descr)
    o += prop("LCSC", lcsc)
    for i, u in enumerate(units, 1):
        o += '\t\t(symbol "%s_%d_1"\n' % (name, i)
        o += rect(*u["box"])
        for t in u.get("texts", []):
            o += text(*t)
        for p in u["pins"]:
            o += pin(*p)
        o += "\t\t)\n"
    o += "\t\t(embedded_fonts no)\n\t)\n"
    return o


def adau1787():
    L, R = -22.86, 22.86
    bi, inp, outp = "bidirectional", "input", "output"
    dig = dict(box=(-20.32, 30.48, 20.32, -35.56), texts=[("digital", 0, -33.02)], pins=[
        (inp, L, 27.94, "left", "SCL/SCLK", "B7"),
        (bi, L, 25.4, "left", "SDA/MISO", "B6"),
        (bi, L, 17.78, "left", "BCLK_0/MP1", "A2"),
        (bi, L, 12.7, "left", "FSYNC_0/MP0", "B2"),
        (bi, L, 7.62, "left", "SDATAI_0/MP2", "B1"),
        (bi, L, 2.54, "left", "SDATAO_0", "A1"),
        (inp, L, -17.78, "left", "~{PD}", "D4"),
        (inp, L, -25.4, "left", "ADDR0/~{SS}", "C6"),
        (inp, L, -27.94, "left", "ADDR1/MOSI", "C7"),
        # D6 / D3 are type D_IN in the datasheet (table 12) and are hard-tied to DGND on this
        # board, as the datasheet asks; they only become outputs if firmware selects MP11 / MP12
        (inp, L, -30.48, "left", "SELFBOOT/MP11", "D6"),
        (inp, L, -33.02, "left", "SW_EN/MP12", "D3"),
        (outp, R, 27.94, "right", "XTALO", "A6"),
        (inp, R, 15.24, "right", "XTALI/MCLKIN", "A7"),
        (bi, R, 5.08, "right", "BCLK_1/MP4", "C5"),
        (bi, R, 2.54, "right", "FSYNC_1/MP3", "D5"),
        (bi, R, 0, "right", "SDATAI_1/MP6", "C4"),
        (bi, R, -2.54, "right", "SDATAO_1/MP5", "C3"),
        (bi, R, -15.24, "right", "DMIC_CLK0/MP7", "B4"),
        (bi, R, -20.32, "right", "DMIC01/MP9", "B5"),
        (bi, R, -25.4, "right", "DMIC_CLK1/MP8", "C2"),
        (bi, R, -30.48, "right", "DMIC23/MP10", "B3"),
    ])
    L, R = -17.78, 17.78
    ana = dict(box=(-15.24, 25.4, 15.24, -40.64), texts=[("analog", -8.89, -38.1)], pins=[
        (inp, L, 20.32, "left", "AIN0", "F6"),
        (inp, L, 15.24, "left", "AIN1", "E5"),
        (inp, L, 10.16, "left", "AIN2", "F5"),
        (inp, L, 5.08, "left", "AIN3", "E4"),
        (outp, R, 20.32, "right", "HPOUTP0/LOUTP0", "E2"),
        (outp, R, 15.24, "right", "HPOUTN0/LOUTN0", "F1"),
        (outp, R, 10.16, "right", "HPOUTP1/LOUTP1", "C1"),
        (outp, R, 5.08, "right", "HPOUTN1/LOUTN1", "D2"),
        ("power_out", R, -5.08, "right", "MICBIAS0", "D7"),
        ("power_out", R, -20.32, "right", "MICBIAS1", "E6"),
        ("passive", R, -35.56, "right", "CM", "F4"),
    ])
    T, B = 10.16, -10.16
    pw = "power_in"
    sup = dict(box=(-50.8, 7.62, 60.96, -7.62), texts=[("supplies", 20.32, 0)], pins=[
        (inp, -45.72, T, "top", "REG_EN", "E3"),
        (pw, -40.64, T, "top", "AVDD", "F2"),
        (pw, -20.32, T, "top", "AVDD", "E7"),
        (pw, 0, T, "top", "HPVDD", "D1"),
        (pw, 35.56, T, "top", "IOVDD", "A5"),
        ("power_out", 55.88, T, "top", "DVDD", "A3"),
        (pw, -40.64, B, "bottom", "AGND", "F3"),
        (pw, -20.32, B, "bottom", "AGND", "F7"),
        (pw, 0, B, "bottom", "HPGND", "E1"),
        (pw, 45.72, B, "bottom", "DGND", "A4"),
    ])
    return symbol(
        "ADAU1787", "U", "openheadphone_jlc:ADAU1787_WLCSP-42_2.695x2.320mm_P0.35mm",
        "https://www.analog.com/media/en/technical-documentation/data-sheets/ADAU1787.pdf",
        "4 ADC + 2 DAC low-power ANC codec with FastDSP, differential headphone driver, WLCSP-42 0.35 mm",
        "C654422", [dig, ana, sup], (-20.32, 33.02), (-20.32, 35.56))


def avc4t774():
    L, R = -15.24, 15.24
    bi, inp, pw = "bidirectional", "input", "power_in"
    u = dict(box=(-12.7, 17.78, 12.7, -22.86),
             texts=[("A: 3V3", -7.62, -8.89), ("B: 1V8", 7.62, -10.16)], pins=[
        (bi, L, 10.16, "left", "A1", "1"),
        (bi, L, 5.08, "left", "A2", "2"),
        (bi, L, 0, "left", "A3", "3"),
        (bi, L, -5.08, "left", "A4", "4"),
        (inp, L, -12.7, "left", "DIR3", "5"),
        (inp, L, -17.78, "left", "DIR1", "15"),
        (inp, L, -20.32, "left", "DIR2", "16"),
        (bi, R, 10.16, "right", "B1", "12"),
        (bi, R, 5.08, "right", "B2", "11"),
        (bi, R, 0, "right", "B3", "10"),
        (bi, R, -5.08, "right", "B4", "9"),
        (pw, -5.08, 20.32, "top", "VCCA", "14"),
        (pw, 5.08, 20.32, "top", "VCCB", "13"),
        (inp, 2.54, -25.4, "bottom", "DIR4", "6"),
        (inp, 5.08, -25.4, "bottom", "~{OE}", "7"),
        (pw, 7.62, -25.4, "bottom", "GND", "8"),
    ])
    return symbol(
        "SN74AVC4T774RSV", "U", "Package_DFN_QFN:UQFN-16_1.8x2.6mm_P0.4mm",
        "https://www.ti.com/lit/ds/symlink/sn74avc4t774.pdf",
        "4-bit dual-supply bus transceiver, direction per bit, 1.1 V to 3.6 V, UQFN-16 (RSV)",
        "C779392", [u], (-12.7, 22.86), (-12.7, 25.4))


def tps7a20():
    u = dict(box=(-7.62, 5.08, 7.62, -5.08), pins=[
        ("power_in", -10.16, 2.54, "left", "IN", "1"),
        ("input", -10.16, -2.54, "left", "EN", "3"),
        ("power_out", 10.16, 2.54, "right", "OUT", "5"),
        ("no_connect", 10.16, -2.54, "right", "NC", "4"),
        ("power_in", 0, -7.62, "bottom", "GND", "2"),
    ])
    return symbol(
        "TPS7A2018PDBV", "U", "Package_TO_SOT_SMD:SOT-23-5",
        "https://www.ti.com/lit/ds/symlink/tps7a20.pdf",
        "300 mA ultra-low-noise LDO, 1.8 V fixed, enable with smart pull-down, SOT-23-5",
        "C963430", [u], (-7.62, 7.62), (-7.62, 10.16))


def solderpad():
    """Wire solder pad: one passive pin, pad drawn left of the connection point."""
    u = dict(box=(-6.35, 1.27, -2.54, -1.27), pins=[("passive", 0, 0, "right", "1", "1")])
    o = symbol("SolderPad", "SP", "openheadphone_jlc:SolderWirePad_1x01_SMD_1.2x1.8mm", "",
               "Solder pad for a hand-soldered wire (donor harness)", "", [u], (-6.35, 2.54), (-6.35, -2.54))
    o = o.replace('\t(symbol "SolderPad"\n', '\t(symbol "SolderPad"\n\t\t(pin_numbers\n\t\t\t(hide yes)\n\t\t)\n'
                  '\t\t(pin_names\n\t\t\t(offset 0)\n\t\t\t(hide yes)\n\t\t)\n')
    return o


def library_text():
    s = "(kicad_symbol_lib\n\t(version 20251024)\n\t(generator \"kicad_symbol_editor\")\n\t(generator_version \"10.0\")\n"
    s += adau1787() + avc4t774() + tps7a20() + solderpad() + ")\n"
    return s
