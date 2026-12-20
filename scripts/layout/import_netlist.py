#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Schematic -> PCB import for MAIN L, without opening the KiCad GUI.

Does what "Update PCB from Schematic" (F8) does, keyed by symbol UUID and
then by reference:
  - exports the netlist from OpenHeadphone.kicad_sch with kicad-cli
  - adds a footprint for every new symbol (parked right of the board)
  - updates value, fields, DNP / BOM / position-file attributes, sheet
    name/file, symbol path (sheet UUIDs + symbol UUID) and pad nets
  - swaps the footprint if the Footprint field changed (position, side and
    rotation are kept)
  - removes footprints whose symbol is gone (board-only footprints such as
    the mounting holes are left alone)
Positions of existing footprints are never touched. Re-run it any time the
schematic changes, then run place.py.

Usage (KiCad's Python):  python scripts/layout/import_netlist.py [--check]
  --check  change nothing, only report what would change (exit 1 if anything)
"""
import os
import sys
import tempfile

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

SKIP_FIELDS = {"Reference", "Value", "Footprint"}
PARK_X, PARK_Y, PARK_COLS, PARK_PITCH = 45.0, 0.0, 12, 4.0   # board mm, new parts


def set_field(fp, name, text):
    """Create or update a footprint field. Returns True if something changed."""
    if fp.HasField(name):
        f = fp.GetField(name)
        if f.GetText() == text:
            return False
        f.SetText(text)
        return True
    fp.SetField(name, text)
    f = fp.GetField(name)
    f.SetVisible(False)
    f.SetLayer(pcbnew.F_Fab if fp.GetLayer() == pcbnew.F_Cu else pcbnew.B_Fab)
    return True


def want_attrs(comp, lib_attrs):
    a = lib_attrs & ~(pcbnew.FP_DNP | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY)
    if comp.dnp:
        a |= pcbnew.FP_DNP
    if comp.no_bom:
        a |= pcbnew.FP_EXCLUDE_FROM_BOM
    if comp.no_pos:
        a |= pcbnew.FP_EXCLUDE_FROM_POS_FILES
    return a


def main():
    check = "--check" in sys.argv
    xml = os.path.join(tempfile.mkdtemp(prefix="oh_net_"), "netlist.xml")
    comps, nets = C.read_netlist(C.export_netlist(xml))
    board = pcbnew.LoadBoard(C.PCB)
    log, problems = [], []

    by_path, by_ref = {}, {}
    for fp in board.GetFootprints():
        if fp.IsBoardOnly():
            continue
        by_ref.setdefault(fp.GetReference(), fp)
        p = fp.GetPath().AsString()
        if p and p != "/":
            by_path[p] = fp

    # ---- footprints -------------------------------------------------------
    used, new_count = set(), 0
    for ref in sorted(comps):
        comp = comps[ref]
        if comp.no_board:
            continue
        fp = by_path.get(comp.path)
        if fp is None:
            cand = by_ref.get(ref)
            if cand is not None and cand.m_Uuid.AsString() not in used and cand.GetPath().AsString() not in \
                    {c.path for c in comps.values()}:
                fp = cand
        lib_fp = None
        if fp is None or fp.GetFPIDAsString() != comp.fpid:
            lib_fp = C.load_footprint(comp.fpid)
            if lib_fp is None:
                problems.append(f"{ref}: footprint '{comp.fpid}' not found in the libraries")
                if fp is not None:
                    used.add(fp.m_Uuid.AsString())
                continue
            lib_fp.SetFPIDAsString(comp.fpid)
            if fp is None:
                col, row = new_count % PARK_COLS, new_count // PARK_COLS
                lib_fp.SetPosition(pcbnew.VECTOR2I_MM(C.ORIGIN[0] + PARK_X + col * PARK_PITCH,
                                                      C.ORIGIN[1] + PARK_Y + row * PARK_PITCH))
                new_count += 1
                log.append(f"add     {ref} ({comp.fpid})")
            else:
                pos, rot, back = fp.GetPosition(), fp.GetOrientation(), fp.GetLayer() == pcbnew.B_Cu
                log.append(f"swap    {ref}: {fp.GetFPIDAsString()} -> {comp.fpid}")
                board.Remove(fp)
                lib_fp.SetPosition(pos)
                if back:
                    lib_fp.Flip(pos, pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
                lib_fp.SetOrientation(rot)
            board.Add(lib_fp)
            fp = lib_fp
        used.add(fp.m_Uuid.AsString())

        ch = []
        if fp.GetReference() != ref:
            fp.SetReference(ref); ch.append("reference")
        if fp.GetValue() != comp.value:
            fp.SetValue(comp.value); ch.append("value")
        if fp.GetPath().AsString() != comp.path:
            fp.SetPath(pcbnew.KIID_PATH(comp.path)); ch.append("path")
        sheetname = comp.sheet_names if comp.sheet_names == "/" else comp.sheet_names.rstrip("/")
        if fp.GetSheetname() != sheetname:
            fp.SetSheetname(sheetname)
        sheetfile = comp.props.get("Sheetfile", "")
        if sheetfile and fp.GetSheetfile() != sheetfile:
            fp.SetSheetfile(sheetfile)
        for name, text in comp.fields.items():
            if name in SKIP_FIELDS:
                continue
            if set_field(fp, name, text):
                ch.append(f"field {name}")
        for f in list(fp.GetFields()):
            n = f.GetName()
            if n not in comp.fields and n not in SKIP_FIELDS and not f.IsMandatory():
                fp.RemoveField(n) if hasattr(fp, "RemoveField") else fp.Remove(f)
                ch.append(f"-field {n}")
        attrs = want_attrs(comp, fp.GetAttributes())
        if attrs != fp.GetAttributes():
            fp.SetAttributes(attrs); ch.append("attributes")
        filters = comp.props.get("ki_fp_filters", "")
        if fp.GetFilters() != filters:
            fp.SetFilters(filters)

        # pad nets, by pad number
        pad_numbers = set()
        for pad in fp.Pads():
            num = pad.GetNumber()
            pad_numbers.add(num)
            netname, func, ptype = comp.pins.get(num, ("", "", ""))
            if pad.GetNetname() != netname:
                if netname:
                    net = board.FindNet(netname)
                    if net is None:
                        net = pcbnew.NETINFO_ITEM(board, netname)
                        board.Add(net)
                    pad.SetNet(net)
                else:
                    pad.SetNetCode(0)
                ch.append(f"pad {num} net")
            if num in comp.pins:
                want_type = ptype + "+no_connect" if netname.startswith("unconnected-(") and \
                    not ptype.endswith("no_connect") else ptype
                if pad.GetPinFunction() != func:
                    pad.SetPinFunction(func)
                if pad.GetPinType() != want_type:
                    pad.SetPinType(want_type)
        for pin, (netname, _, _) in comp.pins.items():
            if pin not in pad_numbers:
                problems.append(f"{ref}: schematic pin {pin} (net {netname}) has no pad in {comp.fpid}")
        if ch and lib_fp is None:
            log.append(f"update  {ref}: {', '.join(ch[:6])}{' ...' if len(ch) > 6 else ''}")

    # ---- footprints no longer in the schematic ------------------------------
    # pcbnew's Python wrappers stop working on a board after Remove(), so everything that
    # reads footprints (nets in use, verification) runs first and the removals come last
    kept, doomed = [], []
    for fp in list(board.GetFootprints()):
        (kept if fp.IsBoardOnly() or fp.m_Uuid.AsString() in used else doomed).append(fp)
    in_use = {p.GetNetname() for fp in kept for p in fp.Pads()}
    in_use |= {t.GetNetname() for t in board.GetTracks()}
    in_use |= {z.GetNetname() for z in board.Zones()}

    # ---- verification: every schematic pin with a net has a pad on that net --
    fps = {fp.GetReference(): fp for fp in kept if not fp.IsBoardOnly()}
    n_pins = 0
    for netname, nodes in nets.items():
        for ref, pin in nodes:
            if ref not in comps or comps[ref].no_board:
                continue
            n_pins += 1
            fp = fps.get(ref)
            if fp is None:
                continue   # already reported as a missing footprint
            pads = [p for p in fp.Pads() if p.GetNumber() == pin]
            if pads and any(p.GetNetname() != netname for p in pads):
                problems.append(f"{ref}.{pin}: pad net differs from schematic net {netname}")
    missing = sorted(r for r, c in comps.items() if not c.no_board and r not in fps)

    for fp in doomed:
        log.append(f"remove  {fp.GetReference()} ({fp.GetFPIDAsString()})")
        board.Remove(fp)
    # ---- drop nets nothing uses any more ------------------------------------
    for name, net in list(board.GetNetsByName().items()):
        name = str(name)
        if name and name not in in_use and net.GetNetCode() > 0:
            board.RemoveNative(net) if hasattr(board, "RemoveNative") else board.Remove(net)

    for line in log:
        print(line)
    print(f"{len(comps)} symbols, {len(fps)} footprints, {len(nets)} nets, {n_pins} pins checked, "
          f"{len(log)} change(s)")
    if missing:
        print("MISSING footprints: " + " ".join(missing))
    for p in problems:
        print("PROBLEM " + p)
    if not check:
        pcbnew.SaveBoard(C.PCB, board)
        print("saved " + os.path.relpath(C.PCB, C.ROOT))
    C.quiet_exit(1 if (problems or missing or (check and log)) else 0)


if __name__ == "__main__":
    main()
