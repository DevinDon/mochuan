#!/usr/bin/env python3
"""Normalize the TUI-critical symbols of both Mochuan fonts.

The TUI gives every code point in this set exactly one Latin cell.  A few
symbols inherited from Noto kept a 1000-unit (full-width) advance, a few
Latin symbols have ink outside their cell, and several code points are missing
from one or both families.  This pass runs on the merged static masters,
before the designspace/varLib build, so advances stay constant at every weight
and the generated HVAR has no width deltas for these glyphs.

It is intentionally idempotent: a private name record marks a normalized
master, and each master is written to a temporary file and atomically replaced
only after the whole file succeeded.
"""
from __future__ import annotations

import argparse
import gc
import os
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "assets"
MARKER = "Mochuan TUI specials normalized v1"
MARKER_ID = 256

HEI_CELL = 615
SONG_CELL = 620
HEI_WEIGHTS = (100, 300, 400, 500, 700, 900)
SONG_WEIGHTS = (100, 200, 300, 400, 500, 600, 700, 800, 900)

# 墨川黑改用 Monaspace Argon 打底后，◍ ✗ ⏹ 等符号已由 Argon 原生提供，
# 下面 mona 档的 donor 仅作极端缺字时的兜底保留；θ π ρ 三个希腊变体
# Argon 与思源黑体都没有，和宋体一样从 Fira 借轮廓补齐单宽格。
MONA_STYLE = {
    100: "ExtraLight",
    300: "Light",
    400: "Regular",
    500: "Medium",
    700: "Bold",
    900: "ExtraBold",
}

# (mode, target_box, target_center) for glyphs already present in the master.
# mode:
#   fit       scale uniformly into the box, then center
#   cap       only shrink when the ink exceeds the box; keep weight variation
#   keep      only normalize the advance; do not move the artwork
#   box_h     horizontal scale around the cell centre (box drawing tiling)
HEI_SPECS = {
    0x25CB: ("fit", (554, 554), (307.5, 277)),
    0x25C9: ("fit", (554, 554), (307.5, 277)),
    0x25CF: ("fit", (554, 554), (307.5, 277)),
    0x25D0: ("fit", (554, 554), (307.5, 277)),
    0x2190: ("fit", (554, 608), (307.5, 342)),
    0x2192: ("fit", (554, 608), (307.5, 342)),
    0x2191: ("fit", (554, 592), (307.5, 342)),
    0x2193: ("fit", (554, 592), (307.5, 342)),
    0x21C4: ("fit", (554, 540), (307.5, 342)),
    0x2318: ("fit", (440, 440), (307.5, 353)),
    0x203C: ("cap", (575, 790), (307.5, 368)),
    0x2500: ("box_h", None, None),
    0x2502: ("box_h", None, None),
    0x2503: ("box_h", None, None),
    0x256D: ("box_h", None, None),
    0x256E: ("box_h", None, None),
    0x256F: ("box_h", None, None),
    0x2570: ("box_h", None, None),
}

SONG_SPECS = {
    0x25CB: ("fit", (502, 506), (310, 365)),
    0x25C9: ("fit", (502, 506), (310, 365)),
    0x25CD: ("fit", (502, 506), (310, 365)),
    0x25CF: ("fit", (502, 506), (310, 365)),
    0x25D0: ("fit", (502, 506), (310, 365)),
    0x2190: ("fit", (506, 501), (310, 365)),
    0x2192: ("fit", (506, 501), (310, 365)),
    0x2191: ("fit", (506, 506), (310, 365)),
    0x2193: ("fit", (506, 506), (310, 365)),
    0x21C4: ("fit", (506, 629), (310, 365)),
    0x2318: ("fit", (440, 440), (310, 365)),
    0x23F9: ("fit", (440, 440), (310, 365)),
    0x2500: ("box_h", None, None),
    0x2502: ("box_h", None, None),
    0x2503: ("box_h", None, None),
    0x256D: ("box_h", None, None),
    0x256E: ("box_h", None, None),
    0x256F: ("box_h", None, None),
    0x2570: ("box_h", None, None),
}

# Missing glyphs: (kind, donor, box, center)
HEI_MISSING = {
    0x25CD: ("donor", "mona", (554, 554), (307.5, 277)),
    0x2717: ("donor", "mona", (493, 493), (307.5, 353)),
    0x23F9: ("donor", "mona", (440, 440), (307.5, 353)),
    # ϑ ϖ ϱ 三个希腊变体 Argon 与思源黑体都不含，同宋体从 Fira 借轮廓补单宽格。
    0x03D1: ("donor", "fira", (500, 780), "theta"),
    0x03D6: ("donor", "fira", (582, 531), "pi"),
    0x03F1: ("donor", "fira", (488, 730), "rho"),
    0x23F1: ("icon", "stopwatch", (440, 480), (307.5, 353)),
    0x270E: ("icon", "pencil", (440, 440), (307.5, 353)),
}

SONG_MISSING = {
    0x03D1: ("donor", "fira", (500, 780), "theta"),
    0x03D6: ("donor", "fira", (582, 531), "pi"),
    0x03F1: ("donor", "fira", (488, 730), "rho"),
    0x23F1: ("icon", "stopwatch", (440, 480), (310, 365)),
    0x270E: ("icon", "pencil", (440, 440), (310, 365)),
}

# The complete review list: status icons, arrows, box drawing, Greek main
# letters plus the math variants, and the few plain Latin symbols used by the
# TUI.  Both families must contain every code point at exactly one cell.
TARGET_CODEPOINTS = (
    0x25CB, 0x25C9, 0x2713, 0x2717, 0x25CD, 0x25D0, 0x203C, 0x25CF,
    0x2191, 0x2193, 0x21C4, 0x2192, 0x2190, 0x00B7, 0x2026, 0x0024,
    0x0043, 0x25B6, 0x25BC, 0x23F1, 0x23F9, 0x270E, 0x2318,
    0x2500, 0x2502, 0x2503, 0x256D, 0x256E, 0x256F, 0x2570,
    0x0391, 0x0392, 0x0393, 0x0394, 0x0395, 0x0396, 0x0397, 0x0398,
    0x0399, 0x039A, 0x039B, 0x039C, 0x039D, 0x039E, 0x039F, 0x03A0,
    0x03A1, 0x03A3, 0x03A4, 0x03A5, 0x03A6, 0x03A7, 0x03A8, 0x03A9,
    0x03B1, 0x03B2, 0x03B3, 0x03B4, 0x03B5, 0x03B6, 0x03B7, 0x03B8,
    0x03B9, 0x03BA, 0x03BB, 0x03BC, 0x03BD, 0x03BE, 0x03BF, 0x03C0,
    0x03C1, 0x03C3, 0x03C4, 0x03C5, 0x03C6, 0x03C7, 0x03C8, 0x03C9,
    0x03C2, 0x03F5, 0x03D1, 0x03D6, 0x03F1, 0x03D5,
    0x0192, 0x003F, 0x2286,
)


def log(*args):
    print(*args, flush=True)


def _marker_present(font):
    for rec in font["name"].names:
        if rec.nameID == MARKER_ID:
            try:
                if rec.toUnicode() == MARKER:
                    return True
            except Exception:
                pass
    return False


def _mark_master(font):
    for platform, encoding in ((3, 1), (1, 0)):
        font["name"].setName(MARKER, MARKER_ID, platform, encoding, 0x409)


def _fix_post_names(font):
    from fontTools.ttLib.tables._p_o_s_t import standardGlyphOrder as STD

    order = font.getGlyphOrder()
    post = font["post"]
    post.formatType = 2.0
    seen, extras = set(), []
    for name in order:
        if name not in STD and name not in seen:
            seen.add(name)
            extras.append(name)
    post.extraNames = extras


def _bounds(glyph_set, glyph_name, transform=None):
    pen = BoundsPen(glyph_set)
    if transform is None:
        glyph_set[glyph_name].draw(pen)
    else:
        glyph_set[glyph_name].draw(TransformPen(pen, transform))
    return pen.bounds


def _fit_transform(bounds, box, center, cap_only=False):
    x0, y0, x1, y1 = bounds
    width, height = x1 - x0, y1 - y0
    if width <= 0 or height <= 0:
        return (1, 0, 0, 1, 0, 0)
    scale = min(box[0] / width, box[1] / height)
    if cap_only:
        scale = min(1.0, scale)
    return (
        scale,
        0,
        0,
        scale,
        center[0] - scale * (x0 + x1) / 2,
        center[1] - scale * (y0 + y1) / 2,
    )


def _rewrite_glyph(font, glyph_name, transform):
    glyph_set = font.getGlyphSet()
    bounds = _bounds(glyph_set, glyph_name, transform)
    pen = TTGlyphPen(None)
    glyph_set[glyph_name].draw(TransformPen(pen, transform))
    font["glyf"][glyph_name] = pen.glyph()
    return bounds


def _add_glyph(font, cp, name, glyph, bounds, advance):
    # Load hmtx before changing glyph order/maxp: it decompiles against the
    # current numberOfGlyphs and would otherwise see a mismatched table.
    hmtx = font["hmtx"]
    order = list(font.getGlyphOrder())
    if name in order:
        raise ValueError(f"glyph name already exists: {name}")
    font["glyf"][name] = glyph
    order.append(name)
    font.setGlyphOrder(order)
    font["glyf"].glyphOrder = order
    hmtx.metrics[name] = (int(round(advance)), int(round(bounds[0])))
    font["maxp"].numGlyphs = len(order)
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap[cp] = name


def _set_advance(font, glyph_name, advance):
    metric = font["hmtx"].metrics[glyph_name]
    font["hmtx"].metrics[glyph_name] = (int(round(advance)), metric[1])


def _set_lsb(font, glyph_name, lsb):
    advance, _ = font["hmtx"].metrics[glyph_name]
    font["hmtx"].metrics[glyph_name] = (advance, int(round(lsb)))


# ---------------------------------------------------------------------------
# Donors
# ---------------------------------------------------------------------------

def _apply_outline(source_font, glyph_name, transform):
    glyph_set = source_font.getGlyphSet()
    bounds = _bounds(glyph_set, glyph_name, transform)
    pen = TTGlyphPen(None)
    if "CFF " in source_font or "CFF2" in source_font:
        converter = Cu2QuPen(pen, 1.0)
        glyph_set[glyph_name].draw(TransformPen(converter, transform))
    else:
        glyph_set[glyph_name].draw(TransformPen(pen, transform))
    return pen.glyph(), bounds


def _mona_donor(family_weight):
    from fontTools.ttLib import TTFont as _TTFont

    style = MONA_STYLE[family_weight]
    path = ASSETS / "monaspace-xenon" / f"MonaspaceXenon-{style}.otf"
    return _TTFont(str(path), lazy=True)


def _fira_donor(weight):
    fira_weight = max(300, min(700, weight))
    font = TTFont(str(ASSETS / "fira-code" / "FiraCode-VF.ttf"))
    scale_upem(font, 1000)
    instantiateVariableFont(font, {"wght": fira_weight}, inplace=True,
                            updateFontNames=False)
    return font


def _donor_glyph(font, cp, donor, donor_font, box, center):
    cmap = donor_font.getBestCmap()
    donor_name = cmap.get(cp)
    if not donor_name:
        raise ValueError(f"donor {donor} has no glyph for U+{cp:04X}")
    source_bounds = _bounds(donor_font.getGlyphSet(), donor_name)
    if not source_bounds:
        raise ValueError(f"donor {donor} glyph U+{cp:04X} has empty bounds")
    transform = _fit_transform(source_bounds, box, center)
    glyph, bounds = _apply_outline(donor_font, donor_name, transform)
    return glyph, bounds


# ---------------------------------------------------------------------------
# Icons
# ---------------------------------------------------------------------------

_CUBIC_K = 0.5522847498307936


def _circle(pen, cx, cy, radius, clockwise=False):
    k = radius * _CUBIC_K
    pen.moveTo((cx + radius, cy))
    if clockwise:
        pen.curveTo((cx + radius, cy - k), (cx + k, cy - radius), (cx, cy - radius))
        pen.curveTo((cx - k, cy - radius), (cx - radius, cy - k), (cx - radius, cy))
        pen.curveTo((cx - radius, cy + k), (cx - k, cy + radius), (cx, cy + radius))
        pen.curveTo((cx + k, cy + radius), (cx + radius, cy + k), (cx + radius, cy))
    else:
        pen.curveTo((cx + radius, cy + k), (cx + k, cy + radius), (cx, cy + radius))
        pen.curveTo((cx - k, cy + radius), (cx - radius, cy + k), (cx - radius, cy))
        pen.curveTo((cx - radius, cy - k), (cx - k, cy - radius), (cx, cy - radius))
        pen.curveTo((cx + k, cy - radius), (cx + radius, cy - k), (cx + radius, cy))
    pen.closePath()


def _polygon(pen, points):
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()


def _rot_rect(pen, x0, y0, x1, y1, width):
    dx, dy = x1 - x0, y1 - y0
    length = (dx * dx + dy * dy) ** 0.5 or 1.0
    px, py = -dy / length * width / 2, dx / length * width / 2
    _polygon(pen, [
        (x0 + px, y0 + py), (x1 + px, y1 + py),
        (x1 - px, y1 - py), (x0 - px, y0 - py),
    ])


def _stem_width(font):
    cmap = font.getBestCmap()
    for cp in (0x49, 0x6C):  # I / l
        name = cmap.get(cp)
        if not name:
            continue
        bounds = _bounds(font.getGlyphSet(), name)
        if bounds:
            return max(40.0, min(110.0, bounds[2] - bounds[0]))
    return 70.0


def _icon_recording(kind, stem):
    pen = RecordingPen()
    if kind == "stopwatch":
        # Ring with a hole; crown and side buttons turn it into a stopwatch.
        thickness = max(44.0, min(92.0, stem * 0.72))
        outer = 182.0
        inner = outer - thickness
        _circle(pen, 0, 0, outer, clockwise=True)
        _circle(pen, 0, 0, inner, clockwise=False)
        _polygon(pen, [(-52, 174), (52, 174), (52, 238), (-52, 238)])
        _polygon(pen, [(-24, 154), (24, 154), (24, 184), (-24, 184)])
        _polygon(pen, [(-220, -24), (-182, -24), (-182, 24), (-220, 24)])
        _polygon(pen, [(182, -24), (220, -24), (220, 24), (182, 24)])
        _rot_rect(pen, 0, 0, 112, 112, max(26.0, thickness * 0.46))
        _circle(pen, 0, 0, max(22.0, thickness * 0.38), clockwise=True)
    elif kind == "pencil":
        # Diagonal pencil: tip at lower-left, body to upper-right, eraser cap.
        body = max(58.0, min(104.0, stem * 1.02))
        dx = dy = 1 / (2 ** 0.5)
        px, py = -dy * body / 2, dx * body / 2
        tip = (-248, -248)
        start = (-158, -158)
        end = (142, 142)
        cap = (186, 186)
        points = [
            tip,
            (start[0] + px, start[1] + py),
            (end[0] + px, end[1] + py),
            (cap[0] + px, cap[1] + py),
            (cap[0] - px, cap[1] - py),
            (end[0] - px, end[1] - py),
            (start[0] - px, start[1] - py),
        ]
        _polygon(pen, points)
        # Cut a small white eraser band by drawing a counter-clockwise rectangle.
        band = [
            (150 + px * 0.55, 150 + py * 0.55),
            (150 - px * 0.55, 150 - py * 0.55),
            (178 - px * 0.55, 178 - py * 0.55),
            (178 + px * 0.55, 178 + py * 0.55),
        ]
        _polygon(pen, band)
    else:
        raise ValueError(f"unknown icon {kind}")
    return pen


def _icon_glyph(font, kind, box, center):
    stem = _stem_width(font)
    recording = _icon_recording(kind, stem)
    bounds_pen = BoundsPen(None)
    recording.replay(bounds_pen)
    if not bounds_pen.bounds:
        raise ValueError(f"icon {kind} has empty bounds")
    transform = _fit_transform(bounds_pen.bounds, box, center)
    pen = TTGlyphPen(None)
    converter = Cu2QuPen(pen, 1.0)
    recording.replay(TransformPen(converter, transform))
    return pen.glyph(), _bounds_from_transform(bounds_pen.bounds, transform)


def _bounds_from_transform(bounds, transform):
    a, b, c, d, e, f = transform
    x0, y0, x1, y1 = bounds
    points = [(x0, y0), (x0, y1), (x1, y0), (x1, y1)]
    xs = [a * x + c * y + e for x, y in points]
    ys = [b * x + d * y + f for x, y in points]
    return (min(xs), min(ys), max(xs), max(ys))


# ---------------------------------------------------------------------------
# Main normalization
# ---------------------------------------------------------------------------

def _resolve_center(font, center):
    if isinstance(center, tuple):
        return center
    cmap = font.getBestCmap()
    base = {"theta": 0x03B8, "pi": 0x03C0, "rho": 0x03C1}[center]
    name = cmap[base]
    bounds = _bounds(font.getGlyphSet(), name)
    return ((bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2)


def normalize_master(path, family, weight, force=False):
    font = TTFont(str(path))
    if not force and _marker_present(font):
        log(f"[norm] {path.name}: already normalized, skip")
        font.close()
        return False

    if family == "hei":
        cell = HEI_CELL
        specs = HEI_SPECS
        missing = HEI_MISSING
        box_scale_x = (cell + 10) / (cell + 11)
    else:
        cell = SONG_CELL
        specs = SONG_SPECS
        missing = SONG_MISSING
        box_scale_x = 1.0

    cmap = font.getBestCmap()
    donor_cache = {}
    changed = []

    # 1) Add missing glyphs first so the cmap lookup in step 2 is complete.
    for cp, (kind, source, box, center) in missing.items():
        if cp in cmap:
            continue
        if kind == "donor":
            if source not in donor_cache:
                donor_cache[source] = _mona_donor(weight) if source == "mona" else _fira_donor(weight)
            donor = donor_cache[source]
            center = _resolve_center(font, center)
            glyph, bounds = _donor_glyph(font, cp, source, donor, box, center)
            name = f"uni{cp:04X}"
            _add_glyph(font, cp, name, glyph, bounds, cell)
            changed.append(f"+{chr(cp)}")
        elif kind == "icon":
            glyph, bounds = _icon_glyph(font, source, box, center)
            name = f"uni{cp:04X}"
            _add_glyph(font, cp, name, glyph, bounds, cell)
            changed.append(f"+{chr(cp)}")

    # 2) Normalize present glyphs.
    cmap = font.getBestCmap()
    for cp, (mode, box, center) in specs.items():
        name = cmap.get(cp)
        if not name:
            continue
        original_bounds = _bounds(font.getGlyphSet(), name)
        if not original_bounds:
            continue
        if mode == "fit":
            transform = _fit_transform(original_bounds, box, center)
            new_bounds = _rewrite_glyph(font, name, transform)
            _set_lsb(font, name, new_bounds[0])
            changed.append(f"~{chr(cp)}")
        elif mode == "cap":
            transform = _fit_transform(original_bounds, box, center, cap_only=True)
            new_bounds = _rewrite_glyph(font, name, transform)
            _set_lsb(font, name, new_bounds[0])
            changed.append(f"~{chr(cp)}")
        elif mode == "box_h":
            target_w = cell + 10
            current_w = original_bounds[2] - original_bounds[0]
            if abs(box_scale_x - 1.0) > 1e-6 and current_w > target_w + 0.5:
                scale = target_w / current_w
                cx = cell / 2
                transform = (scale, 0, 0, 1, cx * (1 - scale), 0)
                new_bounds = _rewrite_glyph(font, name, transform)
                _set_lsb(font, name, new_bounds[0])
                changed.append(f"~{chr(cp)}")
            else:
                _set_lsb(font, name, original_bounds[0])
        # mode == keep: no artwork change.

    # 3) Every target codepoint must have one-cell advance.  This includes the
    # Greek main letters and plain Latin symbols, whose outlines are already
    # correct but still need an explicit advance invariant.
    for cp in TARGET_CODEPOINTS:
        name = font.getBestCmap().get(cp)
        if name:
            _set_advance(font, name, cell)
        else:
            log(f"[norm] WARNING {path.name}: U+{cp:04X} still missing")

    _fix_post_names(font)
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    _mark_master(font)

    tmp = path.with_suffix(path.suffix + ".norm")
    font.save(str(tmp))
    font.close()
    os.replace(tmp, path)
    log(f"[norm] {path.name}: {len(changed)} glyphs -> {', '.join(changed)}")
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", choices=("hei", "song", "all"), default="all")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    families = []
    if args.family in ("hei", "all"):
        families.append(("hei", ROOT / "targets" / "cache" / "hei", HEI_WEIGHTS, "Merged-{w}.ttf"))
    if args.family in ("song", "all"):
        families.append(("song", ROOT / "targets" / "cache" / "song", SONG_WEIGHTS, "SongMerged-{w}.ttf"))

    total = 0
    for family, build_dir, weights, pattern in families:
        for weight in weights:
            path = build_dir / pattern.format(w=weight)
            if not path.exists():
                raise SystemExit(f"missing master: {path}")
            if normalize_master(path, family, weight, force=args.force):
                total += 1
            gc.collect()
    log(f"[norm] done: {total} master(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
