#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Turn raw kicad-cli fabrication outputs into the files JLCPCB asks for.

Usage: python3 scripts/jlc_package.py TMP_DIR OUT_DIR NAME

TMP_DIR must hold:
  gerbers/   Gerber + drill files from kicad-cli
  pos.csv    kicad-cli pcb export pos --format csv --units mm
  bom.csv    kicad-cli sch export bom with the columns
             Comment,Designator,Footprint,LCSC Part #,Quantity

Writes to OUT_DIR:
  NAME_gerbers.zip   every file of gerbers/, flat
  NAME_cpl.csv       Designator,Val,Package,Mid X,Mid Y,Rotation,Layer
                     (only the parts listed in the BOM)
  NAME_bom.csv       Comment,Designator,Footprint,LCSC Part #,Quantity
"""
import csv
import os
import sys
import zipfile


def zip_gerbers(src, dst):
    files = sorted(f for f in os.listdir(src) if os.path.isfile(os.path.join(src, f)))
    if not files:
        sys.exit(f"no Gerber files in {src}")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(src, f), f)
    print(f"{dst}: {len(files)} files")


def jlc_rotation(rot, side):
    """KiCad rotation -> JLC rotation, in (-180, 180].

    KiCad mirrors bottom-side footprints, JLC does not: a bottom part's angle
    becomes 180 - angle (as in kicad-jlcpcb-tools and KiBot's mirror_bottom).
    Top-side angles are kept.
    """
    if side == "bottom":
        rot = 180.0 - rot
    rot = rot % 360.0
    return rot - 360.0 if rot > 180.0 else rot


def cpl(src, dst, refs):
    # kicad-cli: Ref,Val,Package,PosX,PosY,Rot,Side (mm, Y up, X not negated on the bottom)
    # Only parts that are in the BOM: solder jumpers and other footprints
    # without a part would show up as unmatched rows at JLC.
    with open(src, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["Ref"] in refs]
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for r in rows:
            side = r["Side"].strip().lower()
            w.writerow([r["Ref"], r["Val"], r["Package"],
                        f'{float(r["PosX"]):.4f}mm', f'{float(r["PosY"]):.4f}mm',
                        f'{jlc_rotation(float(r["Rot"]), side):.1f}', side])
    print(f"{dst}: {len(rows)} placements")
    missing = refs - {r["Ref"] for r in rows}
    if missing:
        print("WARNING: in the BOM but not placed: " + ", ".join(sorted(missing)))


def bom(src, dst):
    with open(src, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    header, body = rows[0], rows[1:]
    with open(dst, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)
    lcsc = header.index("LCSC Part #")
    missing = [r[1] for r in body if not r[lcsc].strip()]
    print(f"{dst}: {len(body)} lines")
    if missing:
        # not fatal: JLC can still take the BOM, the parts just need matching by hand
        print("WARNING: no LCSC part number for: " + ", ".join(missing))
    return {ref for r in body for ref in r[1].split(",") if ref}


def main(tmp, out, name):
    zip_gerbers(os.path.join(tmp, "gerbers"), os.path.join(out, f"{name}_gerbers.zip"))
    refs = bom(os.path.join(tmp, "bom.csv"), os.path.join(out, f"{name}_bom.csv"))
    cpl(os.path.join(tmp, "pos.csv"), os.path.join(out, f"{name}_cpl.csv"), refs)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
