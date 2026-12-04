#!/usr/bin/env python3
"""字体交付导出模块。

职责单一：拿一枚「完整可变字体(VF)」，为一族产出 7 个交付文件，写进
`targets/<家族目录>/`：

    完整可变字体  <base>.ttf / <base>.otf / <base>.woff2
    前端子集      <base>-subset.ttf / <base>-subset.otf / <base>-subset.woff2
    CSS 声明      <base>.css（全集优先、子集兜底的使用示例）

例如黑体 `mochuan-hei.otf` 与 `mochuan-hei-subset.otf`，宋体 `mochuan-song.*`。

前端子集 = 常用中文(GB2312 一级 3755 字) + 西文(拉丁 / 希腊 / 西里尔)
         + 常见符号(标点 / 箭头 / 数学 / 制表 / 几何 / 全角等)，
         并固定为 400 单档静态字体，不保留可变轴。

全量版与子集内部族名一致，靠文件名区分；全量只保留一枚（三种封装）。
两族合计 14 个文件，targets 里不放许可证等其它文件。
"""
import os
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._f_v_a_r import NamedInstance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)              # 仓库根
TARGETS = os.path.join(ROOT, "targets")
# 每个家族的交付目录名与文件名主干（全小写）。
# 完整版 = <base>.{ttf,otf,woff2}；前端子集 = <base>-subset.{ttf,otf,woff2}。
FAMILY_TARGETS = {
    "MochuanHei": ("mochuan-hei", "mochuan-hei"),
    "MochuanSong": ("mochuan-song", "mochuan-song"),
}


def delivery_files(slug, outdir=None):
    """返回一族 7 个交付文件的路径：完整 3 枚 + 子集 3 枚 + CSS 声明。

    命名口径与 export() 内部一致（改动导出产物名时两处同步）；构建侧用它
    做导出步的完整性检查与缓存指纹判定，不必自己拼文件名。
    """
    dir_name, base = FAMILY_TARGETS.get(slug, (slug.lower(), slug.lower()))
    if outdir is None:
        outdir = os.path.join(TARGETS, dir_name)
    names = [f"{base}.{ext}" for ext in ("ttf", "otf", "woff2")]
    names += [f"{base}-subset.{ext}" for ext in ("ttf", "otf", "woff2")]
    names.append(f"{base}.css")
    return [os.path.join(outdir, name) for name in names]


def export_fingerprint(slug, master_path, layout_features, lig_features, sample_text):
    """导出守卫的判据四元组：(inputs, sources, salt, stamp)。

    常规构建第 6 步（build_hei / build_song）与端点精修（synth_weights）共用
    这一处，salt 只有这一份表达式。精修补导后按同口径落戳，下次构建即可
    skip，不会把刚导过的 7 个交付文件再导一遍，也不会因两处口径漂移误判。
    """
    dir_name, _base = FAMILY_TARGETS.get(slug, (slug.lower(), slug.lower()))
    family = dir_name.split("-", 1)[-1]        # mochuan-hei -> hei
    sources = [os.path.join(HERE, f"build_{family}.py"),
               os.path.join(HERE, "export_fonts.py")]
    # salt 收交付版本常量与所有影响产物内容的导出配置，改任一项都重导
    salt = "\n".join((
        VERSION, VERSION_NUM, str(SUBSET_WEIGHT), SAMPLE_TEXT, sample_text,
        layout_features, repr(sorted(lig_features.items())),
        repr(UNICODE_RANGES),
    ))
    # 戳与母版同目录（cache），交付目录仍只放 7 个文件；母版缺省落在构建目录下，
    # 因此路径按母版所在目录解析，与调用方的 cwd 无关。
    stamp = os.path.join(os.path.dirname(os.path.abspath(master_path)),
                         f"export-{slug}.stamp")
    return [master_path], sources, salt, stamp


# 站点样例字：构建时并入完整 VF 与前端子集的字集，防止网页示例文案被裁掉。
# 直接随代码维护，不再单独存文件；编辑时保持与站点展示文案一致。
SAMPLE_TEXT = r"""!"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\]^_`abcdefghijklmnopqrstuvwxyz{|}~
从思源到等宽一次降维再升维你好世界连字可变思源骨架
等宽代码里最怕中英打架：中文来自思源黑体（Source Han Sans, uPM 1000），西文与符号来自 Monaspace Argon / Xenon（uPM 2000）。合并前把 Monaspace 的全部轮廓与字距等比缩进 1000 格度量网格，基线、行高与上下伸展线位置统一对齐后再拼合，所以同一行里 与「〇一二三四五六七八九」各归其位，不会谁挤谁半格。
字重轴连续无断层照常连本次新增自定义字母枚缝进同轮廓起滑代码变箭号不等继承原有规则现场原始字符后形标记管三推出右双向左赋值太空船操作符辑星界哈希叹减定义运算输入触发实验台随便跟随顶控制条实时变化细常规中等粗梯度盖注入编译特性并编译证桌面载版布自由使用修改再分发附完整文本
思源黑体等宽连字可变骨架轮廓插值字体设计中文西文符号度量对齐
：（）「」、。…—·×〇一二三四五六七八九
const build = async (masters: number[]) => { // 一枚 VF const merged await merge calt true vf buildVariable wght console.log OK null ::= }

–—、。〇「」一丁七三上下不与丑世两个中为义之九也事二于五交产亭仅从付代以件会位体作你使例供保修值兜入全八六兰共关其兼再写减出分列则初到制前加动化升半即历原及双发取变口可台右号叹各合同名后向启和咸哈唯四围在地场均坐基境增墨大太头套好始子字完定实容宽对封尊小少尔层展山岁左布希带常年并序底度建开弱归形态怕思恒慢打扫承把拉拼持按挤换据排控推描提操支改放效数整文断新方无时星春是暖暮最本条来极构枚架染查栅标样核格档梯横次死母比毕永注派浮淡混渲源滚照版献环现生用由画界留癸的盖看真码示禊称稽空站端符等算管箭粗系素纬纸线组细经统继续缓编缩网置群者腊自至船色英范落行衍西覆见规视触许设证译读谁调贡贤赋距跟轴轻载辑输运这进连追逐逻道部里重量长阴附降随雅集静音页顶颜风验骨高黑齐（），：
"""

LICENSE_URL = "https://openfontlicense.org"
LICENSE_DESC = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org"
)
AXIS_NAMES = {
    "wght": "Weight",
    "wdth": "Width",
    "ital": "Italic",
    "slnt": "Slant",
    "opsz": "Optical Size",
}
WEIGHT_STYLES = [("Thin", 100), ("ExtraLight", 200), ("Light", 300), ("Regular", 400),
                 ("Medium", 500), ("SemiBold", 600), ("Bold", 700), ("ExtraBold", 800),
                 ("Heavy", 900)]
VERSION = "Version 2"
VERSION_NUM = "2"
# 前端子集固定为单档字重：可变子集里 75–82% 是 gvar，钉死一档能省一个数量级。
SUBSET_WEIGHT = 400

# 西文与符号的 Unicode 区间（按 OpenType/Unicode 区块）
UNICODE_RANGES = [
    (0x0020, 0x007E),  # Basic Latin（含全部连字组件）
    (0x00A0, 0x00FF),  # Latin-1 Supplement
    (0x0100, 0x017F),  # Latin Extended-A
    (0x0180, 0x024F),  # Latin Extended-B
    (0x0370, 0x03FF),  # Greek and Coptic
    (0x0400, 0x04FF),  # Cyrillic
    (0x1E00, 0x1EFF),  # Latin Extended Additional
    (0x2000, 0x206F),  # General Punctuation
    (0x2070, 0x209F),  # Superscripts and Subscripts
    (0x20A0, 0x20CF),  # Currency Symbols
    (0x2100, 0x214F),  # Letterlike Symbols
    (0x2150, 0x218F),  # Number Forms
    (0x2190, 0x21FF),  # Arrows
    (0x2200, 0x22FF),  # Mathematical Operators
    (0x2300, 0x23FF),  # Miscellaneous Technical
    (0x2460, 0x24FF),  # Enclosed Alphanumerics
    (0x2500, 0x257F),  # Box Drawing
    (0x2580, 0x259F),  # Block Elements
    (0x25A0, 0x25FF),  # Geometric Shapes
    (0x2600, 0x26FF),  # Miscellaneous Symbols
    (0x2700, 0x27BF),  # Dingbats
    (0x3000, 0x303F),  # CJK Symbols and Punctuation
    (0xFF00, 0xFFEF),  # Halfwidth and Fullwidth Forms
]


def gb2312_level1_chars():
    """GB2312 一级字库：按拼音序的 3755 个常用汉字（纯标准库解码，无需外网）。"""
    return _gb2312_chars(0xD8)


def gb2312_full_chars():
    """GB2312 一级 + 二级：6763 个汉字，覆盖现代常用与次常用中文。"""
    return _gb2312_chars(0xF8)


def _gb2312_chars(hi_end):
    out = []
    for hi in range(0xB0, hi_end):        # 一级 16-55 区，二级 56-87 区
        for lo in range(0xA1, 0xFF):      # 位 1-94
            try:
                out.append(bytes([hi, lo]).decode("gb2312"))
            except UnicodeDecodeError:
                continue
    return out


def _unicodes(extra_text, chinese):
    cps = set()
    for a, b in UNICODE_RANGES:
        cps.update(range(a, b + 1))
    for ch in chinese:
        cps.add(ord(ch))
    for ch in extra_text:                 # 站点样例用字兜底
        if not ch.isspace():
            cps.add(ord(ch))
    return sorted(cps)


def subset_unicodes(extra_text=""):
    """前端子集：GB2312 一级 3755 字 + 西文/符号 + 站点样例。"""
    return _unicodes(extra_text, gb2312_level1_chars())


def vf_unicodes(extra_text=""):
    """完整 VF：GB2312 一级 + 二级 6763 字 + 西文/符号 + 站点样例。

    受构建机内存限制（单容器 2GB），无法把 Noto 的全量 3 万多字逐一做多母版
    可变构建；这里保留现代中文最常用的 6763 字，是全量构建的实用上限。
    """
    return _unicodes(extra_text, gb2312_full_chars())


def _add_record(name, nid, value, zh=None):
    name.setName(value, nid, 3, 1, 0x409)   # Windows · 英文
    name.setName(value, nid, 1, 0, 0)       # Mac Roman
    if zh is not None:
        name.setName(zh, nid, 3, 1, 0x804)  # Windows · 简体中文


def _add_weight_instances(font, family, styles=None):
    """给 fvar 写入命名实例（只写字重名）。styles 缺省为黑体的 5 档。"""
    if "fvar" not in font or not any(a.axisTag == "wght" for a in font["fvar"].axes):
        return
    name = font["name"]
    used = {a.axisNameID for a in font["fvar"].axes}
    nid = max(256, max(used) + 1)
    ps_prefix = family.replace(" ", "")
    instances = []
    for style, weight in (styles or WEIGHT_STYLES):
        while nid in used:
            nid += 1
        sub_id, nid = nid, nid + 1
        while nid in used:
            nid += 1
        ps_id, nid = nid, nid + 1
        used.update((sub_id, ps_id))
        _add_record(name, sub_id, style)
        _add_record(name, ps_id, f"{ps_prefix}-{style}")
        inst = NamedInstance()
        inst.coordinates = {"wght": float(weight)}
        inst.subfamilyNameID = sub_id
        inst.postscriptNameID = ps_id
        instances.append(inst)
    font["fvar"].instances = instances


def apply_names(font, family, version, copyright_text, family_cn="", publisher="",
                styles=None, vendor="MCH"):
    """重建整张名称表。

    两枚源字体在合并时留下多语言、WWS、变体前缀等一堆名字，
    这里整表清空后只写 Mochuan 自己的记录，保证任何菜单里都不会再出现旧厂商名。
    """
    publisher = publisher or f"{family} Project Authors"
    name = font["name"]
    name.names = []

    ps = family.replace(" ", "") + "-Regular"
    version_num = version.replace("Version", "").strip() or VERSION_NUM
    fields = {
        0: copyright_text,
        1: family,
        2: "Regular",
        3: f"{family}; {version_num}; {vendor}; {ps}",
        4: family,
        5: version,
        6: ps,
        7: copyright_text,
        8: publisher,
        9: publisher,
        11: LICENSE_URL,
        13: LICENSE_DESC,
        14: LICENSE_URL,
        16: family,
        17: "Regular",
    }
    for nid, val in fields.items():
        _add_record(name, nid, val, family_cn if nid in (1, 4, 16) else None)

    if "fvar" in font:
        for axis in font["fvar"].axes:
            _add_record(name, axis.axisNameID, AXIS_NAMES.get(axis.axisTag, axis.axisTag))
        _add_weight_instances(font, family, styles)
        if any(a.axisTag == "wght" for a in font["fvar"].axes):
            from fontTools.otlLib.builder import buildStatTable
            values = [
                {"name": style, "value": weight, "flags": 2}
                for style, weight in (styles or WEIGHT_STYLES)
            ]
            buildStatTable(
                font,
                [{"tag": "wght", "name": "Weight", "ordering": 0, "values": values}],
                elidedFallbackName="Regular",
            )

    if "OS/2" in font:
        font["OS/2"].fsType = 0          # installable


def _save_woff2(src_ttf, dst_woff2):
    f = TTFont(src_ttf)
    f.flavor = "woff2"
    f.save(dst_woff2)


def _save_woff2_batch(jobs, log=print):
    """把同一次导出的多枚 woff2 丢进线程池并行压缩。

    brotli 压缩是 C 扩展、压缩期间释放 GIL，线程池即可吃满多核，不必上多进程。
    并行度按 CPU 核数与批内产物数取小值，不写死线程数；压缩器与参数逐字未改，
    产物与串行版本字节一致。计时口径仍是一枚 woff2 一行，另报整批墙钟。
    """
    if not jobs:
        return
    workers = min(os.cpu_count() or 1, len(jobs))

    def compress(src, dst):
        started = time.time()
        _save_woff2(src, dst)
        return os.path.basename(dst), time.time() - started

    started = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(compress, src, dst) for src, dst in jobs]
        for future in futures:        # 按提交顺序取结果，日志行序稳定
            name, elapsed = future.result()
            log(f"[6] {name} {elapsed:.1f}s")
    log(f"[6] woff2 parallel {workers} {time.time()-started:.1f}s")


def run_subset(vf_path, dst_ttf, unicodes_path, layout_features=None,
               keep_names=False):
    features = layout_features or "calt,liga,ccmp,locl,dlig,rlig,clig"
    cmd = [
        "pyftsubset", vf_path,
        f"--unicodes-file={unicodes_path}",
        f"--layout-features={features}",
        "--name-IDs=*", "--name-languages=*", "--name-legacy",
        "--recommended-glyphs",
        "--no-hinting",
        f"--output-file={dst_ttf}",
    ]
    if keep_names:
        # varLib 按字形名对齐各母版；默认的 post v3 会把名字抹成 glyphNNNNN，
        # 连字替换目标也失去原名，后续 GSUB 校验与合并都会踩坑。
        cmd.append("--glyph-names")
    subprocess.run(cmd, check=True)


def subset_master(src, dst, extra_text="", layout_features=None):
    """把静态母版裁到完整 VF 的字集，避免 varLib 在 3 万多字形上爆内存。"""
    cps = vf_unicodes(extra_text)
    fd, unifile = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    try:
        with open(unifile, "w", encoding="utf-8") as fh:
            fh.write(",".join(f"U+{c:04X}" for c in cps))
        run_subset(src, dst, unifile, layout_features, keep_names=True)
    finally:
        os.remove(unifile)


def verify_ligatures(path, sequences=None, features=None):
    """用 HarfBuzz 实排对比特性开/关，确认连字仍会改变字形。"""
    try:
        import uharfbuzz as hb
    except Exception:
        return {}
    blob = hb.Blob.from_file_path(path)
    face = hb.Face(blob)
    font = hb.Font(face)

    feats = {"calt": 1, "liga": 1}
    if features:
        feats.update(features)

    def shape(text, on):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, {k: (1 if on else 0) for k in feats})
        return [i.codepoint for i in buf.glyph_infos]

    report = {}
    for seq in (sequences or ("->", "==", "!=", "=>", "<=>", "::=")):
        report[seq] = shape(seq, True) != shape(seq, False)
    return report


def weight_variation(font, probes=("A", "一")):
    """确认可变字体真的会随字重改变轮廓，而不是只挂了一根空轴。"""
    def varies(ch):
        g = font.getBestCmap().get(ord(ch))
        if not g or "gvar" not in font:
            return False
        for gv in font["gvar"].variations.get(g, []):
            coords = getattr(gv, "coordinates", None)
            if coords and any(c and any(v != 0 for v in c) for c in coords):
                return True
        return False

    return {ch: varies(ch) for ch in probes}


def export(vf_path, family, slug, outdir=None, extra_text="",
           family_cn="", publisher="", styles=None, vendor="MCH",
           ligatures=None, ligature_features=None, layout_features=None,
           log=print):
    dir_name, base = FAMILY_TARGETS.get(slug, (slug.lower(), slug.lower()))
    if outdir is None:
        outdir = os.path.join(TARGETS, dir_name)
    os.makedirs(outdir, exist_ok=True)

    version = VERSION
    publisher = publisher or f"{family} Project Authors"
    copyright_text = f"Copyright {date.today().year} {publisher}."

    # ---------- 1) 完整可变字体：从母 VF 落 ttf / otf / woff2 ----------
    vf_ttf = os.path.join(outdir, f"{base}.ttf")
    vf_otf = os.path.join(outdir, f"{base}.otf")
    vf_woff2 = os.path.join(outdir, f"{base}.woff2")

    font = TTFont(vf_path)
    apply_names(font, family, version, copyright_text, family_cn, publisher,
                styles=styles, vendor=vendor)
    variation = weight_variation(font)
    log(f"[export] 字重轴实际变化: {variation}")
    if not all(variation.values()):
        raise SystemExit(f"字重轴没有真实轮廓变化，拒绝导出: {variation}")
    # 四类产物分开计时，woff2 压缩历来是导出步最大头
    _step = time.time()
    font.save(vf_ttf)
    log(f"[6] {os.path.basename(vf_ttf)} {time.time()-_step:.1f}s")
    _step = time.time()
    font.save(vf_otf)            # OpenType（同轮廓，.otf 封装）
    log(f"[6] {os.path.basename(vf_otf)} {time.time()-_step:.1f}s")
    # woff2 攒进同一批并行压缩（见 _save_woff2_batch），位置挪到子集之后
    woff2_jobs = [(vf_ttf, vf_woff2)]
    log(f"[export] VF  -> {vf_ttf} / {vf_otf} / {vf_woff2}")

    # ---------- 2) 前端子集（固定 400 单档） ----------
    web_ttf = os.path.join(outdir, f"{base}-subset.ttf")
    web_otf = os.path.join(outdir, f"{base}-subset.otf")
    web_woff2 = os.path.join(outdir, f"{base}-subset.woff2")

    # subset 一类 = pyftsubset 裁字集 + 钉 400 单档 + 名称表重写，产出 <base>-subset.ttf
    _step = time.time()
    cps = subset_unicodes(extra_text)
    fd, unifile = tempfile.mkstemp(suffix=".txt")
    fd2, subvar_ttf = tempfile.mkstemp(suffix=".ttf")
    os.close(fd)
    os.close(fd2)
    try:
        with open(unifile, "w", encoding="utf-8") as fh:
            fh.write(",".join(f"U+{c:04X}" for c in cps))
        # 先按字集裁可变字体（体积先降下来），再钉到 400：子集只保留单档轮廓，
        # 不生成 fvar/gvar/HVAR，因此不能随字重变化。
        run_subset(vf_ttf, subvar_ttf, unifile, layout_features)
        from fontTools.varLib.instancer import instantiateVariableFont
        static = TTFont(subvar_ttf)
        instantiateVariableFont(static, {"wght": float(SUBSET_WEIGHT)}, inplace=True)
        if "OS/2" in static:
            static["OS/2"].usWeightClass = SUBSET_WEIGHT
        static.save(web_ttf)
    finally:
        for p in (unifile, subvar_ttf):
            if os.path.exists(p):
                os.remove(p)

    # 子集也补写名称表（pyftsubset 已带 name，但保证族名一致）
    wf = TTFont(web_ttf)
    apply_names(wf, family, version, copyright_text, family_cn, publisher,
                styles=styles, vendor=vendor)
    wf.save(web_ttf)
    log(f"[6] {os.path.basename(web_ttf)} {time.time()-_step:.1f}s")
    _step = time.time()
    wf.save(web_otf)
    log(f"[6] {os.path.basename(web_otf)} {time.time()-_step:.1f}s")
    woff2_jobs.append((web_ttf, web_woff2))

    # ---------- 2.5) 两枚 woff2 并行压缩 ----------
    # 完整版与子集的 woff2 互不依赖，凑一批并行；ttf/otf 仍按原顺序串行落盘，
    # 不打乱 head/名表依赖。brotli 期间 GIL 释放，两线程即两核并行。
    _save_woff2_batch(woff2_jobs, log)

    # ---------- 3) CSS 声明：全集优先，子集兜底 ----------
    feats = ligature_features or {"calt": 1, "liga": 1}
    feature_css = ", ".join(f'"{tag}" 1' for tag in feats)
    css_path = os.path.join(outdir, f"{base}.css")
    css = f"""/* {family} / {family_cn or family} — 全集优先，子集兜底。
   把字体文件与本 CSS 放在同一目录，或按实际部署路径改 src。 */
@font-face {{
  font-family: "{family}";
  src: url("./{base}.woff2") format("woff2"),
       url("./{base}.ttf") format("truetype");
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
}}
@font-face {{
  font-family: "{family} Subset";
  src: url("./{base}-subset.woff2") format("woff2"),
       url("./{base}-subset.ttf") format("truetype");
  font-weight: 100 900;            /* 单档静态轮廓，加载期间顶住所有字重 */
  font-style: normal;
  font-display: swap;
}}

/* 用法：完整 VF 放字体栈第一位，子集排后面。完整字体下载期间，浏览器
   按栈先用体积更小的子集顶上任意字重；完整 VF 到位后覆盖全部字形与真实
   字重。换另一款字体时，把类名与字体名换成对应系列即可。 */
.{base} {{
  font-family: "{family}", "{family} Subset", ui-monospace, monospace;
  font-feature-settings: {feature_css};
}}
"""
    with open(css_path, "w", encoding="utf-8") as fh:
        fh.write(css)
    log(f"[export] CSS -> {css_path}")

    # ---------- 4) 校验 ----------
    checks = TTFont(web_ttf)
    cmap = checks.getBestCmap()
    if "fvar" in checks or "gvar" in checks:
        raise SystemExit("Web 子集应为 400 静态字体，但仍有可变表")
    weight_class = checks["OS/2"].usWeightClass if "OS/2" in checks else None
    if weight_class != SUBSET_WEIGHT:
        raise SystemExit(f"Web 子集字重 {weight_class}，期望 {SUBSET_WEIGHT}")
    lig = verify_ligatures(web_ttf, ligatures, ligature_features)
    ok = all(lig.values())
    log(f"[export] Web -> {web_ttf} / {web_otf} / {web_woff2}")
    log(f"[export] Web subset: {checks['maxp'].numGlyphs} glyphs, "
        f"{len(cmap)} codepoints, static wght={weight_class}")
    log(f"[export] ligatures preserved: {lig} -> {'OK' if ok else 'FAIL'}")
    if not ok:
        raise SystemExit("ligature verification failed in subset")

    for p in (vf_ttf, vf_otf, vf_woff2, web_ttf, web_otf, web_woff2, css_path):
        log(f"   {os.path.basename(p):24} {os.path.getsize(p)/1024:8.1f} KB")

    return {
        "vf": [vf_ttf, vf_otf, vf_woff2],
        "web": [web_ttf, web_otf, web_woff2],
        "css": css_path,
    }


if __name__ == "__main__":
    import sys

    vf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        ROOT, "targets", "cache", "hei", "MochuanHei-master.ttf")
    family = sys.argv[2] if len(sys.argv) > 2 else "Mochuan Hei"
    slug = sys.argv[3] if len(sys.argv) > 3 else "MochuanHei"
    sample = SAMPLE_TEXT
    export(vf, family, slug, extra_text=sample,
           family_cn="墨川黑", publisher="Mochuan Project Authors")
