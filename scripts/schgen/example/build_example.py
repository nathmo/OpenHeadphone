#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Worked example: a 2-sheet project drawn the way a human would draw it.

    python build_example.py [outdir]      (default: <temp dir>/openheadphone_schgen/example)

Root sheet : ESP32-S31 module with its supply decoupling, EN RC network, a battery
             connector and the sheet symbol of the child.
Child sheet: 3V3 LDO with its caps, and a dual op-amp (buffer + inverting stage).

Everything is connected with real wires between pin coordinates.  Labels are
only used at the sheet edge (hierarchical labels).
"""
import os
import tempfile
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import schgen  # noqa: E402
from schgen import Sheet, Project, P  # noqa: E402

REPO = os.environ.get("OPENHEADPHONE_REPO", os.path.normpath(os.path.join(HERE, "..", "..", "..")))
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
R0402 = "Resistor_SMD:R_0402_1005Metric"


def build_child():
    sch = Sheet("Power and headphone amp", paper="A4", number=2, rev="0.1")

    # ---------------- 3V3 LDO: input left, output right -------------------
    sch.box("3V3 LDO", 25.4, 20.32, 147.32, 73.66)
    reg = sch.place("Regulator_Linear:AP2112K-3.3", x=88.9, y=43.18,
                    fields={"LCSC": "C51118"})
    vin, vout = reg.pin("VIN"), reg.pin("VOUT")
    # input rail: port -> cap -> VIN, EN tied to the rail
    port = sch.hlabel("VBAT", vin.dx(-40.64), "input", rot=180)
    sch.wire(port, vin)
    sch.shunt("Device:C", vin.dx(-20.32), "1u", footprint=C0402, fields={"LCSC": "C52923"})
    sch.wire(reg.pin("EN"), reg.pin("EN").dx(-5.08), vin.dx(-5.08))
    # output rail: VOUT -> caps -> +3V3
    end = sch.wire(vout, vout.dx(38.1))
    sch.shunt("Device:C", vout.dx(12.7), "1u", footprint=C0402, fields={"LCSC": "C52923"})
    sch.shunt("Device:C", vout.dx(25.4), "100n", footprint=C0402, fields={"LCSC": "C1525"})
    sch.power("+3V3", end)
    sch.gnd(sch.stub(reg.pin("GND"), 2.54))
    sch.no_connect(reg.pin("NC"))

    # ---------------- op-amp: buffer then inverting stage -----------------
    sch.box("Headphone amp (LM358: buffer + inverting gain)", 25.4, 81.28, 236.22, 162.56)
    a = sch.place("Amplifier_Operational:LM358", x=101.6, y=114.3,
                  footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
    inp, inn, out = a.pin("+"), a.pin("-"), a.pin("1")
    # AC coupled input with bias resistor, signal enters from the left
    port = sch.hlabel("AUDIO_IN", inp.dx(-50.8), "input", rot=180)
    cin = sch.series("Device:C", port, "right", lead=10.16, value="1u", footprint=C0402)
    sch.wire(cin.pin("2"), inp)
    sch.shunt("Device:R", inp.dx(-12.7), "100k", footprint=R0402, lead=2.54)
    # unity feedback loop drawn under the amplifier
    n1 = out.dx(5.08)
    sch.wire(out, n1)
    sch.wire(n1, n1.dy(12.7), (inn.x - 5.08, n1.y + 12.7), inn.dx(-5.08), inn)

    # second stage: unit B mirrored so the inverting input is on top, in line
    # with the signal coming from the left
    b = sch.place_unit(a, 2, x=175.26, y=116.84, mirror="x")
    binn, binp, bout = b.pin("-"), b.pin("+"), b.pin("7")
    rin = sch.series("Device:R", n1, "right", lead=12.7, value="10k", footprint=R0402)
    n2 = binn.dx(-15.24)                      # summing node
    sch.wire(rin.pin("2"), binn)
    n3 = bout.dx(7.62)                        # output node
    rf = sch.series("Device:R", (n2.x + 15.24, n2.y - 15.24), "right", value="22k", footprint=R0402)
    sch.wire(n2, (n2.x, n2.y - 15.24), rf.pin("1"))
    sch.wire(rf.pin("2"), (n3.x, n2.y - 15.24), n3)
    sch.wire(bout, n3)
    sch.hlabel("AUDIO_OUT", sch.wire(n3, n3.dx(20.32)), "output", rot=0)
    # mid-rail reference for the non-inverting input
    nref = binp.dx(-7.62)
    sch.wire(binp, nref)
    sch.shunt("Device:R", nref, "100k", to="+3V3", dir="up", lead=7.62, footprint=R0402, side="left")
    sch.shunt("Device:R", nref, "100k", to="GND", dir="down", lead=7.62, footprint=R0402, side="left")

    # supply unit with its decoupling cap right at the pins
    c = sch.place_unit(a, 3, x=50.8, y=137.16)
    top = sch.stub(c.pin("V+"), 2.54)
    sch.power("+3V3", top)
    sch.decouple(top, "100n", side="right", dist=10.16, fields={"LCSC": "C1525"})
    sch.gnd(sch.stub(c.pin("V-"), 2.54))
    return sch


def build_root(child):
    schgen.use_project(REPO)          # registers the project symbol library
    sch = Sheet("OpenHeadphone schgen example", paper="A3", number=1, rev="0.1",
                company="schgen example")

    sch.box("MCU module", 152.4, 63.5, 266.7, 215.9)
    u = sch.place("openheadphone_jlc:ESP32-S31-WROOM-1", x=210.82, y=144.78)
    # supply: stub up to the rail, decoupling right at the pin
    rail = sch.stub(u.pin("3V3"), 15.24)
    sch.power("+3V3", rail)
    sch.decouple(rail, ["100n", ("10u", C0603)], side="right", dist=10.16)
    sch.gnd(sch.stub(u.pin("GND"), 2.54))
    # EN: pull-up + delay cap, drawn where the pin is
    n = sch.stub(u.pin("EN"), 15.24)
    sch.shunt("Device:R", n, "10k", to="+3V3", dir="up", lead=2.54, footprint=R0402, side="left")
    sch.shunt("Device:C", n, "1u", to="GND", dir="down", lead=2.54, footprint=C0402, side="left")

    # child sheet to the right of the MCU, battery connector at the far right
    ss = sch.sheet("Power and amp", "power_amp.kicad_sch", 299.72, 96.52, 38.1, 15.24,
                   pins=[("AUDIO_IN", "input", "left"), ("AUDIO_OUT", "output", "left"),
                         ("VBAT", "input", "right")], child=child)
    sch.wire(u.pin("IO20"), ss.pin("AUDIO_IN"), via="hvh")
    sch.wire(u.pin("IO21"), ss.pin("AUDIO_OUT"), via="hvh", mid=266.7 + 7.62)

    j = sch.place("Connector_Generic:Conn_01x02", ref="J?", value="BAT", x=370.84, y=99.06,
                  footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal")
    sch.wire(ss.pin("VBAT"), j.pin("1"))
    sch.pwr_flag(j.pin("1").dx(-12.7))
    g = sch.wire(j.pin("2"), j.pin("2").dx(-7.62), j.pin("2").off(-7.62, 7.62))
    sch.gnd(g)
    sch.pwr_flag(j.pin("2").dx(-7.62), rot=90)
    sch.nc_rest(u)
    return sch


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    # a project file + library table so kicad-cli resolves the project library
    for f in ("sym-lib-table", "fp-lib-table"):
        shutil.copy(os.path.join(REPO, f), os.path.join(outdir, f))
    shutil.copy(os.path.join(REPO, "OpenHeadphone.kicad_pro"), os.path.join(outdir, "Example.kicad_pro"))
    if not os.path.isdir(os.path.join(outdir, "lib")):
        shutil.copytree(os.path.join(REPO, "lib"), os.path.join(outdir, "lib"))
    child = build_child()
    root = build_root(child)
    res = Project("Example", root).write(outdir)
    return os.path.join(outdir, "Example.kicad_sch"), res


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        tempfile.gettempdir(), "openheadphone_schgen", "example")
    print(main(out)[0])
