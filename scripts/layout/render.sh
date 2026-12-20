#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
# Placement evidence for MAIN L: 2D plots (courtyards, pads, fab outlines) and 3D renders
# of both sides, plus the DRC report with schematic parity. Output in docs/layout/.
#   KICAD_CLI="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" PYTHON=python scripts/layout/render.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
KICAD_CLI=${KICAD_CLI:-kicad-cli}
PYTHON=${PYTHON:-python3}          # any Python with pymupdf, only used to rasterise the SVGs
OUT=docs/layout
TMP=$(mktemp -d)
"$KICAD_CLI" pcb export svg OpenHeadphone.kicad_pcb -o "$TMP/top.svg" --mode-single \
  --layers "F.Cu,F.CrtYd,Dwgs.User,Edge.Cuts" --exclude-drawing-sheet --fit-page-to-board >/dev/null
"$KICAD_CLI" pcb export svg OpenHeadphone.kicad_pcb -o "$TMP/bottom.svg" --mode-single --mirror \
  --layers "B.Cu,B.CrtYd,Dwgs.User,Edge.Cuts" --exclude-drawing-sheet --fit-page-to-board >/dev/null
"$PYTHON" - "$TMP" "$OUT" <<'PY'
import sys, pymupdf
tmp, out = sys.argv[1], sys.argv[2]
for side in ("top", "bottom"):
    page = pymupdf.open(f"{tmp}/{side}.svg")[0]
    r = page.rect
    # the board sits at the left of the sheet, parked parts further right: crop to 62 mm
    clip = pymupdf.Rect(r.x0, r.y0, r.x1, r.y1)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(12, 12), clip=clip, alpha=False)
    pix.save(f"{out}/main-l-placement-{side}.png")
    print("wrote", f"{out}/main-l-placement-{side}.png", pix.width, pix.height)
PY
for side in top bottom; do
  "$KICAD_CLI" pcb render OpenHeadphone.kicad_pcb -o "$OUT/main-l-3d-$side.png" --side "$side" \
    --quality basic --background opaque --width 1600 --height 1400 --zoom 0.9 >/dev/null
done
"$KICAD_CLI" pcb drc OpenHeadphone.kicad_pcb --schematic-parity --severity-all --format json \
  -o "$OUT/main-l-drc.json" | tail -2
rm -rf "$TMP"
