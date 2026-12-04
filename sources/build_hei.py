#!/usr/bin/env python3
# 墨川黑管线（思源黑体 + Monaspace Argon，与墨川宋「思源宋体 + Monaspace Xenon」同构）:
#   Monaspace Argon Var (TrueType VF, uPM 2000, wght 200-800)
#     -> 逐档钉死 wght/wdth/slnt 并等比缩放到 uPM 1000
#   思源黑体 VF -> 六档静态母版 (100/300/400/500/700/900)
#   Merger 合并 (Argon 在前保住西文原名与 liga/ss 字形引用, 思源重名字形作 .1 副本)
#   规范化符号 -> 裁字集 -> designspace -> varLib.build 重建 VF -> 改名/许可 -> 验证 -> 导出
#
# 覆盖规则与宋体完全一致: 凡 Argon 有的西文/符号码位, 一律取 Argon 的轮廓;
# 中文与 Argon 没有的码位落回思源黑体。✗ ✓ 等符号因此同源于 Argon, 不再拼接。
import os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                 # 仓库根
ASSETS = ROOT / "assets"
BUILD = ROOT / "targets" / "cache" / "hei"
BUILD.mkdir(parents=True, exist_ok=True)
os.chdir(BUILD)

# 字体身份参数：一处改名，全流程(母版 → VF → 7 个交付物)跟着走。
FAMILY = "Mochuan Hei"
FAMILY_CN = "墨川黑"
PUBLISHER = "Mochuan Project Authors"
SLUG = "MochuanHei"
MASTER_VF = "MochuanHei-master.ttf"     # 全流程只产出的这一枚完整 VF 母体

WEIGHTS = [100, 300, 400, 500, 700, 900]
# Argon 轴只有 200-800：100 取最细的 200、900 取最粗的 800，其余取同名真实档。
# 六母版网格下 200 由 100→300 插值、800 由 700→900 插值得到，故端点与邻档天然不同形。
ARGON_SLOT = {100: 200, 300: 300, 400: 400, 500: 500, 700: 700, 900: 800}
# fvar 命名实例铺满 100-900；非母版位置 200/600/800 由 varLib 插值。
STYLES = [("Thin", 100), ("ExtraLight", 200), ("Light", 300), ("Regular", 400),
          ("Medium", 500), ("SemiBold", 600), ("Bold", 700), ("ExtraBold", 800),
          ("Heavy", 900)]

# Argon 与 Xenon 同属 Monaspace：编程连字分布在 liga + ss01-ss10，calt 负责 texture healing。
LIG_FEATURES = {"calt": 1, "liga": 1, **{f"ss{i:02d}": 1 for i in range(1, 11)}}
LIG_SEQS = ["->", "=>", "==", "!=", "<=", ">=", "::", "...", "//", "|>",
            "<->", "<=>", "===", "!==", "-->", "<==",
            "+>", "<+", "<+>"]
LAYOUT_FEATURES = "calt,liga,ccmp,locl,dlig,rlig,clig," + ",".join(
    f"ss{i:02d}" for i in range(1, 11))

# 符号一致性验收：这两个码位必须同源于 Argon（见第 5 步）。
SYMBOL_PROBES = (0x2713, 0x2717, 0x2611, 0x2612)


def sample_text():
    import export_fonts
    return export_fonts.SAMPLE_TEXT


def resolve_master(raw):
    """允许传绝对路径、相对 targets/cache/hei、相对仓库根的路径。"""
    p = Path(raw)
    if p.exists():
        return str(p)
    for base in (BUILD, ROOT):
        q = base / raw
        if q.exists():
            return str(q)
    return str(BUILD / raw)


# --check：只检查目录/源文件是否就位，不加载 fontTools、不动字体。
if "--check" in sys.argv:
    required = {
        "Argon VF": ASSETS / "monaspace-argon" / "MonaspaceArgon-Var.ttf",
        "Noto Sans SC VF": ASSETS / "noto-sans-sc" / "NotoSansSC-VF.ttf",
        "LICENSE": ROOT / "LICENSE",
    }
    missing = []
    for label, path in required.items():
        ok = path.exists()
        print(f"{'OK  ' if ok else 'MISS'} {label:16} {path}")
        if not ok:
            missing.append(label)
    master = BUILD / MASTER_VF
    print(f"{'OK  ' if master.exists() else '--  '} {'master (optional)':16} {master}")
    if missing:
        raise SystemExit(f"缺少构建输入: {', '.join(missing)}")
    print(f"cache dir: {BUILD}")
    print(f"output:    {ROOT / 'targets' / 'mochuan-hei'}")
    raise SystemExit(0)

# --export-only [vfPath]：跳过合成，仅用已有母体重出 7 个交付物(改名字/调子集时用)。
if "--export-only" in sys.argv:
    import export_fonts
    _i = sys.argv.index("--export-only")
    _vf = resolve_master(sys.argv[_i + 1] if _i + 1 < len(sys.argv) else MASTER_VF)
    _live = export_fonts.verify_ligatures(_vf, LIG_SEQS, LIG_FEATURES)
    _live = tuple(k for k, v in _live.items() if v)
    export_fonts.export(_vf, FAMILY, SLUG, extra_text=sample_text(),
                        family_cn=FAMILY_CN, publisher=PUBLISHER, styles=STYLES,
                        vendor="MCH", ligatures=_live,
                        ligature_features=LIG_FEATURES,
                        layout_features=LAYOUT_FEATURES)
    # 强制重导后清掉整批导出戳：免得下次常规构建沿用旧戳、误把新产物当已导出。
    Path(f"export-{SLUG}.stamp").unlink(missing_ok=True)
    sys.exit(0)

from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.merge import Merger

ARGON_SRC = str(ASSETS / "monaspace-argon" / "MonaspaceArgon-Var.ttf")
NOTO_SRC = str(ASSETS / "noto-sans-sc" / "NotoSansSC-VF.ttf")


def log(*a):
    print(*a, flush=True)


def fix_post_names(font):
    """Merger 后 post 表只带母版字形名, 合并新增的字形名会退化成 glyphNNNNN;
    按当前字形序重建 extraNames。"""
    from fontTools.ttLib.tables._p_o_s_t import standardGlyphOrder as STD
    order = font.getGlyphOrder()
    post = font["post"]
    post.formatType = 2.0
    seen, extras = set(), []
    for n in order:
        if n not in STD and n not in seen:
            seen.add(n)
            extras.append(n)
    post.extraNames = extras


def set_name(font, nameid, value):
    font["name"].setName(value, nameid, 3, 1, 0x409)
    font["name"].setName(value, nameid, 1, 0, 0)


# ---------- 逐档并行调度 ----------
# 第 1/1.5/2/2.5 步都是「每档产物只依赖本档输入」的独立任务，按档并行；步骤之间
# 仍严格串行（上一步全部完成才起下一步）。脚本以 __main__ 运行，子进程必须用 fork
# 起才能继承模块状态，worker 也才能按 __main__.<fn> 正常 pickle；worker 一律模块级
# 函数，并在进程内重做 os.chdir 与依赖 import，不依赖父进程的调用现场。
import concurrent.futures
import multiprocessing


def _workers_for(count):
    """并行度只由机器核数决定（留一半给系统），上限 4，且不超过任务数。"""
    return max(1, min(min(4, max(1, (os.cpu_count() or 1) // 2)), count))


def _run_per_weight(step, func, weights):
    """按字重并行跑同一个 worker；日志按字重顺序回收后统一打印，避免交错。

    单档失败即整步失败：先撤掉未起跑的档，等在跑的档收尾，再带档位与原始异常退出。
    """
    workers = _workers_for(len(weights))
    start = time.time()
    lines = {}
    if workers == 1:
        for w in weights:
            lines[w] = func(w)
    else:
        ctx = multiprocessing.get_context("fork")
        pool = concurrent.futures.ProcessPoolExecutor(
            max_workers=workers, mp_context=ctx)
        futures = {w: pool.submit(func, w) for w in weights}
        failure = None
        for w in weights:
            try:
                lines[w] = futures[w].result()
            except BaseException as exc:      # 档位信息要原样带出，不能吞掉
                failure = (w, exc)
                break
        pool.shutdown(wait=True, cancel_futures=True)
        if failure is not None:
            raise SystemExit(f"[{step}] {failure[0]} 档失败: {failure[1]!r}") from failure[1]
    for w in weights:
        for line in lines[w]:
            log(line)
    log(f"[{step}] 步骤并行 {workers} workers {time.time()-start:.1f}s")

# ---------- 第 1 步: Argon 逐档钉死三条轴并缩放到 uPM 1000; 思源黑体实例化 ----------
# 缓存判据统一走 sources/cache_fingerprint.py：产物旁挂 {out}.stamp，记上游资产与
# 生成本文件的指纹；改源码、换 assets 或调参数都会让指纹失效，自动重建。
import cache_fingerprint
import ligature_chevron
import normalize_glyphs
SELF = str(Path(__file__).resolve())
EXPORT_SRC = str(HERE / "export_fonts.py")
NORMALIZE_SRC = str(HERE / "normalize_glyphs.py")
CHEVRON_SRC = str(HERE / "ligature_chevron.py")
def _instantiate_weight(w):
    """第 1 步 worker：Argon 钉死三轴并缩放 + 思源黑体实例化（逐档独立）。"""
    os.chdir(BUILD)
    from fontTools.ttLib import TTFont
    from fontTools.ttLib.scaleUpem import scale_upem
    from fontTools.varLib.instancer import instantiateVariableFont
    import cache_fingerprint

    lines = []
    out = f"Argon-{w}.ttf"
    step = time.time()
    if not cache_fingerprint.is_fresh(out, [ARGON_SRC], [SELF], ""):
        f = TTFont(ARGON_SRC)
        # Argon VF 的 GSUB 带「按字重切换」的 FeatureVariations：若让 instancer 逐档
        # 求解，各实例的 lookup 列表长度会不一致(轻档 198 / 重档 194)，varLib 无法
        # 合并结构不等的 GSUB。实例化前统一移除，使六档保留同一套完整 lookup。
        for tag in ("GSUB", "GPOS"):
            if tag in f:
                tab = f[tag].table
                if getattr(tab, "FeatureVariations", None) is not None:
                    tab.FeatureVariations = None
        # Argon 有 wght/wdth/slnt 三轴；把 wdth/slnt 固定在默认，只留 wght 落档。
        instantiateVariableFont(
            f, {"wght": ARGON_SLOT[w], "wdth": 100, "slnt": 0},
            updateFontNames=False, inplace=True)
        assert "fvar" not in f and "gvar" not in f, "Argon 未真正实例化"
        for tag in ("HVAR", "MVAR", "VVAR", "STAT", "DSIG"):
            if tag in f:
                del f[tag]
        scale_upem(f, 1000)
        assert f["head"].unitsPerEm == 1000
        f.save(out)
        cache_fingerprint.write_stamp(out, [ARGON_SRC], [SELF], "")
        lines.append(f"[1] {out} (wght {ARGON_SLOT[w]}) {time.time()-step:.1f}s")
    else:
        lines.append(f"[1] {out} skip")
    out = f"SHS-{w}.ttf"
    step = time.time()
    if not cache_fingerprint.is_fresh(out, [NOTO_SRC], [SELF], ""):
        f = TTFont(NOTO_SRC)
        instantiateVariableFont(f, {"wght": w}, updateFontNames=False, inplace=True)
        assert "fvar" not in f and "gvar" not in f, "思源黑体未真正实例化"
        f.save(out)
        cache_fingerprint.write_stamp(out, [NOTO_SRC], [SELF], "")
        lines.append(f"[1] {out} {time.time()-step:.1f}s")
    else:
        lines.append(f"[1] {out} skip")
    return lines


_run_per_weight("1", _instantiate_weight, WEIGHTS)

# 实例化后 BASE/GDEF 仍带 VarStore, Merger 不认(无 mergeMap), 剥掉并降级表版本
def _strip_layout_stores(w):
    """第 1.5 步 worker：剥掉两档输入里残留的变体存储并降级表版本（逐档独立）。"""
    os.chdir(BUILD)
    from fontTools.ttLib import TTFont

    lines = []
    for path in (f"SHS-{w}.ttf", f"Argon-{w}.ttf"):
        f = TTFont(path)
        changed = False
        for tag in ("BASE", "GDEF", "GSUB", "GPOS"):
            if tag not in f:
                continue
            tab = f[tag].table
            for store_attr in ("VarStore", "varStore", "ItemVariationStore", "itemVariationStore"):
                if hasattr(tab, store_attr) and getattr(tab, store_attr) is not None \
                        and type(getattr(tab, store_attr)).__name__ in ("VarStore", "VarStoreData"):
                    setattr(tab, store_attr, None) if store_attr[0].islower() else delattr(tab, store_attr)
                    changed = True
            for fv_attr in ("featureVariations", "FeatureVariations"):
                if getattr(tab, fv_attr, None) is not None:
                    delattr(tab, fv_attr)
                    changed = True
            if tag == "BASE" and getattr(tab, "Version", 0) != 65536:
                tab.Version = 65536
            if tag == "GDEF" and getattr(tab, "Version", 0) >= 0x00010003:
                tab.Version = 0x00010002 if getattr(tab, "MarkGlyphSetsDef", None) else 0x00010000
        # 思源侧布局表不能参与合并: Merger 拼接两表时不重写链式规则的嵌套
        # lookup 引用, 会把 Argon 的 liga/ss 链全部错位。CJK 无编程连字刚需,
        # 直接丢弃, 合并后 GSUB/GPOS 即 Argon 原表。
        for tag in ("GSUB", "GPOS", "GDEF"):
            if path.startswith("SHS-") and tag in f:
                del f[tag]
                changed = True
        if changed:
            f.save(path)
            lines.append(f"[1.5] {path}: variable-layout stores stripped")
    return lines


_run_per_weight("1.5", _strip_layout_stores, WEIGHTS)

# ---------- 第 2 步: 合并静态母版 (Argon 在前覆盖西文/符号) ----------
def sanitize_notdef(path):
    """Argon 的 .notdef 与母版重名会在 Merger 的 mega order 里被改名成 .notdef.1
    而 hmtx 不跟着改, 保存时 KeyError。先把它改名成 notdefArgon。"""
    f = TTFont(path)
    order = list(f.getGlyphOrder())
    if ".notdef" not in order:
        return path
    glyf = f["glyf"]      # 先强制解表再改名, 避免 lazy 解表复用改名后的 order
    hmtx = f["hmtx"]
    glyf.glyphs["notdefArgon"] = glyf.glyphs.pop(".notdef")
    hmtx.metrics["notdefArgon"] = hmtx.metrics.pop(".notdef")
    order[order.index(".notdef")] = "notdefArgon"
    f.setGlyphOrder(order)
    out = path.replace(".ttf", "-fix.ttf")
    f.save(out)
    return out

def _merge_weight(w):
    """第 2 步 worker：合并静态母版并就地跑规范化/连字重画（逐档独立）。"""
    os.chdir(BUILD)
    from fontTools.merge import Merger
    from fontTools.ttLib import TTFont
    from fontTools.ttLib.tables._h_m_t_x import table__h_m_t_x
    import cache_fingerprint
    import ligature_chevron
    import normalize_glyphs

    lines = []
    out = f"Merged-{w}.ttf"
    # 先做 notdef 改名（幂等），-fix 才是本步的真实输入，改前改名才好在守卫前取指纹
    argon_path = sanitize_notdef(f"Argon-{w}.ttf")
    merged_inputs = [argon_path, f"SHS-{w}.ttf"]
    # 2.2 规范化与 2.3 连字重画在本步的合并结果上就地跑，两模块源码一并进指纹
    merged_sources = [SELF, NORMALIZE_SRC, CHEVRON_SRC]
    step = time.time()
    if not cache_fingerprint.is_fresh(out, merged_inputs, merged_sources, ""):
        m = Merger()
        m.options.drop_tables.extend(["vhea", "vmtx", "VORG"])
        # Argon 在前: Merger 给后来者(思源)的重名字形加 .1 后缀,
        # 西文字形保住 Argon 的原名/原轮廓/原度量, GSUB 引用同步有效。
        font = m.merge([argon_path, f"SHS-{w}.ttf"])
        # hmtx 合并对重名/新增字形不可靠, 按 mega order 从两个源重建水平度量
        from fontTools.ttLib.tables._h_m_t_x import table__h_m_t_x
        order = font.getGlyphOrder()
        src_metrics = [TTFont(p)["hmtx"].metrics for p in (f"SHS-{w}.ttf", argon_path)]
        table = table__h_m_t_x("hmtx")
        table.metrics = {}
        for g in order:
            adv = (0, 0)
            for md in src_metrics:  # Argon 在后, 与覆盖规则同序
                if g in md:
                    adv = md[g]
            table.metrics[g] = adv
        table.numberOfHMetrics = max(1, len(order) - 1)
        font["hmtx"] = table
        # vmtx 键只覆盖思源字形, 留在包里会在 varLib 阶段捣乱, 直接不要
        if "vmtx" in font:
            del font["vmtx"]
        font["OS/2"].usWeightClass = w
        fix_post_names(font)
        # 第 2.2 步: TUI 符号宽度/字形规范化——统一 1 列 advance、收敛超宽轮廓。
        # ✓ ✗ 等已由 Argon 原生提供, 这里只调度量与超宽图形, 不再从别的字体借字。
        # 第 2.3 步: 以 <> 为母版重画 8 枚连字（bar 族 5 + plus 族 3）, chevron 的
        # 端面/臂厚/中缝逐档从同档 <> 归一化读出, 部件紧贴排布重画（不缩放、不摊格）；
        # plus 族 3 枚同时挂进 calt 三层链（type-6 链 → type-4 连字 → type-2 多形）。
        # 两步都就地改这枚合并结果, 与 Merger 的产物共用同一次落盘；判据见
        # sources/normalize_glyphs.py 与 sources/ligature_chevron.py。
        normalize_glyphs.normalize_font(font, "hei", w)
        ligature_chevron.rebuild_ligatures(font, "hei", w)
        font.save(out)
        cache_fingerprint.write_stamp(out, merged_inputs, merged_sources, "")
        chk = TTFont(out)
        lines.append(f"[2] {out} glyphs={chk['maxp'].numGlyphs} upm={chk['head'].unitsPerEm} "
                     f"ascent={chk['hhea'].ascent} descent={chk['hhea'].descent} "
                     f"sTypoAsc={chk['OS/2'].sTypoAscender} sTypoDesc={chk['OS/2'].sTypoDescender} "
                     f"{time.time()-step:.1f}s")
    else:
        lines.append(f"[2] {out} skip")
    return lines


_run_per_weight("2", _merge_weight, WEIGHTS)

# ---------- 第 2.5 步: 母版裁到完整 VF 字集 ----------
# Noto 全量 3 万多字形 × 6 母版会超过 2GB 容器内存；裁到 GB2312 一二级
# 6763 字 + 西文/符号后，既保住现代中文覆盖，也能在限制内完成可变构建。
import export_fonts
_sample = sample_text()
# 裁字集的行为由 export_fonts.py 与这两个参数共同决定，都进指纹
_salt_full = f"{_sample}\n{LAYOUT_FEATURES}"


def _subset_weight(w):
    """第 2.5 步 worker：母版裁到完整 VF 字集（逐档独立）。"""
    os.chdir(BUILD)
    from fontTools.ttLib import TTFont
    import cache_fingerprint
    import export_fonts

    lines = []
    out = f"MergedFull-{w}.ttf"
    step = time.time()
    if not cache_fingerprint.is_fresh(out, [f"Merged-{w}.ttf"], [SELF, EXPORT_SRC], _salt_full):
        export_fonts.subset_master(f"Merged-{w}.ttf", out, _sample, LAYOUT_FEATURES)
        cache_fingerprint.write_stamp(out, [f"Merged-{w}.ttf"], [SELF, EXPORT_SRC], _salt_full)
        chk = TTFont(out)
        lines.append(f"[2.5] {out} glyphs={chk['maxp'].numGlyphs} {time.time()-step:.1f}s")
    else:
        lines.append(f"[2.5] {out} skip")
    return lines


_run_per_weight("2.5", _subset_weight, WEIGHTS)

# ---------- 第 3 步: designspace + varLib 重建 VF，就地改名后落盘 ----------
# 原第 3/4 步合并为一步：varLib.build 交回的是内存 TTFont，紧接着 apply_names，
# 整枚母版只 save 一次（省掉一次全量落盘）。
# 守卫输入为全部 MergedFull-*，源码取本文件与 export_fonts.py（命名/许可规则来源），
# salt 收轴定义与版本常量；designspace 与母版缺任一即重建。
from fontTools.designspaceLib import (
    DesignSpaceDocument, AxisDescriptor, SourceDescriptor)

DESIGNSPACE = "MochuanHei.designspace"
VER = "Version 1"
COPY = f"Copyright {2026} {PUBLISHER}."
_AXIS = ("wght", "Weight", 100, 900, 400)
_VF_NAMES = {100: "Thin", 300: "Light", 400: "Regular", 500: "Medium", 700: "Bold", 900: "Heavy"}
_VF_INPUTS = [f"MergedFull-{w}.ttf" for w in WEIGHTS]
_VF_SALT = "\n".join((
    repr(_AXIS), repr(sorted(_VF_NAMES.items())), repr(STYLES),
    VER, COPY, FAMILY, FAMILY_CN, PUBLISHER, SLUG, MASTER_VF, "MCH",
))
_step = time.time()
if (all(os.path.exists(p) for p in _VF_INPUTS + [DESIGNSPACE, MASTER_VF])
        and cache_fingerprint.is_fresh(MASTER_VF, _VF_INPUTS, [SELF, EXPORT_SRC], _VF_SALT)):
    log("[3] VF built skip")
else:
    doc = DesignSpaceDocument()
    doc.axes.append(AxisDescriptor(tag=_AXIS[0], name=_AXIS[1], minimum=_AXIS[2],
                                   maximum=_AXIS[3], default=_AXIS[4]))
    for w in WEIGHTS:
        doc.sources.append(SourceDescriptor(
            filename=f"MergedFull-{w}.ttf", name=f"{FAMILY} {_VF_NAMES[w]}",
            location={"Weight": float(w)}))
    doc.write(DESIGNSPACE)
    log(f"[3] {DESIGNSPACE} written {time.time()-_step:.1f}s")

    from fontTools.varLib import build
    _step = time.time()
    vf, *_ = build(DESIGNSPACE)
    log(f"[3] VF built: axes={[(a.axisTag,a.minValue,a.defaultValue,a.maxValue) for a in vf['fvar'].axes]} "
        f"{time.time()-_step:.1f}s")

    # 第 4 步内容: 改名 + OFL 许可，直接改同一枚内存 TTFont 后落盘。
    _step = time.time()
    export_fonts.apply_names(vf, FAMILY, VER, COPY, FAMILY_CN, PUBLISHER,
                             styles=STYLES, vendor="MCH")
    vf.save(MASTER_VF)
    cache_fingerprint.write_stamp(MASTER_VF, _VF_INPUTS, [SELF, EXPORT_SRC], _VF_SALT)
    log(f"[4] {MASTER_VF} saved {time.time()-_step:.1f}s, family '{FAMILY}' (全流程只产出这一枚完整 VF 母体)")

# ---------- 第 5 步: 验证 ----------
_step = time.time()
chk = TTFont(MASTER_VF)
a = chk["fvar"].axes[0]
assert (a.axisTag, a.minValue, a.maxValue, a.defaultValue) == ("wght", 100, 900, 400)
_variation = export_fonts.weight_variation(chk)
log(f"[5] 字重轴实际变化: {_variation}")
assert all(_variation.values()), f"字重轴没有真实轮廓变化: {_variation}"
tags = {fr.FeatureTag for fr in chk["GSUB"].table.FeatureList.FeatureRecord}
for tag in ("calt", "liga", "ss01", "ss03"):
    assert tag in tags, f"lost {tag}"
lig = export_fonts.verify_ligatures(MASTER_VF, LIG_SEQS, LIG_FEATURES)
log(f"[5] features OK; ligatures {lig}")
assert any(lig.values()), "no Monaspace ligature survived"
_cmap = chk.getBestCmap()
for ch in "永和九年墨川黑":
    assert ord(ch) in _cmap, f"missing {ch}"
for cp in SYMBOL_PROBES:
    assert cp in _cmap, f"missing symbol U+{cp:04X}"
log(f"[5] CJK coverage OK; family={chk['name'].getDebugName(1)} {time.time()-_step:.1f}s")

# ---------- 第 6 步: 导出前端交付物 ----------
# 由这枚完整 VF 派生子集，写进 targets/mochuan-hei/，共 7 个文件（含 CSS 声明）：
#   完整版  -> mochuan-hei.{ttf,otf,woff2}
#   前端子集 -> mochuan-hei-subset.{ttf,otf,woff2}
# 整批共用一个指纹戳：母版与导出源码/配置不变、且 7 个产物齐全才 skip。
# 戳落在 cache 目录（旁挂交付目录会多出第 8 个文件，破坏「每族 7 个」约定）。
# --export-only 在文件开头就 sys.exit，走不到这里，强制重导不受本守卫阻拦。
import export_fonts
_sample = sample_text()
live = tuple(k for k, v in lig.items() if v)
_step = time.time()
_export_files = export_fonts.delivery_files(SLUG)
_export_stamp = f"export-{SLUG}.stamp"
# salt 收交付版本常量与所有影响产物内容的导出配置，改任一项都重导
_export_salt = "\n".join((
    export_fonts.VERSION, export_fonts.VERSION_NUM, str(export_fonts.SUBSET_WEIGHT),
    export_fonts.SAMPLE_TEXT, _sample, LAYOUT_FEATURES,
    repr(sorted(LIG_FEATURES.items())), repr(export_fonts.UNICODE_RANGES),
))
if (all(os.path.exists(p) for p in _export_files)
        and cache_fingerprint.is_fresh(_export_files[0], [MASTER_VF],
                                       [SELF, EXPORT_SRC], _export_salt,
                                       stamp=_export_stamp)):
    log(f"[6] export {SLUG} skip")
else:
    export_fonts.export(MASTER_VF, FAMILY, SLUG, extra_text=_sample,
                        family_cn=FAMILY_CN, publisher=PUBLISHER, styles=STYLES,
                        vendor="MCH", ligatures=live,
                        ligature_features=LIG_FEATURES,
                        layout_features=LAYOUT_FEATURES)
    cache_fingerprint.write_stamp(_export_files[0], [MASTER_VF],
                                  [SELF, EXPORT_SRC], _export_salt,
                                  stamp=_export_stamp)
    log(f"[6] export {SLUG} {time.time()-_step:.1f}s")
