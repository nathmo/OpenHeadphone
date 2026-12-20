#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""python tests/run_all.py  - runs every test against the installed KiCad."""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
fail = 0
for t in ("test_transform.py", "test_project.py", "test_lint.py"):
    p = subprocess.run([sys.executable, os.path.join(here, t)], cwd=here, capture_output=True, text=True)
    last = (p.stdout.strip().splitlines() or ["(no output)"])[-1]
    print("%-20s %s  %s" % (t, "OK  " if p.returncode == 0 else "FAIL", last))
    if p.returncode:
        fail += 1
        print(p.stdout[-3000:], p.stderr[-3000:])
sys.exit(fail)
