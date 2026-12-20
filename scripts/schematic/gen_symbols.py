#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Regenerate the generated symbols of lib/openheadphone_jlc.kicad_sym.

    python scripts/schematic/gen_symbols.py [--check]

Symbols drawn by hand in KiCad (ESP32-S31-WROOM-1, and anything else that no
gen_syms_*.py module produces) are kept byte for byte.  Symbols produced by the
gen_syms_*.py modules are replaced (or added after the kept ones, sorted by
name) after a pass through `kicad-cli sym upgrade --force`, so
they carry KiCad's own formatting.

--check: write nothing, exit 1 when the library on disk differs.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
LIB = os.path.join(REPO, "lib", "openheadphone_jlc.kicad_sym")
KICAD_CLI = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
sys.path.insert(0, HERE)

SYM_RE = re.compile(r'^\t\(symbol "([^"]+)"[ \t]*\n.*?^\t\)\n', re.S | re.M)


def split(text):
    """-> (header, [(name, block)]) of a KiCad-formatted symbol library."""
    text = text.replace("\r\n", "\n")
    first = SYM_RE.search(text)
    head = text[:first.start()] if first else text[:text.rindex(")")]
    return head, [(m.group(1), m.group(0)) for m in SYM_RE.finditer(text)]


def generated():
    import gen_syms_common
    import gen_syms_power
    import gen_syms_sd_aux
    import gen_syms_codec_audio
    import gen_syms_sub_r
    import gen_syms_link
    out = []
    for mod in (gen_syms_common, gen_syms_power, gen_syms_sd_aux, gen_syms_codec_audio, gen_syms_sub_r,
                gen_syms_link):
        for name, block in split(mod.library_text())[1]:
            if name in dict(out):
                raise SystemExit("symbol %r generated twice" % name)
            out.append((name, block))
    return out


def canonical(text):
    """Text as KiCad itself saves it."""
    d = tempfile.mkdtemp(prefix="ohp_sym_")
    try:
        src, dst = os.path.join(d, "in.kicad_sym"), os.path.join(d, "out.kicad_sym")
        with open(src, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        p = subprocess.run([KICAD_CLI, "sym", "upgrade", "--force", "-o", dst, src],
                           capture_output=True, text=True)
        if p.returncode or not os.path.exists(dst):
            raise SystemExit("kicad-cli sym upgrade failed:\n" + p.stdout + p.stderr)
        with open(dst, encoding="utf-8") as f:
            return f.read().replace("\r\n", "\n")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    with open(LIB, encoding="utf-8") as f:
        old = f.read().replace("\r\n", "\n")
    head, have = split(old)
    gen = generated()
    gen_names = [n for n, _ in gen]
    kept = [(n, b) for n, b in have if n not in gen_names]
    # only the generated symbols go through KiCad's formatter: a hand-drawn symbol
    # must stay byte for byte (KiCad would at least re-sort its pins)
    gen = split(canonical(head + "".join(b for _, b in gen) + ")\n"))[1]
    if sorted(n for n, _ in gen) != sorted(gen_names):       # KiCad saves them sorted by name
        raise SystemExit("kicad-cli dropped symbols: %s" % [n for n, _ in gen])
    new = head + "".join(b for _, b in kept + gen) + ")\n"
    print("kept     :", ", ".join(n for n, _ in kept))
    print("generated:", ", ".join(gen_names))
    if "--check" in sys.argv:
        if new != old:
            print("library is out of date: run gen_symbols.py")
            return 1
        print("library is up to date")
        return 0
    if new != old:
        with open(LIB, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        print("wrote", LIB)
    else:
        print("unchanged", LIB)
    return 0


if __name__ == "__main__":
    sys.exit(main())
