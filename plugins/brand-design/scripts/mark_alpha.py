#!/usr/bin/env python3
"""mark-alpha: prove a mark export is a true knockout, and a palette swap kept its geometry.

A white symbol painted onto a dark tile looks the same as a transparent cutout on a white page.
On any other ground the white shows. This script reads the exported files themselves (no preview
background) and samples alpha at named interior points, so a painted-white substitute fails where
the eye passes it (the-loop.md § Mark variants and true knockouts).

It reads two formats with the standard library only:
  - PNG: 8-bit grey, RGB, palette, grey+alpha or RGBA, non-interlaced, all five row filters.
    A PNG with no alpha channel and no tRNS reads as alpha 1 everywhere.
  - SVG: a declared subset, sampled exactly at a point: svg, g, rect (rx/ry), circle, ellipse,
    polygon, path with straight segments only (M L H V Z, either case), fill (#rgb, #rrggbb,
    none, white, black), fill-opacity (inherited, a child value replaces it), opacity on a shape,
    fill-rule, display (none drops the element and all it holds) and visibility (inherited, a
    visible child shows). Anything else (transform, mask, clip-path, stroke, gradients, use, style, text,
    curves, opacity other than 1 on a group or the svg root) exits 2: rasterize it to a
    transparent PNG and sample that instead. Never guessed.

Points are fractions of the artwork's width and height (0..1), so one set of points serves an SVG
and a PNG of any export size.

Usage:
  mark_alpha.py check <variant>=<file> ... --at tile=X,Y --at symbol=X,Y --at outside=X,Y
        variants: solid [1,1,0], knockout [1,0,0], reverse-knockout [1,0,0], standalone [0,1,0]
        (expected alpha at tile, symbol, outside). Prints expected and observed alpha per point;
        with a knockout (or reverse-knockout) and a standalone it adds the complement row
        (their alphas at the symbol point sum to 1). Exit 1 on any mismatch or edge sample.
  mark_alpha.py geometry <reference> <candidate> [--grid N] [--tolerance F]
        Samples an N x N grid (default 64) in both files and passes only when one consistent
        colour-to-colour mapping explains every sample both ways: a pure palette swap passes,
        a moved, resized or reshaped element fails. Exit 1 on failure.
  mark_alpha.py contrast <foreground hex> <background hex>     # WCAG 2 contrast ratio
  mark_alpha.py example <dir>      # write the synthetic Fernwork exports and palette proofs
  mark_alpha.py selftest

Exit codes: 0 pass, 1 a check failed, 2 usage error or unsupported input. Stdlib only, Python 3.8+.
"""
import contextlib
import io
import os
import re
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
import zlib

EXPECT = {"solid": (1, 1, 0), "knockout": (1, 0, 0), "reverse-knockout": (1, 0, 0),
          "standalone": (0, 1, 0)}
POINTS = ("tile", "symbol", "outside")
EDGE_TOL = 0.02  # an alpha further than this from 0 or 1 is a wrong value or an edge sample


class Unsupported(Exception):
    """Input this script will not interpret (exit 2)."""


# ---------- PNG ----------

def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def read_png(path):
    """Return (width, height, rows) with rows[y][x] = (r, g, b, a) in 0..255."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise Unsupported(f"{path}: not a PNG")
    pos, idat, plte, trns, ihdr = 8, b"", None, None, None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            plte = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat += body
        elif kind == b"IEND":
            break
    if ihdr is None:
        raise Unsupported(f"{path}: no IHDR")
    w, h, depth, ctype, _, _, interlace = ihdr
    if depth != 8 or interlace != 0 or ctype not in (0, 2, 3, 4, 6):
        raise Unsupported(f"{path}: only 8-bit non-interlaced PNG is read "
                          f"(bit depth {depth}, colour type {ctype}, interlace {interlace})")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = w * channels
    raw = zlib.decompress(idat)
    rows, prev = [], bytearray(stride)
    for y in range(h):
        start = y * (stride + 1)
        ftype, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride):
            a = line[i - channels] if i >= channels else 0
            b = prev[i]
            c = prev[i - channels] if i >= channels else 0
            if ftype == 1:
                line[i] = (line[i] + a) & 255
            elif ftype == 2:
                line[i] = (line[i] + b) & 255
            elif ftype == 3:
                line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif ftype == 4:
                line[i] = (line[i] + _paeth(a, b, c)) & 255
            elif ftype != 0:
                raise Unsupported(f"{path}: bad filter type {ftype} on row {y}")
        prev = line
        px = []
        for x in range(w):
            s = line[x * channels:(x + 1) * channels]
            if ctype == 6:
                px.append(tuple(s))
            elif ctype == 4:
                px.append((s[0], s[0], s[0], s[1]))
            elif ctype == 2:
                key = struct.unpack(">HHH", trns[:6]) if trns else None
                px.append((s[0], s[1], s[2], 0 if key == tuple(s) else 255))
            elif ctype == 0:
                key = struct.unpack(">H", trns[:2])[0] if trns else None
                px.append((s[0], s[0], s[0], 0 if key == s[0] else 255))
            else:
                r, g, b = plte[s[0]]
                a = trns[s[0]] if trns and s[0] < len(trns) else 255
                px.append((r, g, b, a))
        rows.append(px)
    return w, h, rows


def write_png(path, rows, filters=(0,)):
    """Write RGBA rows; row y uses filters[y % len(filters)] so the reader's filters are exercised."""
    h, w = len(rows), len(rows[0])
    raw, prev = bytearray(), bytearray(w * 4)
    for y, row in enumerate(rows):
        line = bytearray(v for px in row for v in px)
        ft = filters[y % len(filters)]
        out = bytearray()
        for i, v in enumerate(line):
            a = line[i - 4] if i >= 4 else 0
            b = prev[i]
            c = prev[i - 4] if i >= 4 else 0
            pred = (0, a, b, (a + b) >> 1, _paeth(a, b, c))[ft]
            out.append((v - pred) & 255)
        raw += bytes([ft]) + out
        prev = line

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


# ---------- SVG subset ----------

SHAPES = {"rect", "circle", "ellipse", "polygon", "path"}
IGNORED = {"title", "desc", "metadata"}
REFUSED_ATTRS = ("transform", "mask", "clip-path", "filter", "style", "class", "stroke-width")
NAMED = {"white": (255, 255, 255), "black": (0, 0, 0)}


def _color(value, where):
    v = value.strip().lower()
    if v == "none":
        return None
    if v in NAMED:
        return NAMED[v]
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", v)
    if not m:
        raise Unsupported(f"{where}: fill '{value}' is outside the subset (#rgb, #rrggbb, none, white, black)")
    hx = m.group(1)
    if len(hx) == 3:
        hx = "".join(ch * 2 for ch in hx)
    return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))


def _num(el, name, default=None):
    v = el.get(name)
    if v is None:
        if default is None:
            raise Unsupported(f"<{el.tag}> needs {name}")
        return default
    try:
        return float(v)
    except ValueError:
        raise Unsupported(f"<{el.tag}> {name}='{v}' is not a plain number")


def _opacity(el, name, default):
    """An opacity attribute clamped to 0..1, or `default` when absent."""
    v = _num(el, name, default)
    if v != v:
        raise Unsupported(f"<{el.tag}> {name} is not a number")
    return min(max(v, 0.0), 1.0)


def _path_polys(d):
    tokens = re.findall(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
    polys, cur, x, y, cmd, i = [], [], 0.0, 0.0, None, 0
    while i < len(tokens):
        t = tokens[i]
        if t.isalpha():
            if t not in "MmLlHhVvZz":
                raise Unsupported(f"path command '{t}' is outside the subset (straight segments only)")
            cmd, i = t, i + 1
            if cmd in "Zz":
                if cur:
                    polys.append(cur)
                    x, y = cur[0]
                cur = []
                continue
            continue
        if cmd is None:
            raise Unsupported("path data starts without a command")
        if cmd in "MmLl":
            dx, dy = float(tokens[i]), float(tokens[i + 1])
            i += 2
            x, y = (x + dx, y + dy) if cmd.islower() else (dx, dy)
            if cmd in "Mm":
                if cur:
                    polys.append(cur)
                cur = [(x, y)]
                cmd = "l" if cmd == "m" else "L"
            else:
                cur.append((x, y))
        elif cmd in "Hh":
            v = float(tokens[i])
            i += 1
            x = x + v if cmd == "h" else v
            cur.append((x, y))
        else:
            v = float(tokens[i])
            i += 1
            y = y + v if cmd == "v" else v
            cur.append((x, y))
    if cur:
        polys.append(cur)
    return polys


def _winding(polys, px, py, rule):
    wind, cross = 0, 0
    for poly in polys:
        n = len(poly)
        for k in range(n):
            (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % n]
            if (y1 <= py) != (y2 <= py):
                xi = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
                if xi > px:
                    cross += 1
                    wind += 1 if y2 > y1 else -1
    return (cross % 2 == 1) if rule == "evenodd" else wind != 0


def _contains(el, px, py, rule):
    tag = el.tag
    if tag == "rect":
        x, y, w, h = _num(el, "x", 0.0), _num(el, "y", 0.0), _num(el, "width"), _num(el, "height")
        if not (x <= px <= x + w and y <= py <= y + h):
            return False
        rx = el.get("rx", el.get("ry"))
        ry = el.get("ry", el.get("rx"))
        rx = min(float(rx), w / 2) if rx else 0.0
        ry = min(float(ry), h / 2) if ry else 0.0
        if rx <= 0 or ry <= 0:
            return True
        dx = max(x + rx - px, 0.0, px - (x + w - rx))
        dy = max(y + ry - py, 0.0, py - (y + h - ry))
        return dx == 0 or dy == 0 or (dx / rx) ** 2 + (dy / ry) ** 2 <= 1
    if tag in ("circle", "ellipse"):
        cx, cy = _num(el, "cx", 0.0), _num(el, "cy", 0.0)
        rx = _num(el, "r") if tag == "circle" else _num(el, "rx")
        ry = rx if tag == "circle" else _num(el, "ry")
        return ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 <= 1
    if tag == "polygon":
        nums = [float(v) for v in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", el.get("points", ""))]
        return _winding([list(zip(nums[0::2], nums[1::2]))], px, py, rule)
    return _winding(_path_polys(el.get("d", "")), px, py, rule)


def read_svg(path):
    """Return (viewbox, shapes): shapes is a list of (element, rgb, alpha, fill-rule) in paint order."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        raise Unsupported(f"{path}: not well-formed XML ({e})")
    for el in root.iter():
        el.tag = el.tag.split("}", 1)[-1]
    if root.tag != "svg":
        raise Unsupported(f"{path}: root is <{root.tag}>, not <svg>")
    vb = root.get("viewBox")
    if vb:
        vbox = tuple(float(v) for v in re.split(r"[\s,]+", vb.strip()))
    else:
        vbox = (0.0, 0.0, _num(root, "width"), _num(root, "height"))
    shapes = []

    def walk(el, fill, fill_alpha, rule, visible):
        for name in REFUSED_ATTRS:
            if el.get(name) is not None:
                raise Unsupported(f"{path}: <{el.tag}> uses '{name}', outside the subset; "
                                  "rasterize with a transparency-preserving renderer and sample the PNG")
        if el.get("stroke") not in (None, "none"):
            raise Unsupported(f"{path}: <{el.tag}> has a stroke, outside the subset")
        if el.get("display", "").strip().lower() == "none":
            return  # not rendered, and no child can undo it
        seen = el.get("visibility", "inherit").strip().lower()
        if seen not in ("inherit", "visible", "hidden", "collapse"):
            raise Unsupported(f"{path}: <{el.tag}> visibility '{seen}' is outside the subset "
                              "(visible, hidden, collapse, inherit)")
        visible = visible if seen == "inherit" else seen == "visible"  # inherited; a child value replaces it
        if el.get("fill") is not None:
            fill = _color(el.get("fill"), f"{path}: <{el.tag}>")
        fill_alpha = _opacity(el, "fill-opacity", fill_alpha)  # inherited; a child value replaces it
        alpha = _opacity(el, "opacity", 1.0)
        rule = el.get("fill-rule", rule)
        if el.tag in SHAPES:
            a = alpha * fill_alpha
            if visible and fill is not None and a > 0:
                shapes.append((el, fill, a, rule))
            return
        if alpha != 1:
            # group opacity applies to the composited group, not to each child: overlaps would read too opaque
            raise Unsupported(f"{path}: <{el.tag}> has opacity {el.get('opacity')}, and group compositing is "
                              "outside the subset; rasterize to a transparent PNG and sample the PNG")
        for child in el:
            if child.tag in IGNORED:
                continue
            if child.tag not in SHAPES and child.tag != "g":
                raise Unsupported(f"{path}: <{child.tag}> is outside the subset; "
                                  "rasterize with a transparency-preserving renderer and sample the PNG")
            walk(child, fill, fill_alpha, rule, visible)

    walk(root, (0, 0, 0), 1.0, "nonzero", True)
    return vbox, shapes


# ---------- sampling ----------

class Art:
    """One exported file, sampled at fractions of its width and height."""

    def __init__(self, path):
        self.path = path
        ext = os.path.splitext(path)[1].lower()
        if ext == ".png":
            self.kind = "png"
            self.w, self.h, self.rows = read_png(path)
        elif ext == ".svg":
            self.kind = "svg"
            self.vbox, self.shapes = read_svg(path)
        else:
            raise Unsupported(f"{path}: only .png and .svg are read")

    def rgba(self, fx, fy):
        """Composited (r, g, b, a) at the fraction point, r/g/b 0..255 unpremultiplied, a 0..1."""
        if self.kind == "png":
            x = min(int(fx * self.w), self.w - 1)
            y = min(int(fy * self.h), self.h - 1)
            r, g, b, a = self.rows[y][x]
            return r, g, b, a / 255
        vx, vy, vw, vh = self.vbox
        px, py = vx + fx * vw, vy + fy * vh
        acc, out_a = [0.0, 0.0, 0.0], 0.0  # premultiplied source-over
        for el, rgb, a, rule in self.shapes:
            if _contains(el, px, py, rule):
                acc = [c * a + acc[i] * (1 - a) for i, c in enumerate(rgb)]
                out_a = a + out_a * (1 - a)
        if out_a == 0:
            return 0, 0, 0, 0.0
        return tuple(round(c / out_a) for c in acc) + (out_a,)


def _parse_point(text):
    name, _, xy = text.partition("=")
    try:
        fx, fy = (float(v) for v in xy.split(","))
    except ValueError:
        raise Unsupported(f"--at '{text}': want name=X,Y with fractions 0..1")
    if name not in POINTS or not (0 <= fx <= 1 and 0 <= fy <= 1):
        raise Unsupported(f"--at '{text}': name is one of {', '.join(POINTS)} and X,Y are fractions 0..1")
    return name, (fx, fy)


def check(variants, points):
    """variants: [(variant, path)]; points: {name: (fx, fy)}. Returns (ok, table lines)."""
    missing = [p for p in POINTS if p not in points]
    if missing:
        raise Unsupported(f"missing --at for {', '.join(missing)}")
    lines = ["| file | format | variant | point | at | expected alpha | observed alpha | result |",
             "|---|---|---|---|---|---|---|---|"]
    ok, observed = True, {}
    for variant, path in variants:
        if variant not in EXPECT:
            raise Unsupported(f"unknown variant '{variant}' (one of {', '.join(EXPECT)})")
        art = Art(path)
        for name, want in zip(POINTS, EXPECT[variant]):
            fx, fy = points[name]
            got = art.rgba(fx, fy)[3]
            observed[(variant, art.kind, name)] = got
            if abs(got - want) <= EDGE_TOL:
                verdict = "pass"
            elif EDGE_TOL < got < 1 - EDGE_TOL:
                verdict = "FAIL (partial alpha: an edge sample or a tinted fill)"
            else:
                verdict = "FAIL"
            ok = ok and verdict == "pass"
            lines.append(f"| {os.path.basename(path)} | {art.kind} | {variant} | {name} | {fx:g},{fy:g} "
                         f"| {want} | {got:.3f} | {verdict} |")
    knock = sorted({v for v, _ in variants if v in ("knockout", "reverse-knockout")})
    for kind in ("svg", "png"):
        for kv in knock:
            k = observed.get((kv, kind, "symbol"))
            s = observed.get(("standalone", kind, "symbol"))
            if k is None or s is None:
                continue
            total = k + s
            verdict = "pass" if abs(total - 1) <= EDGE_TOL else "FAIL"
            ok = ok and verdict == "pass"
            lines.append(f"| {kv} + standalone | {kind} | complement | symbol | "
                         f"{points['symbol'][0]:g},{points['symbol'][1]:g} | 1 | {total:.3f} | {verdict} |")
    return ok, lines


def geometry(ref, cand, grid=64, tolerance=0.0):
    """Pass when one colour mapping explains every grid sample in both directions."""
    a, b = Art(ref), Art(cand)
    pairs = []
    for j in range(grid):
        for i in range(grid):
            fx, fy = (i + 0.5) / grid, (j + 0.5) / grid
            ca, cb = a.rgba(fx, fy), b.rgba(fx, fy)
            pairs.append((ca[:3] + (round(ca[3] * 255),), cb[:3] + (round(cb[3] * 255),)))

    def mismatches(src, dst):
        counts = {}
        for p in pairs:
            counts.setdefault(p[src], {}).setdefault(p[dst], 0)
            counts[p[src]][p[dst]] += 1
        best = {k: max(v, key=v.get) for k, v in counts.items()}
        return sum(1 for p in pairs if best[p[src]] != p[dst]), best

    fwd, mapping = mismatches(0, 1)
    back, _ = mismatches(1, 0)
    share = max(fwd, back) / len(pairs)
    hexa = lambda c: "#%02x%02x%02x/%d" % c  # noqa: E731
    lines = [f"geometry {os.path.basename(ref)} -> {os.path.basename(cand)}: grid {grid}x{grid}, "
             f"{fwd} samples break the colour map forward, {back} backward ({share:.2%})"]
    lines += [f"  {hexa(k)} -> {hexa(v)}" for k, v in sorted(mapping.items())]
    ok = share <= tolerance
    lines.append("  result: " + ("pass (only colours changed)" if ok else
                                 "FAIL (geometry differs: a shape moved, resized or changed)"))
    return ok, lines


def _lum(hexcolor):
    rgb = _color(hexcolor, "contrast")
    if rgb is None:
        raise Unsupported("contrast needs two colours")
    lin = [c / 255 for c in rgb]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in lin]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(fg, bg):
    hi, lo = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# ---------- the synthetic Fernwork example ----------

INK, GREEN, PAPER = "#1f3d2b", "#348a57", "#f4f1ea"
TILE = "M8 8 L72 8 L72 72 L8 72 Z"
FROND = "M34 24 L50 24 L50 40 L42 40 L42 56 L34 56 Z"  # the confirmed mark-r1-B-v2 symbol, straightened
SVG_HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" width="80" height="80">'
MARK_POINTS = {"tile": (0.2, 0.5), "symbol": (0.475, 0.55), "outside": (0.05, 0.05)}


def mark_svgs():
    """The four production variants plus two failing substitutes, as SVG text."""
    tile_hole = f'<path fill-rule="evenodd" fill="{{ink}}" d="{TILE} {FROND}"/>'
    tile = f'<path fill="{INK}" d="{TILE}"/>'
    return {
        "solid": SVG_HEAD + tile + f'<path fill="{GREEN}" d="{FROND}"/></svg>',
        "knockout": SVG_HEAD + tile_hole.format(ink=INK) + "</svg>",
        "reverse-knockout": SVG_HEAD + tile_hole.format(ink="#ffffff") + "</svg>",
        "standalone": SVG_HEAD + f'<path fill="{INK}" d="{FROND}"/></svg>',
        "painted-white": SVG_HEAD + tile + f'<path fill="#ffffff" d="{FROND}"/></svg>',
        "baked-preview": (SVG_HEAD + f'<rect x="0" y="0" width="80" height="80" fill="{PAPER}"/>'
                          + tile_hole.format(ink=INK) + "</svg>"),
    }


def svg_to_rows(path, size):
    art = Art(path)
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            r, g, b, a = art.rgba((x + 0.5) / size, (y + 0.5) / size)
            row.append((r, g, b, round(a * 255)))
        rows.append(row)
    return rows


PALETTES = {  # role -> value; the reference and two alternatives map the same four roles
    "ref": {"ground": PAPER, "signature": GREEN, "accent": "#d9a441", "text": INK},
    "alt-b": {"ground": "#eef2f6", "signature": "#2b5f8a", "accent": "#e07a5f", "text": "#1b2633"},
    "alt-c": {"ground": "#faf3e8", "signature": "#a4472f", "accent": "#5b8c5a", "text": "#2a1d17"},
}


def poster_svg(p, shift=0):
    """Composition 1, the launch poster. `shift` moves the sun disc: the disguised geometry change."""
    return (SVG_HEAD + f'<rect x="0" y="0" width="80" height="80" fill="{p["ground"]}"/>'
            f'<rect x="0" y="48" width="80" height="32" fill="{p["signature"]}"/>'
            f'<circle cx="{56 + shift}" cy="26" r="12" fill="{p["accent"]}"/>'
            f'<rect x="8" y="12" width="28" height="4" fill="{p["text"]}"/>'
            f'<rect x="8" y="20" width="20" height="4" fill="{p["text"]}"/></svg>')


def panel_svg(p):
    """Composition 2, a settings panel: the second application the preferred pair is proved on."""
    return (SVG_HEAD + f'<rect x="0" y="0" width="80" height="80" fill="{p["ground"]}"/>'
            f'<rect x="8" y="8" width="64" height="6" fill="{p["text"]}"/>'
            f'<rect x="8" y="22" width="40" height="4" fill="{p["text"]}"/>'
            f'<rect x="8" y="56" width="30" height="12" rx="3" fill="{p["signature"]}"/>'
            f'<circle cx="64" cy="40" r="6" fill="{p["accent"]}"/></svg>')


def write_example(out):
    os.makedirs(out, exist_ok=True)
    written = []
    for name, text in mark_svgs().items():
        svg = os.path.join(out, f"fernwork-mark-{name}.svg")
        with open(svg, "w") as f:
            f.write(text)
        png = svg[:-4] + "@4x.png"
        write_png(png, svg_to_rows(svg, 320), filters=(0, 1, 2, 3, 4))
        written += [svg, png]
    for key, pal in PALETTES.items():
        for comp, text in (("poster", poster_svg(pal)), ("panel", panel_svg(pal))):
            path = os.path.join(out, f"color-r1-{key}-{comp}.svg")
            with open(path, "w") as f:
                f.write(text)
            written.append(path)
    path = os.path.join(out, "color-r1-alt-b-poster-displaced.svg")
    with open(path, "w") as f:
        f.write(poster_svg(PALETTES["alt-b"], shift=-6))
    written.append(path)
    return written


# ---------- CLI ----------

def main(argv):
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if not argv:
        sys.stderr.write("usage: mark_alpha.py check|geometry|contrast|example|selftest (see --help)\n")
        return 2
    cmd, rest = argv[0], argv[1:]
    try:
        if cmd == "selftest":
            return selftest()
        if cmd == "check":
            variants, points, i = [], {}, 0
            while i < len(rest):
                if rest[i] == "--at" and i + 1 < len(rest):
                    name, xy = _parse_point(rest[i + 1])
                    points[name] = xy
                    i += 2
                elif "=" in rest[i] and not rest[i].startswith("-"):
                    v, _, p = rest[i].partition("=")
                    variants.append((v, p))
                    i += 1
                else:
                    raise Unsupported(f"check: unexpected argument '{rest[i]}'")
            if not variants:
                raise Unsupported("check: name at least one <variant>=<file>")
            ok, lines = check(variants, points)
            print("\n".join(lines))
            return 0 if ok else 1
        if cmd == "geometry":
            pos, opts, i = [], {"--grid": "64", "--tolerance": "0"}, 0
            while i < len(rest):
                if rest[i] in opts and i + 1 < len(rest):
                    opts[rest[i]] = rest[i + 1]
                    i += 2
                else:
                    pos.append(rest[i])
                    i += 1
            try:
                grid, tol = int(opts["--grid"]), float(opts["--tolerance"])
            except ValueError:
                raise Unsupported("geometry: --grid is an integer and --tolerance a fraction")
            if len(pos) != 2:
                raise Unsupported("geometry: give <reference> <candidate>")
            ok, lines = geometry(pos[0], pos[1], grid, tol)
            print("\n".join(lines))
            return 0 if ok else 1
        if cmd == "contrast" and len(rest) == 2:
            print(f"{rest[0]} on {rest[1]}: {contrast(rest[0], rest[1]):.2f}:1")
            return 0
        if cmd == "example" and len(rest) == 1:
            for p in write_example(rest[0]):
                print(p)
            return 0
    except Unsupported as e:
        sys.stderr.write(f"mark_alpha: {e}\n")
        return 2
    except OSError as e:
        sys.stderr.write(f"mark_alpha: {e}\n")
        return 2
    sys.stderr.write("usage: mark_alpha.py check|geometry|contrast|example|selftest (see --help)\n")
    return 2


def selftest():
    fails = []

    def expect(cond, msg):
        if not cond:
            fails.append(msg)

    with tempfile.TemporaryDirectory() as tmp:
        files = write_example(tmp)
        f = {os.path.basename(p): p for p in files}
        svg = lambda n: f[f"fernwork-mark-{n}.svg"]  # noqa: E731
        png = lambda n: f[f"fernwork-mark-{n}@4x.png"]  # noqa: E731

        # PNG round trip through every row filter: the reader is not only tested on filter 0
        rows = [[((x * 7 + y) % 256, (x * y) % 256, (255 - x) % 256, (x * 3 + y * 5) % 256)
                 for x in range(13)] for y in range(11)]
        for ft in range(5):
            p = os.path.join(tmp, f"rt{ft}.png")
            write_png(p, rows, filters=(ft,))
            expect(read_png(p)[2] == rows, f"PNG filter {ft} round trip differs")

        # each production variant passes in both formats, with its complement row
        for v in ("solid", "knockout", "reverse-knockout", "standalone"):
            for fmt in (svg, png):
                ok, lines = check([(v, fmt(v))], MARK_POINTS)
                expect(ok, f"{v} {fmt(v)} should pass:\n" + "\n".join(lines))
        for fmt in (svg, png):
            ok, lines = check([("knockout", fmt("knockout")), ("standalone", fmt("standalone"))], MARK_POINTS)
            expect(ok and any("complement" in ln and "pass" in ln for ln in lines),
                   "knockout + standalone complement row missing or failing")

        # negative control 1: painted white looks right on white and fails at the symbol, both formats
        for fmt in (svg, png):
            k, w = Art(fmt("knockout")), Art(fmt("painted-white"))
            fx, fy = MARK_POINTS["symbol"]

            def over_white(c):
                return tuple(round(ch * c[3] + 255 * (1 - c[3])) for ch in c[:3])
            expect(over_white(k.rgba(fx, fy)) == over_white(w.rgba(fx, fy)),
                   "painted white should composite like the knockout over a white page")
            ok, lines = check([("knockout", fmt("painted-white"))], MARK_POINTS)
            bad = [ln for ln in lines if "FAIL" in ln]
            expect(not ok and len(bad) == 1 and "| symbol |" in bad[0],
                   "painted white should fail at the symbol sample only:\n" + "\n".join(lines))
            ok, _ = check([("knockout", fmt("painted-white")), ("standalone", fmt("standalone"))],
                          MARK_POINTS)
            expect(not ok, "painted white + standalone should fail the complement row")

        # negative control 2: a preview background baked into the export fails at the outside sample
        for fmt in (svg, png):
            ok, lines = check([("knockout", fmt("baked-preview"))], MARK_POINTS)
            bad = [ln for ln in lines if "FAIL" in ln]
            expect(not ok and any("| outside |" in ln for ln in bad),
                   "baked preview background should fail at outside:\n" + "\n".join(lines))

        # an edge sample (partial alpha) fails instead of rounding to pass
        p = os.path.join(tmp, "edge.png")
        write_png(p, [[(0, 0, 0, 128)] * 4] * 4)
        ok, lines = check([("standalone", p)], {"tile": (0.5, 0.5), "symbol": (0.5, 0.5), "outside": (0.5, 0.5)})
        expect(not ok and any("partial alpha" in ln for ln in lines), "partial alpha should fail")

        # geometry: a recolour passes, a displaced disc fails (the disguised geometry change)
        ref = f["color-r1-ref-poster.svg"]
        for alt in ("alt-b", "alt-c"):
            ok, lines = geometry(ref, f[f"color-r1-{alt}-poster.svg"])
            expect(ok, f"{alt} recolour should pass:\n" + "\n".join(lines))
            ok, _ = geometry(f["color-r1-ref-panel.svg"], f[f"color-r1-{alt}-panel.svg"])
            expect(ok, f"{alt} panel recolour should pass")
        ok, lines = geometry(ref, f["color-r1-alt-b-poster-displaced.svg"])
        expect(not ok, "displaced disc should fail geometry:\n" + "\n".join(lines))
        ok, _ = geometry(ref, ref)
        expect(ok, "identical artwork should pass geometry")

        # unsupported SVG input exits 2, never guessed
        bad = os.path.join(tmp, "masked.svg")
        with open(bad, "w") as fh:
            fh.write(SVG_HEAD + '<g transform="scale(2)"><rect width="4" height="4"/></g></svg>')
        expect(main(["check", f"knockout={bad}", "--at", "tile=0.2,0.5", "--at", "symbol=0.5,0.5",
                     "--at", "outside=0.05,0.05"]) == 2, "transform should exit 2")
        expect(main(["check", f"knockout={svg('knockout')}"]) == 2, "missing --at should exit 2")
        expect(main([]) == 2, "no arguments should exit 2")

        # inherited fill-opacity and group opacity, with rasters of the alphas a browser renders (0, 230, 255 of
        # 255, measured in Chromium for issue 451) as controls that do not go through the SVG reader
        at = ["--at", "tile=0.2,0.5", "--at", "symbol=0.5,0.5", "--at", "outside=0.05,0.05"]

        def solid(path):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                return main(["check", f"solid={path}"] + at), out.getvalue() + err.getvalue()

        def group_svg(name, group="", child=""):
            path = os.path.join(tmp, name)
            rect = f'<rect x="10" y="10" width="80" height="80"{child}/>'
            with open(path, "w") as fh:
                fh.write('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
                         f'viewBox="0 0 100 100"><g{group}>{rect}{rect}</g></svg>')
            return path

        def raster(name, inner):
            path = os.path.join(tmp, name)
            write_png(path, [[(0, 0, 0, inner if 10 <= x < 90 and 10 <= y < 90 else 0) for x in range(100)]
                             for y in range(100)])
            return path
        for label, path, want in (
                ("opaque group", group_svg("g-opaque.svg"), 0),
                ("fill-opacity 0 group", group_svg("g-fill0.svg", ' fill-opacity="0"'), 1),
                ("child fill-opacity 1 in a fill-opacity 0 group",
                 group_svg("g-child1.svg", ' fill-opacity="0"', ' fill-opacity="1"'), 0),
                ("group opacity 1", group_svg("g-one.svg", ' opacity="1"'), 0),
                ("group opacity 0.9", group_svg("g-op9.svg", ' opacity="0.9"'), 2),
                ("display inline", group_svg("d-inline.svg", "", ' display="inline"'), 0),
                ("display none", group_svg("d-none.svg", "", ' display="none"'), 1),
                ("a shown child in a display none group", group_svg("d-group.svg", ' display="none"', ' display="inline"'), 1),
                ("visibility visible", group_svg("v-visible.svg", "", ' visibility="visible"'), 0),
                ("visibility hidden", group_svg("v-hidden.svg", "", ' visibility="hidden"'), 1),
                ("visibility collapse", group_svg("v-collapse.svg", "", ' visibility="collapse"'), 1),
                ("a child in a hidden group", group_svg("v-group.svg", ' visibility="hidden"'), 1),
                ("a visible child in a hidden group", group_svg("v-child.svg", ' visibility="hidden"', ' visibility="visible"'), 0),
                ("an unknown visibility", group_svg("v-odd.svg", "", ' visibility="faint"'), 2),
                ("style display:none", group_svg("s-none.svg", "", ' style="display:none"'), 2),
                ("style visibility:hidden", group_svg("s-hidden.svg", "", ' style="visibility:hidden"'), 2),
                ("raster alpha 255", raster("r255.png", 255), 0), ("raster alpha 0", raster("r0.png", 0), 1),
                ("raster alpha 230", raster("r230.png", 230), 1)):
            rc, said = solid(path)
            expect(rc == want, f"{label}: solid check exited {rc}, want {want}: {said}")
            if label == "group opacity 0.9":
                expect("transparent PNG" in said, f"{label}: no transparent PNG guidance: {said}")
        half = Art(group_svg("g-half.svg", ' fill-opacity="0.2"', ' fill-opacity="0.5"')).rgba(0.5, 0.5)[3]
        expect(abs(half - 0.75) < 1e-9, f"a child fill-opacity should replace the group's, got alpha {half}")
        rooted = os.path.join(tmp, "root-op.svg")
        with open(rooted, "w") as fh:
            fh.write(SVG_HEAD.replace("<svg ", '<svg opacity="0.9" ') + '<rect width="80" height="80"/></svg>')
        expect(solid(rooted)[0] == 2, "opacity on the svg root should exit 2")

        # contrast arithmetic against known WCAG values
        expect(abs(contrast("#000000", "#ffffff") - 21) < 1e-9, "black on white should be 21:1")
        expect(abs(contrast("#ffffff", "#ffffff") - 1) < 1e-9, "white on white should be 1:1")

    if fails:
        sys.stderr.write("mark_alpha selftest: FAIL\n")
        for m in fails:
            sys.stderr.write(f"  - {m}\n")
        return 1
    print("mark_alpha selftest: OK (PNG filters 0-4 round trip; solid, knockout, reverse-knockout and "
          "standalone pass in SVG and PNG with the complement row; painted white composites like the "
          "knockout on white yet fails at the symbol in both formats; a baked preview background fails "
          "at outside; partial alpha fails; a recolour passes geometry and a displaced disc fails; "
          "unsupported SVG and bad arguments exit 2; fill-opacity inherits and a child value replaces it; "
          "display none and an inherited hidden visibility fail solid and a visible child passes; "
          "group opacity exits 2 and rasters at alpha 0 and 230 fail solid; WCAG contrast endpoints)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
