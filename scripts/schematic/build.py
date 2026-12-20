#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Generate the OpenHeadphone schematic (one project, both boards, 8 sheets) into the repo root.

    python scripts/schematic/build.py [outdir] [--check] [--audit]

Writes OpenHeadphone.kicad_sch (root, sheet 1: block diagram of MAIN L, the relay
connectors J1 / J801, the headband cable W1 and the SUB R block), the six MAIN L
sheets main_*.kicad_sch and sub_r.kicad_sch.  The .kicad_pro / .kicad_pcb are not touched.
--check runs scripts/schgen/check.py on the result (KiCad ERC + PDF + PNG per page
in <outdir>/check_out).  --audit lists LCSC conflicts, parts without an LCSC number,
footprints that are in no library yet, and the DNP parts.

The child sheets come from main_power.py, main_mcu.py, main_sd_aux.py,
main_codec_audio.py and sub_r.py; the symbols they use live in
lib/openheadphone_jlc.kicad_sym (regenerate with gen_symbols.py).  Edit the modules,
not the .kicad_sch files.

Two boards in one project: every net of SUB R is separate from MAIN L's, including
ground and the system rail (GND_R / VSYS_R against GND / VSYS).  The cable symbol W1
(not on a board, not in the BOM) is the only thing between them.
"""
import os
import subprocess
import sys

import common
from common import REPO, PROJECT
import schgen  # noqa: F401
from schgen import Sheet, Project, P

import main_power
import main_mcu
import main_sd_aux
import main_codec_audio
import sub_r

G = 2.54
BOARD = "MAIN L (left ear cup)"
BOARD_R = "SUB R (right ear cup)"
SCRIPT = "build.py"
N_SHEETS = 8
RELAY_FP = "Connector_JST:JST_SUR_SM14B-SURS-TF_1x14-1MP_P0.80mm_Horizontal"
RELAY_MPN, RELAY_LCSC = "SM14B-SURS-TF(LF)(SN)", "C595176"
VSYS, VSYS_R, GND_R = "openheadphone_jlc:VSYS", "openheadphone_jlc:VSYS_R", "openheadphone_jlc:GND_R"


def u(*v):
    """grid units (2.54 mm) -> mm"""
    r = tuple(round(x * G, 4) for x in v)
    return r[0] if len(r) == 1 else r


def hlabels(child):
    out = {}
    for kind, name, _, _, shape in child.labels:
        if kind == "hierarchical_label":
            out[name] = shape
    return out


def build_root(children):
    """children: {file name: Sheet}.  Returns the root Sheet (block diagram)."""
    sch = Sheet("Both boards: MAIN L, relay cable, SUB R", paper="A3", project=PROJECT, number=1, rev="A",
                company="OpenHeadphone")
    sch.file = PROJECT + ".kicad_sch"
    W = sch.wire

    def block(title, file, x, y, w, h, pins):
        """pins: [(name, side, offset in grid units along that side)]; the electrical
        shape is taken from the child's hierarchical label so the two cannot disagree."""
        child = children[file]
        hl = hlabels(child)
        given = [p[0] for p in pins]
        missing = sorted(set(hl) - set(given))
        extra = sorted(set(given) - set(hl))
        if missing or extra:
            raise SystemExit("%s: root pins do not match the sheet's hierarchical labels "
                             "(missing %s, unknown %s)" % (file, missing, extra))
        return sch.sheet(title, file, u(x), u(y), u(w), u(h),
                         pins=[(n, hl[n], side, u(off)) for n, side, off in pins], child=child)

    # ------------------------------------------------------------------ geometry
    XP, WP = 8, 24             # power block
    XM, WM = 56, 28            # MCU block
    XR, WR = 106, 24           # right column: SD, codec, aux
    XA, WA = 141, 19           # audio IO
    YM, HM = 22, 58            # MCU spans the three right-column blocks
    YP, HP = 36, 32
    Y_SD, Y_CODEC, Y_AUX = 22, 40, 70

    pwr_rows = [("USB_DP", 3), ("USB_DM", 4),
                ("SUB_INT_SENSE", 8), ("BTN_PWR_SENSE", 9), ("BTN_CUSTOM_N", 10), ("PWR_HOLD", 11),
                ("BB_MODE", 15), ("VSYS_ADC", 16), ("LED_RED", 17), ("LED_BLUE", 18)]
    cup_r = ["SPK_R_P", "SPK_R_N", "FF_R", "FB_R", "MIC_AGND_R"]     # relay pins 10..14
    rly = ["RLY_USB_DP", "RLY_USB_DM", "RLY_SDA", "RLY_SCL", "SUB_INT_N"]   # relay pins 5..9

    power = block("2  Power, relay cable, buttons", "main_power.kicad_sch", XP, YP, WP, HP,
                  [(n, "right", o) for n, o in pwr_rows]
                  # bottom pins sit right of the "File: ..." caption so no wire crosses it
                  + [(n, "bottom", 12 + i) for i, n in enumerate(rly)]
                  + [("I2C_SDA", "bottom", 22), ("I2C_SCL", "bottom", 23)])

    sd_rows = ["SD_CLK", "SD_CMD", "SD_D0", "SD_D1", "SD_D2", "SD_D3", "SD_CD_N", "SD_PWR_EN"]
    i2s0_rows = ["I2S0_BCLK", "I2S0_WS", "I2S0_DOUT", "I2S0_DIN", "AUD_1V8_EN"]
    i2c18_rows = ["I2C_1V8_SCL", "I2C_1V8_SDA"]            # 1.8 V side of the PCA9306 -> J4
    i2s1_rows = ["I2S1_MCLK", "I2S1_BCLK", "I2S1_WS", "I2S1_DIN", "JACK_DET"]
    mcu = block("3  ESP32-S31 module", "main_mcu.kicad_sch", XM, YM, WM, HM,
                [(n, "left", YP - YM + o) for n, o in pwr_rows]
                + [(n, "right", Y_SD - YM + 2 + i) for i, n in enumerate(sd_rows)]
                + [(n, "right", Y_CODEC - YM + 4 + i) for i, n in enumerate(i2s0_rows)]
                + [(n, "right", Y_CODEC - YM + 12 + i) for i, n in enumerate(i2c18_rows)]
                + [(n, "right", Y_AUX - YM + 2 + i) for i, n in enumerate(i2s1_rows)]
                + [("I2C_SDA", "bottom", 14), ("I2C_SCL", "bottom", 15)])

    sd = block("4  microSD", "main_sd.kicad_sch", XR, Y_SD, WR, 12,
               [(n, "left", 2 + i) for i, n in enumerate(sd_rows)])

    cod_rows = [("MICBIAS_L", 2), ("MICBIAS_R", 3),
                ("AIN0", 5), ("AIN1", 6), ("AIN2", 7), ("AIN3", 8),
                ("HPL_P", 10), ("HPL_N", 11), ("HPR_P", 12), ("HPR_N", 13),
                ("DMIC_CLK0", 15), ("DMIC_DAT01", 16), ("DMIC_CLK1", 17), ("DMIC_DAT23", 18)]
    codec = block("5  ANC codec", "main_codec.kicad_sch", XR, Y_CODEC, WR, 20,
                  [(n, "left", 4 + i) for i, n in enumerate(i2s0_rows)]
                  + [(n, "left", 12 + i) for i, n in enumerate(i2c18_rows)]
                  + [(n, "right", o) for n, o in cod_rows]
                  + [("I2C_SCL", "bottom", 14), ("I2C_SDA", "bottom", 15)])

    audio = block("6  Mics and headphone outputs", "main_audio_io.kicad_sch", XA, Y_CODEC, WA, 26,
                  [(n, "left", o) for n, o in cod_rows]
                  + [(n, "bottom", 18 - i) for i, n in enumerate(cup_r)])

    aux = block("7  Aux input", "main_aux.kicad_sch", XR, Y_AUX, WR, 12,
                [(n, "left", 2 + i) for i, n in enumerate(i2s1_rows)]
                + [("I2C_SDA", "right", 8), ("I2C_SCL", "right", 9)])

    # ------------------------------------------------------------------ straight buses
    for n, _ in pwr_rows:
        W(power.pin(n), mcu.pin(n))
    for n in sd_rows:
        W(mcu.pin(n), sd.pin(n))
    for n in i2s0_rows + i2c18_rows:
        W(mcu.pin(n), codec.pin(n))
    for n in i2s1_rows:
        W(mcu.pin(n), aux.pin(n))
    for n, _ in cod_rows:
        W(codec.pin(n), audio.pin(n))

    # ------------------------------------------------------------------ I2C bus (under the MCU)
    y_sda, y_scl = u(84), u(85)
    xr_sda, xr_scl = u(134), u(135)                 # riser between the aux and audio IO blocks
    yt_sda, yt_scl = u(66), u(65)                   # turn towards the codec
    W(power.pin("I2C_SDA"), P(power.pin("I2C_SDA").x, y_sda), P(xr_sda, y_sda), P(xr_sda, yt_sda),
      P(codec.pin("I2C_SDA").x, yt_sda), codec.pin("I2C_SDA"))
    W(power.pin("I2C_SCL"), P(power.pin("I2C_SCL").x, y_scl), P(xr_scl, y_scl), P(xr_scl, yt_scl),
      P(codec.pin("I2C_SCL").x, yt_scl), codec.pin("I2C_SCL"))
    W(mcu.pin("I2C_SDA"), P(mcu.pin("I2C_SDA").x, y_sda))
    W(mcu.pin("I2C_SCL"), P(mcu.pin("I2C_SCL").x, y_scl))
    W(aux.pin("I2C_SDA"), P(xr_sda, aux.pin("I2C_SDA").y))
    W(aux.pin("I2C_SCL"), P(xr_scl, aux.pin("I2C_SCL").y))

    # ------------------------------------------------------------------ headband link
    # SUB R block - J801 - W1 (cable) - J1 - MAIN L blocks, relay wire n on row 95 + n
    Y1 = 96
    XS, XB = 23, 49                 # board-side pin ends of J801 and J1
    sub = block("8  SUB R (right cup)", "sub_r.kicad_sch", 5, 99, 12, 11,
                [(n, "right", 1 + i) for i, n in enumerate(rly + cup_r)])
    conn = dict(value=RELAY_MPN, footprint=RELAY_FP, fields={"LCSC": RELAY_LCSC}, hide_value=True)
    j1 = sch.place_at_pin("openheadphone_jlc:XM4_Relay_14_Mated", pin="B1", at=u(XB, Y1), ref="J1", **conn)
    j8 = sch.place_at_pin("openheadphone_jlc:XM4_Relay_14_Mated", pin="B1", at=u(XS, Y1), ref="J801",
                          mirror="y", **conn)
    w1 = sch.place_at_pin("openheadphone_jlc:XM4_Relay_Cable_14", pin="M1", at=u(XB - 5, Y1), ref="W1",
                          value="XM4 relay cable (donor, 14 wires)", in_bom=False, on_board=False)
    for n in range(1, 15):
        W(j8.pin("M%d" % n), w1.pin("S%d" % n))
        W(w1.pin("M%d" % n), j1.pin("M%d" % n))

    def row(n):
        return u(Y1 + n - 1)

    # power pins: each board has its own rail and ground net
    W(j1.pin("B1"), P(u(XB + 2), row(1)))
    W(j1.pin("B2"), P(u(XB + 2), row(2)), P(u(XB + 2), row(1)))
    sch.power(VSYS, P(u(XB + 2), row(1)))
    W(j1.pin("B3"), P(u(XB + 3), row(3)))
    W(j1.pin("B4"), P(u(XB + 3), row(4)), P(u(XB + 3), row(3)))
    sch.gnd(P(u(XB + 3), row(3)), rot=90)
    sch.gnd(W(j1.pin("MP"), P(u(XB + 1), row(15))))
    W(j8.pin("B1"), P(u(XS - 2), row(1)))
    W(j8.pin("B2"), P(u(XS - 2), row(2)), P(u(XS - 2), row(1)))
    sch.power(VSYS_R, P(u(XS - 2), row(1)))
    W(j8.pin("B3"), P(u(XS - 3), row(3)))
    W(j8.pin("B4"), P(u(XS - 3), row(4)), P(u(XS - 3), row(3)))
    sch.power(GND_R, P(u(XS - 3), row(3)), rot=270)
    sch.power(GND_R, W(j8.pin("MP"), P(u(XS - 1), row(15))))
    # SUB R side: straight into the block
    for i, n in enumerate(rly + cup_r):
        W(sub.pin(n), j8.pin("B%d" % (5 + i)))
    # MAIN L side, wires 5-9: up to the power block (entry parts are on sheet 2)
    for i, n in enumerate(rly):
        d, t = u(XB + 6 + i), u(91 - i)
        pin = j1.pin("B%d" % (5 + i))
        W(pin, P(d, pin.y), P(d, t), P(power.pin(n).x, t), power.pin(n))
    # MAIN L side, wires 10-14: right-cup audio, straight to the audio IO block
    for i, n in enumerate(cup_r):
        c, r = u(XB + 11 + i), u(92 - i)
        pin = j1.pin("B%d" % (10 + i))
        W(pin, P(c, pin.y), P(c, r), P(audio.pin(n).x, r), audio.pin(n))

    # ------------------------------------------------------------------ bus captions
    def cap(s, x, y):
        sch.text(s, (u(x), u(y)))

    cap("USB 2.0 pair (to the USB-C port in the right cup)", 33, 38.4)
    cap("power latch and buttons", 33, 43.4)
    cap("buck-boost mode, battery sense, LEDs", 33, 50.4)
    cap("SDIO 4-bit, 3.3 V", 87, 23.4)
    cap("I2S0 / TDM: music out,", 87, 41.6)
    cap("mic taps back; 1V8 enable", 87, 42.6)
    cap("1.8 V I2C branch: proximity", 87, 50.6)
    cap("sensor on J4 (sheet 3)", 87, 51.6)
    cap("I2S1: aux ADC, jack detect", 87, 71.4)
    cap("bias, 4 ANC mics,", 131, 40.2)
    cap("2 BTL outputs,", 131.4, 60.0)
    cap("3 PDM voice mics", 131.4, 61.0)
    cap("I2C bus, 100 kHz, 3.3 V, pull-ups on sheet 3. On it:", 33, 80.4)
    cap("charger 0x6A, fuel gauge 0x36 (right cup, wires 7-8),", 33, 81.4)
    cap("aux ADC 0x10. Behind the PCA9306 level shifter (sheet 5), on its", 33, 82.4)
    cap("1.8 V side, live only with +1V8: codec 0x28, proximity sensor (J4).", 33, 83.4)
    cap("Relay wires 10-14: right driver (BTL pair), right FF and FB microphones and their return. "
        "Wires 5-9: USB, I2C and wake (entry parts on sheet 2).", 66, 93.4)
    cap("Cable wiring (wire n to wire n) and the connector family are ASSUMED from photos.", 66, 94.4)
    cap("The two boards share no net: SUB R uses GND_R / VSYS_R, and W1 (donor part, not on a board, "
        "not in the BOM) is the only link.", 66, 95.4)

    # ------------------------------------------------------------------ what is inside each block
    def inside(lines, x, y):
        for i, s in enumerate(lines):
            sch.text(s, (u(x), u(y) + i * 2.3))

    inside(["relay cable entry (J1 below)", "VSYS in, 3.0-4.6 V", "TPS63802 buck-boost",
            "  -> +3V3, 2 A", "soft power latch", "J2 KEY flex: 2 buttons,", "  2 LEDs"], 11, 58.5)
    inside(["ESP32-S31-WROOM-1", "Wi-Fi 6, BT 5.4 LE Audio", "32.768 kHz crystal",
            "EN / BOOT / UART pads", "I2C pull-ups", "J4 proximity flex", "spare-GPIO test pads"], 63.5, 26)
    inside(["DM3AT socket,", "TPS22917 card", "power switch,", "ESD arrays"], 119.5, 25.5)
    inside(["ADAU1787", "ANC codec", "(FastDSP)", "TPS7A20", " +1V8 LDO", "I2S + I2C", "level", "shifters"], 114.5, 49.5)
    inside(["mic bias + filters", "ferrite + 100p on", "the HP outputs", "J3 voice-mic flex",
            "left driver pads"], 148.5, 55.5)
    inside(["jack wire pads,", "attenuator,", "ES7243E ADC"], 119, 73)

    # ------------------------------------------------------------------ title and description
    sch.text("OpenHeadphone rev A: MAIN L and SUB R", (u(6), u(8.5)), size=5.0, bold=True)
    inside([
        "Two boards replace the Sony WH-1000XM4 electronics. MAIN L (left cup, about 32 x 37 mm, sheets 2-7) carries the",
        "ESP32-S31 module (Wi-Fi 6 / Bluetooth LE Audio), the ADAU1787 ANC codec with the four electret ANC microphones and",
        "both drivers, the microSD socket and the aux-in ADC. SUB R (right cup, sheet 8) carries the battery, charger, fuel",
        "gauge and the USB-C flex. The donor's 14-wire relay cable through the headband (W1, bottom left) is the only link.",
        "",
        "Read this page as: right cup and cable at the bottom left, MAIN L power on the left, MCU in the middle, peripherals",
        "on the right. Signals are the wires drawn here. Power rails are global power symbols and are not drawn on this page:",
    ], 6, 11.5)
    rails = [("VSYS", "3.0-4.6 V from the right cup, always live", "J1 pins 1-2"),
             ("+3V3", "TPS63802 buck-boost, on while PWR_EN is high", "sheet 2"),
             ("+1V8", "TPS7A20 LDO, on while AUD_1V8_EN is high (codec rail)", "sheet 5"),
             ("+3.3VA", "+3V3 through a ferrite: aux ADC analog supply", "sheet 7"),
             ("GND", "MAIN L ground, no split", ""),
             ("VSYS_R", "charger output on SUB R; becomes VSYS through W1", "sheet 8"),
             ("GND_R", "SUB R ground; meets GND through W1", "sheet 8")]
    for i, (rail, what, where) in enumerate(rails):
        y = u(11.5) + (7 + i) * 2.3
        sch.text(rail, (u(7), y), bold=True)
        sch.text(what, (u(11), y))
        sch.text(where, (u(38), y))

    Y0 = 98
    # ------------------------------------------------------------------ where to read more
    sch.box("Read with", u(67), u(Y0 - 1.5), u(113), u(Y0 + 13.5))
    inside([
        "docs/decisions.md: every trade-off made in rev A, with pros and cons",
        "  (no bypass relays, one 1.8 V rail, differential outputs, ...).",
        "docs/teardown/sony-wh-1000xm4.md: donor connectors, flexes and",
        "  board outline. Every donor pinout on these sheets is ASSUMED",
        "  from photos until buzzed out on a real unit.",
        "README.md: product brief.",
        "",
        "References are numbered by sheet: R2xx is on sheet 2, C5xx",
        "  on sheet 5, anything 8xx is on SUB R. J1-J4 and the wire",
        "  pads SP1-SP12 are on MAIN L.",
    ], 68, Y0 + 2.2)
    return sch


def build():
    """-> (root Sheet, [child Sheets])"""
    main = main_power.build() + main_mcu.build() + main_sd_aux.build() + main_codec_audio.build()
    sub = sub_r.build()
    kids = main + sub
    children = {s.file: s for s in kids}
    common.bare_pads_out_of_bom(kids)
    root = build_root(children)
    common.bare_pads_out_of_bom([root])
    common.title_blocks([root], "Both boards", SCRIPT, N_SHEETS)
    common.title_blocks(main, BOARD, SCRIPT, N_SHEETS)
    common.title_blocks(sub, BOARD_R, SCRIPT, N_SHEETS)
    return root, kids


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    outdir = os.path.abspath(args[0]) if args else REPO
    root, kids = build()
    if outdir != REPO:
        # a scratch copy needs the project file and library tables next to the root
        import shutil
        os.makedirs(outdir, exist_ok=True)
        for f in ("sym-lib-table", "fp-lib-table", PROJECT + ".kicad_pro"):
            shutil.copy(os.path.join(REPO, f), os.path.join(outdir, f))
        shutil.rmtree(os.path.join(outdir, "lib"), ignore_errors=True)
        shutil.copytree(os.path.join(REPO, "lib"), os.path.join(outdir, "lib"))
    Project(PROJECT, root).write(outdir)
    path = os.path.join(outdir, PROJECT + ".kicad_sch")
    print(path)
    if "--audit" in argv:
        common.audit(kids)
    if "--check" in argv:
        out = os.path.join(outdir, "check_out") if outdir != REPO else None
        cmd = [sys.executable, os.path.join(common.SCHGEN, "check.py"), path]
        if out is None:
            import tempfile
            out = os.path.join(tempfile.gettempdir(), "openheadphone_check_out")
        return subprocess.call(cmd + ["--out", out])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
