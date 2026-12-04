#!/usr/bin/env python3
# 宋体姊妹款管线:
#   Monaspace Xenon 静态 OTF (CFF, uPM 2000) -> 转 TTF, 缩放到 uPM 1000
#   Noto Serif SC VF -> 9 个静态母版 (100-900，100 复用 200 轮廓)
#   Merger 合并 (Monaspace 在前保住 calt/ss 的字形引用, 思源在后)
#   designspace -> varLib.build 重建 VF -> 改名/许可 -> 验证 -> 出 web 子集
import os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                 # 仓库根
ASSETS = ROOT / "assets"
BUILD = ROOT / "targets" / "cache" / "song"
BUILD.mkdir(parents=True, exist_ok=True)
os.chdir(BUILD)

FAMILY = "Mochuan Song"
FAMILY_CN = "墨川宋"
PUBLISHER = "Mochuan Project Authors"
SLUG = "MochuanSong"
MASTER_VF = "MochuanSong-master.ttf"

WEIGHTS = [100, 200, 300, 400, 500, 600, 700, 800, 900]
STYLE = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular",
         500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold",
         900: "Heavy"}
STYLES = [(STYLE[w], w) for w in WEIGHTS]

MONA_DIR = ASSETS / "monaspace-xenon"
# Monaspace 静态只有 200-800：100 复用 ExtraLight，900 复用 ExtraBold。
MONA_MAP = {100: 200, 200: 200, 300: 300, 400: 400, 500: 500,
            600: 600, 700: 700, 800: 800, 900: 800}
MONA_SRC = {w: str(MONA_DIR / f"MonaspaceXenon-{STYLE[MONA_MAP[w]]}.otf")
            for w in WEIGHTS}
SHS_VF = str(ASSETS / "noto-serif-sc" / "NotoSerifSC-VF.ttf")
# 思源宋体轴从 200 起；100 复用 200，端点仍落在 100-900。
SHS_WEIGHT = {w: max(200, w) for w in WEIGHTS}

# Monaspace 的编程连字分布在 liga + ss01-ss10，calt 负责 texture healing。
LIG_FEATURES = {"calt": 1, "liga": 1, **{f"ss{i:02d}": 1 for i in range(1, 11)}}
LIG_SEQS = ["->", "=>", "==", "!=", "<=", ">=", "::", "...", "//", "|>",
            "<->", "<=>", "===", "!==", "-->", "<==",
            "+>", "<+", "<+>"]
LAYOUT_FEATURES = "calt,liga,ccmp,locl,dlig,rlig,clig," + ",".join(
    f"ss{i:02d}" for i in range(1, 11))


def _sample_text():
    import export_fonts
    return export_fonts.SAMPLE_TEXT


def _resolve_master(raw):
    """允许传绝对路径、相对 targets/cache/song、相对仓库根的路径。"""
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
        "Noto Serif SC VF": Path(SHS_VF),
        "LICENSE": ROOT / "LICENSE",
    }
    for w in sorted(set(MONA_MAP.values())):
        required[f"Monaspace {w}"] = Path(MONA_SRC[w])
    missing = []
    for label, path in required.items():
        ok = path.exists()
        print(f"{'OK  ' if ok else 'MISS'} {label:18} {path}")
        if not ok:
            missing.append(label)
    master = BUILD / MASTER_VF
    print(f"{'OK  ' if master.exists() else '--  '} {'master (optional)':18} {master}")
    if missing:
        raise SystemExit(f"缺少构建输入: {', '.join(missing)}")
    print(f"cache dir: {BUILD}")
    print(f"output:    {ROOT / 'targets' / 'mochuan-song'}")
    raise SystemExit(0)

# --export-only [vfPath]：跳过合成，仅用已有母体重出 7 个交付物。
if "--export-only" in sys.argv:
    import export_fonts
    _i = sys.argv.index("--export-only")
    _vf = _resolve_master(sys.argv[_i + 1] if _i + 1 < len(sys.argv) else MASTER_VF)
    _live = export_fonts.verify_ligatures(_vf, LIG_SEQS, LIG_FEATURES)
    _live = tuple(k for k, v in _live.items() if v)
    export_fonts.export(_vf, FAMILY, SLUG, extra_text=_sample_text(),
                        family_cn=FAMILY_CN, publisher=PUBLISHER,
                        styles=STYLES, vendor="MCS", ligatures=_live,
                        ligature_features=LIG_FEATURES,
                        layout_features=LAYOUT_FEATURES)
    # 强制重导后清掉整批导出戳：免得下次常规构建沿用旧戳、误把新产物当已导出。
    Path(f"export-{SLUG}.stamp").unlink(missing_ok=True)
    sys.exit(0)

from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.merge import Merger
from otf2ttf.cli import otf_to_ttf


def log(*a):
    print(*a, flush=True)


def fix_post_names(font):
    """Merger 后 post 表只带母版字形名，合并新增的字形名会退化成 glyphNNNNN。"""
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


def sanitize_notdef(path):
    """两侧都带 .notdef 时 Merger 的 mega order 会撞名；先给西文侧改名。"""
    f = TTFont(path)
    order = list(f.getGlyphOrder())
    if ".notdef" not in order:
        return path
    glyf, hmtx = f["glyf"], f["hmtx"]
    if "notdefMona" in glyf.glyphs:
        return path
    glyf.glyphs["notdefMona"] = glyf.glyphs.pop(".notdef")
    hmtx.metrics["notdefMona"] = hmtx.metrics.pop(".notdef")
    order[order.index(".notdef")] = "notdefMona"
    f.setGlyphOrder(order)
    out = path.replace(".ttf", "-fix.ttf")
    f.save(out)
    return out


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


# ---------- 第 0 步: Monaspace OTF -> 可插值的 TTF 母版 ----------
# 逐档单独 otf2ttf 会让各字重的节点数不一致（e f L R 5 6 8 9 等），varLib 重建
# 时会静默跳过这些西文字形，导致它们不随字重变化。改为 7 档一起做兼容二阶化，
# 天生不同构的少数字形以 Regular 为基准做轮廓法向合成，详见 compat_convert。
# 这一步是 7 档联合的 cu2qu（各档点数必须逐档一致），整段只能单进程，不参与逐档并行。
# 缓存判据统一走 sources/cache_fingerprint.py：产物旁挂 {out}.stamp，记上游资产与
# 生成源码的指纹；改源码、换 assets 或调参数都会让指纹失效，自动重建。
import cache_fingerprint
import ligature_chevron
import normalize_glyphs
SELF = str(Path(__file__).resolve())
EXPORT_SRC = str(HERE / "export_fonts.py")
NORMALIZE_SRC = str(HERE / "normalize_glyphs.py")
CHEVRON_SRC = str(HERE / "ligature_chevron.py")
import compat_convert
_COMPAT_SRCS = [SELF, str(HERE / "compat_convert.py")]
_mona_inputs = sorted({MONA_SRC[w] for w in WEIGHTS})
_step = time.time()
if not all(cache_fingerprint.is_fresh(f"MonaXenon-{w}.ttf", _mona_inputs,
                                     _COMPAT_SRCS, "")
           for w in WEIGHTS):
    compat_convert.build_weights(
        MONA_DIR, BUILD, WEIGHTS,
        {w: MONA_MAP[w] for w in WEIGHTS},
        {w: s for s, w in compat_convert.STYLE_WEIGHT.items()},
    )
    for w in WEIGHTS:
        cache_fingerprint.write_stamp(f"MonaXenon-{w}.ttf", _mona_inputs,
                                      _COMPAT_SRCS, "")
    log(f"[0] 兼容 Monaspace 母版就绪 {time.time()-_step:.1f}s")
else:
    log("[0] MonaXenon skip")

# ---------- 第 1 步: 思源宋体 VF 实例化静态母版 ----------
def _instantiate_weight(w):
    """第 1 步 worker：思源宋体 VF 实例化到本档静态母版（逐档独立）。"""
    os.chdir(BUILD)
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    import cache_fingerprint

    lines = []
    out = f"SongSHS-{w}.ttf"
    step = time.time()
    if not cache_fingerprint.is_fresh(out, [SHS_VF], [SELF], ""):
        f = TTFont(SHS_VF)
        # 名称稍后整表重写，这里不做命名更新，避免 STAT 缺少 800 档 AxisValue 报错。
        # inplace=True 必须写：否则 instancer 返回副本，存下来的还是默认 200 档。
        instantiateVariableFont(f, {"wght": SHS_WEIGHT[w]}, updateFontNames=False, inplace=True)
        assert "fvar" not in f and "gvar" not in f, "思源宋体未真正实例化"
        # 中文侧的布局表不参与合并(否则 Merger 会错位 Monaspace 的链式 lookup)；
        # 竖排表对本项目无用。
        for tag in ("BASE", "GDEF", "GSUB", "GPOS", "STAT", "vhea", "vmtx", "VORG"):
            if tag in f:
                del f[tag]
        f.save(out)
        cache_fingerprint.write_stamp(out, [SHS_VF], [SELF], "")
        lines.append(f"[1] {out} {time.time()-step:.1f}s")
    else:
        lines.append(f"[1] {out} skip")
    return lines


_run_per_weight("1", _instantiate_weight, WEIGHTS)

# ---------- 第 1.5 步: 统一垂直度量 ----------
def _align_vertical_metrics(w):
    """第 1.5 步 worker：把西文侧的垂直度量对齐到同档思源宋体（逐档独立）。"""
    os.chdir(BUILD)
    from fontTools.ttLib import TTFont

    mp, sp = f"MonaXenon-{w}.ttf", f"SongSHS-{w}.ttf"
    m, s = TTFont(mp), TTFont(sp)
    m["hhea"].ascent = s["hhea"].ascent
    m["hhea"].descent = s["hhea"].descent
    m["hhea"].lineGap = s["hhea"].lineGap
    for attr in ("sTypoAscender", "sTypoDescender", "sTypoLineGap",
                 "usWinAscent", "usWinDescent"):
        setattr(m["OS/2"], attr, getattr(s["OS/2"], attr))
    m["OS/2"].usWeightClass = w
    m.save(mp)
    return []


_run_per_weight("1.5", _align_vertical_metrics, WEIGHTS)

# ---------- 第 2 步: 合并静态母版 (Monaspace 在前保住字形名/GSUB) ----------
from fontTools.ttLib.tables._h_m_t_x import table__h_m_t_x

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
    out = f"SongMerged-{w}.ttf"
    # 先做 notdef 改名（幂等），-fix 才是本步的真实输入，改前改名才好在守卫前取指纹
    mona_path = sanitize_notdef(f"MonaXenon-{w}.ttf")
    merged_inputs = [mona_path, f"SongSHS-{w}.ttf"]
    # 2.2 规范化与 2.3 连字重画在本步的合并结果上就地跑，两模块源码一并进指纹
    merged_sources = [SELF, NORMALIZE_SRC, CHEVRON_SRC]
    step = time.time()
    if not cache_fingerprint.is_fresh(out, merged_inputs, merged_sources, ""):
        m = Merger()
        m.options.drop_tables.extend(["vhea", "vmtx", "VORG"])
        font = m.merge([mona_path, f"SongSHS-{w}.ttf"])

        # hmtx 合并对重名/新增字形不可靠，按 mega order 从两个源重建；西文侧最后覆盖
        order = font.getGlyphOrder()
        src_metrics = [TTFont(p)["hmtx"].metrics for p in (f"SongSHS-{w}.ttf", mona_path)]
        table = table__h_m_t_x("hmtx")
        table.metrics = {}
        for g in order:
            adv = (0, 0)
            for md in src_metrics:
                if g in md:
                    adv = md[g]
            table.metrics[g] = adv
        table.numberOfHMetrics = max(1, len(order) - 1)
        font["hmtx"] = table
        if "vmtx" in font:
            del font["vmtx"]
        font["OS/2"].usWeightClass = w
        fix_post_names(font)
        # 第 2.2 步: TUI 符号宽度/字形规范化——统一 1 列 advance、收敛超宽轮廓、补齐缺字。
        # 第 2.3 步: 与墨川黑同案, 几何逐档从同档 <> 归一化读出、部件紧贴排布重画
        # 8 枚连字, plus 族 3 枚挂进 calt 三层链（type-6 链 → type-4 连字 → type-2 多形）。
        # 两步都就地改这枚合并结果, 与 Merger 的产物共用同一次落盘；判据见
        # sources/normalize_glyphs.py 与 sources/ligature_chevron.py。
        normalize_glyphs.normalize_font(font, "song", w)
        ligature_chevron.rebuild_ligatures(font, "song", w)
        font.save(out)
        cache_fingerprint.write_stamp(out, merged_inputs, merged_sources, "")
        chk = TTFont(out)
        lines.append(f"[2] {out} glyphs={chk['maxp'].numGlyphs} upm={chk['head'].unitsPerEm} "
                     f"ascent={chk['hhea'].ascent} descent={chk['hhea'].descent} "
                     f"{time.time()-step:.1f}s")
    else:
        lines.append(f"[2] {out} skip")
    return lines


_run_per_weight("2", _merge_weight, WEIGHTS)

# ---------- 第 2.5 步: 母版裁到完整 VF 字集 ----------
# 全量 3 万多字形 × 9 母版会超过 2GB 容器内存；裁到 GB2312 一二级 6763 字
# + 西文/符号后，保住现代中文覆盖，也能在限制内完成可变构建。
import export_fonts
# 裁字集的行为由 export_fonts.py 与这两个参数共同决定，都进指纹
_salt_full = f"{_sample_text()}\n{LAYOUT_FEATURES}"


def _subset_weight(w):
    """第 2.5 步 worker：母版裁到完整 VF 字集（逐档独立）。"""
    os.chdir(BUILD)
    from fontTools.ttLib import TTFont
    import cache_fingerprint
    import export_fonts

    lines = []
    out = f"SongMergedFull-{w}.ttf"
    step = time.time()
    if not cache_fingerprint.is_fresh(out, [f"SongMerged-{w}.ttf"], [SELF, EXPORT_SRC], _salt_full):
        export_fonts.subset_master(f"SongMerged-{w}.ttf", out, _sample_text(),
                                   LAYOUT_FEATURES)
        cache_fingerprint.write_stamp(out, [f"SongMerged-{w}.ttf"], [SELF, EXPORT_SRC], _salt_full)
        chk = TTFont(out)
        lines.append(f"[2.5] {out} glyphs={chk['maxp'].numGlyphs} {time.time()-step:.1f}s")
    else:
        lines.append(f"[2.5] {out} skip")
    return lines


_run_per_weight("2.5", _subset_weight, WEIGHTS)

# ---------- 第 3 步: designspace + varLib 重建 VF，就地改名后落盘 ----------
# 原第 3/4 步合并为一步：varLib.build 交回的是内存 TTFont，紧接着 apply_names，
# 整枚母版只 save 一次（省掉一次全量落盘）。
# 守卫输入为全部 SongMergedFull-*，源码取本文件与 export_fonts.py（命名/许可规则来源），
# salt 收轴定义与版本常量；designspace 与母版缺任一即重建。
from fontTools.designspaceLib import DesignSpaceDocument, AxisDescriptor, SourceDescriptor

DESIGNSPACE = "MochuanSong.designspace"
VER = "Version 1"
COPY = f"Copyright {2026} {PUBLISHER}."
_AXIS = ("wght", "Weight", 100, 900, 400)
_VF_INPUTS = [f"SongMergedFull-{w}.ttf" for w in WEIGHTS]
_VF_SALT = "\n".join((
    repr(_AXIS), repr(sorted(STYLE.items())), repr(STYLES),
    VER, COPY, FAMILY, FAMILY_CN, PUBLISHER, SLUG, MASTER_VF, "MCS",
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
            filename=f"SongMergedFull-{w}.ttf", name=f"{FAMILY} {STYLE[w]}",
            location={"Weight": float(w)}))
    doc.write(DESIGNSPACE)
    log(f"[3] {DESIGNSPACE} written {time.time()-_step:.1f}s")

    from fontTools.varLib import build
    _step = time.time()
    vf, *_ = build(DESIGNSPACE)
    log(f"[3] VF built: axes={[(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in vf['fvar'].axes]} "
        f"{time.time()-_step:.1f}s")

    # 第 4 步内容: 改名 + OFL 许可，直接改同一枚内存 TTFont 后落盘。
    _step = time.time()
    export_fonts.apply_names(vf, FAMILY, VER, COPY, FAMILY_CN, PUBLISHER,
                             styles=STYLES, vendor="MCS")
    vf.save(MASTER_VF)
    cache_fingerprint.write_stamp(MASTER_VF, _VF_INPUTS, [SELF, EXPORT_SRC], _VF_SALT)
    log(f"[4] {MASTER_VF} saved {time.time()-_step:.1f}s, family '{FAMILY}'")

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
assert any(lig.values()), "no ligature survived"
cmap = chk.getBestCmap()
for ch in "永和九年墨川宋":
    assert ord(ch) in cmap, f"missing {ch}"
log(f"[5] CJK coverage OK; family={chk['name'].getDebugName(1)} {time.time()-_step:.1f}s")

# ---------- 第 6 步: 导出前端交付物 ----------
# 写进 targets/mochuan-song/，共 7 个文件（含 CSS 声明）：
#   完整版  -> mochuan-song.{ttf,otf,woff2}
#   前端子集 -> mochuan-song-subset.{ttf,otf,woff2}
# 整批共用一个指纹戳：母版与导出源码/配置不变、且 7 个产物齐全才 skip。
# 戳落在 cache 目录（旁挂交付目录会多出第 8 个文件，破坏「每族 7 个」约定）。
# --export-only 在文件开头就 sys.exit，走不到这里，强制重导不受本守卫阻拦。
live = tuple(k for k, v in lig.items() if v)
_step = time.time()
_export_files = export_fonts.delivery_files(SLUG)
_export_stamp = f"export-{SLUG}.stamp"
# salt 收交付版本常量与所有影响产物内容的导出配置，改任一项都重导
_export_salt = "\n".join((
    export_fonts.VERSION, export_fonts.VERSION_NUM, str(export_fonts.SUBSET_WEIGHT),
    export_fonts.SAMPLE_TEXT, _sample_text(), LAYOUT_FEATURES,
    repr(sorted(LIG_FEATURES.items())), repr(export_fonts.UNICODE_RANGES),
))
if (all(os.path.exists(p) for p in _export_files)
        and cache_fingerprint.is_fresh(_export_files[0], [MASTER_VF],
                                       [SELF, EXPORT_SRC], _export_salt,
                                       stamp=_export_stamp)):
    log(f"[6] export {SLUG} skip")
else:
    export_fonts.export(MASTER_VF, FAMILY, SLUG, extra_text=_sample_text(),
                        family_cn=FAMILY_CN, publisher=PUBLISHER,
                        styles=STYLES, vendor="MCS", ligatures=live,
                        ligature_features=LIG_FEATURES,
                        layout_features=LAYOUT_FEATURES)
    cache_fingerprint.write_stamp(_export_files[0], [MASTER_VF],
                                  [SELF, EXPORT_SRC], _export_salt,
                                  stamp=_export_stamp)
    log(f"[6] export {SLUG} {time.time()-_step:.1f}s")
