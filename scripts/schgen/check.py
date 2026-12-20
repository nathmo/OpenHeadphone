#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""check.py <root.kicad_sch> [--out DIR] [--dpi 150] [--no-svg]

Runs KiCad's own ERC on the whole hierarchy, summarises the violations by
type and by sheet, exports PDF + SVG, and rasterises every page to PNG so the
drawing can be LOOKED at.  Exit code 1 when ERC reports errors.
"""
import argparse
import collections
import json
import os
import subprocess
import sys

KICAD_CLI = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")


def run(args):
    p = subprocess.run([KICAD_CLI] + args, capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def erc(root, out_json):
    code, log = run(["sch", "erc", "--severity-all", "--format", "json", "--units", "mm", "-o", out_json, root])
    with open(out_json, encoding="utf-8") as f:
        data = json.load(f)
    return data, log


def summarise(data, max_items=12, file=sys.stdout):
    by_type = collections.Counter()
    n_err = n_warn = 0
    lines = []
    for sh in data.get("sheets", []):
        vs = sh.get("violations", [])
        if not vs:
            continue
        lines.append("  sheet %s : %d violation(s)" % (sh.get("path", "?"), len(vs)))
        per = collections.defaultdict(list)
        for v in vs:
            by_type[(v["severity"], v["type"])] += 1
            if v["severity"] == "error":
                n_err += 1
            else:
                n_warn += 1
            per[(v["severity"], v["type"])].append(v)
        for (sev, typ), lst in sorted(per.items()):
            lines.append("    %-7s %-28s x%d  (%s)" % (sev, typ, len(lst), lst[0]["description"]))
            for v in lst[:max_items]:
                its = []
                for it in v.get("items", []):
                    pos = it.get("pos", {})
                    # kicad-cli reports positions in units of 100 mm
                    its.append("%s @(%.2f, %.2f)" % (it.get("description", ""), pos.get("x", 0) * 100, pos.get("y", 0) * 100))
                lines.append("        - " + " | ".join(its))
            if len(lst) > max_items:
                lines.append("        ... %d more" % (len(lst) - max_items))
    print("ERC: %d error(s), %d warning(s)" % (n_err, n_warn), file=file)
    for (sev, typ), n in sorted(by_type.items()):
        print("  %-7s %-28s %d" % (sev, typ, n), file=file)
    print("\n".join(lines), file=file)
    return n_err, n_warn, by_type


def render(root, outdir, dpi=150, svg=True):
    """Export PDF (+SVG) and rasterise every page.  Returns list of PNG paths."""
    import pymupdf
    os.makedirs(outdir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(root))[0]
    pdf = os.path.join(outdir, stem + ".pdf")
    code, log = run(["sch", "export", "pdf", "-o", pdf, root])
    if code or not os.path.exists(pdf):
        raise RuntimeError("pdf export failed:\n" + log)
    if svg:
        run(["sch", "export", "svg", "-o", os.path.join(outdir, "svg"), root])
    pngs = []
    doc = pymupdf.open(pdf)
    for i, page in enumerate(doc):
        png = os.path.join(outdir, "%s-page%d.png" % (stem, i + 1))
        page.get_pixmap(dpi=dpi, alpha=False).save(png)
        pngs.append(png)
    return pdf, pngs, log


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root")
    ap.add_argument("--out", default=None, help="output dir (default <root dir>/check_out)")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--no-svg", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    out = a.out or os.path.join(os.path.dirname(root), "check_out")
    os.makedirs(out, exist_ok=True)
    data, log = erc(root, os.path.join(out, "erc.json"))
    if log.strip():
        print("kicad-cli erc output:\n" + log.strip())
    n_err, n_warn, _ = summarise(data)
    pdf, pngs, log = render(root, out, a.dpi, not a.no_svg)
    if log.strip():
        print("kicad-cli export output:\n" + log.strip())
    print("PDF : " + pdf)
    for p in pngs:
        print("PNG : " + p)
    print("Zoom: python zoom.py \"%s\" <page> <x1> <y1> <x2> <y2> out.png   (sheet mm)" % pdf)
    sys.exit(1 if n_err else 0)


if __name__ == "__main__":
    main()
