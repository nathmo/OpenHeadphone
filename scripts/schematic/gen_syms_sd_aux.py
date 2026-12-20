#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Symbols of MAIN L sheets 4 and 7 (microSD, aux): ES7243E, TPS22917DBV.

library_text() returns them as a kicad_symbol_lib; gen_symbols.py merges that
into lib/openheadphone_jlc.kicad_sym.  (Wire pads use the shared SolderPad
symbol from gen_syms_codec_audio.py.)
"""


def prop(name, value, x=0, y=0, hide=True, just=None):
    j = "\n\t\t\t\t(justify %s)" % just if just else ""
    return """		(property "%s" "%s"
			(at %s %s 0)
			(show_name no)
			(do_not_autoplace no)%s
			(effects
				(font
					(size 1.27 1.27)
				)%s
			)
		)
""" % (name, value, x, y, "\n\t\t\t(hide yes)" if hide else "", j)


def pin(etype, x, y, ang, name, number, length=2.54):
    return """			(pin %s line
				(at %s %s %s)
				(length %s)
				(name "%s"
					(effects
						(font
							(size 1.27 1.27)
						)
					)
				)
				(number "%s"
					(effects
						(font
							(size 1.27 1.27)
						)
					)
				)
			)
""" % (etype, x, y, ang, length, name, number)


def symbol(name, ref, value, footprint, datasheet, desc, keywords, fpfilter, rect, pins,
           refpos, valpos, extra_head=""):
    s = """	(symbol "%s"
%s		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(in_pos_files yes)
		(duplicate_pin_numbers_are_jumpers no)
""" % (name, extra_head)
    s += prop("Reference", ref, refpos[0], refpos[1], hide=False, just="left")
    s += prop("Value", value, valpos[0], valpos[1], hide=False, just="left")
    s += prop("Footprint", footprint)
    s += prop("Datasheet", datasheet)
    s += prop("Description", desc)
    s += prop("LCSC", "")
    s += prop("ki_keywords", keywords)
    s += prop("ki_fp_filters", fpfilter)
    s += """		(symbol "%s_0_1"
			(rectangle
				(start %s %s)
				(end %s %s)
				(stroke
					(width 0.254)
					(type default)
				)
				(fill
					(type background)
				)
			)
		)
		(symbol "%s_1_1"
""" % ((name,) + rect + (name,))
    for p in pins:
        s += pin(*p)
    s += """		)
		(embedded_fonts no)
	)
"""
    return s


# ---- ES7243E: analog in left, digital right, supplies top, grounds bottom -------------
# sheet-style y (down positive) is written here and negated for the library (y up)
L, R, T, B = -20.32, 20.32, 27.94, -40.64
es = []
for nm, num, y, et in (("AINLP", "9", -15.24, "input"), ("AINLN", "10", -2.54, "input"),
                       ("AINRN", "15", 2.54, "input"), ("AINRP", "16", 15.24, "input"),
                       ("REFP", "14", 25.4, "passive"), ("REFQ", "11", 30.48, "passive")):
    es.append((et, L, -y, 0, nm, num))
for nm, num, y, et in (("CCLK", "19", -15.24, "input"), ("CDATA", "18", -12.7, "bidirectional"),
                       ("MCLK", "20", -5.08, "input"), ("SCLK", "6", -2.54, "bidirectional"),
                       ("LRCK", "7", 0, "bidirectional"), ("SDOUT/AD2", "3", 5.08, "bidirectional"),
                       ("TDMIN", "2", 15.24, "input"), ("AD0", "17", 25.4, "input"),
                       ("AD1", "8", 27.94, "input")):
    es.append((et, R, -y, 180, nm, num))
for nm, num, x in (("VDDA", "12", -12.7), ("VDDD", "5", 0), ("VDDP", "1", 15.24)):
    es.append(("power_in", x, T, 270, nm, num))
for nm, num, x in (("GNDA", "13", -12.7), ("GNDD", "4", 0), ("PGND", "21", 15.24)):
    es.append(("power_in", x, B, 90, nm, num))

body = "(kicad_symbol_lib\n\t(version 20251024)\n\t(generator \"kicad_symbol_editor\")\n\t(generator_version \"10.0\")\n"
body += symbol("ES7243E", "U", "ES7243E",
               "Package_DFN_QFN:WQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm",
               "http://www.everest-semi.com/pdf/ES7243E%20PB.pdf",
               "Everest ES7243E stereo audio ADC, I2S/TDM out, I2C control, 1.8-3.3 V, QFN-20 3x3 mm",
               "audio ADC stereo I2S Everest", "*QFN*20*3x3mm*P0.4mm*",
               (-17.78, 25.4, 17.78, -38.1), es, (-17.78, 29.21), (-17.78, 26.67))
# ---- TPS22917: same drawing as the stock symbol, QOD/CT typed passive so that the datasheet's
# QOD-to-VOUT connection does not raise an ERC pin conflict (stock: open collector vs power out)
body += symbol("TPS22917DBV", "U", "TPS22917DBV", "Package_TO_SOT_SMD:SOT-23-6",
               "https://www.ti.com/lit/ds/symlink/tps22917.pdf",
               "1 V-5.5 V, 2 A, 80 mOhm ultra-low leakage load switch, adjustable rise time and output discharge, SOT-23-6",
               "load switch", "SOT?23*",
               (-7.62, 5.08, 7.62, -5.08),
               [("power_in", -10.16, 2.54, 0, "VIN", "1"), ("power_in", 0, -7.62, 90, "GND", "2"),
                ("input", -10.16, -2.54, 0, "ON", "3"), ("passive", -10.16, 0, 0, "CT", "4"),
                ("passive", 10.16, 0, 180, "QOD", "5"), ("power_out", 10.16, 2.54, 180, "VOUT", "6")],
               (-7.62, 6.35), (-1.27, 6.35))
body += ")\n"


def library_text():
    return body
