#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Helpers shared by the tests: run kicad-cli, parse netlists / ERC."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import schgen  # noqa: E402

KICAD_CLI = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")


def cli(*args):
    p = subprocess.run([KICAD_CLI] + list(args), capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def netlist(sch):
    """{net name: set((ref, pin))} from KiCad's own netlister."""
    out = os.path.splitext(sch)[0] + ".net"
    code, log = cli("sch", "export", "netlist", "-o", out, sch)
    assert code == 0 and os.path.exists(out), log
    tree = schgen.sexpr_parse(open(out, encoding="utf-8").read())
    nets = {}
    for net in schgen._findall(schgen._find(tree, "nets"), "net"):
        name = schgen._find(net, "name")[1]
        nets[name] = {(schgen._find(n, "ref")[1], schgen._find(n, "pin")[1]) for n in schgen._findall(net, "node")}
    comps = {}
    for c in schgen._findall(schgen._find(tree, "components"), "comp"):
        comps[schgen._find(c, "ref")[1]] = schgen._find(c, "value")[1]
    return nets, comps, log


def erc(sch):
    out = os.path.splitext(sch)[0] + ".erc.json"
    code, log = cli("sch", "erc", "--severity-all", "--format", "json", "-o", out, sch)
    data = json.load(open(out, encoding="utf-8"))
    vio = []
    for sh in data.get("sheets", []):
        for v in sh.get("violations", []):
            vio.append((sh.get("path"), v["severity"], v["type"], v["description"],
                        [i.get("description") for i in v.get("items", [])]))
    return vio, log
