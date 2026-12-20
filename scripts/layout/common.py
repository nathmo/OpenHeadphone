# SPDX-License-Identifier: MPL-2.0
"""Shared helpers for the MAIN L layout scripts (run with KiCad's Python)."""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NAME = "OpenHeadphone"
SCH = os.path.join(ROOT, NAME + ".kicad_sch")
PCB = os.path.join(ROOT, NAME + ".kicad_pcb")
PRO = os.path.join(ROOT, NAME + ".kicad_pro")
OUTLINE_JSON = os.path.join(ROOT, "docs", "layout", "main-l-outline.json")

# Board coordinates used by every script: mm from the top-left corner of the
# outline bounding box, top view (module side up), X right, Y down.
# ORIGIN is where that corner sits on the KiCad page.
ORIGIN = (100.0, 100.0)
# SUB R (right-cup board) has its own outline in the same PCB file, drawn to the
# right of MAIN L. Same convention: mm from the top-left corner of its bounding box.
SUB_R_OUTLINE_JSON = os.path.join(ROOT, "docs", "layout", "sub-r-outline.json")
SUB_R_ORIGIN = (160.0, 100.0)


def kicad_cli():
    cli = os.environ.get("KICAD_CLI")
    if cli:
        return cli
    exe = "kicad-cli.exe" if os.name == "nt" else "kicad-cli"
    cand = os.path.join(os.path.dirname(sys.executable), exe)
    return cand if os.path.exists(cand) else "kicad-cli"


def kicad_share():
    """KiCad's share/kicad directory (stock footprint libraries)."""
    for env in ("KICAD10_FOOTPRINT_DIR", "KICAD9_FOOTPRINT_DIR", "KICAD_FOOTPRINT_DIR"):
        if os.environ.get(env):
            return os.path.dirname(os.environ[env])
    here = os.path.dirname(sys.executable)
    for cand in (os.path.join(here, "..", "share", "kicad"), "/usr/share/kicad",
                 "/app/share/kicad", "/Applications/KiCad/KiCad.app/Contents/SharedSupport"):
        if os.path.isdir(os.path.join(cand, "footprints")):
            return os.path.abspath(cand)
    sys.exit("cannot find KiCad's footprint libraries: set KICAD10_FOOTPRINT_DIR")


def fp_lib_paths():
    """Library nickname -> .pretty directory (project table first, then stock)."""
    libs = {}
    table = os.path.join(ROOT, "fp-lib-table")
    if os.path.exists(table):
        txt = open(table, encoding="utf-8").read()
        for m in re.finditer(r'\(lib \(name "([^"]+)"\).*?\(uri "([^"]+)"\)', txt):
            libs[m.group(1)] = m.group(2).replace("${KIPRJMOD}", ROOT)
    stock = os.path.join(kicad_share(), "footprints")
    return libs, stock


_LIBS = None


def load_footprint(fpid):
    """Load 'lib:name' from the project or stock libraries. None if missing."""
    import pcbnew
    global _LIBS
    if _LIBS is None:
        _LIBS = fp_lib_paths()
    libs, stock = _LIBS
    if ":" not in fpid:
        return None
    lib, name = fpid.split(":", 1)
    path = libs.get(lib, os.path.join(stock, lib + ".pretty"))
    if not os.path.isdir(path):
        return None
    try:
        return pcbnew.FootprintLoad(path, name)
    except Exception:
        return None


def export_netlist(out_xml):
    subprocess.run([kicad_cli(), "sch", "export", "netlist", SCH, "--format", "kicadxml",
                    "--output", out_xml], check=True, stdout=subprocess.DEVNULL)
    return out_xml


class Comp:
    def __init__(self, el):
        self.ref = el.get("ref")
        self.value = el.findtext("value") or ""
        self.fpid = el.findtext("footprint") or ""
        self.fields = {f.get("name"): (f.text or "") for f in el.findall("fields/field")}
        self.props = {p.get("name"): (p.get("value") or "") for p in el.findall("property")}
        sp = el.find("sheetpath")
        self.sheet_names = sp.get("names") if sp is not None else "/"
        self.sheet_tstamps = sp.get("tstamps") if sp is not None else "/"
        self.uuids = (el.findtext("tstamps") or "").split()
        self.path = self.sheet_tstamps + (self.uuids[0] if self.uuids else "")
        self.dnp = "dnp" in self.props
        self.no_bom = "exclude_from_bom" in self.props
        self.no_board = "exclude_from_board" in self.props
        self.no_pos = "exclude_from_pos_files" in self.props
        self.pins = {}       # pin number -> (net, pinfunction, pintype)


def board_net_name(name):
    """Net name as KiCad stores it on the board. The XML netlist prints
    auto-generated names (from a pin name) with a plain '/', the board keeps
    the escaped form: Net-(U301-IO55{slash}MTCK)."""
    if name.startswith(("Net-(", "unconnected-(")):
        return name.replace("/", "{slash}")
    return name


def read_netlist(xml_path):
    """-> (comps by ref, nets: name -> [(ref, pin)])"""
    root = ET.parse(xml_path).getroot()
    comps = {}
    for el in root.find("components"):
        c = Comp(el)
        comps[c.ref] = c
    nets = {}
    for n in root.find("nets"):
        name = board_net_name(n.get("name"))
        nodes = []
        for node in n.findall("node"):
            ref, pin = node.get("ref"), node.get("pin")
            nodes.append((ref, pin))
            if ref in comps:
                comps[ref].pins[pin] = (name, node.get("pinfunction") or "", node.get("pintype") or "")
        nets[name] = nodes
    return comps, nets


def quiet_exit(code=0):
    """Skip interpreter teardown: SWIG prints harmless 'memory leak' lines."""
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
