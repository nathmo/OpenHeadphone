#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Symbols of the SUB R board (right ear cup): BQ25180YBG, MAX17048, XM4_USB_FFC_14
(J809), XM4_THM_FPC_4 (J807).  RELAY_OFF gives the row offsets of the relay cable
entry on the SUB R sheet (the connector itself, J801, is on the root sheet).

library_text() returns them as a kicad_symbol_lib; gen_symbols.py merges that
into lib/openheadphone_jlc.kicad_sym.
"""
from gen_syms_power import pin, symbol, connector


def bq25180():
    # IN -> SYS along the top (power path), battery and ground at the bottom,
    # thermistor input left, host interface right.  Ball numbers per SLUSE99C p4.
    p = [
        pin("power_in", -12.7, 10.16, 0, "IN", "A2"),
        pin("passive", -12.7, -7.62, 0, "TS/~{MR}", "D1"),
        pin("power_out", 12.7, 10.16, 180, "SYS", "B2"),
        pin("open_collector", 12.7, -2.54, 180, "~{INT}", "A1"),
        pin("bidirectional", 12.7, -7.62, 180, "SDA", "C1"),
        pin("input", 12.7, -10.16, 180, "SCL", "B1"),
        pin("passive", -5.08, -20.32, 90, "BAT", "C2"),
        pin("power_in", 5.08, -20.32, 90, "GND", "D2"),
    ]
    return symbol(
        "BQ25180YBG", "U", "openheadphone_jlc:Texas_DSBGA-8_1.06x1.61mm_Layout2x4_P0.4mm",
        "https://www.ti.com/lit/ds/symlink/bq25180.pdf",
        "1-cell 1 A linear Li-ion charger with power path, I2C, ship mode, 25 V tolerant input, "
        "DSBGA-8 0.4 mm pitch (YBG)",
        "battery charger power path I2C linear TI", (-10.16, 15.24, 10.16, -17.78), p,
        (-10.16, 16.51, "left"), (-10.16, 19.05, "left"), fp_filter="*DSBGA*8*P0.4mm*")


def max17048():
    p = [
        pin("power_in", -12.7, 5.08, 0, "VDD", "3"),
        pin("passive", -12.7, 0, 0, "CELL", "2"),
        pin("input", -12.7, -5.08, 0, "QSTRT", "6"),
        pin("input", 12.7, 5.08, 180, "SCL", "7"),
        pin("bidirectional", 12.7, 2.54, 180, "SDA", "8"),
        pin("open_collector", 12.7, -5.08, 180, "~{ALRT}", "5"),
        pin("passive", -5.08, -15.24, 90, "CTG", "1"),
        pin("power_in", 0, -15.24, 90, "GND", "4"),
        pin("passive", 5.08, -15.24, 90, "EP", "9"),
    ]
    return symbol(
        "MAX17048", "U", "Package_DFN_QFN:TDFN-8-1EP_2x2mm_P0.5mm_EP0.8x1.2mm",
        "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX17048-MAX17049.pdf",
        "1-cell ModelGauge fuel gauge, no sense resistor, I2C 0x36, 23 uA, TDFN-8 2x2 mm "
        "(VDD is also the voltage sense input; CELL is not connected inside the MAX17048)",
        "fuel gauge battery ModelGauge I2C", (-10.16, 10.16, 10.16, -12.7), p,
        (-10.16, 11.43, "left"), (-10.16, 13.97, "left"), fp_filter="*TDFN*8*2x2mm*")


# pin offsets (mm below pin 1), grouped by function with gaps for the parts drawn at the pins
RELAY_OFF = [0, 2.54, 10.16, 12.7, 22.86, 25.4, 35.56, 43.18, 53.34, 63.5, 68.58, 76.2, 81.28, 86.36]
RELAY_NAMES = ["VSYS", "VSYS", "GND", "GND", "USB_DP", "USB_DM", "I2C_SDA", "I2C_SCL",
               "SUB_INT_N", "SPK_R+", "SPK_R-", "FF_R", "FB_R", "MIC_AGND_R"]
USB_OFF = [0, 2.54, 5.08, 12.7, 15.24, 17.78, 33.02, 48.26, 53.34, 76.2, 91.44, 99.06, 101.6, 104.14]
USB_NAMES = ["VBUS", "VBUS", "VBUS", "GND", "GND", "GND", "USB_DP", "USB_DM", "CC1", "CC2",
             "LED_CHG_A", "GND", "GND", "GND"]
THM_OFF = [0, 5.08, 10.16, 12.7]
THM_NAMES = ["NTC", "GND", "NC3", "NC4"]



def library_text():
    out = "(kicad_symbol_lib\n\t(version 20251024)\n\t(generator \"kicad_symbol_editor\")\n"
    out += "\t(generator_version \"10.0\")\n"
    out += bq25180()
    out += max17048()
    out += connector(
        "XM4_USB_FFC_14", USB_OFF, USB_NAMES,
        "Sony WH-1000XM4 USB R daughterboard flat cable, 14 core 0.5 mm. "
        "Pin functions ASSUMED, verify on a real unit",
        "openheadphone_jlc:JUSHUO_AFC01-S14FCA-00_1x14-1MP_P0.50mm_Horizontal",
        "*_1x14-1MP*", 12.7)
    out += connector(
        "XM4_THM_FPC_4", THM_OFF, THM_NAMES,
        "Sony WH-1000XM4 THM R battery thermistor flex, 4 contacts 0.5 mm. "
        "Pin functions ASSUMED, verify on a real unit",
        "openheadphone_jlc:JUSHUO_AFC01-S04FCA-00_1x04-1MP_P0.50mm_Horizontal",
        "*_1x04-1MP*", 15.24)
    out += ")\n"
    return out
