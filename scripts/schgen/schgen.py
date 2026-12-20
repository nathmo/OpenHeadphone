#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""schgen - write human-readable KiCad 10 schematics from Python.
See README.md next to this file.  Coordinates are millimetres in KiCad sheet
space (origin top-left, X right, Y DOWN).  Everything is wired by real pin
coordinates: `part.pin("VDD")` returns the exact connection point.
"""
from __future__ import annotations
import copy
import math
import os
import re
import sys
import uuid as _uuid
__all__ = [
    "Sheet", "Project", "Part", "P", "Pin", "use_project", "add_library", "add_library_extra",
    "snap", "GRID", "LintError",
]
GRID = 1.27
KICAD_ROOT = os.environ.get("KICAD_ROOT", r"C:\Program Files\KiCad\10.0")
STOCK_SYMBOL_DIR = os.environ.get(
    "KICAD_SYMBOL_DIR", os.path.join(KICAD_ROOT, "share", "kicad", "symbols"))
SCH_VERSION = 20260306
GENERATOR_VERSION = "10.0"
_NS = _uuid.UUID("6f1d3c52-0b0e-4b6e-9d0a-0a5c6e2d9a10")
PAPER = {"A5": (210, 148), "A4": (297, 210), "A3": (420, 297),
         "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}
# Average glyph advance / text size for KiCad's stroke font (measured on
# kicad-cli output, slightly conservative).
CHAR_W = 0.94
TEXT_H = 1.25

class LintError(Exception):
    pass

# --------------------------------------------------------------------------
# S-expressions
# --------------------------------------------------------------------------
class Sym(str):
    """Bare (unquoted) token."""
    __slots__ = ()

_TOK = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+')

def sexpr_parse(text):
    stack = [[]]
    for m in _TOK.finditer(text):
        t = m.group(0)
        if t == "(":
            new = []
            stack[-1].append(new)
            stack.append(new)
        elif t == ")":
            stack.pop()
        elif t[0] == '"':
            s = t[1:-1]
            if "\\" in s:
                s = re.sub(r"\\(.)", lambda k: {"n": "\n", "t": "\t", "r": "\r"}.get(k.group(1), k.group(1)), s)
            stack[-1].append(s)
        else:
            stack[-1].append(Sym(t))
    return stack[0][0]

def _num(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return str(v)
    s = "%.4f" % v
    s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s

def _atom(a):
    if isinstance(a, Sym):
        return str(a)
    if isinstance(a, str):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    return _num(a)

def sexpr_dump(node, indent=0, out=None):
    top = out is None
    if top:
        out = []
    tab = "\t" * indent
    if not any(isinstance(c, list) for c in node):
        out.append(tab + "(" + " ".join(_atom(c) for c in node) + ")")
    else:
        i = 0
        head = []
        while i < len(node) and not isinstance(node[i], list):
            head.append(_atom(node[i]))
            i += 1
        out.append(tab + "(" + " ".join(head))
        for c in node[i:]:
            if isinstance(c, list):
                sexpr_dump(c, indent + 1, out)
            else:
                out.append(tab + "\t" + _atom(c))
        out.append(tab + ")")
    if top:
        return "\n".join(out) + "\n"

def _S(*a):
    """Build a node; first element and bare-string *keywords* become Sym."""
    return [Sym(a[0])] + list(a[1:])

def _find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None

def _findall(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]

# --------------------------------------------------------------------------
# Points
# --------------------------------------------------------------------------
def snap(v, grid=GRID):
    """Snap a value (or an (x, y) pair) to the grid."""
    if isinstance(v, (tuple, list)):
        return P(snap(v[0], grid), snap(v[1], grid))
    return round(round(v / grid) * grid, 4)

def _r(v):
    return round(float(v), 4)

class P(tuple):
    """An (x, y) point in sheet mm.  Supports offsets: p.dx(2.54), p + (1, 2)."""
    __slots__ = ()
    def __new__(cls, x, y=None):
        if y is None:
            x, y = x[0], x[1]
        return tuple.__new__(cls, (_r(x), _r(y)))
    x = property(lambda s: s[0])
    y = property(lambda s: s[1])
    def off(self, dx=0.0, dy=0.0):
        return P(self[0] + dx, self[1] + dy)
    def dx(self, d):
        return P(self[0] + d, self[1])
    def dy(self, d):
        return P(self[0], self[1] + d)
    def __add__(self, o):
        return P(self[0] + o[0], self[1] + o[1])
    def __sub__(self, o):
        return P(self[0] - o[0], self[1] - o[1])
    def __repr__(self):
        return "P(%s, %s)" % (_num(self[0]), _num(self[1]))

class Pin(P):
    """Pin connection point.  Extra attributes: name, number, etype, dir
    (unit vector pointing AWAY from the symbol body, sheet coords), part."""
    def __new__(cls, x, y, name="", number="", etype="", d=(0, 0), part=None, hidden=False):
        o = tuple.__new__(cls, (_r(x), _r(y)))
        o.name, o.number, o.etype, o.dir, o.part, o.hidden = name, number, etype, d, part, hidden
        return o
    def out(self, dist=2.54):
        """Point `dist` mm away from the body along the pin direction."""
        return P(self[0] + self.dir[0] * dist, self[1] + self.dir[1] * dist)
    def __repr__(self):
        return "Pin(%s/%s @ %s, %s)" % (self.number, self.name, _num(self[0]), _num(self[1]))

def _pt(p):
    if isinstance(p, P):
        return P(p[0], p[1])
    return P(p[0], p[1])

def _key(p):
    return (int(round(p[0] * 10000)), int(round(p[1] * 10000)))

def _ongrid(v):
    q = v / GRID
    return abs(q - round(q)) < 1e-3

# --------------------------------------------------------------------------
# Symbol libraries
# --------------------------------------------------------------------------
_LIB_PATHS = {}      # nickname -> file
_LIB_TEXT = {}       # file -> text
_LIBSYM_CACHE = {}   # lib_id -> LibSym

def add_library(nickname, path):
    """Register a .kicad_sym file under a library nickname."""
    _LIB_PATHS[nickname] = os.path.abspath(path)

_LIB_EXTRA = {}      # nickname -> [extra fragment files searched first]

def add_library_extra(nickname, path):
    """Register an extra .kicad_sym fragment searched (first) under a nickname.
    Lets several authors add symbols to one library without editing one file."""
    _LIB_EXTRA.setdefault(nickname, []).append(os.path.abspath(path))

def use_project(project_dir):
    """Read <project_dir>/sym-lib-table and register its libraries."""
    tbl = os.path.join(project_dir, "sym-lib-table")
    if not os.path.exists(tbl):
        return
    with open(tbl, encoding="utf-8") as f:
        tree = sexpr_parse(f.read())
    for lib in _findall(tree, "lib"):
        name = _find(lib, "name")[1]
        uri = _find(lib, "uri")[1]
        uri = uri.replace("${KIPRJMOD}", project_dir)
        uri = uri.replace("${KICAD10_SYMBOL_DIR}", STOCK_SYMBOL_DIR)
        add_library(name, uri)

def _lib_file(nick):
    if nick in _LIB_PATHS:
        return _LIB_PATHS[nick]
    p = os.path.join(STOCK_SYMBOL_DIR, nick + ".kicad_sym")
    if os.path.exists(p):
        return p
    raise KeyError("symbol library %r not found (stock dir %s; use schgen.use_project(dir) "
                   "or schgen.add_library(nick, path) for project libs)" % (nick, STOCK_SYMBOL_DIR))

def _raw_symbol(nick, name):
    """Return the parsed (symbol "name" ...) node from a library file."""
    for extra in _LIB_EXTRA.get(nick, []):
        with open(extra, encoding="utf-8") as f:
            tree = sexpr_parse(f.read())
        for s in _findall(tree, "symbol"):
            if s[1] == name:
                return s
    path = _lib_file(nick)
    text = _LIB_TEXT.get(path)
    if text is None:
        with open(path, encoding="utf-8") as f:
            text = f.read().replace("\r\n", "\n")
        _LIB_TEXT[path] = text
    m = re.search(r'^\t\(symbol "%s"[ \t]*$' % re.escape(name), text, re.M)
    if m:
        end = text.find("\n\t)\n", m.start())
        if end > 0:
            return sexpr_parse(text[m.start():end + 4])
    # Fallback: full parse (non-KiCad formatted file).
    tree = sexpr_parse(text)
    for s in _findall(tree, "symbol"):
        if s[1] == name:
            return s
    names = re.findall(r'^\t\(symbol "([^"]+)"', text, re.M)
    import difflib
    close = difflib.get_close_matches(name, names, 8, 0.5)
    raise KeyError("symbol %r not in library %r (%s). Close matches: %s" % (name, nick, path, close))

def _flat_symbol(nick, name):
    """Parsed symbol node with `extends` resolved (flattened like KiCad does)."""
    node = _raw_symbol(nick, name)
    ext = _find(node, "extends")
    if ext is None:
        return node
    parent = copy.deepcopy(_flat_symbol(nick, ext[1]))
    pname = parent[1]
    parent[1] = name
    for sub in _findall(parent, "symbol"):
        if sub[1].startswith(pname + "_"):
            sub[1] = name + sub[1][len(pname):]
    # child's properties override / extend the parent's
    def _pname(p):
        return ("private", p[2]) if isinstance(p[1], Sym) and p[1] == "private" else p[1]
    cprops = {_pname(p): p for p in _findall(node, "property")}
    out = []
    seen = set()
    for c in parent:
        if isinstance(c, list) and c and c[0] == "property":
            if _pname(c) in cprops:
                out.append(cprops[_pname(c)])
                seen.add(_pname(c))
            else:
                out.append(c)
        else:
            out.append(c)
    extra = [p for n, p in cprops.items() if n not in seen]
    if extra:
        idx = max(i for i, c in enumerate(out) if isinstance(c, list) and c and c[0] == "property") + 1
        out[idx:idx] = extra
    return out

_GFX = ("rectangle", "polyline", "circle", "arc", "bezier", "text")

class LibPin:
    __slots__ = ("number", "name", "x", "y", "angle", "length", "etype", "hidden", "alts", "unit")

class LibSym:
    """A flattened library symbol plus the geometry we need."""
    def __init__(self, lib_id):
        self.lib_id = lib_id
        nick, name = lib_id.split(":", 1)
        self.nick, self.name = nick, name
        node = copy.deepcopy(_flat_symbol(nick, name))
        node[1] = lib_id
        self.node = node
        self.is_power = _find(node, "power") is not None
        self.props = {}
        for p in _findall(node, "property"):
            at = _find(p, "at")
            eff = _find(p, "effects") or []
            hide = (_find(p, "hide") or [None, "no"])[1] == "yes" or \
                   (_find(eff, "hide") or [None, "no"])[1] == "yes"
            j = _find(eff, "justify")
            # KiCad 10 stock symbols carry `(property private "KLC_S3.3" "...")`: the
            # bare token `private` precedes the name.  Such properties stay in the
            # lib_symbols copy but are never written on an instance.
            if isinstance(p[1], Sym) and p[1] == "private":
                continue
            self.props[p[1]] = dict(value=p[2], x=float(at[1]), y=float(at[2]),
                                    angle=float(at[3]) if len(at) > 3 else 0.0,
                                    hide=hide, just=[str(t) for t in j[1:]] if j else [])
        self.ref_prefix = self.props.get("Reference", {}).get("value", "U")
        self.in_bom = (_find(node, "in_bom") or [0, "yes"])[1] == "yes"
        self.on_board = (_find(node, "on_board") or [0, "yes"])[1] == "yes"
        self.pins = []       # LibPin (body style 1 only)
        self.gfx = {}        # unit -> [xmin, ymin, xmax, ymax] in lib coords (Y up)
        self.units = set()
        for sub in _findall(node, "symbol"):
            m = re.match(r".*_(\d+)_(\d+)$", sub[1])
            unit, style = int(m.group(1)), int(m.group(2))
            if unit:
                self.units.add(unit)
            if style > 1:
                continue
            for c in sub:
                if not isinstance(c, list):
                    continue
                if c[0] == "pin":
                    lp = LibPin()
                    at = _find(c, "at")
                    lp.x, lp.y, lp.angle = float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0
                    lp.length = float(_find(c, "length")[1])
                    lp.name = _find(c, "name")[1]
                    lp.number = _find(c, "number")[1]
                    lp.etype = str(c[1])
                    h = _find(c, "hide")
                    lp.hidden = (h is not None and h[1] == "yes") or any(
                        (not isinstance(t, list)) and t == "hide" for t in c[3:])
                    lp.alts = [a[1] for a in _findall(c, "alternate")]
                    lp.unit = unit
                    self.pins.append(lp)
                elif c[0] in _GFX:
                    self._grow(unit, c)
        if not self.units:
            self.units = {1}
        self.n_units = max(self.units)
    def _grow(self, unit, c):
        pts = []
        if c[0] == "rectangle":
            pts = [_find(c, "start")[1:3], _find(c, "end")[1:3]]
        elif c[0] in ("polyline", "bezier"):
            pts = [xy[1:3] for xy in _findall(_find(c, "pts"), "xy")]
        elif c[0] == "circle":
            cx, cy = map(float, _find(c, "center")[1:3])
            r = float(_find(c, "radius")[1])
            pts = [(cx - r, cy - r), (cx + r, cy + r)]
        elif c[0] == "arc":
            pts = [_find(c, k)[1:3] for k in ("start", "mid", "end") if _find(c, k)]
        elif c[0] == "text":
            pts = [_find(c, "at")[1:3]]
        b = self.gfx.get(unit)
        for x, y in pts:
            x, y = float(x), float(y)
            if b is None:
                b = self.gfx[unit] = [x, y, x, y]
            else:
                b[0], b[1], b[2], b[3] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)
    def unit_pins(self, unit):
        return [p for p in self.pins if p.unit in (0, unit)]
    def body_box(self, unit):
        """Graphics bbox in lib coords (Y up) for the unit, or None."""
        bs = [self.gfx[u] for u in (0, unit) if u in self.gfx]
        if not bs:
            return None
        return [min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)]

def libsym(lib_id):
    if lib_id not in _LIBSYM_CACHE:
        _LIBSYM_CACHE[lib_id] = LibSym(lib_id)
    return _LIBSYM_CACHE[lib_id]

# --------------------------------------------------------------------------
# Transforms.   sheet = origin + M * (lib_x, -lib_y)
# Verified against KiCad netlists for every rot/mirror (tests/test_transform.py)
# --------------------------------------------------------------------------
_ROT = {0: (1, 0, 0, 1), 90: (0, 1, -1, 0), 180: (-1, 0, 0, -1), 270: (0, -1, 1, 0)}
# matrices are (a, b, c, d):  x' = a*x + b*y ; y' = c*x + d*y

def _matrix(rot, mirror):
    a, b, c, d = _ROT[int(rot) % 360]
    # KiCad applies the file's (mirror ...) AFTER the rotation, in sheet space.
    if mirror == "x":      # flip about the X axis: top <-> bottom as seen on the sheet
        c, d = -c, -d
    elif mirror == "y":    # flip about the Y axis: left <-> right as seen on the sheet
        a, b = -a, -b
    elif mirror:
        raise ValueError("mirror must be None, 'x' or 'y'")
    return (a, b, c, d)

def _apply(M, x, y):
    return (M[0] * x + M[1] * y, M[2] * x + M[3] * y)

def _text_w(s, size=1.27):
    return max(len(str(s)), 1) * size * CHAR_W

class Rect:
    __slots__ = ("x1", "y1", "x2", "y2")
    def __init__(self, x1, y1, x2, y2):
        self.x1, self.x2 = min(x1, x2), max(x1, x2)
        self.y1, self.y2 = min(y1, y2), max(y1, y2)
    def shrink(self, d):
        if self.x2 - self.x1 <= 2 * d or self.y2 - self.y1 <= 2 * d:
            cx, cy = (self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2
            hx, hy = max((self.x2 - self.x1) / 2 - d, 0.01), max((self.y2 - self.y1) / 2 - d, 0.01)
            return Rect(cx - hx, cy - hy, cx + hx, cy + hy)
        return Rect(self.x1 + d, self.y1 + d, self.x2 - d, self.y2 - d)
    def hits(self, o):
        return self.x1 < o.x2 and o.x1 < self.x2 and self.y1 < o.y2 and o.y1 < self.y2
    def hits_seg(self, a, b):
        """Axis-aligned (or any) segment vs rect (Liang-Barsky)."""
        x0, y0, x1, y1 = a[0], a[1], b[0], b[1]
        dx, dy = x1 - x0, y1 - y0
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, x0 - self.x1), (dx, self.x2 - x0), (-dy, y0 - self.y1), (dy, self.y2 - y0)):
            if abs(p) < 1e-12:
                if q <= 0:
                    return False
            else:
                t = q / p
                if p < 0:
                    if t >= t1:
                        return False
                    t0 = max(t0, t)
                else:
                    if t <= t0:
                        return False
                    t1 = min(t1, t)
        return t0 < t1
    def __repr__(self):
        return "(%.2f,%.2f)-(%.2f,%.2f)" % (self.x1, self.y1, self.x2, self.y2)

def _text_rect(x, y, s, just="center", vertical=False, size=1.27, vjust="center"):
    w, h = _text_w(s, size), size * TEXT_H
    if vertical:
        # reads bottom-to-top; "left" = starts at anchor and goes up
        x1, x2 = x - h / 2, x + h / 2
        if just == "left":
            y1, y2 = y - w, y
        elif just == "right":
            y1, y2 = y, y + w
        else:
            y1, y2 = y - w / 2, y + w / 2
        return Rect(x1, y1, x2, y2)
    if just == "left":
        x1, x2 = x, x + w
    elif just == "right":
        x1, x2 = x - w, x
    else:
        x1, x2 = x - w / 2, x + w / 2
    if vjust == "bottom":
        y1, y2 = y - h, y
    elif vjust == "top":
        y1, y2 = y, y + h
    else:
        y1, y2 = y - h / 2, y + h / 2
    return Rect(x1, y1, x2, y2)

# --------------------------------------------------------------------------
# Placed part
# --------------------------------------------------------------------------
class Part:
    def __init__(self, sheet, lib, ref, value, footprint, x, y, rot, mirror, unit,
                 fields, dnp, in_bom, on_board, alternates):
        self.sheet, self.lib = sheet, lib
        self.ref, self.value, self.footprint = ref, value, footprint
        self.x, self.y, self.rot, self.mirror, self.unit = _r(x), _r(y), int(rot) % 360, mirror, unit
        self.fields = dict(fields or {})
        self.dnp, self.in_bom, self.on_board = dnp, in_bom, on_board
        self.alternates = dict(alternates or {})
        self.M = _matrix(self.rot, mirror)
        self._lib_fields = False
        self.field_pos = {}      # name -> (x, y, just, vertical) absolute, as DISPLAYED
        self.hidden_fields = set()
        self._pins = None
    # -- geometry ----------------------------------------------------------
    def to_sheet(self, lx, ly):
        """Library coords (Y up) -> absolute sheet coords."""
        dx, dy = _apply(self.M, lx, -ly)
        return P(self.x + dx, self.y + dy)
    @property
    def at(self):
        return P(self.x, self.y)
    def _all_pins(self):
        if self._pins is None:
            self._pins = []
            for lp in self.lib.unit_pins(self.unit):
                x, y = self.to_sheet(lp.x, lp.y)
                a = math.radians(lp.angle)
                ox, oy = -round(math.cos(a)), -round(math.sin(a))      # outward, lib frame
                d = _apply(self.M, ox, -oy)
                pin = Pin(x, y, lp.name, lp.number, lp.etype, d, self, lp.hidden)
                self._pins.append((lp, pin))
        return self._pins
    def pins(self, ident=None):
        """All pins (of this unit), or all pins matching a name/number."""
        if ident is None:
            return [p for _, p in self._all_pins()]
        ident = str(ident)
        r = [p for lp, p in self._all_pins() if lp.number == ident]
        if not r:
            r = [p for lp, p in self._all_pins() if lp.name == ident]
        if not r:
            r = [p for lp, p in self._all_pins() if ident in lp.alts]
        return r
    def pin(self, ident):
        """Connection point of a pin, by number first, then name, then alternate name."""
        r = self.pins(ident)
        if not r:
            other = [lp for lp in self.lib.pins if str(ident) in (lp.number, lp.name)]
            if other:
                raise KeyError("%s (%s): pin %r belongs to unit %d, this is unit %d" % (
                    self.ref, self.lib.lib_id, ident, other[0].unit, self.unit))
            raise KeyError("%s (%s) unit %d has no pin %r. Pins: %s" % (
                self.ref, self.lib.lib_id, self.unit, ident,
                ", ".join("%s=%s" % (lp.number, lp.name) for lp, _ in self._all_pins())))
        return r[0]
    def body_rect(self):
        b = self.lib.body_box(self.unit)
        if b is None:
            ps = self.pins()
            if not ps:
                return Rect(self.x - .5, self.y - .5, self.x + .5, self.y + .5)
            return Rect(min(p[0] for p in ps), min(p[1] for p in ps), max(p[0] for p in ps), max(p[1] for p in ps))
        p1, p2 = self.to_sheet(b[0], b[1]), self.to_sheet(b[2], b[3])
        return Rect(p1[0], p1[1], p2[0], p2[1])
    def pin_segs(self):
        """[(pin_end, inner_end)] segments for the visible pin lines."""
        out = []
        for lp, pin in self._all_pins():
            if lp.length <= 0:
                continue
            out.append((pin, P(pin[0] - pin.dir[0] * lp.length, pin[1] - pin.dir[1] * lp.length)))
        return out
    def bbox(self):
        """Body + pins bounding rect (sheet coords)."""
        r = self.body_rect()
        xs, ys = [r.x1, r.x2], [r.y1, r.y2]
        for p in self.pins():
            xs.append(p[0])
            ys.append(p[1])
        return Rect(min(xs), min(ys), max(xs), max(ys))
    # -- fields ------------------------------------------------------------
    def set_field_pos(self, name, dx, dy, just="center", vertical=False):
        """Put a visible field at symbol origin + (dx, dy) (sheet mm, as displayed)."""
        self.field_pos[name] = (_r(self.x + dx), _r(self.y + dy), just, vertical)
        self._lib_fields = False
        return self
    def fields_side(self, side):
        """Stack Reference/Value on one side of the symbol: right|left|top|bottom."""
        b = self.bbox()
        self._lib_fields = False
        cx, cy = (b.x1 + b.x2) / 2, (b.y1 + b.y2) / 2
        if side == "right":
            x = b.x2 + 1.27
            self.field_pos["Reference"] = (_r(x), _r(cy - 1.27), "left", False)
            self.field_pos["Value"] = (_r(x), _r(cy + 1.27), "left", False)
        elif side == "left":
            x = b.x1 - 1.27
            self.field_pos["Reference"] = (_r(x), _r(cy - 1.27), "right", False)
            self.field_pos["Value"] = (_r(x), _r(cy + 1.27), "right", False)
        elif side == "top":
            self.field_pos["Value"] = (_r(cx), _r(b.y1 - 1.524), "center", False)
            self.field_pos["Reference"] = (_r(cx), _r(b.y1 - 3.556), "center", False)
        elif side == "bottom":
            self.field_pos["Reference"] = (_r(cx), _r(b.y2 + 1.524), "center", False)
            self.field_pos["Value"] = (_r(cx), _r(b.y2 + 3.556), "center", False)
        else:
            raise ValueError("side must be right|left|top|bottom")
        return self
    def _auto_fields(self):
        lib = self.lib
        vis = [lp for lp, _ in self._all_pins()]
        if lib.is_power:
            pr = lib.props["Value"]
            p = self.to_sheet(pr["x"], pr["y"])
            if abs(p[0] - self.x) > 0.01:          # symbol lying on its side
                just = "left" if p[0] > self.x else "right"
                b = self.body_rect()
                x = (b.x2 + 0.8) if just == "left" else (b.x1 - 0.8)
                self.field_pos["Value"] = (_r(x), _r(self.y), just, False)
            else:
                self.field_pos["Value"] = (p[0], p[1], "center", False)
            self.field_pos["Reference"] = (self.x, self.y, "center", False)
            return
        if len(vis) == 2:
            a, b = self.pins()[0], self.pins()[1]
            if abs(a[0] - b[0]) < 0.01:
                return self.fields_side("right")
            if abs(a[1] - b[1]) < 0.01:
                return self.fields_side("top")
        if self.rot in (90, 270) and vis:
            # rotated multi-pin part: use the first side that has no pins
            used = {(int(p.dir[0]), int(p.dir[1])) for p in self.pins()}
            for side, d in (("right", (1, 0)), ("left", (-1, 0)), ("top", (0, -1)), ("bottom", (0, 1))):
                if d not in used:
                    return self.fields_side(side)
        # generic: library positions carried through the symbol transform
        ident = self.rot == 0 and not self.mirror
        for name in ("Reference", "Value"):
            pr = lib.props.get(name)
            if not pr:
                continue
            p = self.to_sheet(pr["x"], pr["y"])
            j = "center"
            if "left" in pr["just"]:
                j = "left"
            elif "right" in pr["just"]:
                j = "right"
            vertical = False
            if ident:
                vertical = abs(pr["angle"] - 90) < 1
            elif j != "center":
                # keep the text growing away from the symbol centre line
                lx = pr["x"] + (1 if j == "left" else -1)
                q = self.to_sheet(lx, pr["y"])
                if abs(q[0] - p[0]) > 0.5:
                    j = "left" if q[0] > p[0] else "right"
                else:
                    j = "left" if p[0] >= self.x else "right"
            self.field_pos[name] = (p[0], p[1], j, vertical)
        self._lib_fields = True
        # library layouts assume short references ("U1"): keep Reference and Value apart
        if "Reference" in self.field_pos and "Value" in self.field_pos:
            rx, ry, rj, rv = self.field_pos["Reference"]
            vx, vy, vj, vv = self.field_pos["Value"]
            if not rv and not vv and abs(ry - vy) < 1.0:
                rr = _text_rect(rx, ry, self.ref, rj)
                vr = _text_rect(vx, vy, self.value, vj)
                if rr.x1 <= vr.x1 and rr.x2 + 1.0 > vr.x1:
                    self.field_pos["Value"] = (_r(vx + rr.x2 + 1.27 - vr.x1), vy, vj, vv)
                elif vr.x1 < rr.x1 and vr.x2 + 1.0 > rr.x1:
                    self.field_pos["Reference"] = (_r(rx + vr.x2 + 1.27 - rr.x1), ry, rj, rv)
    def field_rects(self):
        out = []
        for name, txt in (("Reference", self.ref), ("Value", self.value)):
            if name in self.hidden_fields or name not in self.field_pos:
                continue
            if name == "Reference" and self.lib.is_power:
                continue
            x, y, j, v = self.field_pos[name]
            out.append((name, txt, _text_rect(x, y, txt, j, v)))
        return out
    def _stored_field(self, name):
        """(x, y, angle, justify) as KiCad wants them in the file.
        KiCad draws a field by transforming the text box with the symbol
        matrix, so angle and left/right must be pre-compensated."""
        x, y, just, vertical = self.field_pos[name]
        rot90 = self.rot in (90, 270)
        angle = 90 if (vertical != rot90) else 0
        if just != "center":
            # direction in which a 'left' justified text grows, in the stored frame
            d = (1, 0) if angle == 0 else (0, -1)
            g = _apply(self.M, d[0], d[1])
            if vertical:
                flip = g[1] > 0       # displayed vertical text must grow upwards (-y)
            else:
                flip = g[0] < 0
            if flip:
                just = "right" if just == "left" else "left"
        return x, y, angle, just
    def __repr__(self):
        return "<Part %s %s @%s,%s r%d %s>" % (self.ref, self.lib.lib_id, _num(self.x), _num(self.y), self.rot, self.mirror or "")

class SheetSym:
    """A hierarchical sheet symbol on a parent sheet."""
    def __init__(self, parent, name, file, x, y, w, h, pins, child):
        self.parent, self.name, self.file = parent, name, file
        self.x, self.y, self.w, self.h = x, y, w, h
        self.child = child
        self.pin_list = []      # (name, shape, side, P)
        self.uuid = parent._uuid("sheetsym", file)
        n = {"left": 0, "right": 0, "top": 0, "bottom": 0}
        for spec in pins:
            name_, shape, side = spec[0], spec[1], spec[2]
            pos = spec[3] if len(spec) > 3 else None
            i = n[side]
            n[side] += 1
            if side in ("left", "right"):
                py = y + (pos if pos is not None else 2.54 + 2.54 * i)
                pt = P(x if side == "left" else x + w, snap(py))
            else:
                px = x + (pos if pos is not None else 2.54 + 2.54 * i)
                pt = P(snap(px), y if side == "top" else y + h)
            self.pin_list.append((name_, shape, side, pt))
    def pin(self, name):
        for n, _, _, pt in self.pin_list:
            if n == name:
                return pt
        raise KeyError("sheet %r has no pin %r (pins: %s)" % (self.name, name, [p[0] for p in self.pin_list]))
    def rect(self):
        return Rect(self.x, self.y, self.x + self.w, self.y + self.h)

_SHAPES = ("input", "output", "bidirectional", "tri_state", "passive")
_DIRV = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}

# --------------------------------------------------------------------------
# Sheet
# --------------------------------------------------------------------------
class Sheet:
    """One schematic file.
    number: sheet number used for reference ranges (sheet 2 -> R201, C201, #PWR0201...).
            0 = plain numbering (R1, C1...).
    """
    def __init__(self, title, paper="A3", project="OpenHeadphone", number=0, name=None,
                 rev="", company="", date="", comments=None, uuid=None, sheet_uuid_path=None,
                 quiet=False):
        self.title = title
        self.name = name or title
        self.paper = paper
        self.project = project
        self.number = number
        self.rev, self.company, self.date = rev, company, date
        self.comments = comments or {}
        self.uuid = uuid or str(_uuid.uuid5(_NS, "%s/file/%s" % (project, self.name)))
        self.path = sheet_uuid_path      # e.g. "/<root uuid>/<sheet symbol uuid>"; set by Project
        self.page = "1"
        self.quiet = quiet
        self.parts, self.wires, self.junctions, self.labels = [], [], [], []
        self.no_connects, self.texts, self.rects, self.lines, self.sheets = [], [], [], [], []
        self._refn = {}
        self._uuid_seen = {}
        self._ncset = set()
        self.lint_ignore = []     # substrings; matching lint messages are dropped
    # -- ids ---------------------------------------------------------------
    def _uuid(self, kind, key):
        k = "%s/%s/%s/%s" % (self.project, self.name, kind, key)
        n = self._uuid_seen.get(k, 0)
        self._uuid_seen[k] = n + 1
        if n:
            k += "#%d" % n
        return str(_uuid.uuid5(_NS, k))
    def next_ref(self, prefix):
        """Next free reference for a prefix, in this sheet's number range."""
        used = {p.ref for p in self.parts}
        while True:
            n = self._refn.get(prefix, 0) + 1
            self._refn[prefix] = n
            if prefix.startswith("#"):
                ref = "%s%02d%02d" % (prefix, self.number, n)
            elif self.number:
                ref = "%s%d" % (prefix, self.number * 100 + n)
            else:
                ref = "%s%d" % (prefix, n)
            if ref not in used:
                return ref
    # -- symbols -----------------------------------------------------------
    def place(self, lib_id, ref=None, value=None, footprint=None, x=0.0, y=0.0, rot=0, mirror=None,
              fields=None, unit=1, dnp=False, in_bom=True, on_board=True, side=None,
              ref_at=None, value_at=None, hide_value=False, hide_ref=False, alternates=None,
              snap_grid=True):
        """Place a symbol with its ORIGIN at (x, y).
        ref: explicit ("U1"), or None / "C?" for the next free number of this sheet.
        rot: 0/90/180/270 counter-clockwise as seen on screen.  mirror: None, "x"
        (flip top<->bottom) or "y" (flip left<->right), applied AFTER the rotation
        (i.e. in sheet space, exactly what KiCad stores).
        side: force Reference/Value to "right|left|top|bottom" of the symbol.
        ref_at / value_at: (dx, dy[, just[, vertical]]) from the symbol origin.
        alternates: {pin_number: alternate_name} to select pin alternate functions.
        """
        lib = libsym(lib_id)
        if rot not in (0, 90, 180, 270):
            raise ValueError("rot must be 0/90/180/270")
        if unit not in lib.units:
            raise ValueError("%s has units %s, not %r" % (lib_id, sorted(lib.units), unit))
        if snap_grid:
            x, y = snap(x), snap(y)
        if ref is None or ref.endswith("?"):
            prefix = ref[:-1] if ref else lib.ref_prefix
            ref = self.next_ref(prefix)
        if value is None:
            value = lib.props.get("Value", {}).get("value", lib.name)
        if footprint is None:
            footprint = lib.props.get("Footprint", {}).get("value", "")
        part = Part(self, lib, ref, value, footprint, x, y, rot, mirror, unit, fields, dnp,
                    in_bom, on_board, alternates)
        for other in self.parts:
            if other.ref == ref and (other.lib is not lib or other.unit == unit):
                raise ValueError("duplicate reference %s on sheet %r" % (ref, self.name))
        part._auto_fields()
        if side:
            part.fields_side(side)
        if ref_at:
            part.set_field_pos("Reference", *ref_at)
        if value_at:
            part.set_field_pos("Value", *value_at)
        if hide_value:
            part.hidden_fields.add("Value")
        if hide_ref:
            part.hidden_fields.add("Reference")
        self.parts.append(part)
        return part
    def place_at_pin(self, lib_id, pin="1", at=(0, 0), dx=0.0, dy=0.0, **kw):
        """Place a symbol so that its pin `pin` lands exactly on `at` + (dx, dy)."""
        lib = libsym(lib_id)
        probe = Part(self, lib, "?", "", "", 0, 0, kw.get("rot", 0), kw.get("mirror"),
                     kw.get("unit", 1), None, False, True, True, None)
        off = probe.pin(pin)
        t = _pt(at)
        kw["x"], kw["y"] = t[0] + dx - off[0], t[1] + dy - off[1]
        kw["snap_grid"] = False
        return self.place(lib_id, **kw)
    def place_unit(self, part, unit, x, y, **kw):
        """Place another unit of an already placed multi-unit part (same reference)."""
        kw.setdefault("value", part.value)
        kw.setdefault("footprint", part.footprint)
        kw.setdefault("fields", part.fields)
        return self.place(part.lib.lib_id, ref=part.ref, unit=unit, x=x, y=y, **kw)
    def two_pin(self, lib_id, at, dir="right", lead=0.0, pins=("1", "2"), **kw):
        """Place a 2-terminal part in line: pin `pins[0]` at `at` + lead (a wire is drawn
        for the lead), body continuing in direction `dir` (right|left|up|down).
        Returns the Part; continue from part.pin(pins[1])."""
        d = _DIRV[dir]
        a = _pt(at)
        start = P(a[0] + d[0] * lead, a[1] + d[1] * lead)
        lib = libsym(lib_id)
        for rot in (0, 90, 180, 270):
            probe = Part(self, lib, "?", "", "", 0, 0, rot, kw.get("mirror"), kw.get("unit", 1),
                         None, False, True, True, None)
            p1, p2 = probe.pin(pins[0]), probe.pin(pins[1])
            v = (p2[0] - p1[0], p2[1] - p1[1])
            n = math.hypot(*v)
            if n and abs(v[0] / n - d[0]) < 1e-6 and abs(v[1] / n - d[1]) < 1e-6:
                break
        else:
            raise ValueError("%s: pins %s are not in line" % (lib_id, pins))
        if lead:
            self.wire(a, start)
        return self.place_at_pin(lib_id, pin=pins[0], at=start, rot=rot, **kw)
    series = two_pin
    def shunt(self, lib_id, at, value=None, to="GND", dir="down", lead=0.0, **kw):
        """2-terminal part from `at` to a power symbol (pull-up/down, decoupling...)."""
        part = self.two_pin(lib_id, at, dir=dir, lead=lead, value=value, **kw)
        if to:
            rot = 0
            name = to.split(":")[-1]
            gndish = name.upper().startswith(("GND", "VSS", "EARTH", "-"))
            if (dir == "up" and gndish) or (dir == "down" and not gndish):
                rot = 180
            elif dir in ("left", "right"):
                rot = {("right", True): 90, ("left", True): 270,
                       ("right", False): 270, ("left", False): 90}[(dir, gndish)]
            self.power(to, part.pin("2"), rot=rot)
        return part
    def decouple(self, at, value="100n", side="right", dist=5.08, pitch=12.7, gnd="GND",
                 footprint="Capacitor_SMD:C_0402_1005Metric", lib_id="Device:C", drop=0.0, **kw):
        """Decoupling cap(s) drawn right beside a supply point.
        A short horizontal wire leaves `at` to the `side` (left|right), the cap hangs
        down from it and ends on a GND symbol.  `value` may be a list: several caps
        spaced `pitch` apart on the same rail.  Returns the Part (or list of Parts).
        """
        vals = value if isinstance(value, (list, tuple)) else [value]
        s = 1 if side == "right" else -1
        a = _pt(at)
        out = []
        prev = a
        for i, v in enumerate(vals):
            top = P(a[0] + s * (dist + pitch * i), a[1])
            self.wire(prev, top)
            k = dict(kw)
            if isinstance(v, (tuple, list)):       # (value, footprint[, fields])
                k["footprint"] = v[1]
                if len(v) > 2:
                    k["fields"] = v[2]
                v = v[0]
            else:
                k.setdefault("footprint", footprint)
            k.setdefault("side", "right")
            out.append(self.shunt(lib_id, top, value=v, to=gnd, dir="down", lead=drop, **k))
            prev = top
        return out if isinstance(value, (list, tuple)) else out[0]
    def power(self, lib_id, at, rot=0, value=None):
        """Power symbol (GND, +3V3, VBUS...) with its pin exactly on `at`.
        rot=0 is the natural orientation (GND points down, supplies point up)."""
        if ":" not in lib_id:
            lib_id = "power:" + lib_id
        return self.place_at_pin(lib_id, pin="1", at=at, rot=rot, value=value, ref=None)
    def gnd(self, at, rot=0):
        return self.power("power:GND", at, rot)
    def pwr_flag(self, at, rot=0):
        return self.place_at_pin("power:PWR_FLAG", pin="1", at=at, rot=rot, ref=None)
    # -- wires -------------------------------------------------------------
    def wire(self, *pts, via=None, mid=None):
        """Draw orthogonal wire(s) through the given points.  Returns the last point.
        Two consecutive points that are not aligned are joined according to `via`:
          "h"   horizontal first, then vertical   (default when leaving a horizontal pin)
          "v"   vertical first, then horizontal   (default when leaving a vertical pin)
          "hvh" horizontal - vertical at x=`mid` - horizontal   (Z route)
          "vhv" vertical - horizontal at y=`mid` - vertical
          "direct" a diagonal wire (avoid)
        """
        if len(pts) == 1 and isinstance(pts[0], (list,)):
            pts = pts[0]
        if len(pts) < 2:
            raise ValueError("wire needs at least two points")
        for a, b in zip(pts[:-1], pts[1:]):
            pa, pb = _pt(a), _pt(b)
            if pa == pb:
                continue
            if abs(pa[0] - pb[0]) < 1e-4 or abs(pa[1] - pb[1]) < 1e-4 or via == "direct":
                self._seg(pa, pb)
                continue
            v = via
            if v is None:
                v = "h"
                if isinstance(a, Pin) and a.dir[1] != 0:
                    v = "v"
                elif isinstance(b, Pin) and not isinstance(a, Pin):
                    v = "h" if b.dir[1] != 0 else "v"
            if v == "h":
                c = P(pb[0], pa[1])
                self._seg(pa, c), self._seg(c, pb)
            elif v == "v":
                c = P(pa[0], pb[1])
                self._seg(pa, c), self._seg(c, pb)
            elif v == "hvh":
                m = snap((pa[0] + pb[0]) / 2) if mid is None else mid
                c1, c2 = P(m, pa[1]), P(m, pb[1])
                self._seg(pa, c1), self._seg(c1, c2), self._seg(c2, pb)
            elif v == "vhv":
                m = snap((pa[1] + pb[1]) / 2) if mid is None else mid
                c1, c2 = P(pa[0], m), P(pb[0], m)
                self._seg(pa, c1), self._seg(c1, c2), self._seg(c2, pb)
            else:
                raise ValueError("via must be h|v|hvh|vhv|direct")
        return _pt(pts[-1])
    def _seg(self, a, b):
        if a != b:
            self.wires.append((a, b))
    def stub(self, pin, length=2.54, label=None, nc=False):
        """Wire going straight out of a pin.  Returns the far end.  Optionally drop a
        net label on the far end."""
        end = pin.out(length)
        self.wire(pin, end)
        if label:
            rot = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(int(pin.dir[0]), int(pin.dir[1]))]
            self.label(label, end, rot)
        return end
    def junction(self, pt):
        self.junctions.append(_pt(pt))
        return _pt(pt)
    def no_connect(self, *pts):
        for pt in pts:
            p = _pt(pt)
            if _key(p) not in self._ncset:
                self._ncset.add(_key(p))
                self.no_connects.append(p)
    def nc_rest(self, part, include_power=False):
        """Put a no_connect on every pin of `part` that touches nothing yet.
        Call it AFTER wiring the part.  Returns the list of flagged pins."""
        others = {}
        for q in self.parts:
            if q is not part:
                for p in q.pins():
                    others[_key(p)] = 1
        for kind, name, p, rot, shape in self.labels:
            others[_key(p)] = 1
        out = []
        for p in part.pins():
            if _key(p) in others or (p.etype in ("power_in", "power_out") and not include_power):
                continue
            hit = False
            for a, b in self.wires:
                if (abs(a[0] - b[0]) < 1e-4 and abs(p[0] - a[0]) < 1e-4 and min(a[1], b[1]) - 1e-4 <= p[1] <= max(a[1], b[1]) + 1e-4) or \
                   (abs(a[1] - b[1]) < 1e-4 and abs(p[1] - a[1]) < 1e-4 and min(a[0], b[0]) - 1e-4 <= p[0] <= max(a[0], b[0]) + 1e-4):
                    hit = True
                    break
            if not hit:
                self.no_connect(p)
                out.append(p)
        return out

    # -- labels ------------------------------------------------------------
    def label(self, name, at, rot=0):
        """Local net label.  rot 0: text runs right from `at`; 180: text ends at `at`
        (use at the left end of a wire); 90 up; 270 down."""
        self.labels.append(("label", name, _pt(at), int(rot) % 360, None))
        return _pt(at)
    def glabel(self, name, at, shape="bidirectional", rot=0):
        """Global label.  rot 0: flag extends to the right of `at`; 180: to the left."""
        self._chk_shape(shape)
        self.labels.append(("global_label", name, _pt(at), int(rot) % 360, shape))
        return _pt(at)
    def hlabel(self, name, at, shape="bidirectional", rot=0):
        """Hierarchical label (sheet port).  rot 180 for ports on the LEFT edge (text to
        the left of `at`), rot 0 for ports on the RIGHT edge."""
        self._chk_shape(shape)
        self.labels.append(("hierarchical_label", name, _pt(at), int(rot) % 360, shape))
        return _pt(at)
    @staticmethod
    def _chk_shape(shape):
        if shape not in _SHAPES:
            raise ValueError("shape must be one of %s" % (_SHAPES,))
    # -- graphics ----------------------------------------------------------
    def text(self, s, at, size=1.27, bold=False, italic=False, justify="left", rot=0):
        """Free text.  `at` is the bottom-left of the text for justify="left"."""
        self.texts.append((s, _pt(at), size, bold, italic, justify, rot))
    def rect(self, x1, y1, x2, y2, style="dash", width=0):
        self.rects.append((P(x1, y1), P(x2, y2), style, width))
    def box(self, title, x1, y1, x2, y2, size=2.0):
        """Titled dashed frame around a functional group."""
        self.rect(x1, y1, x2, y2, "dash")
        self.text(title, (min(x1, x2) + 1.27, min(y1, y2) + 1.27 + size), size=size, bold=True)
    def line(self, a, b, style="dash", width=0):
        self.lines.append((_pt(a), _pt(b), style, width))
    # -- hierarchy ---------------------------------------------------------
    def sheet(self, name, file, x, y, w=None, h=None, pins=None, child=None):
        """Hierarchical sheet symbol.  pins = [(name, shape, side[, offset])...] with side
        left|right|top|bottom.  With `child` (a Sheet) and pins=None, pins are derived from
        the child's hierarchical labels: inputs on the left, everything else on the right.
        Returns a SheetSym; `.pin(name)` gives the connection point."""
        if pins is None:
            if child is None:
                raise ValueError("give pins=[...] or child=Sheet")
            pins = []
            seen = set()
            for kind, n, _, _, shape in child.labels:
                if kind == "hierarchical_label" and n not in seen:
                    seen.add(n)
                    pins.append((n, shape, "left" if shape == "input" else "right"))
        nl = sum(1 for p in pins if p[2] == "left")
        nr = sum(1 for p in pins if p[2] == "right")
        if h is None:
            h = snap(max(nl, nr, 2) * 2.54 + 2.54)
        if w is None:
            longest = max([len(p[0]) for p in pins] + [8])
            w = snap(max(25.4, longest * 1.27 * 2 + 7.62))
        ss = SheetSym(self, name, file, snap(x), snap(y), w, h, pins, child)
        self.sheets.append(ss)
        return ss
    # -- connectivity model -------------------------------------------------
    def _pin_points(self):
        out = []
        for part in self.parts:
            for lp, pin in part._all_pins():
                out.append((pin, part, lp))
        return out
    def _normalise(self):
        """Dedupe wires, merge collinear overlaps, compute junctions, split wires at
        junctions.  Returns (segments, junction_points)."""
        # merge collinear overlapping/abutting segments on the same line
        hs, vs, diag = {}, {}, []
        for a, b in self.wires:
            if abs(a[1] - b[1]) < 1e-4:
                hs.setdefault(_key(a)[1], []).append((min(a[0], b[0]), max(a[0], b[0]), a[1]))
            elif abs(a[0] - b[0]) < 1e-4:
                vs.setdefault(_key(a)[0], []).append((min(a[1], b[1]), max(a[1], b[1]), a[0]))
            else:
                diag.append((a, b))
        # points that must stay segment ends (so we do not merge through them)
        segs = []
        for group, horiz in ((hs, True), (vs, False)):
            for _, lst in sorted(group.items()):
                lst.sort()
                cur = list(lst[0])
                merged = []
                for s in lst[1:]:
                    if s[0] < cur[1] - 1e-4 or abs(s[0] - cur[1]) < 1e-4 and False:
                        cur[1] = max(cur[1], s[1])
                    else:
                        merged.append(tuple(cur))
                        cur = list(s)
                merged.append(tuple(cur))
                for lo, hi, c in merged:
                    segs.append((P(lo, c), P(hi, c)) if horiz else (P(c, lo), P(c, hi)))
        segs += diag
        # dedupe
        seen, uniq = set(), []
        for a, b in segs:
            k = (_key(a), _key(b))
            if k not in seen:
                seen.add(k)
                uniq.append((a, b))
        segs = uniq
        def interior(p, s):
            a, b = s
            if _key(p) in (_key(a), _key(b)):
                return False
            if abs(a[1] - b[1]) < 1e-4:
                return abs(p[1] - a[1]) < 1e-4 and min(a[0], b[0]) < p[0] < max(a[0], b[0])
            if abs(a[0] - b[0]) < 1e-4:
                return abs(p[0] - a[0]) < 1e-4 and min(a[1], b[1]) < p[1] < max(a[1], b[1])
            return False
        ends = {}
        for a, b in segs:
            for p in (a, b):
                ends[_key(p)] = ends.get(_key(p), 0) + 1
        pinpts = {}
        for pin, part, lp in self._pin_points():
            pinpts[_key(pin)] = pinpts.get(_key(pin), 0) + 1
        for ss in self.sheets:
            for _, _, _, pt in ss.pin_list:
                pinpts[_key(pt)] = pinpts.get(_key(pt), 0) + 1
        cands = {}
        for a, b in segs:
            cands[_key(a)] = a
            cands[_key(b)] = b
        for pin, _, _ in self._pin_points():
            cands.setdefault(_key(pin), P(pin[0], pin[1]))
        junc = {}
        for k, p in cands.items():
            n_end = ends.get(k, 0)
            n_mid = sum(1 for s in segs if interior(p, s))
            n_pin = pinpts.get(k, 0)
            if n_end + 2 * n_mid + n_pin >= 3 and (n_end + n_mid) >= 1 and (n_end + 2 * n_mid) >= 2:
                junc[k] = p
        for p in self.junctions:
            junc[_key(p)] = p
        # split
        out = []
        for a, b in segs:
            cuts = [p for p in junc.values() if interior(p, (a, b))]
            if not cuts:
                out.append((a, b))
                continue
            cuts.sort(key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
            chain = [a] + cuts + [b]
            out += list(zip(chain[:-1], chain[1:]))
        return out, list(junc.values())
    # -- lint --------------------------------------------------------------
    def lint(self):
        """Return a list of (severity, kind, message)."""
        res = []
        segs, juncs = self._normalise()
        def on_seg(p, s, ends=True):
            a, b = s
            if abs(a[1] - b[1]) < 1e-4:
                ok = abs(p[1] - a[1]) < 1e-4 and min(a[0], b[0]) - 1e-4 <= p[0] <= max(a[0], b[0]) + 1e-4
            elif abs(a[0] - b[0]) < 1e-4:
                ok = abs(p[0] - a[0]) < 1e-4 and min(a[1], b[1]) - 1e-4 <= p[1] <= max(a[1], b[1]) + 1e-4
            else:
                ok = _key(p) in (_key(a), _key(b))
            if ok and not ends and _key(p) in (_key(a), _key(b)):
                return False
            return ok
        pins = self._pin_points()
        pin_keys = {}
        for pin, part, lp in pins:
            pin_keys.setdefault(_key(pin), []).append((part, lp))
        label_keys = {_key(l[2]) for l in self.labels}
        sheetpin_keys = {_key(pt) for ss in self.sheets for _, _, _, pt in ss.pin_list}
        nc_keys = {_key(p) for p in self.no_connects}
        end_count = {}
        for a, b in segs:
            for p in (a, b):
                end_count[_key(p)] = end_count.get(_key(p), 0) + 1
        # diagonal wires / off grid
        for a, b in segs:
            if abs(a[0] - b[0]) > 1e-4 and abs(a[1] - b[1]) > 1e-4:
                res.append(("warn", "diagonal_wire", "wire %s -> %s is not orthogonal" % (a, b)))
            for p in (a, b):
                if not (_ongrid(p[0]) and _ongrid(p[1])):
                    res.append(("warn", "off_grid", "wire end %s is off the 1.27 mm grid" % (p,)))
        for part in self.parts:
            bad = [p for p in part.pins() if not (_ongrid(p[0]) and _ongrid(p[1]))]
            if bad:
                res.append(("warn", "off_grid", "%s (%s) has %d pin(s) off grid, e.g. %r" % (
                    part.ref, part.lib.lib_id, len(bad), bad[0])))
        for kind, name, p, rot, shape in self.labels:
            if not (_ongrid(p[0]) and _ongrid(p[1])):
                res.append(("warn", "off_grid", "label %r at %s is off grid" % (name, p)))
        # dangling wire ends
        for a, b in segs:
            for p in (a, b):
                k = _key(p)
                if end_count[k] >= 2 or k in pin_keys or k in label_keys or k in sheetpin_keys:
                    continue
                if any(on_seg(p, s, ends=False) for s in segs):
                    continue
                res.append(("error", "wire_dangling", "wire end at %s touches nothing" % (p,)))
        # unconnected pins
        for pin, part, lp in pins:
            k = _key(pin)
            if k in nc_keys or lp.etype == "no_connect":
                continue
            if lp.hidden and lp.etype == "power_in" and not part.lib.is_power:
                continue
            if any(pp is not part for pp, _ in pin_keys[k]) or k in label_keys or k in sheetpin_keys:
                continue
            if any(on_seg(pin, s) for s in segs):
                continue
            res.append(("error", "pin_unconnected", "%s pin %s (%s) at %s is not connected and has no no_connect" % (
                part.ref, lp.number, lp.name, P(pin[0], pin[1]))))
        for p in self.no_connects:
            k = _key(p)
            if k not in pin_keys and not any(on_seg(p, s) for s in segs):
                res.append(("warn", "nc_dangling", "no_connect at %s is not on a pin" % (p,)))
            elif any(on_seg(p, s) for s in segs):
                res.append(("warn", "nc_connected", "no_connect at %s sits on a wire" % (p,)))
        for ss in self.sheets:
            for n, _, _, pt in ss.pin_list:
                if not any(on_seg(pt, s) for s in segs) and _key(pt) not in pin_keys and _key(pt) not in label_keys:
                    res.append(("error", "sheet_pin_unconnected", "sheet %r pin %r at %s is not connected" % (ss.name, n, pt)))
        # dangling labels
        for kind, name, p, rot, shape in self.labels:
            if _key(p) in pin_keys or any(on_seg(p, s) for s in segs) or _key(p) in sheetpin_keys:
                continue
            res.append(("error", "label_dangling", "%s %r at %s is not on a wire or pin" % (kind, name, p)))
        # ---- geometry / readability ----
        bodies = [(part, part.body_rect().shrink(0.3)) for part in self.parts]
        frects = []
        for part in self.parts:
            for fname, txt, r in part.field_rects():
                frects.append((part, fname, txt, Rect(r.x1 - 0.4, r.y1 + 0.15, r.x2 + 0.4, r.y2 - 0.15)))
        lrects = []
        for kind, name, p, rot, shape in self.labels:
            lrects.append((kind, name, p, self._label_rect(kind, name, p, rot).shrink(0.15)))
        W, H = PAPER.get(self.paper, (1e9, 1e9))
        for part, r in bodies:
            b = part.bbox()
            if b.x1 < 10 or b.y1 < 10 or b.x2 > W - 10 or b.y2 > H - 10:
                res.append(("warn", "off_page", "%s lies outside the %s drawing area" % (part.ref, self.paper)))
            elif b.x2 > W - 119 and b.y2 > H - 43:
                res.append(("warn", "title_block", "%s overlaps the title block area" % part.ref))
        for a, b, style, width in self.rects:
            rr = Rect(a[0], a[1], b[0], b[1])
            if rr.x1 < 10 or rr.y1 < 10 or rr.x2 > W - 10 or rr.y2 > H - 10:
                res.append(("warn", "off_page", "box %r lies outside the %s drawing area" % (rr, self.paper)))
            elif rr.x2 > W - 119 and rr.y2 > H - 43:
                res.append(("warn", "title_block", "box %r overlaps the title block (keep x < %.0f or y < %.0f)" % (rr, W - 119, H - 43)))
        for kind, name, p, lr in lrects:
            if lr.x1 < 10 or lr.y1 < 10 or lr.x2 > W - 10 or lr.y2 > H - 10:
                res.append(("warn", "off_page", "label %r at %s lies outside the drawing area" % (name, p)))
        n = len(bodies)
        for i in range(n):
            pa, ra = bodies[i]
            for j in range(i + 1, n):
                pb, rb = bodies[j]
                if ra.hits(rb):
                    res.append(("error", "symbol_overlap", "%s and %s overlap (bodies %r / %r)" % (
                        pa.ref, pb.ref, ra, rb)))
                    continue
                hit = False
                for (x, y, pr) in ((pa, pb, rb), (pb, pa, ra)):
                    for s in x.pin_segs():
                        if pr.hits_seg(s[0], s[1]):
                            res.append(("error", "symbol_overlap", "pin of %s runs through the body of %s" % (x.ref, y.ref)))
                            hit = True
                            break
                    if hit:
                        break
        # wires through symbol bodies
        for part, r in bodies:
            cnt = 0
            for a, b in segs:
                if r.hits_seg(a, b):
                    cnt += 1
                    first = (a, b)
            if cnt:
                res.append(("error", "wire_through_symbol", "%d wire segment(s) cross the body of %s, e.g. %s -> %s" % (
                    cnt, part.ref, first[0], first[1])))
        # wires running along pins of other parts
        for part in self.parts:
            for s in part.pin_segs():
                r = Rect(s[0][0], s[0][1], s[1][0], s[1][1])
                horiz = abs(s[0][1] - s[1][1]) < 1e-4
                for a, b in segs:
                    if horiz and abs(a[1] - b[1]) < 1e-4 and abs(a[1] - s[0][1]) < 1e-4:
                        ov = min(max(a[0], b[0]), r.x2) - max(min(a[0], b[0]), r.x1)
                    elif not horiz and abs(a[0] - b[0]) < 1e-4 and abs(a[0] - s[0][0]) < 1e-4:
                        ov = min(max(a[1], b[1]), r.y2) - max(min(a[1], b[1]), r.y1)
                    else:
                        continue
                    if ov > 0.1:
                        res.append(("error", "wire_over_pin", "wire %s -> %s runs on top of pin %s of %s" % (
                            a, b, s[0].number, part.ref)))
        # sheet symbols vs parts
        for ss in self.sheets:
            for part, r in bodies:
                if ss.rect().hits(r):
                    res.append(("error", "symbol_overlap", "%s overlaps sheet symbol %r" % (part.ref, ss.name)))
        # field text checks
        for i, (part, fname, txt, r) in enumerate(frects):
            for pb, rb in bodies:
                if pb is part and part._lib_fields:
                    continue          # library-designed position (e.g. beside an op-amp triangle)
                if r.hits(rb):
                    res.append(("warn", "text_overlap", "%s %s %r overlaps the body of %s" % (part.ref, fname, txt, pb.ref)))
            for pb in self.parts:
                for s in pb.pin_segs():
                    if r.hits_seg(s[0], s[1]):
                        res.append(("warn", "text_overlap", "%s %s %r overlaps pin %s of %s" % (
                            part.ref, fname, txt, s[0].number, pb.ref)))
                        break
            for a, b in segs:
                if r.hits_seg(a, b):
                    res.append(("warn", "text_overlap", "%s %s %r is crossed by wire %s -> %s" % (part.ref, fname, txt, a, b)))
                    break
            for (p2, f2, t2, r2) in frects[i + 1:]:
                if r.hits(r2):
                    res.append(("warn", "text_overlap", "%s %s %r overlaps %s %s %r" % (part.ref, fname, txt, p2.ref, f2, t2)))
            for kind, name, p, lr in lrects:
                if r.hits(lr):
                    res.append(("warn", "text_overlap", "%s %s %r overlaps label %r" % (part.ref, fname, txt, name)))
        for i, (kind, name, p, lr) in enumerate(lrects):
            for pb, rb in bodies:
                if lr.hits(rb):
                    res.append(("warn", "label_overlap", "label %r at %s overlaps symbol %s" % (name, p, pb.ref)))
            for k2, n2, p2, lr2 in lrects[i + 1:]:
                if lr.hits(lr2):
                    res.append(("warn", "label_overlap", "label %r at %s overlaps label %r at %s" % (name, p, n2, p2)))
            for a, b in segs:
                # a wire other than the one the label sits on
                if lr.hits_seg(a, b) and not on_seg(p, (a, b)):
                    res.append(("warn", "label_overlap", "label %r at %s is crossed by wire %s -> %s" % (name, p, a, b)))
                    break
        for s, p, size, bold, italic, justify, rot in self.texts:
            lines = s.split("\n")
            w = max(_text_w(l, size) for l in lines) * (1.1 if bold else 1.0)
            h = size * 1.6 * len(lines)
            if justify == "left":
                tr = Rect(p[0], p[1] - h, p[0] + w, p[1])
            elif justify == "right":
                tr = Rect(p[0] - w, p[1] - h, p[0], p[1])
            else:
                tr = Rect(p[0] - w / 2, p[1] - h, p[0] + w / 2, p[1])
            if rot in (90, 270):
                continue
            for pb, rb in bodies:
                if tr.hits(rb):
                    res.append(("warn", "text_overlap", "text %r overlaps symbol %s" % (s[:30], pb.ref)))
            for a, b in segs:
                if tr.shrink(0.2).hits_seg(a, b):
                    res.append(("warn", "text_overlap", "text %r is crossed by wire %s -> %s" % (s[:30], a, b)))
                    break
        res = [r for r in res if not any(ig in r[2] or ig == r[1] for ig in self.lint_ignore)]
        return res
    @staticmethod
    def _label_rect(kind, name, p, rot):
        w = _text_w(name)
        if kind == "label":
            lo, hi, a, b = 0.0, w, -1.27 * TEXT_H - 0.3, -0.3
        else:
            lo, hi, a, b = 0.0, w + 3.0, -1.0, 1.0
        if rot == 0:
            return Rect(p[0] + lo, p[1] + a, p[0] + hi, p[1] + b)
        if rot == 180:
            return Rect(p[0] - hi, p[1] + a, p[0] - lo, p[1] + b)
        if rot == 90:
            return Rect(p[0] + a, p[1] - hi, p[0] + b, p[1] - lo)
        return Rect(p[0] + a, p[1] + lo, p[0] + b, p[1] + hi)
    def report(self, res=None, file=None):
        """Print the lint report.  Returns number of errors."""
        res = self.lint() if res is None else res
        file = file or sys.stderr
        errs = sum(1 for r in res if r[0] == "error")
        if not res:
            print("[schgen] %s: lint clean (%d parts, %d wires)" % (self.name, len(self.parts), len(self.wires)), file=file)
            return 0
        print("[schgen] %s: %d error(s), %d warning(s)" % (self.name, errs, len(res) - errs), file=file)
        kinds = {}
        for sev, kind, msg in res:
            kinds.setdefault((sev, kind), []).append(msg)
        for (sev, kind), msgs in sorted(kinds.items()):
            print("  %-5s %-20s x%d" % (sev.upper(), kind, len(msgs)), file=file)
            for m in msgs:
                print("        - " + m, file=file)
        return errs
    # -- output ------------------------------------------------------------
    @staticmethod
    def _effects(size=1.27, just=None, bold=False, italic=False, hide=False):
        font = _S("font", _S("size", size, size))
        if bold:
            font.append(_S("bold", Sym("yes")))
        if italic:
            font.append(_S("italic", Sym("yes")))
        e = _S("effects", font)
        if just:
            e.append(_S("justify", *[Sym(j) for j in just]))
        if hide:
            e.append(_S("hide", Sym("yes")))
        return e
    def _prop(self, name, value, x, y, angle=0, hide=False, just=None):
        n = _S("property", name, str(value), _S("at", x, y, angle))
        if hide:
            n.append(_S("hide", Sym("yes")))
        n.append(_S("show_name", Sym("no")))
        n.append(_S("do_not_autoplace", Sym("no")))
        n.append(self._effects(just=just))
        return n
    def _symbol_node(self, part, project, path):
        lib = part.lib
        yn = lambda b: Sym("yes" if b else "no")
        n = _S("symbol", _S("lib_id", lib.lib_id), _S("at", part.x, part.y, part.rot))
        if part.mirror:
            n.append(_S("mirror", Sym(part.mirror)))
        n += [_S("unit", part.unit), _S("body_style", 1), _S("exclude_from_sim", Sym("no")),
              _S("in_bom", yn(part.in_bom and lib.in_bom)), _S("on_board", yn(part.on_board and lib.on_board)),
              _S("in_pos_files", Sym("yes")), _S("dnp", yn(part.dnp)),
              _S("uuid", self._uuid("symbol", "%s/%d" % (part.ref, part.unit)))]
        vals = {"Reference": part.ref, "Value": part.value, "Footprint": part.footprint}
        done = set()
        names = [k for k in lib.props if not k.startswith("ki_")]
        for k in ("Reference", "Value", "Footprint", "Datasheet", "Description"):
            if k not in names:
                names.append(k)
        for name in names:
            v = part.fields.get(name, vals.get(name, lib.props.get(name, {}).get("value", "")))
            done.add(name)
            visible = name in ("Reference", "Value") and name in part.field_pos and name not in part.hidden_fields
            if name == "Reference" and lib.is_power:
                visible = False
            if visible:
                x, y, angle, just = part._stored_field(name)
                n.append(self._prop(name, v, x, y, angle, False, None if just == "center" else [just]))
            else:
                n.append(self._prop(name, v, part.x, part.y, 0, True))
        for name, v in part.fields.items():
            if name not in done:
                n.append(self._prop(name, v, part.x, part.y, 0, True))
        seen = set()
        for lp in sorted(lib.pins, key=lambda q: (q.unit not in (0, part.unit))):
            if lp.number in seen:
                continue
            seen.add(lp.number)
            pn = _S("pin", lp.number, _S("uuid", self._uuid("pin", "%s/%d/%s" % (part.ref, part.unit, lp.number))))
            alt = part.alternates.get(lp.number) or part.alternates.get(lp.name)
            if alt:
                if alt not in lp.alts:
                    raise ValueError("%s pin %s has no alternate %r (has %s)" % (part.ref, lp.number, alt, lp.alts))
                pn.append(_S("alternate", alt))
            n.append(pn)
        n.append(_S("instances", _S("project", project,
                                    _S("path", path, _S("reference", part.ref), _S("unit", part.unit)))))
        return n
    def _tree(self, project, path, is_root, page_of=None):
        root = _S("kicad_sch", _S("version", SCH_VERSION), _S("generator", "eeschema"),
                  _S("generator_version", GENERATOR_VERSION), _S("uuid", self.uuid), _S("paper", self.paper))
        tb = _S("title_block", _S("title", self.title))
        if self.date:
            tb.append(_S("date", self.date))
        if self.rev:
            tb.append(_S("rev", self.rev))
        if self.company:
            tb.append(_S("company", self.company))
        for k in sorted(self.comments):
            tb.append(_S("comment", int(k), self.comments[k]))
        root.append(tb)
        libs = _S("lib_symbols")
        for lid in sorted({p.lib.lib_id for p in self.parts}):
            libs.append(libsym(lid).node)
        root.append(libs)
        segs, juncs = self._normalise()
        for p in sorted(juncs):
            root.append(_S("junction", _S("at", p[0], p[1]), _S("diameter", 0), _S("color", 0, 0, 0, 0),
                           _S("uuid", self._uuid("junction", "%s,%s" % p))))
        for p in self.no_connects:
            root.append(_S("no_connect", _S("at", p[0], p[1]), _S("uuid", self._uuid("nc", "%s,%s" % p))))
        for a, b in segs:
            root.append(_S("wire", _S("pts", _S("xy", a[0], a[1]), _S("xy", b[0], b[1])),
                           _S("stroke", _S("width", 0), _S("type", Sym("default"))),
                           _S("uuid", self._uuid("wire", "%s,%s-%s,%s" % (tuple(a) + tuple(b))))))
        for a, b, style, width in self.lines:
            root.append(_S("polyline", _S("pts", _S("xy", a[0], a[1]), _S("xy", b[0], b[1])),
                           _S("stroke", _S("width", width), _S("type", Sym(style))),
                           _S("uuid", self._uuid("line", "%s,%s-%s,%s" % (tuple(a) + tuple(b))))))
        for a, b, style, width in self.rects:
            root.append(_S("rectangle", _S("start", a[0], a[1]), _S("end", b[0], b[1]),
                           _S("stroke", _S("width", width), _S("type", Sym(style))),
                           _S("fill", _S("type", Sym("none"))),
                           _S("uuid", self._uuid("rect", "%s,%s-%s,%s" % (tuple(a) + tuple(b))))))
        for s, p, size, bold, italic, justify, rot in self.texts:
            just = ["bottom"] if justify == "center" else [justify, "bottom"]
            root.append(_S("text", s, _S("exclude_from_sim", Sym("no")), _S("at", p[0], p[1], rot),
                           self._effects(size, just, bold, italic),
                           _S("uuid", self._uuid("text", "%s@%s,%s" % (s, p[0], p[1])))))
        for kind, name, p, rot, shape in self.labels:
            n = _S(kind, name)
            lr = "left" if rot in (0, 90) else "right"
            if kind == "label":
                n += [_S("at", p[0], p[1], rot), self._effects(just=[lr, "bottom"])]
                n.append(_S("uuid", self._uuid(kind, "%s@%s,%s" % (name, p[0], p[1]))))
            else:
                n += [_S("shape", Sym(shape)), _S("at", p[0], p[1], rot), self._effects(just=[lr])]
                n.append(_S("uuid", self._uuid(kind, "%s@%s,%s" % (name, p[0], p[1]))))
                if kind == "global_label":
                    pr = _S("property", "Intersheetrefs", "${INTERSHEET_REFS}", _S("at", p[0], p[1], 0),
                            _S("show_name", Sym("no")), _S("do_not_autoplace", Sym("no")),
                            self._effects(just=[lr], hide=True))
                    n.append(pr)
            root.append(n)
        for part in self.parts:
            root.append(self._symbol_node(part, project, path))
        for ss in self.sheets:
            n = _S("sheet", _S("at", ss.x, ss.y), _S("size", ss.w, ss.h),
                   _S("exclude_from_sim", Sym("no")), _S("in_bom", Sym("yes")), _S("on_board", Sym("yes")),
                   _S("dnp", Sym("no")),
                   _S("stroke", _S("width", 0.1524), _S("type", Sym("solid"))),
                   _S("fill", _S("color", 0, 0, 0, 0.0)),
                   _S("uuid", ss.uuid))
            n.append(_S("property", "Sheetname", ss.name, _S("at", ss.x, ss.y - 0.7, 0),
                        _S("show_name", Sym("no")), _S("do_not_autoplace", Sym("no")),
                        self._effects(just=["left", "bottom"])))
            n.append(_S("property", "Sheetfile", ss.file, _S("at", ss.x, ss.y + ss.h + 0.7, 0),
                        _S("show_name", Sym("no")), _S("do_not_autoplace", Sym("no")),
                        self._effects(just=["left", "top"])))
            for name, shape, side, pt in ss.pin_list:
                ang = {"left": 180, "right": 0, "top": 90, "bottom": 270}[side]
                just = {"left": "left", "right": "right", "top": "right", "bottom": "left"}[side]
                n.append(_S("pin", name, Sym(shape), _S("at", pt[0], pt[1], ang),
                            _S("uuid", self._uuid("sheetpin", ss.file + "/" + name)),
                            self._effects(just=[just])))
            page = (page_of or {}).get(ss.uuid, "?")
            n.append(_S("instances", _S("project", project, _S("path", path, _S("page", str(page))))))
            root.append(n)
        if is_root:
            root.append(_S("sheet_instances", _S("path", "/", _S("page", "1"))))
        root.append(_S("embedded_fonts", Sym("no")))
        return root
    def write(self, path, strict=False, _project=None, _hpath=None, _is_root=True, _page_of=None):
        """Write a standalone .kicad_sch (for a hierarchy use Project.write).
        Runs lint and prints the report; strict=True raises on lint errors."""
        res = self.lint()
        if not self.quiet or res:
            errs = self.report(res)
        else:
            errs = 0
        if strict and errs:
            raise LintError("%d lint error(s) on sheet %r" % (errs, self.name))
        project = _project or os.path.splitext(os.path.basename(path))[0]
        hpath = _hpath or self.path or ("/" + self.uuid)
        self._uuid_seen = {k: v for k, v in self._uuid_seen.items() if "/sheetsym/" in k}
        text = sexpr_dump(self._tree(project, hpath, _is_root, _page_of))
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return res

# --------------------------------------------------------------------------
# Project (root + children)
# --------------------------------------------------------------------------
class Project:
    """Writes a hierarchy with consistent instance paths, pages and references.
        root = Sheet("Top", number=1, ...)
        pwr = build_power()                 # a Sheet(number=2) with hlabels
        root.sheet("Power", "power.kicad_sch", 50, 50, child=pwr)
        Project("OpenHeadphone", root).write(outdir)
    The root file is <outdir>/<name>.kicad_sch.  Nested sheets are supported;
    using the same child file twice is not.
    """
    def __init__(self, name, root):
        self.name, self.root = name, root
    def _walk(self):
        out = []          # (sheet, hpath, file, is_root)
        def rec(sh, hpath):
            for ss in sh.sheets:
                if ss.child is None:
                    print("[schgen] note: sheet symbol %r has no child Sheet object; file %s must exist" % (ss.name, ss.file), file=sys.stderr)
                    out.append((None, hpath + "/" + ss.uuid, ss.file, False, ss))
                    continue
                out.append((ss.child, hpath + "/" + ss.uuid, ss.file, False, ss))
                rec(ss.child, hpath + "/" + ss.uuid)
        out.append((self.root, "/" + self.root.uuid, self.name + ".kicad_sch", True, None))
        rec(self.root, "/" + self.root.uuid)
        return out
    def check(self):
        """Cross-sheet checks.  Returns list of (severity, kind, message)."""
        res = []
        refs = {}
        files = set()
        for sh, hpath, file, is_root, ss in self._walk():
            if file in files:
                res.append(("error", "duplicate_file", "sheet file %s used twice (not supported)" % file))
            files.add(file)
            if sh is None:
                continue
            for part in sh.parts:
                key = part.ref
                prev = refs.get(key)
                if prev and (prev[0] is not sh) :
                    res.append(("error", "duplicate_ref", "%s used on sheets %r and %r" % (key, prev[0].name, sh.name)))
                refs[key] = (sh, part)
            if ss is not None:
                hl = {}
                for kind, n, _, _, shape in sh.labels:
                    if kind == "hierarchical_label":
                        hl[n] = shape
                sp = {n: shape for n, shape, _, _ in ss.pin_list}
                for n in sp:
                    if n not in hl:
                        res.append(("error", "sheet_pin_mismatch", "sheet symbol %r has pin %r but %s has no such hierarchical label" % (ss.name, n, file)))
                    elif hl[n] != sp[n]:
                        res.append(("warn", "sheet_pin_shape", "pin %r of %r is %s on the symbol but %s in %s" % (n, ss.name, sp[n], hl[n], file)))
                for n in hl:
                    if n not in sp:
                        res.append(("error", "sheet_pin_mismatch", "%s has hierarchical label %r but sheet symbol %r has no such pin" % (file, n, ss.name)))
        return res
    def write(self, outdir, strict=False):
        walk = self._walk()
        res = self.check()
        if res:
            print("[schgen] project %s: cross-sheet problems" % self.name, file=sys.stderr)
            for sev, kind, msg in res:
                print("  %-5s %-20s %s" % (sev.upper(), kind, msg), file=sys.stderr)
        page_of = {}
        for i, (sh, hpath, file, is_root, ss) in enumerate(walk):
            if ss is not None:
                page_of[ss.uuid] = i + 1
        nerr = sum(1 for r in res if r[0] == "error")
        for i, (sh, hpath, file, is_root, ss) in enumerate(walk):
            if sh is None:
                continue
            sh.project, sh.path, sh.page = self.name, hpath, str(i + 1)
            r = sh.write(os.path.join(outdir, file), _project=self.name, _hpath=hpath,
                         _is_root=is_root, _page_of=page_of)
            nerr += sum(1 for x in r if x[0] == "error")
            res += r
        if strict and nerr:
            raise LintError("%d lint error(s) in project" % nerr)
        return res
