#!/usr/bin/env python3
"""Monaspace 静态 OTF -> 可插值的 TTF 母版。

问题: Monaspace 只发布逐字重的静态 OTF，各字重是分别绘制的，同一字形的
节点/段数并不一致（e f L R 5 6 8 9 等 310 个字在三次空间里就不同构）。
逐档单独跑 otf2ttf 会把这些差异固化，varLib 重建可变字体时判为不兼容而
跳过，导致这些字形在所有档位都停在 400 档 —— 西文看起来完全不随字重变化。

修法:
  1) 绝大多数字形在三次空间本就同构：用 Cu2QuMultiPen 把 7 档一起做二阶化，
     输出的点数/开关曲线模式完全一致，varLib 可以正常插值，保留原生设计。
  2) 少数天生不同构的字形：以 Regular 为基准做一次二阶化得到单一轮廓，再
     沿法向按字重对称加粗/减细合成各档。点数一致即可插值。加粗量用竖线
     bar 的笔画宽度标定（每 100 字重 +34 单位，uPM2000），与原生粗细吻合。
"""
from __future__ import annotations

import copy
from pathlib import Path

from fontTools.ttLib import TTFont, newTable
from fontTools.pens.recordingPen import RecordingPen, DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuMultiPen, Cu2QuPen
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

MAX_ERR = 1.0          # 在 uPM 2000 下，等价于 uPM1000 的 0.5
REVERSE = True         # 与 otf2ttf 默认一致：轮廓翻成顺时针
STEM_PER_100 = 17.0    # 半笔画增量: 竖线每 100 字重 +34 单位，两侧各加 17
NORMAL_SIGN = -1.0     # 法向方向；渲染验证为正向加粗

STYLE_WEIGHT = {
    "ExtraLight": 200, "Light": 300, "Regular": 400, "Medium": 500,
    "SemiBold": 600, "Bold": 700, "ExtraBold": 800,
}


def _log(*a):
    print(*a, flush=True)


def weight_to_d(wght: float) -> float:
    """目标字重 -> 需施加的法向偏移量（uPM2000，负值减细，正值加粗）。"""
    return STEM_PER_100 * (wght - 400) / 100.0


def _record(gs, name):
    pen = RecordingPen()
    gs[name].draw(pen)
    return pen.value


def _same_structure(recs) -> bool:
    seqs = [tuple(op for op, _ in r) for r in recs]
    return all(s == seqs[0] for s in seqs)


def _multi_quadratic(recs, gsets):
    """7 档同一字形一起二阶化，保证点数与开/关曲线模式一致。"""
    pens = [TTGlyphPen(gs) for gs in gsets]
    multi = Cu2QuMultiPen(pens, MAX_ERR, reverse_direction=REVERSE)
    n = len(recs)
    for i, (op, _) in enumerate(recs[0]):
        if op in ("moveTo", "lineTo", "curveTo"):
            getattr(multi, op)([recs[m][i][1] for m in range(n)])
        elif op == "closePath":
            multi.closePath()
        elif op == "endPath":
            multi.endPath()
        elif op == "addComponent":
            name = recs[0][i][1][0]
            multi.addComponent(name, [recs[m][i][1][1] for m in range(n)])
        else:
            raise SystemExit(f"未处理的绘制指令: {op}")
    return [p.glyph() for p in pens]


def _base_quadratic(gs, name):
    """把单个字形分解后二阶化成一份基准轮廓（供法向外推）。"""
    rec = DecomposingRecordingPen(gs)
    gs[name].draw(rec)
    pen = TTGlyphPen(gs)
    rec.replay(Cu2QuPen(pen, MAX_ERR, reverse_direction=REVERSE))
    return pen.glyph()


def _offset_glyph(ttg, d: float):
    """所有轮廓点沿法向平移 d，点结构不变，故各档可插值。"""
    if d == 0 or ttg.numberOfContours <= 0 or ttg.isComposite():
        return ttg
    g = copy.deepcopy(ttg)
    coords = list(g.coordinates)
    start = 0
    for end in g.endPtsOfContours:
        pts = coords[start:end + 1]
        n = len(pts)
        moved = []
        for i in range(n):
            px, py = pts[i - 1]
            x, y = pts[i]
            nx_, ny_ = pts[(i + 1) % n]
            dx, dy = nx_ - px, ny_ - py
            L = (dx * dx + dy * dy) ** 0.5
            if L < 1e-6:
                moved.append((x, y))
                continue
            ox = NORMAL_SIGN * (dy / L) * d
            oy = NORMAL_SIGN * (-dx / L) * d
            moved.append((int(round(x + ox)), int(round(y + oy))))
        coords[start:end + 1] = moved
        start = end + 1
    g.coordinates = GlyphCoordinates(coords)
    g.recalcBounds(None)
    return g


def _install_glyf(font, quad_glyphs):
    order = font.getGlyphOrder()
    font["loca"] = newTable("loca")
    glyf = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = quad_glyphs
    del font["CFF "]
    font["glyf"] = glyf
    glyf.compile(font)

    maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    maxp.maxZones = 1
    maxp.maxTwilightPoints = 0
    maxp.maxStorage = 0
    maxp.maxFunctionDefs = 0
    maxp.maxInstructionDefs = 0
    maxp.maxStackElements = 0
    maxp.maxSizeOfInstructions = 0
    maxp.maxComponentElements = max(
        (len(g.components) if hasattr(g, "components") else 0)
        for g in glyf.glyphs.values()
    )
    font["maxp"] = maxp
    maxp.compile(font)

    post = font["post"]
    post.formatType = 2.0
    post.extraNames = []
    post.mapping = {}
    post.glyphOrder = order
    try:
        post.compile(font)
    except OverflowError:
        post.formatType = 3
    font.sfntVersion = "\000\001\000\000"


def convert_family(items, target_upm=1000):
    """items: [(weight, otf_path), ...]，返回 {weight: TTFont}（已缩放到 target_upm）。"""
    weights = [w for w, _ in items]
    fonts = [TTFont(str(p)) for _, p in items]
    for f in fonts:
        assert "CFF " in f, "输入必须是 CFF 轮廓的 OTF"
    gsets = [f.getGlyphSet() for f in fonts]
    orders = [f.getGlyphOrder() for f in fonts]
    reg = weights.index(400)

    common = set(orders[reg])
    for o in orders:
        common &= set(o)

    quad = [dict() for _ in fonts]
    n_compat = n_synth = n_single = 0

    for name in orders[reg]:
        if name in common:
            recs = [_record(gs, name) for gs in gsets]
            if _same_structure(recs):
                glyphs = _multi_quadratic(recs, gsets)
                for m in range(len(fonts)):
                    quad[m][name] = glyphs[m]
                n_compat += 1
            else:
                base = _base_quadratic(gsets[reg], name)
                for m, w in enumerate(weights):
                    quad[m][name] = _offset_glyph(base, weight_to_d(w))
                n_synth += 1
        else:
            quad[reg][name] = _base_quadratic(gsets[reg], name)
            n_single += 1

    # 仅存在于非 Regular 母版的字形：逐档单独二阶化（极少，可能不参与插值）
    for m, order in enumerate(orders):
        for name in order:
            if name not in quad[m]:
                quad[m][name] = _base_quadratic(gsets[m], name)
                n_single += 1

    out = {}
    for m, w in enumerate(weights):
        font = fonts[m]
        _install_glyf(font, quad[m])
        scale_upem(font, target_upm)
        out[w] = font
    _log(f"[compat] {n_compat} 原生兼容 / {n_synth} 法向合成 / {n_single} 单档处理")
    return out


def build_weights(mona_dir, out_dir, out_weights, mona_map, style, target_upm=1000):
    """转换 Monaspace 全部字重，并把输出字重写成 MonaXenon-<w>.ttf。"""
    mona_dir, out_dir = Path(mona_dir), Path(out_dir)
    unique = sorted({mona_map[w] for w in out_weights})
    items = [(w, mona_dir / f"MonaspaceXenon-{style[w]}.otf") for w in unique]
    fonts = convert_family(items, target_upm)
    for w, f in fonts.items():
        f.save(str(out_dir / f"MonaXenon-{w}.ttf"))
        _log(f"[0] MonaXenon-{w}.ttf (兼容二阶化)")
    # 输出字重若落在被夹住的端点(100/900)，直接复用最近真实档
    for w in out_weights:
        dst = out_dir / f"MonaXenon-{w}.ttf"
        if not dst.exists():
            src = out_dir / f"MonaXenon-{mona_map[w]}.ttf"
            dst.write_bytes(src.read_bytes())
            _log(f"[0] MonaXenon-{w}.ttf <- {mona_map[w]} 档")
