# 墨川设计原理与实现

本文记录墨川两款可变字体（墨川黑 / 墨川宋）的选源依据、字重策略、逐档构建流程、
导出规则、缓存失效机制与验收判据。

- 使用入口、交付清单、仓库目录与常用命令：见 [README.md](../README.md)
- 版本变更与历史口径：见 [changelog.md](./changelog.md)

内容对应原 README.md 的 §2 上游来源、§3 字重策略、§5 墨川黑构建流程、
§6 墨川宋构建流程、§7.1–7.3 导出规则、§8 内存约束、§9 增量构建、§10.1 字体层验收。

---

## 1. 上游源字体与依赖

两款墨川都由开放许可的原字体合并重建，融合逻辑完全一致：中文取思源黑体 /
思源宋体，西文、数字、符号与编程连字取同属 Monaspace 家族的 Argon（黑体）/
Xenon（宋体）。Argon 与 Xenon 字符集几乎一致，只是衬线与否不同，所以 `✓` `✗`
`◍` `⏹` 等符号在两款里都同源于 Monaspace，不再跨族拼接。

| 字体族 | 文件 | unitsPerEm | 源字重轴 | 在墨川中的角色 |
|---|---|---:|---|---|
| Monaspace Argon | `assets/monaspace-argon/MonaspaceArgon-Var.ttf` | 2000 | 200–800（可变，含 wght/wdth/slnt） | 墨川黑的拉丁、数字、符号、`liga` / `ss01–ss10` 连字 |
| Noto Sans SC | `assets/noto-sans-sc/NotoSansSC-VF.ttf` | 1000 | 100–900 | 墨川黑的中文骨架 |
| Monaspace Xenon | `assets/monaspace-xenon/MonaspaceXenon-*.otf` | 2000 | 200–800（七枚静态） | 墨川宋的拉丁、数字、符号、`liga` / `ss01–ss10` |
| Noto Serif SC | `assets/noto-serif-sc/NotoSerifSC-VF.ttf` | 1000 | 200–900 | 墨川宋的中文骨架 |

四者均为 SIL Open Font License 1.1。Argon 与 Xenon 都不含 `ϑ`/`ϖ`/`ϱ`
三个希腊变体，思源黑体 / 宋体也没有，于是由 Fira Code 作为 **donor** 为两款
各补一次轮廓（同许可内借字，不新增授权条款）。墨川自己的授权声明在根目录的
`LICENSE` 里，站点许可证链接直接指向它。

> 注意：`assets/noto-serif-sc/NotoSerifSC-VF.ttf` 才是 25 MB 的有效源文件。

构建期的 Python 依赖（`fonttools` / `uharfbuzz` / `otf2ttf` / `brotli`）与安装
命令见 README.md「构建前检查 › 依赖」。

---

## 2. 字重策略

目标轴统一为 `wght 100–900`，默认 `400`，命名实例铺满九档，且**全部字集
（中文、西文、数字、符号）在 100–900 上都有独立的真实轮廓**，没有把某一端
折叠成邻档：

| wght | 名称 | 中文骨架 | 西文（Argon / Xenon） |
|---:|---|---|---|
| 100 | Thin | 100（宋体 100 由 200 外推补出） | 黑体取 Argon 200；宋体由 200 外推补出 |
| 200 | ExtraLight | 200 | 200（黑体在两档间插值） |
| 300 | Light | 300 | 300 |
| 400 | Regular | 400 | 400 |
| 500 | Medium | 500 | 500 |
| 600 | SemiBold | 600 | 600（黑体在两档间插值） |
| 700 | Bold | 700 | 700 |
| 800 | ExtraBold | 800 | 800（黑体在两档间插值） |
| 900 | Heavy | 900 | 黑体取 Argon 800；宋体由 700 / 800 外推补出 |

上游西文字重有限（Monaspace Argon / Xenon 都是 200–800），中文骨架分别覆盖
100–900 / 200–900。为让**每一个字符**都能随滑杆从 100 到 900 变化，管线额外
做了两件事：

1. **端点外推（主要在宋体）**（`sources/synth_weights.py`）：宋体 Xenon 是七枚
   独立静态 OTF、原生只到 200–800，最细 / 最粗两端的西文用相邻两档轮廓做线性
   外推补出，而不是把端点复用成邻档。黑体 Argon 是可变的 TrueType VF，六档母版
   网格直接跨 100–900 插值，端点母版取 Argon 真实的 200 / 800，无需外推。
2. **宋体西文兼容化**（`sources/compat_convert.py`）：Xenon 的七档静态 OTF 同一
   字形在不同字重里节点数不一致，逐档单独转曲线再重建可变字体会被判不可插值而
   静默跳过。这个模块把七档放在一起做二阶兼容化，保证每档都有独立轮廓、全程可
   插值。Argon 是原生可变字体，跳过这一步。

设计空间只写实际存在的母版位置：

- 黑体：`100, 300, 400, 500, 700, 900` 六个源（`ARGON_SLOT` 把 100 / 900 落到
  Argon 最细 200 / 最粗 800，其余取同名档）。
- 宋体：`100, 200, 300, 400, 500, 600, 700, 800, 900` 九个源。

200/600/800（黑体）与宋体 100 的中文由 `varLib` 在相邻母版之间插值；宋体 100 /
900 两端的西文由 `synth_weights` 外推。黑体六档母版本身就是六套真实轮廓，整条
轴插值出来处处不同形，没有任何一段是“两档同形”。

---

## 3. 墨川黑构建流程

入口：

```bash
bash sources/build.sh hei
# 等价于 python3 sources/build_hei.py
```

脚本先 `os.chdir(targets/cache/hei)`，所有中间文件都落在这个目录；源文件用
`assets/` 下的绝对路径读取。

每步产物旁挂 `.stamp` 指纹戳：输入、源码或参数变化时自动重建，未变则跳过
（见第 6 章）。第 0.5 + 1 步、第 1.5 步、第 2 步、第 2.5 步都是「每档只依赖本档
输入」的独立任务，按档并行；步骤之间严格串行，上一步全部完成才起下一步。

### 第 0.5 步：Argon 实例化与度量对齐

```text
MonaspaceArgon-Var.ttf (TrueType VF, uPM 2000, 轴 wght 200–800 / wdth / slnt)
  ├─ 清掉 GSUB / GPOS 的 FeatureVariations（见下）
  ├─ instantiateVariableFont(wght=ARGON_SLOT[w], wdth=100, slnt=0)  # 钉死三条轴
  └─ scale_upem(..., 1000)                                          # uPM 2000 -> 1000
       └─ Argon-{w}.ttf
```

`scale_upem` 同时缩放轮廓、`hmtx`、`gvar` 等度量数据，不能只改 `head.unitsPerEm`。
Argon 是 TrueType `glyf` 可变字体，无需 CFF→二次曲线那一步。

> Argon 的 GSUB 带「按字重切换」的 `FeatureVariations`：逐档实例化会在不同字重
> 上裁出长度不等的 lookup 列表（轻档 198 / 重档 194），`varLib` 无法合并。所以
> 实例化前先把 GSUB / GPOS 的 `FeatureVariations` 统一清掉，让六档保留同一套
> 完整 lookup。

第 0.5 步与第 1 步在代码里是同一个逐档 worker（`_instantiate_weight`）：同一档的
Argon 实例化与思源实例化一起跑完、一起落 `.stamp`。

### 第 1 步：实例化静态母版

对 `WEIGHTS = [100, 300, 400, 500, 700, 900]`：

```text
MonaspaceArgon-Var.ttf --instantiate wght=ARGON_SLOT[w]--> Argon-{w}.ttf
NotoSansSC-VF.ttf       --instantiate wght=w-------------> SHS-{w}.ttf
```

`ARGON_SLOT = {100: 200, 300: 300, 400: 400, 500: 500, 700: 700, 900: 800}`
只决定西文母版从 Argon 哪个字重取形（Argon 原生只有 200–800）。实例化后断言
`fvar` / `gvar` 已消失，避免把可变表带进 `Merger`。

黑体是六档母版网格：端点母版直接取 Argon 真实的 200 / 800，200 / 600 / 800 由
`varLib` 插值，所以无需 `synth_weights` 的端点外推。

### 第 1.5 步：清理静态母版的变量布局

实例化后的 `BASE/GDEF/GSUB/GPOS` 仍可能带 `VarStore`，`Merger` 没有对应
mergeMap。脚本会：

1. 清掉 `VarStore` / `ItemVariationStore` / `FeatureVariations`；
2. 把 `BASE` 降到 1.0，`GDEF` 降到 1.2；
3. **删掉思源侧的 `GSUB/GPOS/GDEF`**。

第 3 点是有意为之：`Merger` 拼接两张 GSUB 时不会重写链式规则里的嵌套
lookup 下标，Argon 的 `liga` / `ss01–ss10` 链会整体错位。中文侧没有必须
保留的编程连字，所以合并后 GSUB/GPOS 就是 Argon 的原表。

本步原地改写两档输入、不落 `.stamp`（改与不改都幂等，重写代价小）。

### 第 2 步：合并静态母版

```text
sanitize_notdef(Argon-{w}.ttf)  → Argon-{w}-fix.ttf
Merger.merge([Argon-{w}-fix.ttf, SHS-{w}.ttf])
  → 重建 hmtx / 删 vmtx / 修 post / 写 usWeightClass
  → normalize_glyphs.normalize_font(font, "hei", w)      # 2.2 符号单宽化
  → ligature_chevron.rebuild_ligatures(font, "hei", w)   # 2.3 连字重画
  → font.save("Merged-{w}.ttf")
```

合并与两个就地改造共用**一次 load/save**：`Merger` 出的字体对象留在内存里接着跑
符号规范化与连字重画，最后只落一次盘。缓存指纹因此把 `build_hei.py`、
`normalize_glyphs.py`、`ligature_chevron.py` 三个源码与两枚输入一并计入，改任一处
都会重跑本步（见第 6 章）。

关键处理：

1. **顺序**：Argon 在前。`Merger` 给后来者的重名字形加 `.1` 后缀，这样西文
   保住 Argon 的原名、原轮廓、原度量，GSUB 里的字形引用继续有效；中文重名
   字形变成 `.1` 副本。
2. **`.notdef`**：侧车先改名为 `notdefArgon`，否则 `Merger` 的 mega order
   会改名而 `hmtx` 不跟，保存时 `KeyError`。
3. **hmtx 重建**：`Merger` 对重名/新增字形的水平度量不可靠，按最终
   `glyphOrder` 从两个源重新拼 `hmtx`；西文侧后写入，覆盖同名度量。
4. **删 `vmtx`**：只覆盖思源字形，留在包里会干扰 `varLib`。
5. **修 `post`**：按最终字形序重建 `extraNames`，避免新增字形退化成
   `glyphNNNNN`。
6. **原地规范化与连字重画**：合并结果在同一对象上做完 2.2 / 2.3 两小步再落盘；
   顺序固定为先 2.2 后 2.3，连字几何全部从同一份 `glyf` 里的同档 `<>`（含
   `plus` 的横杠）读出，不取 `bar`。

### 第 2.2 步：TUI 符号单宽化

TUI 按每个码点 1 个拉丁格计宽，而部分符号从上游继承了 1000 单位全宽、
轮廓超出格子，或根本缺字。`normalize_glyphs.py` 在合并母版上、`varLib`
之前统一处理，保证可变轴各档的 advance 一致，重建出的 `HVAR` 不会留下
符号宽度变化。

覆盖 **87 个码点**：

- 状态与几何：`○ ◉ ✓ ✗ ◍ ◐ ‼ ● ▶ ▼`
- 箭头与 UI：`↑ ↓ ⇄ → ← · … $ C ⏱ ⏹ ✎ ⌘`
- 制表：`─ │ ┃ ╭ ╮ ╯ ╰`
- 希腊主字母 49 个（大写 Α–Ω 去掉未分配的 U+03A2，小写 α–ω 含词尾 ς）
- 希腊数学变体：`ϵ ϑ ϖ ϱ ϕ`
- 拉丁与数学：`ƒ ? ⊆`

处理规则：

| 模式 | 作用 | 例子 |
|---|---|---|
| `fit` | 等比缩进目标框后居中 | 圆点、箭头、`⌘`、`⇄` |
| `cap` | 只在超框时缩小，保留字重变化 | `‼` |
| `keep` | 只改 advance，不动字形 | 希腊字母、`?`、`⊆` |
| `box_h` | 只水平收 1 个单位，保留制表接缝 | `─ │ ┃ ╭ ╮ ╯ ╰` |

- 黑体所有目标 advance 统一为 **615**（= Argon 半宽格），宋体统一为 **620**
  （= Monaspace 半宽格）；`○`/`●` 在状态与 UPL 两处共用同一字形，不重复补字。
- 缺字补齐：黑体的 `◍`/`✗`/`⏹` 已由 Monaspace Argon 原生提供，无需借字；
  黑体与宋体的 `ϑ`/`ϖ`/`ϱ` 因 Monaspace 与思源都不含，统一从 Fira Code 借轮廓；
  `⏱`/`✎` 用 `RecordingPen` 程序化绘制成单色图标，不引入彩色/位图表。`‼`
  始终保持一个码点、一个字形，不拆成两个 `!`。
- 制表线保留左右各 5 单位的接缝溢出；黑体只把右侧多出的 1 个单位收回。
- 幂等交给外层指纹戳：`normalize_font` 每次都从头算，不再读字体内的 marker；
  命令行入口 `normalize_master` 先写临时名再 `os.replace` 原子替换，失败不会留下
  半成品。

### 第 2.3 步：以 `<>` 为母版重画八枚连字

`ligature_chevron.py` 以每档母版自带的 `<>`（`less_greater`）为唯一几何母版，
重画 bar 族 5 枚、新增 plus 族 3 枚：

| 连字 | 字形 | 占格 | 组件（左→右） |
|---|---|---:|---|
| `<\|>` | `less_bar_greater` | 3 | less + bar + greater（`<>` 中缝加竖线） |
| `<\|` | `less_bar` | 2 | less + bar（删右 chevron） |
| `\|>` | `bar_greater` | 2 | bar + greater（删左 chevron） |
| `<+>` | `less_plus_greater.liga` | 3 | less + plus + greater（中竖线换 plus 十字） |
| `<+` | `less_plus.liga` | 2 | less + plus（删右 chevron） |
| `+>` | `plus_greater.liga` | 2 | plus + greater（删左 chevron） |
| `>>` | `greater_greater` | 2 | greater + greater（双右 chevron） |
| `<<` | `less_less` | 2 | less + less（双左 chevron） |

几何口径（B2 紧贴：部件直接取同档 `<>` 的实尺，不缩放、不改角度、不摊格）：

- 单格 620u，八枚连字 advance 恒 620；字形原点在最后一格的起点。
- chevron 的几何不是常数，逐档从该档 `<>` 归一化读出：竖直端面高 `face`、臂厚
  `arm`、中缝宽 `seam`、腰口高 `waist`、臂端面内侧角点 `end`，加上端面中心
  `center` 与半高 `half`。臂的斜率是这些量算出的结果（上游 `<>` 臂角实测 33.2°，
  非 45°），不写死角度。400 档 hei 实测：中柱宽 84、高 712、端面高 72、臂厚 79.7。
- 排布按「列」定位：`<>` 的中柱是一列（宽 2×`seam`、高 2×`half`），竖线与十字
  占这一列；相邻 chevron 共享该列列心，臂端面贴列边缘、尖点朝外；两枚同向
  chevron 之间没有列，后一枚的墨迹左缘直接等于前一枚的墨迹右缘。所有相接处的
  目标间隙恒为 0——列相接实测为负值（臂端面内侧角点伸进列内，即贴合），同向
  chevron 相接实测为 0。
- 竖线即同档 `<>` 的中柱本身（400 档 hei 宽 84u、高 712u、y −28..684）；十字 =
  中柱作竖杠 + 同档 `plus` 本体的横杠（400 档 hei 宽 474u、厚 81u），横杠纵向
  中心对齐中柱中心（整数坐标下允许 0.5u 取整），不加高、不改中柱。
- 居中：整枚字形在所占格数（2 格 1240u / 3 格 1860u）内按墨迹包围盒居中，两侧
  留白 = 格宽与墨迹宽之差。
- 轮廓拆分随族惯例：hei 用分离轮廓（每枚 chevron 拆成两只臂形 + 两块缝帽，
  Argon 风格），song 合成单条轮廓（Xenon 风格）。
- 硬约束：15 枚母版（hei 6 档 + song 9 档）里八枚字形的轮廓点数必须逐档完全一致，
  否则 `varLib` 无法合并；每枚字形都是定长点列，与字重无关。
- 只写 `glyf` / `hmtx` / `post` / `maxp` 与 `GSUB`，不加 `cmap`；八枚之外的字形
  一个点都不动。

400 档 hei 实测墨迹宽与相接间隙（负值表示贴合，不是分离）：

| 字形 | 墨迹宽 | 相接间隙 |
|---|---:|---:|
| `bar_greater` | 572 | −47 |
| `less_bar` | 572 | −47 |
| `less_bar_greater` | 1060 | −47 ×2 |
| `greater_greater` / `less_less` | 1070 | 0 |
| `plus_greater.liga` / `less_plus.liga` | 767 | −242 |
| `less_plus_greater.liga` | 1060 | −242 ×2 |

宋体同档同构，数值随上游 `<>` 的端面与中缝差异各有出入（墨迹宽与相接间隙同为
负值或 0，不出现正间隙）。

GSUB 挂载：bar 族五枚沿用母版既有特性（`|>` 与 `<|` 在 `ss05`，其余在原属
`liga` / `ss` 特性）。plus 族三枚新挂 `calt`，三层结构照搬母版 `ss03` 的
`less` + `hyphen` + `greater` 链：

1. type-6 上下文链：命中 `plus+greater` / `less+plus` / `less+plus+greater`
   后调第 0 位的连字 lookup；
2. type-4 连字替换：三串各合成一枚连字字形，长匹配优先；
3. type-2 多形替换：把连字展开成以 `emptyAdvanceWidth` 打头的 n 字形，占 n 格
   而不是 1 格。

三个 lookup 追加在 `calt` 的 lookup 链尾，标记沿用上游的 `IgnoreMarks`；既有
`calt` / `liga` / `ss01–ss10` 的 lookup 一个都不改。

### 第 3 步：保留 Argon 的布局表

黑体与宋体同构：合并时在第 1.5 步删掉思源侧布局表后，`Merged-{w}.ttf` 的
`GSUB`/`GPOS` 就是 Argon 原表——`liga` 与 `ss01–ss10` 的编程连字、`calt`
的字形疏密修补全部原样继承。这依赖第 1.5 步先清掉 `FeatureVariations`，使六档
母版持有同一套完整 lookup，`varLib` 才能在各档间一致地重建。

八枚连字的重画与 `calt` 注入已在第 2.3 步就地完成，本步不再改布局表。

### 第 3.5 步：裁静态母版到完整 VF 字集

`Noto` 全量 3 万多字形 × 6 母版会撑爆内存。合并后、写
designspace 前，先把每个 `Merged-{w}.ttf` 裁到：

- GB2312 一级 + 二级 **6763** 汉字；
- 拉丁、希腊、西里尔、标点、箭头、数学、制表、几何、全角等 Unicode 区间；
- `export_fonts.SAMPLE_TEXT` 里的站点样例字（随脚本维护）。

输出 `MergedFull-{w}.ttf`。裁剪用 `pyftsubset --glyph-names`，保留字形名，
因为 `varLib` 按字形名对齐各母版；默认的 `post` v3 会把名字抹成
`glyphNNNNN`，连字目标和后续校验都会失效。

### 第 4 步：designspace + varLib

```python
AxisDescriptor(tag="wght", name="Weight",
               minimum=100, maximum=900, default=400)
SourceDescriptor(filename=f"MergedFull-{w}.ttf",
                 location={"Weight": float(w)})
```

写出 `MochuanHei.designspace`，然后：

```python
vf, *_ = fontTools.varLib.build("MochuanHei.designspace")
```

断言 `fvar` 轴为 `("wght", 100, 900, 400)`。

### 第 4 步（续）：命名、许可证、命名实例

`export_fonts.apply_names` 清空整套 `name` 表，只写墨川自己的记录：

- family：`Mochuan Hei`，中文名：`墨川黑`；
- PostScript 名：`MochuanHei-Regular`；
- version：`Version 1`；
- Unique ID：`Mochuan Hei; 1; MCH; MochuanHei-Regular`；
- 九个 `fvar` 命名实例：Thin…Heavy；
- `STAT` 表九个字重值；
- OFL 描述、许可证 URL、`fsType=0`。

然后保存 `targets/cache/hei/MochuanHei-master.ttf`。

### 第 4.5 步：端点细化

`sources/synth_weights.py hei` 把首轮构建里被夹住的 100 / 900 端点补成独立
轮廓，再重建一次 VF：

```text
MochuanHei-master.ttf
  ├─ 实例化 100/300/400/500/700/900 六个静态母版
  ├─ 100 档：把仍是 300 轮廓的字形，按 300→500 的方向外推到 100
  ├─ 900 档：把仍是 700 轮廓的字形，按 500→700 的方向外推到 900
  └─ 六源 designspace -> varLib.build -> 细化后的 MochuanHei-master.ttf
```

- 只替换「和邻档几乎同形」的字形，真正设计过的中文字形原样保留；判定带
  亚像素容差（`SAME_TOL`），因为端点复用经 varLib 重建后只剩 <1 单位的取整差。
- 外推是逐点线性插值（复合字形按变换矩阵插值），并同步 `hmtx`。
- 首次运行会把原母版备份成 `MochuanHei-master.pre-refine.ttf`。
- 完成后自动接导出（第 6 步），`--no-export` 可只重写母版。

### 第 5 步：母版验证

```text
- fvar: wght 100–900, default 400
- gvar: A / 一 都有真实轮廓变化
- 端点: 西文 e / g / A / 0 在 100≠300、700≠900 上轮廓不同（六档真实轮廓）
- GSUB: calt / liga / ss01-ss10 存在，且 Monaspace 编程连字能触发
- cmap: 永、和、九、年、墨、川 均存在
```

`synth_weights.py` 结束时打印 `endpoint probes`，直接给出 100-300 / 700-800 /
800-900 的画布是否不同，可用于确认端点没有仍然复用邻档。

### 第 6 步：导出

`export_fonts.export` 读取 `MochuanHei-master.ttf`，重新应用名称，然后写入
`targets/mochuan-hei/`：

```text
targets/mochuan-hei/mochuan-hei.ttf
targets/mochuan-hei/mochuan-hei.otf
targets/mochuan-hei/mochuan-hei.woff2
targets/mochuan-hei/mochuan-hei-subset.ttf
targets/mochuan-hei/mochuan-hei-subset.otf
targets/mochuan-hei/mochuan-hei-subset.woff2
targets/mochuan-hei/mochuan-hei.css
```

整批 7 个文件共用一个指纹戳（落在 `targets/cache/hei/export-hei.stamp`）：母版、
导出源码与配置不变，且 7 个文件齐全才跳过。

---

## 4. 墨川宋构建流程

入口：

```bash
bash sources/build.sh song
# 等价于 python3 sources/build_song.py
```

工作目录 `targets/cache/song/`。第 1 / 1.5 / 2 / 2.5 步按档并行，第 0 步是七档
联合转换、整段单进程；缓存判据与黑体同构（见第 6 章）。

### 第 0 步：Monaspace OTF → 可插值的 TTF 母版

对九档 `WEIGHTS = [100…900]`，按 `MONA_MAP` 取实际静态文件：

```text
100/200 → ExtraLight
300     → Light
400     → Regular
500     → Medium
600     → SemiBold
700     → Bold
800/900 → ExtraBold
```

**不能逐档单独 `otf2ttf`**：Monaspace 是七枚独立静态 OTF，同一字形在不同字重里
的控制点数量并不一致（`e f L R 5 6 8 9`、`five/eight` 等）。逐档各自做三次→二次
曲线转换后，同一字形跨档的节点拓扑对不上，`varLib` 重建会逐条打印
`glyph X has incompatible masters; skipping` 并静默退回默认母版——结果就是这些
西文完全不随字重变化。

`sources/compat_convert.py` 把七档放在一起处理：

```text
MonaspaceXenon-*.otf (CFF, uPM 2000) × 7
  ├─ 逐字形比较七档的三次控制点结构
  ├─ 结构一致：Cu2QuMultiPen 七档联转二次曲线（输出仍互相兼容）
  ├─ 结构不一致：以 Regular 为基准取形，按字重差做轮廓法向加粗/减细
  └─ scale_upem(..., 1000) -> MonaXenon-{w}.ttf
```

- 法向偏移量 `d(w) = 17*(w-400)/100`（uPM 2000），由 `bar` 竖干宽度
  （126/160/194/228/262/296/330）线性拟合而来，每 100 字重约 ±34 单位。
- 天生不同构的字形只占少数，其余绝大多数走七档联转，保住真实字形。
- 100 / 900 先用 `MONA_MAP` 映射到 ExtraLight / ExtraBold，再由第 3.5 步端点
  细化把这两端外推成独立轮廓（见本章末）。
- 运行结束打印 `[compat] N 原生兼容 / M 法向合成 / K 单档处理`。
- 七档产物共用一个戳：任一枚缺失或指纹失效，整批重跑。

### 第 1 步：思源宋体实例化

```text
NotoSerifSC-VF.ttf (wght 200–900)
  └─ instantiateVariableFont(f, {"wght": max(200, w)}, inplace=True)
       └─ SongSHS-{w}.ttf
```

- 100 实例化为 200，首轮 100 与 200 轮廓一致（中间态，端点细化后 100 会外推成
  独立的细体，见第 3.5 步）；
- `updateFontNames=False`，避免源 VF 的 STAT 缺 800 档时实例化报错；
- 删除 `BASE/GDEF/GSUB/GPOS/STAT/vhea/vmtx/VORG`。中文侧布局表不参与
  合并，原因同黑体：`Merger` 会错位 Monaspace 的链式 lookup。

### 第 1.5 步：垂直度量对齐

把每档 `MonaXenon-{w}.ttf` 的 `hhea` 与 `OS/2` 垂直度量改成对应
`SongSHS-{w}.ttf` 的值，并写入 `OS/2.usWeightClass = w`。这样中英基线、
行高、升降部在同一行里对齐。本步原地改写、不落 `.stamp`。

### 第 2 步：合并

```text
sanitize_notdef(MonaXenon-{w}.ttf)  → MonaXenon-{w}-fix.ttf
Merger.merge([MonaXenon-{w}-fix.ttf, SongSHS-{w}.ttf])
  → 重建 hmtx / 删 vmtx / 写 usWeightClass / 修 post
  → normalize_glyphs.normalize_font(font, "song", w)      # 2.2 符号单宽化
  → ligature_chevron.rebuild_ligatures(font, "song", w)   # 2.3 连字重画
  → font.save("SongMerged-{w}.ttf")
```

Monaspace 在前，保住 `calt/liga/ss01–ss10` 的字形引用；思源在后。之后同
黑体：按 mega order 重建 `hmtx`、删 `vmtx`、写 `usWeightClass`、修 `post`。

**连字注入与黑体同案**：两族都在这一步以 `<>` 为母版重画同样 8 枚连字，
plus 族三枚同样挂进 `calt` 三层链（几何口径见 §3 第 2.3 步）。区别只在轮廓拆分
惯例——hei 分离轮廓、song 合并单轮廓。既有 `calt` 的 texture healing 与
Monaspace 的 `liga` / `ss01–ss10` 全部保留，规则不改。

合并结果与两小步改造共用一次 `load/save`；`build_song.py`、
`normalize_glyphs.py`、`ligature_chevron.py` 与两枚输入一并进指纹。

### 第 2.2 步：TUI 符号单宽化

与黑体共用同一套 87 个码点规范，区别只有格子宽度和供体：

- 宋体目标 advance 统一为 **620**（Monaspace 半宽格），黑体为 615；
- 宋体本来就有的 `◉`、`⏹` 只做 `fit` 收敛，不换字形；
- 宋体缺的 `ϑ`/`ϖ`/`ϱ` 从 Fira Code 取轮廓，按 `θ`/`π`/`ρ` 的中心对齐；
- `⏱`/`✎` 同样程序化绘制，九档母版写入相同轮廓，避免插值抖动。

同样在 `varLib` 之前完成，运行后 `SongMerged` 里的每个目标字形在所有
字重上都是 620，HVAR 没有宽度增量。

### 第 2.3 步：连字重画

与黑体同一模块、同一套几何：八枚连字（bar 族 5 + plus 族 3）、advance 恒 620、
单格 620u、部件按 B2 紧贴排布（不缩放、不摊格，相接间隙恒为 0）、chevron 参数
逐档从该档 `<>` 归一化读出、15 枚母版轮廓点数逐档一致。差异仅在轮廓拆分（song
单轮廓）与目标字形的供体。详见 §3 第 2.3 步。

### 第 2.5 步：裁母版

同黑体，把 `SongMerged-{w}.ttf` 裁到 GB2312 6763 字 + 西文/符号 + 样例字，
输出 `SongMergedFull-{w}.ttf`。九档母版比黑体多三档，内存压力更大。

### 第 3 步：designspace + varLib

九源 `100…900`，轴 `wght 100–900 default 400`，写
`MochuanSong.designspace`，然后 `varLib.build`。断言轴值与黑体相同。

这一步的重建日志里 `skipped` 必须为 0——若出现 `incompatible masters`，说明
第 0 步的 `compat_convert` 没生效，这些西文会退回默认母版。

### 第 3.5 步：端点细化

`bash sources/build.sh refine-song` 调 `sources/synth_weights.py song`：

- **100**：中文与西文都与 200 同形，`whole=True` 整族按 200→300 外推，连中文
  也补出真正的极细体；
- **900**：中文是真实设计（思源宋体到 900），只把仍是 800 轮廓的西文与符号
  按 700→800 外推。
- 首次运行备份为 `MochuanSong-master.pre-refine.ttf`，完成后自动导出。

### 第 4 步：命名与保存

```text
family:      Mochuan Song
中文名:       墨川宋
PostScript:  MochuanSong-Regular
version:     Version 1
Unique ID:   Mochuan Song; 1; MCS; MochuanSong-Regular
vendor:      MCS
```

保存 `targets/cache/song/MochuanSong-master.ttf`。

### 第 5 步：母版验证

- `fvar` 轴 `100/900/400`；
- `gvar` 对 `A`、`一` 都有变化；
- 端点 100≠200、800≠900：西文 `e g L R 5 6 8 9` 与中文 `永 中` 在两端都有独立
  轮廓（`synth_weights.py` 末尾的 `endpoint probes` 给出画布差异）；
- GSUB 至少含 `calt`、`liga`、`ss01`、`ss03`；
- 19 组编程连字至少有一组能通过 HarfBuzz 开关差异验证；
- cmap 含 `永和九年墨川宋`。

### 第 6 步：导出

同黑体，输出 `targets/mochuan-song/` 下 `mochuan-song.*` 与
`mochuan-song-subset.*` 六件字体文件，加一枚 `mochuan-song.css` 声明。整批
7 个文件共用一个戳（`targets/cache/song/export-song.stamp`）。

---

## 5. 导出规则

### 5.1 十四个文件

交付物只放 `targets/<家族目录>`，两族各 7 个文件，合计 14 个；中间产物在
`targets/cache/`，许可证在工程根 `LICENSE`。文件名全小写，目录名与文件名
主干一致：

| 文件 | 字集 | 用途 |
|---|---|---|
| `mochuan-hei/{mochuan-hei.ttf,otf,woff2}` | GB2312 6763 + 西文/符号 | 完整版：桌面安装、网页全量 |
| `mochuan-hei/mochuan-hei-subset.{ttf,otf,woff2}` | GB2312 一级 3755 + 西文/符号 | 前端子集（固定 400） |
| `mochuan-hei/mochuan-hei.css` | — | CSS 声明：`Mochuan Hei` / `Mochuan Hei Subset` |
| `mochuan-song/{mochuan-song.ttf,otf,woff2}` | 同上 | 完整版 |
| `mochuan-song/mochuan-song-subset.{ttf,otf,woff2}` | 同上 | 前端子集（固定 400） |
| `mochuan-song/mochuan-song.css` | — | CSS 声明：`Mochuan Song` / `Mochuan Song Subset` |

CSS 文件里声明两套 `@font-face`（全集 100–900 可变 + 子集单档），并给出把完整
VF 排在前面、子集排在后面的类名示例；完整字体加载期间由子集顶住所有字重，
到位后整页切到完整 VF。
完整版与子集内部族名相同（`Mochuan Hei` / `Mochuan Song`），CSS 的
`font-family` 名只是对外的别名，位于同目录的字体文件用相对 `src` 引用。
许可证在 `LICENSE`，站点通过 `/fonts/LICENSE` 读取，不放进 `targets`。
站点开发时由 Vite 插件把 `/fonts/<目录>/<文件>` 映射到 `targets`，构建时
拷贝到 `website/targets/fonts`。

### 5.2 Web 子集范围

`export_fonts.UNICODE_RANGES` 定义西文/符号区间：

- Basic Latin、Latin-1 Supplement、Latin Extended-A/B、Latin Extended Additional
- Greek and Coptic、Cyrillic
- 常用标点、上下标、货币、字母式符号、数字形式、箭头、数学运算符、
  Miscellaneous Technical、带圈字母数字、制表、方块、几何、杂项符号、
  Dingbats
- CJK 标点、半角/全角形式

中文部分由 `gb2312_level1_chars()` 生成 3755 个一级汉字；完整 VF 用
`gb2312_full_chars()` 生成 6763 个一二级汉字。两者都额外并入
`export_fonts.SAMPLE_TEXT` 的非空白字符，防止网页示例字被裁掉。

### 5.3 版本与 Unique ID

当前交付版本为 **1**，Unique ID 形如：

```text
Mochuan Hei; 1; MCH; MochuanHei-Regular
Mochuan Song; 1; MCS; MochuanSong-Regular
```

版本号出现在两处，改名时必须同步：

1. `sources/build_hei.py` / `sources/build_song.py` 的 `VER = "Version 1"`；
2. `sources/export_fonts.py` 的 `VERSION = "Version 1"` 与
   `VERSION_NUM = "1"`。

只想改交付物名称/版本、不动轮廓时，改完后跑：

```bash
bash sources/build.sh export-hei
bash sources/build.sh export-song
```

`export_fonts.export` 会对母版和 Web 子集重新执行 `apply_names`，所以版本、
UID、命名实例、STAT 都会同步，不需要重跑 `varLib`。

---

## 6. 增量构建与缓存失效

缓存判据在 `sources/cache_fingerprint.py`：每个产物旁挂 `{out}.stamp`，内容是
`sha256(排序后的 inputs 内容 + sources 内容 + salt)`。输入（上游资产、上一步
产物）、生成源码或参数任一变化，指纹即失效，对应步骤自动重建；不再依赖人工删
`targets/cache/` 中间产物。

### 6.1 指纹口径

- `is_fresh(out, inputs, sources, salt, stamp=None)`：产物与戳都在位、且戳里记的
  指纹等于当前指纹，才允许跳过；`write_stamp(...)` 在产物写完后落戳。
- `inputs` 按集合语义排序参与哈希，`sources` 按声明顺序参与；`salt` 收不进文件
  的参数（样例字串、子集字符区间、交付版本常量、布局特性映射等）。
- **head 表归零**：fontTools 每次 `save` 都刷新 `head.created` / `head.modified`，
  与派生的 `checkSumAdjustment`、表目录里 `head` 的校验和一起，在算摘要前归零，
  否则幂等原地重写会让指纹每次都 miss。
- 指纹只决定「跳不跳」，不写进产物本身，因此不改变任何交付文件的字节内容。
- 只看内容不看时间戳：`touch` 或 `git checkout` 改 mtime 但不改内容时不触发重建。
- 整批产出共用一个戳：`out` 传该批代表产物，`stamp=` 显式指定落盘位置（放在
  `targets/cache/`，免得交付目录多出第 8 个文件）；整批文件是否齐全由调用方
  另行确认（第 6 步会先查 7 个文件是否都在位）。

### 6.2 各步覆盖范围

| 步骤 | 产物 | inputs | sources / salt |
|---|---|---|---|
| 黑 0.5+1 | `Argon-{w}.ttf`、`SHS-{w}.ttf` | 对应上游 VF | `build_hei.py` |
| 黑 2 | `Merged-{w}.ttf` | `Argon-{w}-fix.ttf`、`SHS-{w}.ttf` | `build_hei.py`、`normalize_glyphs.py`、`ligature_chevron.py` |
| 黑 2.5 | `MergedFull-{w}.ttf` | `Merged-{w}.ttf` | `build_hei.py`、`export_fonts.py`；salt = 样例字 + `LAYOUT_FEATURES` |
| 黑 6 | 7 个交付文件 | `MochuanHei-master.ttf` | `build_hei.py`、`export_fonts.py`；salt = 版本常量、子集权重、样例、连字特性映射、`UNICODE_RANGES` |
| 宋 0 | `MonaXenon-{w}.ttf` × 9 | 7 枚 Xenon OTF | `build_song.py`、`compat_convert.py` |
| 宋 1 / 2 / 2.5 / 6 | 同黑体对应步骤 | 同构 | 同构 |

无戳、每次重写的步骤：

- 第 1.5 步（hei 剥变量布局存储 / song 对齐垂直度量）原地改写输入，幂等但必写；
- 第 3 步 `designspace + varLib.build` 与第 4 步 `vf.save` 无守卫，幂等构建仍会
  重写母版（黑体母版约 29 MiB）。

### 6.3 常见改动与重建范围

| 改动 | 自动失效范围 | 命令 |
|---|---|---|
| 只改名称/版本/子集范围（Web） | 第 6 步整批重导 | `bash sources/build.sh export-hei` / `export-song` |
| 改 `vf_unicodes()` 或完整 VF 字集 | 第 2.5 步及下游 | 对应全量构建 |
| 改合并逻辑 / 2.2 符号规范化 / 2.3 连字重画 | 第 2 步及下游 | 对应全量构建 |
| 改 `compat_convert.py`（宋体西文兼容化） | 第 0 步七档整批及下游 | 宋体全量构建 |
| 改 `synth_weights.py`（端点外推规则） | 母版原地重写 | `bash sources/build.sh refine-hei` / `refine-song` |
| 改上游实例化方式 | 对应档母版及下游 | 对应全量构建 |
| 彻底重来 | — | 删 `targets/cache/{hei,song}` 后全量构建 |

> 端点细化是幂等的最后一步：母版已是细化后的结果时再跑一次，`refine_vf`
> 会重新实例化、外推，结果稳定。只想改端点方向/幅度就调 `CONFIG` 里的
> `endpoints`，再跑 `refine-*`，不必从头合并九母版。

彻底重来的示例：

```bash
cd <仓库根>
rm -rf targets/cache/hei
bash sources/build.sh hei
```

`targets/cache/` 是生成目录，删除安全；`assets/`、`sources/` 和根目录 `LICENSE`
不要删。

---

## 7. 内存约束

仓内没有任何代码级内存限制（无 `ulimit`、`systemd-run` 或内存上限配置），实际
可用内存由宿主容器的 cgroup 决定——构建机本机实测 `memory.max` 为 64 GiB。
风险点仍是峰值：

1. 思源全量 3 万多字形 × 多母版合并；
2. 宋体九母版的 `varLib.build`；
3. 从 19 MB 母版生成 19 MB TTF/OTF、9 MB WOFF2 及 11 MB Web 文件时的
   `TTFont.save` / Brotli 压缩。

已做的控制：

- 在 `varLib` 前把每个母版裁到 6763 字 + 西文/符号（第 2.5 步）；
- 黑体 6 母版、宋体 9 母版，均不保留全量 3 万字；
- 导出阶段逐个文件保存，只有两枚 WOFF2 用两条线程并行压缩，其余串行；
- 构建脚本与导出脚本分离：母版保存后，OOM 只影响导出，可单独重导。

并行度与实际内存无关，只按核数定：`min(4, max(1, cpu//2))`，且不超过任务数。
第 1 / 1.5 / 2 / 2.5 步按档并行后，同时驻留内存的字体对象数量升到 worker 数量
级，但每档对象是裁前的单档母版，宿主内存不足时需要先把并行度降回 1。

### 中断恢复

如果宋体在导出阶段被杀，而 `targets/cache/song/MochuanSong-master.ttf` 已存在：

```bash
bash sources/build.sh export-song
```

不要从头重跑九母版。若在 `varLib` 阶段被杀：

1. 确认 `targets/cache/song/MochuanSong-master.ttf` 是否完整（`verify_fonts.py` 会报错）；
2. 释放页面缓存/等待回收后重跑 `bash sources/build.sh song`；
3. 仍失败时，先只跑宋体，确保黑体构建进程已退出。

查看 cgroup 事件与当前用量：

```bash
cat /sys/fs/cgroup/memory.events
cat /sys/fs/cgroup/memory.current
cat /sys/fs/cgroup/memory.max
```

`memory.current` 包含可回收页缓存，接近上限不一定代表会 OOM；以
`memory.events` 里的 `oom_kill` 增长为准。

---

## 8. 验收判据

### 8.1 字体层

```bash
cd <仓库根>
python3 sources/verify_fonts.py
```

检查：

- 两枚 master 的 `fvar` 轴都是 `100/900/400`；
- 每族九个命名实例；
- master cmap 覆盖 GB2312 6763 字；
- Web 子集 cmap 覆盖 GB2312 一级 3755 字；
- 两族 master 与 Web 子集都含全部 87 个 TUI 码点，advance 分别恒为 615/620；
- Web 子集是固定 400 的静态字体，不含 `fvar/gvar/HVAR`，`usWeightClass` 为 400；
- 这 87 个字形没有 `HVAR` 宽度增量，字体里没有 `COLR/CPAL/CBDT/sbix/SVG` 表；
- `gvar` 对 `A`、`一` 有真实变化；
- 端点 100≠200 与 800≠900：西文 `e g L R 5 6 8 9`、中文 `永 中` 在八/九档上有
  互不相同的画布（端点已外推，没有折叠成邻档）；
- 黑体、宋体各 19 组连字在子集里仍能触发；
- `targets/mochuan-hei` 与 `targets/mochuan-song` 各恰好 7 个交付文件且非空，
  交付物只放家族目录，中间产物在 `targets/cache/`；`LICENSE` 存在。

单独扫连字：

```bash
python3 sources/verify_ligs.py targets/cache/hei/MochuanHei-master.ttf
python3 sources/verify_ligs.py targets/cache/song/MochuanSong-master.ttf
```

该脚本只扫 `calt` 里的 type-4 连字替换，stdout 恒为 3 条 plus 族记录；其余五枚
bar 族连字分布在 `liga` / `ss` 特性里，属上游特性归位，由 `verify_fonts.py`
的 19 组编程连字用例覆盖。

### 8.2 连字专项断言

| 判据 | 期望 |
|---|---|
| 八枚连字 advance | 恒 620u（uPM 1000） |
| 三格连字（`less_bar_greater` / `less_plus_greater.liga`） | 实排 3 格 1860u，墨迹宽 1060u，居中后两侧各留约 400u 空白（有意收窄，非缺陷） |
| 两格连字（其余六枚） | 实排 2 格 1240u |
| 部件相接 | 竖线/十字占满列、chevron 臂端面贴列边缘；`>>` / `<<` 两枚同向外缘相等。目标间隙恒 0，列相接实测为负值（贴合）、同向实测为 0 |
| 两族同档形状 | 同一档 hei 与 song 的连字轮廓点数一致，varLib 可合并 |

- HarfBuzz 实排取证：`<+>` 3 格 1860u、`<+` / `+>` 各 2 格 1240u，两族一致；
  `<|>` 墨迹宽 1060u，居中于 1860u 格宽内。
- **判断 `calt` 是否生效必须显式设 `calt=0` 做对照**：不传特征不等于关闭 `calt`，
  字体默认特征表本身就会启用它，不设对照会得出「两边都触发」的错误结论。
