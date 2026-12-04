#!/usr/bin/env python3
"""以 <>（less_greater）为唯一几何母版，紧贴重画 bar 族与 plus 族连字轮廓。

施工判据（uPM 1000，单格 620u，advance 恒 620）：

1. 母版：每档母版自带的 <>（less_greater）。chevron 的几何不是常数，逐档从该
   字形归一化读出——竖直端面高 face、臂厚 arm、中缝宽 seam（<> 中柱半宽）、
   腰口高 waist、臂端面内侧角点 end，加上端面中心 center 与半高 half，并由此确定
   臂的斜率（center+half 与端面顶角连线的仰角；上游 <> 的臂并非 45°，斜率是
   结果量，不是输入量，故不写死角度）。
2. 紧贴排布：不再按格位平铺，也不缩放。部件按"列"定位——<> 的中柱是一列（宽
   2*seam、高 2*half、纵向 center±half），竖线与十字占这一列；chevron 的臂端面
   贴该列边缘、尖点朝外；两枚同向 chevron 之间没有列，后一枚的墨迹左缘直接等于
   前一枚的墨迹右缘。所有相接处间隙恒为 0。
3. 竖线：即 <> 中柱本身（400 档 hei 宽 84u、高 712u、y −28..684）。
4. 十字：<> 中柱作竖杠 + plus 本体的横杠（400 档宽 474u、厚 81u）；横杠纵向
   中心对齐中柱中心（整数坐标下允许 0.5u 取整）。
5. 居中：整枚字形在所占格数（2 格 1240u / 3 格 1860u）内按墨迹包围盒居中，
   两侧留白 = 格数宽度与墨迹宽度之差；advance 恒 620，原点在最后一格起点。
6. 轮廓拆分沿用上游族内惯例：hei 每枚 chevron 拆成上臂 + 下臂两条轮廓（分离
   轮廓，Argon 风格），song 合成单条 8 点轮廓（Xenon 风格）；十字同理（hei 两
   矩形、song 单条 12 点）。
7. 只写 glyf / hmtx / post / maxp 与 GSUB，不加 cmap；八枚之外的字形一个点都不动。
8. GSUB：plus 族三枚连字挂进 calt 链尾（type-6 链 → type-4 连字 → type-2 多形），
   结构照搬母版 ss03 的 less+hyphen+greater 三层链；既有 calt / liga / ss01–ss10
   的 lookup 一个都不改。

硬约束：15 枚母版（hei 6 档 + song 9 档）每枚的八枚字形轮廓点数必须完全一致，
否则 varLib 无法合并——本模块的每一枚字形都是定长点列，与字重无关。

入口两个：rebuild_ligatures(font, family, weight) 就地改造已加载的 TTFont、不负责
保存（构建管线与 Merger 结果共用一次落地）；normalize_master(path, ...) 是
load → rebuild_ligatures → 原地保存的薄包装。是否重跑由外层旁挂指纹戳判定。
"""

from __future__ import annotations

import math

from fontTools.otlLib.builder import (
    ChainContextSubstBuilder,
    ChainContextualRule,
    ChainContextualRuleset,
    buildLigatureSubstSubtable,
    buildLookup,
    buildMultipleSubstSubtable,
)
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

CELL = 620                  # 单格 advance；连字恒 620
CHEVRON = "less_greater"    # 唯一几何母版
WAIST_BAND = 0.15           # 腰口点搜索带宽（相对半高）
JOINT_PARTS = ("bar", "plus")   # 占满整列（宽 2*seam、高 2*half）的部件，列本体
FAMILIES = ("hei", "song")

# 字形 -> 自左至右的组件（组件数 = 占格数）；相接规则见 _layout
GLYPH_PLAN = {
    "bar_greater": ("bar", "greater"),
    "less_bar": ("less", "bar"),
    "less_bar_greater": ("less", "bar", "greater"),
    "greater_greater": ("greater", "greater"),
    "less_less": ("less", "less"),
    "plus_greater.liga": ("plus", "greater"),
    "less_plus.liga": ("less", "plus"),
    "less_plus_greater.liga": ("less", "plus", "greater"),
}

# 族内轮廓惯例：split=True 用分离轮廓（hei），False 用合并单轮廓（song）
SPLIT_CONTOURS = {"hei": True, "song": False}

# GSUB：plus 族三枚连字挂 calt，排布照搬母版 ss03 的三层链；长匹配在前
LIGATURE_FEATURE = "calt"
EMPTY_ADVANCE = "emptyAdvanceWidth"   # 上游占位字形：advance 620、无轮廓
MARK_FLAG = 8                         # LookupFlag.IgnoreMarks，与上游连字 lookup 一致
PLUS_LIGATURES = sorted(
    ((parts, name) for name, parts in GLYPH_PLAN.items() if "plus" in parts),
    key=lambda item: -len(item[0]),
)


def _points(glyf, name):
    """字形顶点表（简单字形专用）。"""
    if name not in glyf:
        raise RuntimeError(f"母版缺字形 {name}")
    glyph = glyf[name]
    if glyph.isComposite():
        raise RuntimeError(f"{name}: 复合字形，不作轮廓母版")
    coords, _ends, _flags = glyph.getCoordinates(glyf)
    pts = [(int(x), int(y)) for x, y in coords]
    if not pts:
        raise RuntimeError(f"{name}: 空轮廓")
    return pts


def _distance_to_line(point, a, b):
    """点到直线 ab 的垂距。"""
    px, py = point
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    if length == 0:
        raise RuntimeError("母版退化：端面与外缘重合")
    return abs(dx * (ay - py) - dy * (ax - px)) / length


def _chevron_params(glyf):
    """从 <> 归一化 chevron 几何：center/half/face/seam/arm/waist/end。"""
    pts = _points(glyf, CHEVRON)
    tip = max(x for x, _ in pts)
    face_ys = [y for x, y in pts if x == tip]
    if len(face_ys) < 2:
        raise RuntimeError(f"{CHEVRON}: 尖点端面点不足，判据失配")
    top = max(y for _, y in pts)
    bottom = min(y for _, y in pts)
    center = (top + bottom) / 2.0
    face_center = (max(face_ys) + min(face_ys)) / 2.0
    if abs(face_center - center) > 2:
        raise RuntimeError(f"{CHEVRON}: 端面中心 {face_center} 与 ink 中心 {center} 偏离，判据失配")
    rim = [x for x, y in pts if y in (top, bottom)]
    half = (top - bottom) / 2.0
    seam = (max(rim) - min(rim)) / 2.0
    band = WAIST_BAND * half
    waist_pts = sorted({(x, y) for x, y in pts
                       if x > 0.5 * tip and x != tip and abs(y - center) <= band})
    if len(waist_pts) != 2:
        raise RuntimeError(f"{CHEVRON}: 腰口点 {len(waist_pts)} 枚，期望 2，判据失配")
    upper = max(waist_pts, key=lambda p: p[1])
    lower = min(waist_pts, key=lambda p: p[1])
    if abs(upper[0] - lower[0]) > 3:
        raise RuntimeError(f"{CHEVRON}: 腰口两侧 x 不齐（{upper[0]} / {lower[0]}），判据失配")
    face_top, face_bottom = max(face_ys), min(face_ys)
    arm = _distance_to_line(upper, (seam, top), (tip, face_top))
    # 臂端面内侧角点：<> 里臂端面止于中缝的那一小段斜面（被缝帽盖住）。逐档实测——
    # 取「到上臂外缘垂距 ≈ 臂厚」的候选点，即真正落在内缘上的那个角点；按臂厚反推
    # 会得到另一条切角，臂端面暴露时（>> / <<）与 <> 不一致。
    outer = ((seam, top), (tip, face_top))
    ends = [(x, y) for x, y in pts if abs(x) <= seam and center < y < top]
    if not ends:
        raise RuntimeError(f"{CHEVRON}: 找不到臂端面内侧角点，判据失配")
    end = min(ends, key=lambda q: abs(_distance_to_line(q, *outer) - arm))
    if abs(_distance_to_line(end, *outer) - arm) > 2:
        raise RuntimeError(f"{CHEVRON}: 臂端面内侧角点 {end} 不在内缘上，判据失配")
    params = {
        "center": center,
        "half": half,
        "face": face_top - face_bottom,
        "seam": seam,
        "arm": arm,
        "waist": upper[1] - lower[1],
        "tip": tip,
        "end": end,
    }
    if not all(params[k] > 0 for k in ("half", "face", "seam", "arm")):
        raise RuntimeError(f"{CHEVRON}: 几何量非正 {params}")
    return params


def _cross_params(glyf):
    """从 plus 读出横杠矩形（竖杠改由 <> 中柱充当，竖杠矩形只作判据校验）。"""
    pts = _points(glyf, "plus")
    hx0, hx1 = min(x for x, _ in pts), max(x for x, _ in pts)
    vy0, vy1 = min(y for _, y in pts), max(y for _, y in pts)
    vx = [x for x, y in pts if y in (vy0, vy1)]
    hy = [y for x, y in pts if x in (hx0, hx1)]
    if len(vx) < 2 or len(hy) < 2:
        raise RuntimeError("plus: 横杠/竖杠端点缺失，判据失配")
    return {
        "hx0": hx0, "hx1": hx1, "hy0": min(hy), "hy1": max(hy),
        "center": (hx0 + hx1) / 2.0,
    }


def _mirror_y(points, center):
    return [(x, 2.0 * center - y) for x, y in points]


def _mirror_x(points):
    return [(-x, y) for x, y in points]


def _greater_contours(p, column, split):
    """右 chevron 的臂形：臂端面在 column+seam，尖点在 column+tip。

    臂端面两侧角点分别是 a_out（column+seam, center+half）与 end（<> 实测的臂端面
    内侧角点），故臂端面、臂厚、斜率、端面高都与同档 <> 一致。
    """
    center, half, face = p["center"], p["half"], p["face"]
    seam, arm, waist = p["seam"], p["arm"], p["waist"]
    tip = column + p["tip"]
    top_y, bottom_y = center + half, center - half
    a_out = (column + seam, top_y)
    t_top = (tip, center + face / 2.0)
    t_bot = (tip, center - face / 2.0)
    dx, dy = t_top[0] - a_out[0], t_top[1] - a_out[1]
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    nx, ny = uy, -ux                      # 指向 ink 内侧（臂的下方）的单位法向

    def inner(y):
        """上臂内缘（外缘平移 arm）上 y 处的点。"""
        ox, oy = a_out[0] + nx * arm, a_out[1] + ny * arm
        return (ox + ux * ((y - oy) / uy), y)

    waist_y = waist / 2.0
    w_top = inner(center + waist_y)
    a_in = (column + p["end"][0], p["end"][1])
    upper = [(w_top[0], center - waist_y), w_top, a_in, a_out, t_top, t_bot]
    lower = list(reversed(_mirror_y(upper, center)))
    if split:
        return [upper, lower]
    return [[a_out, t_top, t_bot, (column + seam, bottom_y),
             (a_in[0], 2.0 * center - a_in[1]), (w_top[0], center - waist_y),
             w_top, a_in]]


def _less_contours(p, column, split):
    """左 chevron：column 处的右 chevron 取 x 镜像，绕向后与上游同向。"""
    mirrored = [[(-x, y) for x, y in contour] for contour in _greater_contours(p, 0.0, split)]
    return [list(reversed([(x + column, y) for x, y in contour])) for contour in mirrored]


def _bar_contours(chevron, column):
    """竖线：即 <> 中柱本身——宽 2*seam、纵向 center±half。"""
    seam = chevron["seam"]
    bottom = chevron["center"] - chevron["half"]
    top = chevron["center"] + chevron["half"]
    return [[(column - seam, bottom), (column + seam, bottom),
             (column + seam, top), (column - seam, top)]]


def _cross_contours(p, chevron, column, split):
    """十字：<> 中柱作竖杠 + plus 本体横杠，横杠纵向中心对齐中柱中心。"""
    seam = chevron["seam"]
    bottom = chevron["center"] - chevron["half"]
    top = chevron["center"] + chevron["half"]
    shift = int(round(column - p["center"]))
    hx0, hx1 = p["hx0"] + shift, p["hx1"] + shift
    dy = int(round(chevron["center"] - (p["hy0"] + p["hy1"]) / 2.0))
    hy0, hy1 = p["hy0"] + dy, p["hy1"] + dy
    vx0, vx1 = column - seam, column + seam
    if split:
        return [
            [(hx0, hy1), (hx1, hy1), (hx1, hy0), (hx0, hy0)],
            [(vx1, top), (vx1, bottom), (vx0, bottom), (vx0, top)],
        ]
    return [[(hx0, hy0), (hx0, hy1), (vx0, hy1), (vx0, top), (vx1, top), (vx1, hy1),
             (hx1, hy1), (hx1, hy0), (vx1, hy0), (vx1, bottom), (vx0, bottom), (vx0, hy0)]]


def _extent(contours):
    """轮廓集合的墨迹 x 范围；按落盘取整后的坐标算，间隙才可实测为 0。"""
    xs = [int(round(x)) for contour in contours for x, _ in contour]
    return min(xs), max(xs)


def _shift(contours, dx):
    return [[(x + dx, y) for x, y in contour] for contour in contours]


def _part_contours(part, chevron, cross, split, column):
    if part == "greater":
        return _greater_contours(chevron, column, split)
    if part == "less":
        return _less_contours(chevron, column, split)
    if part == "bar":
        return _bar_contours(chevron, column)
    if part == "plus":
        return _cross_contours(cross, chevron, column, split)
    raise ValueError(f"未知组件 {part}")


def _layout(parts, chevron, cross, split):
    """按列紧贴排布组件，返回全部轮廓（未居中）。

    相接规则：竖线与十字占满整列，相邻 chevron 的臂端面贴该列边缘（共享列心）；
    两枚同向 chevron 之间没有列，后一枚的墨迹左缘直接等于前一枚的墨迹右缘。
    """
    contours, columns, right = [], [], None
    for index, part in enumerate(parts):
        shares = index > 0 and (part in JOINT_PARTS or parts[index - 1] in JOINT_PARTS)
        if index == 0:
            column = 0.0
        elif shares:
            column = columns[-1]
        else:
            probe = _part_contours(part, chevron, cross, split, 0.0)
            column = right - _extent(probe)[0]
        piece = _part_contours(part, chevron, cross, split, column)
        lo, hi = _extent(piece)
        if index > 0 and not shares and lo != right:
            piece = _shift(piece, right - lo)   # 取整补偿：相接间隙恰为 0
            lo, hi = right, hi + right - lo
        columns.append(column)
        right = hi
        contours.extend(piece)
    return contours


def _center(contours, count):
    """整枚字形在所占格数内按墨迹包围盒居中。

    原点在最后一格的起点，count 格覆盖 [-(count-1)*CELL, CELL]，故格心是
    -(count-2)*CELL/2（2 格为 0，3 格为 -310）；advance 恒 620。
    """
    lo, hi = _extent(contours)
    dx = int(round(-(count - 2) * CELL / 2.0 - (lo + hi) / 2.0))
    return _shift(contours, dx)


def _build_glyph(contours):
    """轮廓 -> 简单字形；返回 (glyph, lsb)。"""
    pen = TTGlyphPen(None)
    xs = []
    for contour in contours:
        pts = [(int(round(x)), int(round(y))) for x, y in contour]
        xs.extend(x for x, _ in pts)
        pen.moveTo(pts[0])
        for point in pts[1:]:
            pen.lineTo(point)
        pen.closePath()
    if not xs:
        raise RuntimeError("空轮廓")
    return pen.glyph(), min(xs)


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


def _install(font, name, glyph, lsb):
    """写回 glyf / hmtx / post / maxp；已有字形原位替换，新字形追加到字序末尾。"""
    glyf, hmtx = font["glyf"], font["hmtx"]
    order = list(font.getGlyphOrder())
    if name not in glyf.glyphs:
        order.append(name)
        font.setGlyphOrder(order)
        glyf.glyphOrder = order
    glyf[name] = glyph
    hmtx.metrics[name] = (CELL, int(lsb))
    font["maxp"].numGlyphs = len(font.getGlyphOrder())


def _inject_calt_ligatures(font):
    """把 plus 族三枚连字挂到 calt 链尾，三层结构与母版 ss03 一致：

    1. type-6 ChainContextSubst：上下文分别 plus+greater、less+plus、
       less+plus+greater，命中后在第 0 位调用 type-4 连字 lookup；
    2. type-4 LigatureSubst：三串各合成一枚连字，less 的 LigatureSet 内两连与
       三连并存，长匹配优先；
    3. type-2 MultipleSubst：连字展开成 emptyAdvanceWidth 打头的 n 字形，占 n 格
       而不是 1 格。三个 lookup 一并追加到 calt 的 lookup 链尾，排布与母版 ss03
       的「链 lookup → 连字 lookup → 多形 lookup」同序。
    """
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup
    ligature = buildLookup(
        [buildLigatureSubstSubtable({tuple(parts): name for parts, name in PLUS_LIGATURES})],
        flags=MARK_FLAG, table="GSUB",
    )
    multiple = buildLookup(
        [buildMultipleSubstSubtable({
            name: [EMPTY_ADVANCE] * (len(parts) - 1) + [name]
            for parts, name in PLUS_LIGATURES})],
        flags=MARK_FLAG, table="GSUB",
    )
    ligature.lookup_index = len(lookups)
    multiple.lookup_index = len(lookups) + 1
    builder = ChainContextSubstBuilder(font, "ligature_chevron")
    rules = ChainContextualRuleset()
    for parts, _name in PLUS_LIGATURES:
        rules.addRule(ChainContextualRule(
            [], [[parts[0]]] + [[glyph] for glyph in parts[1:]], [], [[ligature]]))
    chain = buildLookup([builder.buildFormat1Subtable(rules, chaining=True)],
                        flags=MARK_FLAG, table="GSUB")
    chain.lookup_index = len(lookups) + 2
    lookups.extend([ligature, multiple, chain])
    gsub.LookupList.LookupCount = len(lookups)
    indices = [chain.lookup_index, ligature.lookup_index, multiple.lookup_index]
    seen = set()
    for record in gsub.FeatureList.FeatureRecord:
        if record.FeatureTag != LIGATURE_FEATURE or id(record.Feature) in seen:
            continue
        seen.add(id(record.Feature))
        record.Feature.LookupListIndex.extend(indices)
        record.Feature.LookupCount = len(record.Feature.LookupListIndex)
    return {"feature": LIGATURE_FEATURE, "lookups": indices}


def rebuild_ligatures(font, family, weight):
    """就地重画八枚连字轮廓并注入 calt，返回逐字汇报；不负责保存。"""
    if family not in FAMILIES:
        raise ValueError(f"未知族: {family}")
    split = SPLIT_CONTOURS[family]
    glyf = font["glyf"]
    chevron = _chevron_params(glyf)
    cross = _cross_params(glyf)
    report = {}
    for name, parts in GLYPH_PLAN.items():
        contours = _center(_layout(parts, chevron, cross, split), len(parts))
        glyph, lsb = _build_glyph(contours)
        _install(font, name, glyph, lsb)
        lo, hi = _extent(contours)
        report[name] = f"{glyph.numberOfContours}c/{len(glyph.coordinates)}p w={hi - lo}"
    _fix_post_names(font)
    layout = _inject_calt_ligatures(font)
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    return {
        "family": family,
        "weight": weight,
        "chevron": {k: (round(v, 1) if isinstance(v, float) else v)
                    for k, v in chevron.items()},
        "glyphs": report,
        "calt": layout,
    }


def normalize_master(path, family, weight):
    """薄包装：load → rebuild_ligatures → 原地保存，返回逐字汇报。"""
    font = TTFont(str(path))
    report = rebuild_ligatures(font, family, weight)
    font.save(str(path))
    return report

