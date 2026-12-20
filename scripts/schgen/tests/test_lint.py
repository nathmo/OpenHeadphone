#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Lint must catch bad drawings, and stay quiet on a good one.  Also draws a
gallery of passives / power symbols in every orientation for visual review."""
import os
import tempfile

from kicad import schgen, erc

OUT = os.path.join(tempfile.gettempdir(), "openheadphone_schgen", "lint")
os.makedirs(OUT, exist_ok=True)


def kinds(res):
    return {r[1] for r in res}


def bad_sheet():
    s = schgen.Sheet("bad", paper="A4", quiet=True)
    r1 = s.place("Device:R", x=50.8, y=50.8)
    s.place("Device:R", x=52.07, y=50.8)                    # overlapping bodies
    c = s.place("Device:C", x=101.6, y=50.8)
    s.wire(c.pin("1"), c.pin("1").dy(-5.08))                # dangling end
    s.wire((90, 50.8), (110, 50.8))                          # through the cap body + off grid
    s.label("FLOAT", (150, 150))                             # label on nothing
    s.label("LBL", r1.at)                                    # label over a symbol
    s.place("Device:R", x=20.32, y=20.32, ref="R1x")         # unconnected pins
    return s


def gallery():
    s = schgen.Sheet("gallery", paper="A4", quiet=True)
    i = 0
    for mir in (None, "x", "y"):
        for rot in (0, 90, 180, 270):
            x, y = 30.48 + (i % 4) * 60.96, 30.48 + (i // 4) * 50.8
            i += 1
            c = s.place("Device:C_Polarized", x=x, y=y, rot=rot, mirror=mir, value="10u")
            a, b = c.pin("1"), c.pin("2")
            s.power("+3V3", s.stub(a, 5.08), rot={(0, -1): 0, (0, 1): 180, (1, 0): 270, (-1, 0): 90}[tuple(map(int, a.dir))])
            s.power("GND", s.stub(b, 5.08), rot={(0, 1): 0, (0, -1): 180, (1, 0): 90, (-1, 0): 270}[tuple(map(int, b.dir))])
            q = s.place("Transistor_FET:BSS138", x=x + 25.4, y=y, rot=rot, mirror=mir)
            for p in q.pins():
                s.no_connect(p)
    s.pwr_flag((20.32, 180.34))
    s.wire((20.32, 180.34), (30.48, 180.34))
    s.power("+3V3", (30.48, 180.34))
    s.pwr_flag((45.72, 180.34))
    s.wire((45.72, 180.34), (55.88, 180.34))
    s.gnd((55.88, 180.34))
    return s


def main():
    res = bad_sheet().lint()
    k = kinds(res)
    print("bad sheet lint kinds:", sorted(k))
    for need in ("symbol_overlap", "wire_dangling", "wire_through_symbol", "label_dangling",
                 "label_overlap", "pin_unconnected", "off_grid"):
        assert need in k, "lint missed " + need
    g = gallery()
    path = os.path.join(OUT, "gallery.kicad_sch")
    res = g.write(path)
    print("gallery lint:", [(r[1], r[2]) for r in res])
    assert not [r for r in res if r[0] == "error"], res
    vio, log = erc(path)
    errs = [v for v in vio if v[1] == "error"]
    print("gallery ERC:", sorted({(v[1], v[2]) for v in vio}))
    assert not errs, errs
    print("PASS test_lint")


if __name__ == "__main__":
    main()
