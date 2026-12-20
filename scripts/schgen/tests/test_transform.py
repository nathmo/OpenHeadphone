#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Proves Part.pin() against KiCad's netlister for every rotation x mirror.

Every pin of an asymmetric part gets a wire stub + uniquely named label placed
purely from schgen's computed coordinates.  KiCad's exported netlist must then
contain, for every label, exactly that one pin.
"""
import os
import tempfile
import sys

from kicad import schgen, netlist, erc, cli

OUT = os.path.join(tempfile.gettempdir(), "openheadphone_schgen", "transform")
os.makedirs(OUT, exist_ok=True)


def build():
    sch = schgen.Sheet("Transform test", paper="A3", number=0)
    expected = {}
    combos = [(r, m) for m in (None, "x", "y") for r in (0, 90, 180, 270)]
    parts = [("Regulator_Linear:AP2112K-3.3", 1, ["1", "2", "3", "5"]),
             ("Amplifier_Operational:LM358", 1, ["1", "2", "3"]),
             ("Amplifier_Operational:LM358", 3, ["4", "8"]),
             ("Transistor_FET:BSS138", 1, ["1", "2", "3"]),
             ("Device:D", 1, ["1", "2"])]
    for i, (rot, mir) in enumerate(combos):
        tag = "R%d%s" % (rot, (mir or "n").upper())
        x0 = 40 + (i % 4) * 90
        y0 = 40 + (i // 4) * 85
        sch.text(tag, (x0 - 20, y0 - 22), size=2.5, bold=True)
        opamp = None
        for j, (lib, unit, pins) in enumerate(parts):
            x, y = x0 + (j % 2) * 40, y0 + (j // 2) * 27 - (10 if j == 4 else 0)
            if j == 4:
                x, y = x0 + 20, y0 + 54 - 10
            if lib.endswith("LM358") and unit == 3:
                u = sch.place_unit(opamp, 3, x, y, rot=rot, mirror=mir)
            else:
                u = sch.place(lib, x=x, y=y, rot=rot, mirror=mir)
                if lib.endswith("LM358"):
                    opamp = u
                    # unit B is not under test: park it far away with NC flags
            for pn in pins:
                pin = u.pin(pn)
                name = "%s_%s_%s" % (tag, u.ref, pn)
                sch.stub(pin, 5.08, label=name)
                expected["/" + name] = {(u.ref, pn)}
            for p in u.pins():
                if p.etype == "no_connect":
                    sch.no_connect(p)
    return sch, expected


def main():
    sch, expected = build()
    path = os.path.join(OUT, "transform.kicad_sch")
    res = sch.write(path)
    nets, comps, log = netlist(path)
    bad = 0
    for name, pins in sorted(expected.items()):
        got = nets.get(name)
        if got != pins:
            bad += 1
            print("MISMATCH %s: expected %s got %s" % (name, sorted(pins), sorted(got) if got else got))
    print("transform: %d labelled nets checked, %d mismatches" % (len(expected), bad))
    vio, log = erc(path)
    kinds = {}
    for v in vio:
        kinds[(v[1], v[2])] = kinds.get((v[1], v[2]), 0) + 1
    print("ERC:", kinds)
    fatal = [v for v in vio if v[2] in ("pin_not_connected", "wire_dangling", "label_dangling", "unconnected_wire_endpoint")]
    for v in fatal[:10]:
        print("  ", v)
    assert bad == 0, "pin transform disagrees with KiCad"
    assert not fatal, "ERC connectivity errors"
    print("PASS test_transform")


if __name__ == "__main__":
    main()
