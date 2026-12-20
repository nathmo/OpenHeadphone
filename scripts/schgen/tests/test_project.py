#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Builds the 2-sheet example and checks it against KiCad itself:
   - KiCad's netlist must contain exactly the hand-written expected nets,
   - ERC must report no connectivity errors,
   - references annotated through the hierarchy path, no '?' and no duplicates,
   - kicad-cli loads without warnings and regenerating gives identical files.
"""
import hashlib
import os
import tempfile
import sys

from kicad import schgen, netlist, erc, cli

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "example"))
import build_example  # noqa: E402

OUT = os.path.join(tempfile.gettempdir(), "openheadphone_schgen", "project")

# Written by hand from the circuit description, NOT derived from schgen.
EXPECTED = {
    "+3V3": {("U101", "2"), ("C101", "1"), ("C102", "1"), ("R101", "2"),
             ("U201", "5"), ("C202", "1"), ("C203", "1"),
             ("U202", "8"), ("C205", "1"), ("R204", "2")},
    "GND": {("U101", "1"), ("U101", "40"), ("U101", "41"), ("C101", "2"), ("C102", "2"), ("C103", "2"),
            ("J101", "2"), ("U201", "2"), ("C201", "2"), ("C202", "2"), ("C203", "2"),
            ("U202", "4"), ("C205", "2"), ("R201", "2"), ("R205", "2")},
    "VBAT": {("J101", "1"), ("U201", "1"), ("U201", "3"), ("C201", "1")},
    "EN": {("U101", "3"), ("R101", "1"), ("C103", "1")},
    "AUDIO_IN": {("U101", "15"), ("C204", "1")},
    "AUDIO_OUT": {("U101", "16"), ("U202", "7"), ("R203", "2")},
    "amp_in+": {("C204", "2"), ("R201", "1"), ("U202", "3")},
    "buf_out": {("U202", "1"), ("U202", "2"), ("R202", "1")},
    "sum": {("R202", "2"), ("R203", "1"), ("U202", "6")},
    "vref": {("R204", "1"), ("R205", "1"), ("U202", "5")},
}


def digest(d):
    h = hashlib.sha256()
    for f in sorted(os.listdir(d)):
        if f.endswith(".kicad_sch"):
            h.update(open(os.path.join(d, f), "rb").read())
    return h.hexdigest()


def main():
    root, res = build_example.main(OUT)
    lint_err = [r for r in res if r[0] == "error"]
    d1 = digest(OUT)
    build_example.main(OUT)
    assert digest(OUT) == d1, "regeneration is not deterministic"
    nets, comps, log = netlist(root)
    print("netlist log:", log.strip() or "(empty)")
    got = {frozenset(v): k for k, v in nets.items() if len(v) > 1}
    bad = 0
    for name, pins in EXPECTED.items():
        if frozenset(pins) not in got:
            bad += 1
            near = max(nets.items(), key=lambda kv: len(kv[1] & pins))
            print("MISSING net %s: expected %s\n   closest KiCad net %s: %s" % (name, sorted(pins), near[0], sorted(near[1])))
        else:
            print("ok  %-10s == KiCad net %-28s (%d pins)" % (name, got[frozenset(pins)], len(pins)))
    extra = [k for v, k in got.items() if v not in {frozenset(p) for p in EXPECTED.values()}]
    assert not extra, "unexpected multi-pin nets: %s" % extra
    assert bad == 0
    refs = sorted(comps)
    print("components:", " ".join(refs))
    assert not any("?" in r for r in refs)
    assert refs == sorted(["U101", "C101", "C102", "C103", "R101", "J101", "U201", "U202", "C201", "C202",
                           "C203", "C204", "C205", "R201", "R202", "R203", "R204", "R205"]), refs
    vio, log = erc(root)
    print("erc log:", log.strip().splitlines()[0])
    kinds = {}
    for v in vio:
        kinds[(v[0], v[1], v[2])] = kinds.get((v[0], v[1], v[2]), 0) + 1
    print("ERC:", kinds)
    errors = [v for v in vio if v[1] == "error"]
    assert not errors, errors
    assert not lint_err, lint_err
    # the file must load as current format: upgrade without --force must be a no-op
    before = open(root, "rb").read()
    code, log = cli("sch", "upgrade", root)
    print("upgrade:", log.strip())
    assert open(root, "rb").read() == before, "kicad-cli rewrote the file"
    print("PASS test_project")


if __name__ == "__main__":
    main()
