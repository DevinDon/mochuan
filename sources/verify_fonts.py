#!/usr/bin/env python3
"""构建产物验收：字重轴、命名实例、GB2312 覆盖、连字与交付文件齐全性。

只读检查，不修改字体。用法：
    cd <仓库根>
    python3 sources/verify_fonts.py

任一检查失败返回非零退出码，适合放进发布前检查。
"""
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

import export_fonts
import normalize_glyphs

ROOT = Path(__file__).resolve().parent.parent
TARGETS = ROOT / "targets"
DELIVERABLE_SUFFIXES = (".ttf", ".otf", ".woff2",
                        "-subset.ttf", "-subset.otf", "-subset.woff2", ".css")


def target_file(slug, suffix):
    dir_name, base = export_fonts.FAMILY_TARGETS[slug]
    return TARGETS / dir_name / f"{base}{suffix}"


CASES = [
    {
        "name": "Mochuan Hei",
        "slug": "MochuanHei",
        "master": ROOT / "targets" / "cache" / "hei" / "MochuanHei-master.ttf",
        "web": target_file("MochuanHei", "-subset.ttf"),
        "cell": normalize_glyphs.HEI_CELL,
        "styles": 9,
        # 黑体与宋体同源 Monaspace 家族，编程连字都在 liga + ss01-ss10；
        # 末尾三组是 ligature_chevron.py 新增的 plus 族自定义连字（挂 calt）。
        "ligatures": ("->", "=>", "==", "!=", "<=", ">=", "::", "...",
                      "//", "|>", "<->", "<=>", "===", "!==", "-->", "<==",
                      "+>", "<+", "<+>"),
        "features": {"calt": 1, "liga": 1,
                     **{f"ss{i:02d}": 1 for i in range(1, 11)}},
    },
    {
        "name": "Mochuan Song",
        "slug": "MochuanSong",
        "master": ROOT / "targets" / "cache" / "song" / "MochuanSong-master.ttf",
        "web": target_file("MochuanSong", "-subset.ttf"),
        "cell": normalize_glyphs.SONG_CELL,
        "styles": 9,
        "ligatures": ("->", "=>", "==", "!=", "<=", ">=", "::", "...",
                      "//", "|>", "<->", "<=>", "===", "!==", "-->", "<==",
                      "+>", "<+", "<+>"),
        "features": {"calt": 1, "liga": 1,
                     **{f"ss{i:02d}": 1 for i in range(1, 11)}},
    },
]


def check_axis(font, path, errors):
    if "fvar" not in font:
        errors.append(f"{path}: 没有 fvar")
        return
    axis = next((a for a in font["fvar"].axes if a.axisTag == "wght"), None)
    if not axis:
        errors.append(f"{path}: 没有 wght 轴")
        return
    got = (axis.minValue, axis.maxValue, axis.defaultValue)
    if got != (100, 900, 400):
        errors.append(f"{path}: 字重轴 {got}，期望 (100, 900, 400)")


def check_static_subset(font, path, errors):
    """Web 子集应固定为 400 单档静态字体，不能带可变轴。"""
    if "fvar" in font or "gvar" in font:
        errors.append(f"{path}: 前端子集应为静态字体，但仍有可变表")
    weight = font["OS/2"].usWeightClass if "OS/2" in font else None
    print(f"   子集字重   static {weight}")
    if weight != export_fonts.SUBSET_WEIGHT:
        errors.append(f"{path}: 子集字重 {weight}，期望 {export_fonts.SUBSET_WEIGHT}")


def check_coverage(font, path, chars, label, errors):
    cmap = font.getBestCmap()
    missing = [ch for ch in chars if ord(ch) not in cmap]
    print(f"   {label:10} {len(chars) - len(missing):5}/{len(chars)}")
    if missing:
        errors.append(f"{path}: {label} 缺 {len(missing)} 字，例如 {''.join(missing[:8])}")


def _deltas(item):
    return list(item.DeltaSet if hasattr(item, "DeltaSet") else item)


def check_specials(font, path, cell, errors):
    """The 87 TUI symbols must exist, occupy one cell, and never vary width."""
    targets = normalize_glyphs.TARGET_CODEPOINTS
    cmap = font.getBestCmap()
    missing = [cp for cp in targets if cp not in cmap]
    wrong = [(cp, font["hmtx"].metrics[cmap[cp]][0])
             for cp in targets if cp in cmap
             and font["hmtx"].metrics[cmap[cp]][0] != cell]
    color = [tag for tag in ("COLR", "CPAL", "CBDT", "sbix", "SVG ")
             if tag in font]

    varying = []
    if "HVAR" in font:
        hvar = font["HVAR"].table
        mapping = hvar.AdvWidthMap.mapping if hvar.AdvWidthMap is not None else None
        for cp in targets:
            name = cmap.get(cp)
            if not name:
                continue
            if mapping is None:
                idx = font.getGlyphID(name)
            elif name in mapping:
                idx = mapping[name]
            else:
                continue  # no width map entry -> default advance, no delta
            for vardata in hvar.VarStore.VarData:
                if idx < len(vardata.Item) and any(_deltas(vardata.Item[idx])):
                    varying.append((cp, _deltas(vardata.Item[idx])))
                    break

    print(f"   符号单宽   {len(targets) - len(missing):5}/{len(targets)}  cell={cell}")
    if missing:
        errors.append(f"{path}: 符号缺 {len(missing)} 个，例如 "
                      f"{', '.join(f'U+{cp:04X}' for cp in missing[:8])}")
    if wrong:
        errors.append(f"{path}: 符号宽度不是 {cell}: "
                      f"{', '.join(f'U+{cp:04X}={adv}' for cp, adv in wrong[:8])}")
    if varying:
        errors.append(f"{path}: HVAR 仍有符号宽度变化: "
                      f"{', '.join(f'U+{cp:04X}' for cp, _ in varying[:8])}")
    if color:
        errors.append(f"{path}: 含彩色/位图字形表 {color}")


def check_case(case, errors):
    print(f"\n[{case['name']}]")
    master, web = case["master"], case["web"]

    for path in (master, web):
        if not path.exists():
            errors.append(f"缺少文件: {path}")

    if master.exists():
        font = TTFont(master)
        check_axis(font, master, errors)
        count = len(font["fvar"].instances) if "fvar" in font else 0
        print(f"   master     {master.name}  glyphs={font['maxp'].numGlyphs}  "
              f"instances={count}")
        if count != case["styles"]:
            errors.append(f"{master}: 命名实例 {count}，期望 {case['styles']}")
        check_coverage(font, master, export_fonts.gb2312_full_chars(),
                       "GB2312 全量", errors)
        check_specials(font, master, case["cell"], errors)
        variation = export_fonts.weight_variation(font)
        print(f"   字重变化   {variation}")
        if not all(variation.values()):
            errors.append(f"{master}: 字重轴没有真实轮廓变化 {variation}")
        del font

    if web.exists():
        font = TTFont(web)
        check_static_subset(font, web, errors)
        check_coverage(font, web, export_fonts.gb2312_level1_chars(),
                       "GB2312 一级", errors)
        check_specials(font, web, case["cell"], errors)
        lig = export_fonts.verify_ligatures(
            str(web), case["ligatures"], case["features"])
        print(f"   连字       {lig}")
        if not all(lig.values()):
            errors.append(f"{web}: 连字未全部保留 {lig}")
        del font

    expected = set()
    for suffix in DELIVERABLE_SUFFIXES:
        path = target_file(case["slug"], suffix)
        expected.add(path.name)
        if not path.exists() or path.stat().st_size == 0:
            errors.append(f"交付文件缺失或为空: {path}")

    # targets/<家族目录> 只应恰好有这 7 个交付文件，不放许可证或中间产物。
    if web.parent.exists():
        extra = sorted(p.name for p in web.parent.iterdir()
                       if p.is_file() and p.name not in expected)
        if extra:
            errors.append(f"{web.parent}: 多出非交付文件 {extra}")

    if not (ROOT / "LICENSE").exists():
        errors.append(f"缺少许可证: {ROOT / 'LICENSE'}")


def main():
    errors = []
    for case in CASES:
        check_case(case, errors)
    if errors:
        print("\n失败:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("\n全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
