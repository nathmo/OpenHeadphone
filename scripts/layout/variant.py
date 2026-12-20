#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Switch the MAIN L schematic between its two board variants.

    python scripts/layout/variant.py production    (branch rev-a-schematic / main)
    python scripts/layout/variant.py devboard      (branch devboard)

Both variants share one circuit. The only difference is which debug-only symbols are
on the board:
  devboard    everything: all test pads, all not-fitted (DNP) options, the BOOT switch
  production  those symbols get "exclude from board" (and the BOOT switch leaves the
              BOM); the pads in KEEP stay, for flashing and recovery

Only the attributes on_board / in_bom of those symbols change; no wire, net or position
is touched. Run import_netlist.py and place.py afterwards to bring the PCB in line.
"""
import glob
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
KEEP = {"TP205", "TP301", "TP305", "TP306", "TP325"}     # +3V3, EN, UART RX, UART TX, BOOT
SWITCHES = {"SW301"}                                     # BOOT switch: dev board only


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("production", "devboard"):
        sys.exit(__doc__)
    dev = sys.argv[1] == "devboard"
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "main_*.kicad_sch"))):
        with open(path, encoding="utf-8") as fh:
            parts = re.split(r"(?m)^(?=\t\(symbol\n)", fh.read())
        for i, block in enumerate(parts):
            if not block.startswith("\t(symbol\n"):
                continue
            ref = re.search(r'\(property "Reference" "([^"]+)"', block).group(1)
            debug_only = ((ref.startswith("TP") and ref not in KEEP) or ref in SWITCHES
                          or "\t\t(dnp yes)\n" in block)
            if not debug_only:
                continue
            new = re.sub(r"\(on_board (yes|no)\)", "(on_board %s)" % ("yes" if dev else "no"), block, count=1)
            if ref in SWITCHES:
                new = re.sub(r"\(in_bom (yes|no)\)", "(in_bom %s)" % ("yes" if dev else "no"), new, count=1)
            changed += new != block
            parts[i] = new
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(parts))
    print("%s variant: %d symbol(s) changed" % (sys.argv[1], changed))


if __name__ == "__main__":
    main()
