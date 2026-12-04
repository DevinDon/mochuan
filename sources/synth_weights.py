#!/usr/bin/env python3
"""Fill the clamped weight endpoints with linearly extrapolated masters.

Monaspace Argon / Xenon ship 200-800, and Noto Serif SC starts at 200.  The old pipeline reused the nearest endpoint, which made
100/200 and 800/900 look identical to 300 and 700.  This pass keeps those
designed parts of the axis, but replaces only the reused endpoints with
outlines extrapolated from the two nearest real masters.

The output is still a normal static master: same glyph order, same component
structure, same OpenType layout.  It is then rebuilt through varLib, so the
delivery remains one variable font with a continuous wght axis.
"""
from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

from fontTools.designspaceLib import (
    AxisDescriptor,
    DesignSpaceDocument,
    SourceDescriptor,
)
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib import build
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = ROOT / "targets" / "cache"

# 每个家族只声明一次：输出轴上的真实母版、被夹住的端点、外推所用的两档。
# whole=True 表示整个字体都复用邻档（宋体 100 连中文都来自 200）；
# 否则只替换「和邻档轮廓完全相同」的字形，保住真正设计过的另一端。
CONFIG = {
    "hei": {
        "family": "Mochuan Hei",
        "family_cn": "墨川黑",
        "slug": "MochuanHei",
        "vendor": "MCH",
        "master": "MochuanHei-master.ttf",
        "weights": [100, 300, 400, 500, 700, 900],
        "styles": [
            ("Thin", 100), ("ExtraLight", 200), ("Light", 300),
            ("Regular", 400), ("Medium", 500), ("SemiBold", 600),
            ("Bold", 700), ("ExtraBold", 800), ("Heavy", 900),
        ],
        "endpoints": {
            100: {"neighbor": 300, "a": 300, "b": 500},
            900: {"neighbor": 700, "a": 500, "b": 700},
        },
    },
    "song": {
        "family": "Mochuan Song",
        "family_cn": "墨川宋",
        "slug": "MochuanSong",
        "vendor": "MCS",
        "master": "MochuanSong-master.ttf",
        "weights": [100, 200, 300, 400, 500, 600, 700, 800, 900],
        "styles": [
            ("Thin", 100), ("ExtraLight", 200), ("Light", 300),
            ("Regular", 400), ("Medium", 500), ("SemiBold", 600),
            ("Bold", 700), ("ExtraBold", 800), ("Heavy", 900),
        ],
        "endpoints": {
            # 100 与 200 完全同形，两端一起外推，中文也补出真正的细体。
            100: {"neighbor": 200, "a": 200, "b": 300, "whole": True},
            # 900 的中文是真实设计，只补仍是 800 轮廓的西文与符号。
            900: {"neighbor": 800, "a": 700, "b": 800},
        },
    },
}


def log(*args):
    print(*args, flush=True)


def _lerp(a, b, t):
    return a + (b - a) * t


# 端点挡与邻档「几乎同形」的判定阈值。被夹住复用的端点经 varLib 重建后，
# 两点间只剩亚单位（<1）的取整误差；真实设计的两档差异远大于此（十几个单位）。
SAME_TOL = 1.5


def _close(a, b):
    return abs(a - b) <= SAME_TOL


def _same_outline(g1, g2):
    """两个字形是否几乎一致（含亚像素容差），用于找出被夹住复用的端点。"""
    if g1.numberOfContours != g2.numberOfContours:
        return False
    if g1.numberOfContours == 0:
        return True
    if g1.isComposite() != g2.isComposite():
        return False
    if g1.isComposite():
        if len(g1.components) != len(g2.components):
            return False
        for c1, c2 in zip(g1.components, g2.components):
            if c1.glyphName != c2.glyphName:
                return False
            if not (_close(c1.x, c2.x) and _close(c1.y, c2.y)):
                return False
            t1 = c1.getComponentInfo()[1]
            t2 = c2.getComponentInfo()[1]
            if any(not _close(p, q) for p, q in zip(t1, t2)):
                return False
        return True
    if list(g1.endPtsOfContours) != list(g2.endPtsOfContours):
        return False
    return all(
        _close(p[0], q[0]) and _close(p[1], q[1])
        for p, q in zip(g1.coordinates, g2.coordinates)
    )


def _endpoint_glyphs(endpoint_path, neighbor_path, whole=False):
    font = TTFont(endpoint_path)
    order = font.getGlyphOrder()
    if whole:
        return set(order)
    neighbor = TTFont(neighbor_path)
    ep, nb = font["glyf"], neighbor["glyf"]
    only = {name for name in order if _same_outline(ep[name], nb[name])}
    log(f"[synth] {Path(endpoint_path).name}: {len(only)}/{len(order)} glyphs reused from neighbor")
    return only


def synthesize(template_path, a_path, b_path, w1, w2, wt, out_path, only=None):
    """以 template 为壳，把 only 里的字形沿 a→b 的直线外推到 wt。"""
    template = TTFont(template_path)
    a = TTFont(a_path)
    b = TTFont(b_path)
    tf, af, bf = template["glyf"], a["glyf"], b["glyf"]
    th, ah, bh = template["hmtx"], a["hmtx"], b["hmtx"]
    order = template.getGlyphOrder()
    selected = set(order) if only is None else set(only)
    t = (wt - w1) / (w2 - w1)
    changed = 0

    for name in order:
        if name not in selected:
            continue
        gt, ga, gb = tf[name], af[name], bf[name]
        if (
            gt.numberOfContours != ga.numberOfContours
            or ga.numberOfContours != gb.numberOfContours
        ):
            raise SystemExit(f"{name}: 轮廓拓扑不一致，无法外推")

        if gt.numberOfContours == 0:
            pass
        elif gt.isComposite():
            if not (ga.isComposite() and gb.isComposite()):
                raise SystemExit(f"{name}: 复合字形类型不一致")
            if not (len(gt.components) == len(ga.components) == len(gb.components)):
                raise SystemExit(f"{name}: 复合部件数量不一致")
            for ct, ca, cb in zip(gt.components, ga.components, gb.components):
                if not (ct.glyphName == ca.glyphName == cb.glyphName):
                    raise SystemExit(f"{name}: 复合部件引用不一致")
                _, ta = ca.getComponentInfo()
                _, tb = cb.getComponentInfo()
                vals = [_lerp(ta[i], tb[i], t) for i in range(6)]
                ct.x = int(round(vals[4]))
                ct.y = int(round(vals[5]))
                if (
                    abs(vals[0] - 1) > 1e-6 or abs(vals[1]) > 1e-6
                    or abs(vals[2]) > 1e-6 or abs(vals[3] - 1) > 1e-6
                ):
                    ct.transform = [[vals[0], vals[1]], [vals[2], vals[3]]]
                elif hasattr(ct, "transform"):
                    del ct.transform
            gt.recalcBounds(tf)
        else:
            if ga.isComposite() or gb.isComposite():
                raise SystemExit(f"{name}: 简单/复合字形不一致")
            ca, cb = ga.coordinates, gb.coordinates
            if len(ca) != len(cb) or len(gt.coordinates) != len(ca):
                raise SystemExit(f"{name}: 简单字形点数不一致")
            gt.coordinates = GlyphCoordinates([
                (int(round(_lerp(x1, x2, t))), int(round(_lerp(y1, y2, t))))
                for (x1, y1), (x2, y2) in zip(ca, cb)
            ])
            gt.recalcBounds(tf)

        a_adv, a_lsb = ah[name]
        b_adv, b_lsb = bh[name]
        adv = int(round(_lerp(a_adv, b_adv, t)))
        lsb = (
            int(round(_lerp(a_lsb, b_lsb, t)))
            if gt.numberOfContours == 0
            else gt.xMin
        )
        th[name] = (adv, lsb)
        changed += 1

    template["OS/2"].usWeightClass = wt
    for tag in ("STAT", "DSIG"):
        if tag in template:
            del template[tag]
    template.save(out_path)
    log(f"[synth] {Path(out_path).name}: {changed} glyphs, target wght {wt}")


def _instantiate(vf, weight, out_path):
    font = TTFont(vf)
    instantiateVariableFont(font, {"wght": weight}, updateFontNames=False, inplace=True)
    assert "fvar" not in font and "gvar" not in font, f"{weight} 档没有实例化"
    for tag in ("STAT", "DSIG"):
        if tag in font:
            del font[tag]
    font.save(out_path)


def refine_vf(vf, family):
    """把现有 VF 的端点补成独立轮廓，再用 varLib 重建并返回新 VF。"""
    cfg = CONFIG[family]
    with tempfile.TemporaryDirectory(prefix=f"mochuan-{family}-refine-") as tmp:
        tmp = Path(tmp)
        base = tmp / "base.ttf"
        vf.save(base)

        statics = {}
        for w in cfg["weights"]:
            path = tmp / f"w{w}.ttf"
            _instantiate(base, w, path)
            statics[w] = path
        log(f"[synth] {cfg['family']}: instantiated {len(statics)} masters")

        sources = dict(statics)
        for w, ep in cfg["endpoints"].items():
            only = _endpoint_glyphs(
                statics[w], statics[ep["neighbor"]], whole=ep.get("whole", False)
            )
            out = tmp / f"w{w}-synth.ttf"
            synthesize(
                statics[w], statics[ep["a"]], statics[ep["b"]],
                ep["a"], ep["b"], w, out, only=only,
            )
            sources[w] = out

        doc = DesignSpaceDocument()
        doc.axes.append(
            AxisDescriptor(tag="wght", name="Weight", minimum=100, maximum=900, default=400)
        )
        for w in cfg["weights"]:
            doc.sources.append(
                SourceDescriptor(
                    filename=str(sources[w]),
                    name=f"{cfg['family']} {w}",
                    location={"Weight": float(w)},
                )
            )
        ds_path = tmp / f"{cfg['slug']}.designspace"
        doc.write(ds_path)
        refined, *_ = build(str(ds_path))
        log(f"[synth] {cfg['family']}: rebuilt VF from {len(cfg['weights'])} masters")
        return refined


def _report_endpoints(path, family):
    """打印端点与邻档的画布差异，确认不是仍然复用的同一套轮廓。"""
    from fontTools.pens.boundsPen import BoundsPen

    font = TTFont(path)
    cmap = font.getBestCmap()
    probes = [(ch, cmap[ord(ch)]) for ch in ("A", "g", "0", "永") if ord(ch) in cmap]
    cache = {}

    def at(wght):
        if wght not in cache:
            f = TTFont(path)
            instantiateVariableFont(f, {"wght": wght}, updateFontNames=False, inplace=True)
            cache[wght] = (f.getGlyphSet(), f["hmtx"])
        return cache[wght]

    def bbox(name, wght):
        glyph_set, hmtx = at(wght)
        pen = BoundsPen(glyph_set)
        glyph_set[name].draw(pen)
        return pen.bounds, hmtx[name][0]

    report = {}
    pairs = [(100, 300), (200, 300), (700, 800), (800, 900)]
    for ch, name in probes:
        report[ch] = {}
        for a, b in pairs:
            ba, aa = bbox(name, a)
            bb, ab = bbox(name, b)
            report[ch][f"{a}-{b}"] = {
                "bboxDifferent": ba != bb,
                "advance": [aa, ab],
            }
    return report


def main():
    parser = argparse.ArgumentParser(description="补齐墨川字体两端外推母版")
    parser.add_argument("family", choices=sorted(CONFIG))
    parser.add_argument("--input", help="已有母版 VF，默认 targets/cache/<family>/Mochuan*-master.ttf")
    parser.add_argument("--no-export", action="store_true", help="只重写母版，不导出 targets")
    args = parser.parse_args()

    cfg = CONFIG[args.family]
    master = Path(args.input) if args.input else BUILD / args.family / cfg["master"]
    if not master.exists():
        raise SystemExit(f"找不到母版: {master}")

    backup = master.with_name(master.stem + ".pre-refine.ttf")
    if not backup.exists():
        shutil.copy2(master, backup)
        log(f"[synth] backup -> {backup.name}")

    refined = refine_vf(TTFont(master), args.family)

    import cache_fingerprint
    import export_fonts

    export_fonts.apply_names(
        refined,
        cfg["family"],
        export_fonts.VERSION,
        f"Copyright 2026 Mochuan Project Authors.",
        cfg["family_cn"],
        "Mochuan Project Authors",
        styles=cfg["styles"],
        vendor=cfg["vendor"],
    )
    refined.save(master)
    log(f"[synth] refined master -> {master.name}")
    log(f"[synth] endpoint probes: {_report_endpoints(master, args.family)}")

    if not args.no_export:
        ligatures, lig_feats, layout_feats = _ligature_config(args.family, master)
        export_fonts.export(
            str(master),
            cfg["family"],
            cfg["slug"],
            extra_text=export_fonts.SAMPLE_TEXT,
            family_cn=cfg["family_cn"],
            publisher="Mochuan Project Authors",
            styles=cfg["styles"],
            vendor=cfg["vendor"],
            ligatures=ligatures,
            ligature_features=lig_feats,
            layout_features=layout_feats,
        )
        # 与构建第 6 步同口径落戳：刚导出的 7 个交付文件就是最新，
        # 下次 build.sh hei/all 的第 6 步直接 skip，不再冗余重导一遍。
        inputs, sources, salt, stamp = export_fonts.export_fingerprint(
            cfg["slug"], str(master), layout_feats, lig_feats,
            export_fonts.SAMPLE_TEXT,
        )
        cache_fingerprint.write_stamp(
            export_fonts.delivery_files(cfg["slug"])[0], inputs, sources, salt,
            stamp=stamp,
        )
        log(f"[synth] export stamp -> {Path(stamp).name}")

    log("[synth] 母版已精修：后续改源码或上游资产会触发重建，覆盖本次精修结果")


def _ligature_config(family, master):
    # 黑体改用 Monaspace Argon、宋体用 Monaspace Xenon，两族的编程连字都分布在
    # liga + ss01-ss10，导出配置完全相同。
    import export_fonts
    seqs = ["->", "=>", "==", "!=", "<=", ">=", "::", "...", "//", "|>",
            "<->", "<=>", "===", "!==", "-->", "<==",
            "+>", "<+", "<+>"]
    feats = {"calt": 1, "liga": 1, **{f"ss{i:02d}": 1 for i in range(1, 11)}}
    layout = "calt,liga,ccmp,locl,dlig,rlig,clig," + ",".join(
        f"ss{i:02d}" for i in range(1, 11)
    )
    live = export_fonts.verify_ligatures(str(master), seqs, feats)
    return tuple(k for k, v in live.items() if v), feats, layout


if __name__ == "__main__":
    main()
