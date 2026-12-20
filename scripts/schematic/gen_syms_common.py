#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Symbols shared by several MAIN L sheets: FFC_01x06_MountingPin and
FFC_01x10_MountingPin (J3, J4).

They are the stock Connector_Generic_MountingPin:Conn_01xNN_MountingPin symbols,
copied because the stock footprint filter ("Connector*:*_1x??-1MP*") only accepts
footprints from a library whose nickname starts with "Connector", and the JUSHUO
AFC01 footprints live in openheadphone_jlc.  Same drawing, same pins.

library_text() returns them as a kicad_symbol_lib; gen_symbols.py merges that
into lib/openheadphone_jlc.kicad_sym.
"""
import os

STOCK = os.path.join(os.environ.get("KICAD10_SYMBOL_DIR", r"C:\Program Files\KiCad\10.0\share\kicad\symbols"),
                     "Connector_Generic_MountingPin.kicad_sym")


def ffc(n):
    with open(STOCK, encoding="utf-8") as f:
        t = f.read().replace("\r\n", "\n")
    old = "Conn_01x%02d_MountingPin" % n
    new = "FFC_01x%02d_MountingPin" % n
    a = t.index('\t(symbol "%s"\n' % old)
    blk = t[a:t.index("\n\t)\n", a) + 4].replace(old, new)
    filt = '"Connector*:*_1x??-1MP*"'
    assert filt in blk
    blk = blk.replace(filt, '"*_1x%02d-1MP*"' % n)
    desc = '(property "Description" "'
    i = blk.index(desc) + len(desc)
    blk = blk[:i] + "0.5 mm FFC/FPC socket, %d contacts + mounting pins (copy of the stock generic connector). " % n + blk[i:]
    return blk


def library_text():
    s = "(kicad_symbol_lib\n\t(version 20251024)\n\t(generator \"kicad_symbol_editor\")\n\t(generator_version \"10.0\")\n"
    return s + ffc(6) + ffc(10) + ")\n"
