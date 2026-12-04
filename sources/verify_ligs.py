#!/usr/bin/env python3
# 从构建产物的 GSUB 里扫出全部 calt 连字序列(还原为可打字符), 供前端核对。
import json, sys
from pathlib import Path
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
src = sys.argv[1] if len(sys.argv) > 1 else str(
    ROOT / "targets" / "cache" / "hei" / "MochuanHei-master.ttf")
f = TTFont(src)
g2u = {}
for t in f["cmap"].tables:
    if t.isUnicode():
        for u, g in t.cmap.items():
            g2u.setdefault(g, u)
gsub = f["GSUB"].table
calt_looks = set()
for r in gsub.FeatureList.FeatureRecord:
    if r.FeatureTag == "calt":
        calt_looks.update(r.Feature.LookupListIndex)

# 非 Monaspace 上游的自定义连字：连字名逐个登记，便于核对新建字形是否真被 calt 引用。
CUSTOM_LIGATURES = {"colon_colon_equal.liga", "plus_greater.liga",
                    "less_plus.liga", "less_plus_greater.liga"}
seqs = set()
custom = []
for li in sorted(calt_looks):
    lk = gsub.LookupList.Lookup[li]
    if lk.LookupType != 4:
        continue
    for st in lk.SubTable:
        for first, ligs in st.ligatures.items():
            for lig in ligs:
                comps = lig.Component  # GSUB 里 Component 不含首个(覆盖)字形
                if lig.LigGlyph in CUSTOM_LIGATURES:
                    custom.append([lig.LigGlyph, first] + list(comps))
                chars = [g2u.get(g) for g in [first] + list(comps)]
                if all(c is not None and 33 <= c < 127 for c in chars) and 2 <= len(chars) <= 5:
                    seqs.add("".join(chr(c) for c in chars))
out = sorted(seqs)
print(json.dumps(out, ensure_ascii=False))
print("custom ligatures:", custom, file=sys.stderr)
