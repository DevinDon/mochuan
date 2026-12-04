#!/usr/bin/env python3
"""以 <>（less_greater）为唯一几何母版，重画 bar 族与 plus 族连字轮廓。

施工判据（用户定案 G2 + H2；uPM 1000，单格 620u，advance 恒 620）：

1. 母版：每档母版自带的 <>（less_greater）。chevron 的几何不是常数，逐档从该
   字形归一化读出四个量——竖直端面高 face、臂厚 arm、中缝宽 seam（<> 中柱半宽）、
   腰口高 waist，加上端面中心 center 与半高 half，并由此确定臂的斜率
   （center+half 与端面顶角连线的仰角；上游 <> 的臂并非 45°，斜率是结果量，
   不是输入量，故不写死角度）。
2. 格位：字形原点在最后一格的起点，单格 620u。chevron 落在自己那一格里，
   尖点距该格外缘 TIP_INSET（75u）；中格放竖线（bar 族）或十字（plus 族），
   居中于该格。
3. 竖线：宽 = <> 该档中缝宽（400 档 hei 84u），高取同档 bar 字形 ink 范围。
4. 十字：取 plus 本体尺寸（400 档 481 高 × 474 宽），逐档按同档 plus 实测矩形，
   纵向位置原样沿用 plus（不加高、不改中柱）。
5. 轮廓拆分沿用上游族内惯例：hei 每枚 chevron 拆成两只臂形 + 两块缝帽（分离
   轮廓，Argon 风格），song 合成单条轮廓（Xenon 风格）；十字同理（hei 两矩形、
   song 单条 12 点）。
6. 只写 glyf / hmtx / post / maxp 与 GSUB，不加 cmap；八枚之外的字形一个点都不动。
7. GSUB：plus 族三枚连字挂进 calt 链尾（type-6 链 → type-4 连字 → type-2 多形），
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
TIP_INSET = 75              # 尖点距所在格外缘的内缩量（3 格连字总宽因此恰为 1710u）
CHEVRON = "less_greater"    # 唯一几何母版
WAIST_BAND = 0.15           # 腰口点搜索带宽（相对半高）
FAMILIES = ("hei", "song")

# 字形 -> 自左至右的组件（组件数 = 占格数）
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
    """从 <> 归一化 chevron 几何：center/half/face/seam/arm/waist。"""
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
    params = {
        "center": center,
        "half": half,
        "face": face_top - face_bottom,
        "seam": seam,
        "arm": arm,
        "waist": upper[1] - lower[1],
        "tip": tip,
    }
    if not all(params[k] > 0 for k in ("half", "face", "seam", "arm")):
        raise RuntimeError(f"{CHEVRON}: 几何量非正 {params}")
    return params


def _cross_params(glyf):
    """从 plus 读出横杠 / 竖杠两组矩形（hei 两矩形、song 单轮廓同解）。"""
    pts = _points(glyf, "plus")
    hx0, hx1 = min(x for x, _ in pts), max(x for x, _ in pts)
    vy0, vy1 = min(y for _, y in pts), max(y for _, y in pts)
    vx = [x for x, y in pts if y in (vy0, vy1)]
    hy = [y for x, y in pts if x in (hx0, hx1)]
    if len(vx) < 2 or len(hy) < 2:
        raise RuntimeError("plus: 横杠/竖杠端点缺失，判据失配")
    return {
        "hx0": hx0, "hx1": hx1, "hy0": min(hy), "hy1": max(hy),
        "vx0": min(vx), "vx1": max(vx), "vy0": vy0, "vy1": vy1,
        "center": (hx0 + hx1) / 2.0,
    }


def _bar_params(glyf):
    """竖线：纵向沿用同档 bar 字形，横向取 <> 中缝宽。"""
    pts = _points(glyf, "bar")
    return {"y0": min(y for _, y in pts), "y1": max(y for _, y in pts)}


def _mirror_y(points, center):
    return [(x, 2.0 * center - y) for x, y in points]


def _mirror_x(points):
    return [(-x, y) for x, y in points]


def _greater_contours(p, tip_x, split):
    """右 chevron 的轮廓（局部缝在 x=0、尖点在 <> 的 p['tip']，再整体平移到 tip_x）。"""
    center, half, face = p["center"], p["half"], p["face"]
    seam, arm, waist = p["seam"], p["arm"], p["waist"]
    top_y, bottom_y = center + half, center - half
    a_out = (seam, top_y)
    t_top = (p["tip"], center + face / 2.0)
    t_bot = (p["tip"], center - face / 2.0)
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
    a_in = inner(top_y - arm)             # 内缘止于缝帽下沿，臂身保持与 <> 同厚
    upper = [(w_top[0], center - waist_y), w_top, a_in, a_out, t_top, t_bot]
    lower = list(reversed(_mirror_y(upper, center)))
    cap_top = [(-seam, top_y), (seam, top_y), (seam, top_y - arm), (-seam, top_y - arm)]
    cap_bottom = list(reversed(_mirror_y(cap_top, center)))
    if split:
        contours = [cap_top, upper, lower, cap_bottom]
    else:
        contours = [[
            (-seam, top_y), (seam, top_y), t_top, t_bot, (seam, bottom_y), (-seam, bottom_y),
            (-seam, bottom_y + arm), (a_in[0], 2.0 * center - a_in[1]),
            (w_top[0], center - waist_y), w_top, a_in, (-seam, top_y - arm),
        ]]
    shift = tip_x - p["tip"]
    return [[(x + shift, y) for x, y in contour] for contour in contours]


def _less_contours(p, tip_x, split):
    """左 chevron：右 chevron 的 x 镜像并绕向后保持与上游同向绕。"""
    mirrored = [[(-x, y) for x, y in contour] for contour in _greater_contours(p, p["tip"], split)]
    shift = tip_x + p["tip"]
    return [list(reversed([(x + shift, y) for x, y in contour])) for contour in mirrored]


def _bar_contours(p, chevron, center_x):
    """竖线：网格居中，宽取 <> 中缝宽。"""
    seam = chevron["seam"]
    return [[(center_x - seam, p["y0"]), (center_x + seam, p["y0"]),
             (center_x + seam, p["y1"]), (center_x - seam, p["y1"])]]


def _cross_contours(p, center_x, split):
    """十字：plus 本体，横向平移到网格中心，纵向原样。"""
    shift = int(round(center_x - p["center"]))
    hx0, hx1 = p["hx0"] + shift, p["hx1"] + shift
    vx0, vx1 = p["vx0"] + shift, p["vx1"] + shift
    hy0, hy1, vy0, vy1 = p["hy0"], p["hy1"], p["vy0"], p["vy1"]
    if split:
        return [
            [(hx0, hy1), (hx1, hy1), (hx1, hy0), (hx0, hy0)],
            [(vx1, vy1), (vx1, vy0), (vx0, vy0), (vx0, vy1)],
        ]
    return [[(hx0, hy0), (hx0, hy1), (vx0, hy1), (vx0, vy1), (vx1, vy1), (vx1, hy1),
             (hx1, hy1), (hx1, hy0), (vx1, hy0), (vx1, vy0), (vx0, vy0), (vx0, hy0)]]


def _cell_bounds(index, count):
    """组件格位：最后一格的起点为原点。返回 (left, right)。"""
    left = (index - count + 1) * CELL
    return left, left + CELL


def _layout(glyph_name, parts, chevron, cross, bar, split):
    count = len(parts)
    contours = []
    for index, part in enumerate(parts):
        left, right = _cell_bounds(index, count)
        if part == "greater":
            contours += _greater_contours(chevron, right - TIP_INSET, split)
        elif part == "less":
            contours += _less_contours(chevron, left + TIP_INSET, split)
        elif part == "bar":
            contours += _bar_contours(bar, chevron, (left + right) / 2.0)
        elif part == "plus":
            contours += _cross_contours(cross, (left + right) / 2.0, split)
        else:
            raise ValueError(f"{glyph_name}: 未知组件 {part}")
    return contours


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
    bar = _bar_params(glyf)
    report = {}
    for name, parts in GLYPH_PLAN.items():
        contours = _layout(name, parts, chevron, cross, bar, split)
        glyph, lsb = _build_glyph(contours)
        _install(font, name, glyph, lsb)
        report[name] = f"{glyph.numberOfContours}c/{len(glyph.coordinates)}p"
    _fix_post_names(font)
    layout = _inject_calt_ligatures(font)
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    return {
        "family": family,
        "weight": weight,
        "chevron": {k: round(v, 1) for k, v in chevron.items()},
        "glyphs": report,
        "calt": layout,
    }


def normalize_master(path, family, weight):
    """薄包装：load → rebuild_ligatures → 原地保存，返回逐字汇报。"""
    font = TTFont(str(path))
    report = rebuild_ligatures(font, family, weight)
    font.save(str(path))
    return report

