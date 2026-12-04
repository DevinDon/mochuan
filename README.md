# 墨川字体

两款中英合并可变等宽字体的源文件、构建脚本、验收工具与最终交付物都在这里。
网页在本仓库的 `website/`，站点直接根据本仓库根目录的 `targets/` 读取字体文件。

两款字体都把 TUI 使用的 87 个状态、几何、箭头、制表与希腊字母符号统一为
单宽字形：黑体 advance 615、宋体 620，所有字重一致，无彩色字形表。

## 预览

在线体验：<https://devindon.github.io/mochuan/>

| 墨川黑 | 移动端 |
|---|---|
| <img src="e2e/baselines/01-hei-top.png" alt="墨川黑"> | <img src="e2e/baselines/06-mobile.png" alt="移动端"> |

## 交付物

`targets/` 下两族各 7 个文件，合计 14 个，是字体与 CSS 的最终产物；
许可证单独放在工程根目录的 `LICENSE`：

```
targets/
├─ mochuan-hei/
│  ├─ mochuan-hei.ttf / .otf / .woff2              完整可变字体（6763 字）
│  ├─ mochuan-hei-subset.ttf / .otf / .woff2       前端子集（3755 字 · 固定 400）
│  └─ mochuan-hei.css                              CSS 声明（全集优先、子集兜底）
└─ mochuan-song/
   ├─ mochuan-song.ttf / .otf / .woff2              完整可变字体（6763 字）
   ├─ mochuan-song-subset.ttf / .otf / .woff2       前端子集（3755 字 · 固定 400）
   └─ mochuan-song.css                              CSS 声明（全集优先、子集兜底）
```

CSS 里的字体名是这四个：`Mochuan Hei`（全集）、`Mochuan Hei Subset`（子集）、
`Mochuan Song`、`Mochuan Song Subset`。用法是把完整 VF 排在前面、子集排在后面：

```css
.my-code {
  font-family: "Mochuan Hei", "Mochuan Hei Subset", ui-monospace, monospace;
}
```

完整 VF 是首选字体族；它下载期间，浏览器按字体栈回落到后面的子集。子集体积小、
先到，`@font-face` 又声明了 `font-weight: 100 900`，所以任意字重都先由它的
400 轮廓顶上；完整 VF 到位后覆盖全部字形与真实字重。每个 CSS 文件里已带完整的
`@font-face` 与类名示例。

这条路线要付的代价是完整 VF 从首屏就开始下载，总流量高于「只加载子集」；
换来的是网络慢时也有子集先显示，完整字体到位后自动接管全部字形和真实字重。

## 目录

```
.
├─ targets/                交付物（14 个文件，见上）+ cache/ 中间产物
│  ├─ mochuan-hei/        黑体交付物
│  ├─ mochuan-song/       宋体交付物
│  └─ cache/              中间产物（母版与中间文件）
│     ├─ hei/             黑体
│     └─ song/            宋体
├─ assets/                 上游源字体，每个字体族一个子目录
│  ├─ fira-code/           FiraCode-VF.ttf（仅 ϑ/ϖ/ϱ donor）
│  ├─ noto-sans-sc/        NotoSansSC-VF.ttf
│  ├─ noto-serif-sc/       NotoSerifSC-VF.ttf
│  ├─ monaspace-argon/     MonaspaceArgon-Var.ttf
│  └─ monaspace-xenon/     MonaspaceXenon-*.otf
├─ sources/                构建源码
│  ├─ build_hei.py         黑体全流程
│  ├─ build_song.py        宋体全流程
│  ├─ compat_convert.py    宋体 Monaspace 七档兼容化（联转二次曲线 + 法向合成）
│  ├─ synth_weights.py     端点外推，补齐 100 / 900 独立轮廓
│  ├─ export_fonts.py      共用导出/子集/命名/CSS/校验
│  ├─ normalize_glyphs.py  87 个 TUI 符号单宽化、补缺字、单色图标
│  ├─ verify_fonts.py      产物验收
│  ├─ verify_ligs.py       扫 GSUB 连字
│  └─ build.sh             统一入口
├─ LICENSE                 交付许可证：OFL 正文 + 各上游版权/保留字体名声明
├─ README.md               本文件
├─ e2e/                    Playwright 网页回归
└─ website/                站点源码（React + Vite，见 website/README.md）
```

## 常用命令

```bash
cd <仓库根>

bash sources/build.sh check          # 只检查源文件是否就位
bash sources/build.sh export-hei     # 用已有黑体母版重出 7 个交付物
bash sources/build.sh export-song    # 用已有宋体母版重出 7 个交付物
bash sources/build.sh hei            # 从头构建黑体（含端点细化与导出）
bash sources/build.sh song           # 从头构建宋体（含端点细化与导出）
bash sources/build.sh refine-hei     # 端点细化后重建黑体母版并导出
bash sources/build.sh refine-song    # 端点细化后重建宋体母版并导出
bash sources/build.sh verify         # 验收字重轴、覆盖、连字、交付文件
```

全部命令在仓库根目录执行。站点通过 Vite 插件在开发时直接读取
`targets`，构建时把它拷进 `website/targets/fonts`，工程目录与网页各用一份，不产生重复的
源文件。

---

## 1. 名称与来历

「墨川」是这套字体的名字，也是它想解决的事：

- **墨**：黑。字形与这份样张都以黑色为主，黑体骨架也落在墨色的底子上。
- **川**：河流。中英两套度量原本各自成体系，合并后要像一条河那样接得上、流得顺；川的三竖也对应等宽栅格的一列列。
- 中文名 **墨川黑** / **墨川宋**，英文名 **Mochuan Hei** / **Mochuan Song**。「黑」「宋」只说明中文骨架来自黑体还是宋体，不是另外两款无关字体。

「川」同时是默认样张里的单字，也是网页首屏右侧那块字板，用来直接看字重变化。

## 2. 原始字体与上游来源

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
> 旧工作区根目录曾有一个 0 字节同名占位文件，已删除，不要把它当源。

---

## 3. 字重策略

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

## 4. 构建前检查

```bash
cd <仓库根>
bash sources/build.sh check
```

它会打印每个源文件的绝对路径，并检查：

- Monaspace Argon VF、Noto Sans SC VF、Noto Serif SC VF、七枚 Monaspace Xenon OTF；
- `LICENSE`；
- 输出目录 `targets/mochuan-hei`、`targets/mochuan-song`（不要求已存在，导出时创建）。

`--check` 只做 `Path.exists()`，不加载字体，不消耗大内存。

### 依赖

```bash
python3 -m pip install fonttools[woff] uharfbuzz otf2ttf brotli
```

- `fonttools`：`varLib`、`instancer`、`Merger`、`pyftsubset`
- `uharfbuzz`：`verify_ligatures` 实际排版对比
- `otf2ttf`：宋体 Monaspace CFF → TrueType 二次曲线
- `brotli`：WOFF2 压缩

网页回归另需 Node.js、项目依赖和 `e2e/node_modules` 里的 Playwright。

---

## 5. 墨川黑构建流程

入口：

```bash
bash sources/build.sh hei
# 等价于 python3 sources/build_hei.py
```

脚本先 `os.chdir(targets/cache/hei)`，所有中间文件都落在这个目录；源文件用
`assets/` 下的绝对路径读取。每一步先判断输出是否存在，存在就跳过，
所以中断后可以直接重跑，但改源后要删掉对应中间文件（见第 7 节）。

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

### 第 2 步：合并静态母版

```text
sanitize_notdef(Argon-{w}.ttf)  → Argon-{w}-fix.ttf
Merger.merge([Argon-{w}-fix.ttf, SHS-{w}.ttf])
  → Merged-{w}.ttf
```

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

### 第 3 步：保留 Argon 的布局表

黑体与宋体同构：合并时在第 1.5 步删掉思源侧布局表后，`Merged-{w}.ttf` 的
`GSUB`/`GPOS` 就是 Argon 原表——`liga` 与 `ss01–ss10` 的编程连字、`calt`
的字形疏密修补全部原样继承。这依赖第 1.5 步先清掉 `FeatureVariations`，使六档
母版持有同一套完整 lookup，`varLib` 才能在各档间一致地重建。

第 2.3 步（`ligature_chevron.py`）在这张原表上再以 `<>` 为几何母版改 8 枚
连字：重画 `|>` `<|` `<|>` `>>` `<<`（字形 `bar_greater` `less_bar`
`less_bar_greater` `greater_greater` `less_less`），新增 `+>` `<+` `<+>`
（字形 `plus_greater.liga` `less_plus.liga` `less_plus_greater.liga`）；
新增三枚挂 `calt`，按 ss03 的三层链注入（type-6 上下文链 → type-4 连字 →
type-2 多形），逐档幂等，早期版本的 `::=` 已移除。

### 第 3.2 步：TUI 符号单宽化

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
- 每枚母版写私有 name ID 256 作为标记，重复运行会跳过；文件先写临时名再
  原子替换，失败不会留下半成品。

### 第 3.5 步：裁静态母版到完整 VF 字集

`Noto` 全量 3 万多字形 × 6 母版会超过 2 GiB 容器内存。合并后、写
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

---

## 6. 墨川宋构建流程

入口：

```bash
bash sources/build.sh song
# 等价于 python3 sources/build_song.py
```

工作目录 `targets/cache/song/`。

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
  细化把这两端外推成独立轮廓（见第 6 节末）。
- 运行结束打印 `[compat] N 原生兼容 / M 法向合成 / K 单档处理`。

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
行高、升降部在同一行里对齐。

### 第 2 步：合并

```text
sanitize_notdef(MonaXenon-{w}.ttf)  → MonaXenon-{w}-fix.ttf
Merger.merge([MonaXenon-{w}-fix.ttf, SongSHS-{w}.ttf])
  → SongMerged-{w}.ttf
```

Monaspace 在前，保住 `calt/liga/ss01–ss10` 的字形引用；思源在后。之后同
黑体：按 mega order 重建 `hmtx`、删 `vmtx`、写 `usWeightClass`、修 `post`。
宋体**不注入**自定义 `::=`，连字完全来自 Monaspace 的 `liga` 与
`ss01–ss10`，`calt` 负责 texture healing。

### 第 2.2 步：TUI 符号单宽化

与黑体共用同一套 87 个码点规范，区别只有格子宽度和供体：

- 宋体目标 advance 统一为 **620**（Monaspace 半宽格），黑体为 615；
- 宋体本来就有的 `◉`、`⏹` 只做 `fit` 收敛，不换字形；
- 宋体缺的 `ϑ`/`ϖ`/`ϱ` 从 Fira Code 取轮廓，按 `θ`/`π`/`ρ` 的中心对齐；
- `⏱`/`✎` 同样程序化绘制，九档母版写入相同轮廓，避免插值抖动。

同样在 `varLib` 之前完成，运行后 `SongMerged` 里的每个目标字形在所有
字重上都是 620，HVAR 没有宽度增量。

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
`mochuan-song-subset.*` 六件字体文件，加一枚 `mochuan-song.css` 声明。

---

## 7. 导出规则

### 7.1 十四个文件

交付物只放 `targets/<家族目录>`，两族各 7 个文件，合计 14 个；中间产物在 `targets/cache/`，许可证在工程根 `LICENSE`。
文件名全小写，目录名与文件名主干一致：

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

### 7.2 Web 子集范围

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

### 7.3 版本与 Unique ID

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

### 7.4 子集体积还能再减多少（实测）

子集里 75–82% 是 `gvar`（可变轴逐字重的轮廓差），`glyf` 只占 17–23%；
GSUB 连字约 17 KB，可忽略。用当前子集实测 woff2：

| 方案 | 黑体 | 宋体 |
|---|---:|---:|
| 当前子集（固定 400 单档） | 0.58 MB | 0.77 MB |
| 若加回可变轴（100–900） | 2.75 MB | 4.91 MB |
| 可变并去掉非必要符号区块 | 2.59 MB | 4.69 MB |
| 可变并再去掉 500 个汉字 | 2.24 MB | 4.03 MB |

- 最大头是可变轴，不是字表。子集固定 400 后比可变子集小约 80%；
  完整版仍保留 100–900 可变轴，多字重场景用全集。
- 每个汉字约 0.7 KB（黑）/ 1.3 KB（宋），减 500 字约省 0.35 / 0.66 MB。
  继续精简的顺序：先按频次把 3755 收到 3500 或 3000，再按需裁符号。
- 可整块去掉的符号：西里尔、拉丁扩展附加（越南语等）、拉丁扩展-B、
  带圈字母数字 ①⑴、方块元素、半角片假名、数字形式 ⅰⅱ、上下标、
  字母式符号、杂项技术、杂项符号、几何、Dingbats（87 个 TUI 码点除外）。
  这些整体只占 4–6%，收益远小于砍轴或砍字。
- 子集只有 400 单档轮廓，但声明成 `100 900`，完整 VF 下载期间任何字重都能先用它顶上。

---

## 8. 内存限制与中断恢复

构建容器 cgroup 内存上限为 **2 GiB**。风险点：

1. 思源全量 3 万多字形 × 多母版合并；
2. Song 九母版的 `varLib.build`；
3. 从 19 MB 母版生成 19 MB TTF/OTF、9 MB WOFF2 及 11 MB Web 文件时的
   `TTFont.save` / Brotli 压缩。

已做的控制：

- 在 `varLib` 前把每个母版裁到 6763 字 + 西文/符号；
- 黑体 6 母版、宋体 9 母版，均不保留全量 3 万字；
- 导出阶段逐个文件保存，不并行；
- 构建脚本与导出脚本分离：母版保存后，OOM 只影响导出。

如果宋体在导出阶段被杀，而 `targets/cache/song/MochuanSong-master.ttf` 已存在：

```bash
bash sources/build.sh export-song
```

不要从头重跑九母版。若在 `varLib` 阶段被杀：

1. 确认 `targets/cache/song/MochuanSong-master.ttf` 是否完整（`verify_fonts.py` 会报错）；
2. 释放页面缓存/等待回收后重跑 `bash sources/build.sh song`；
3. 仍失败时，先只跑宋体，确保黑体构建进程已退出。

查看 cgroup 事件：

```bash
cat /sys/fs/cgroup/memory.events
cat /sys/fs/cgroup/memory.current
cat /sys/fs/cgroup/memory.max
```

`memory.current` 包含可回收页缓存，接近上限不一定代表会 OOM；以
`memory.events` 里的 `oom_kill` 增长为准。

---

## 9. 增量构建与清理

每个阶段都用 `if not os.path.exists(out)` 跳过已有输出：

| 改动 | 需要删除的产物 | 然后运行 |
|---|---|---|
| 只改名称/版本/子集范围（Web） | 无 | `bash sources/build.sh export-hei` / `export-song` |
| 改 `vf_unicodes()` 或完整 VF 字集 | `targets/cache/{hei,song}/MergedFull-*` 与 master | 对应全量构建 |
| 改合并逻辑/连字注入 | 对应 `Merged-*` 及下游 | 对应全量构建 |
| 改 `normalize_glyphs.py` | 先 `--force` 重跑规范化，再删 `MergedFull-*`、designspace、master | 对应全量构建 |
| 改 `compat_convert.py`（宋体西文兼容化） | `targets/cache/song/MonaXenon-*` 及下游 | 宋体全量构建 |
| 改 `synth_weights.py`（端点外推规则） | 母版会原地重写；若已有 `.pre-refine.ttf` 需先删，否则不会重新备份 | `refine-hei` / `refine-song` |
| 改思源/西文母版实例化 | 对应 `SHS-*`/`Argon-*` 或 `SongSHS-*`/`MonaXenon-*` 及下游 | 对应全量构建 |
| 彻底重来 | `targets/cache/hei` 或 `targets/cache/song` 整个目录 | 对应全量构建 |

> 端点细化是幂等的最后一步：母版已是细化后的结果时再跑一次，`refine_vf`
> 会重新实例化、外推，结果稳定。只想改端点方向/幅度就调 `CONFIG` 里的
> `endpoints`，再跑 `refine-*`，不必从头合并九母版。

示例：

```bash
cd <仓库根>
rm -rf targets/cache/hei
bash sources/build.sh hei
```

`targets/cache/` 是生成目录，删除安全；`assets/`、`sources/` 和根目录 `LICENSE`
不要删。

---

## 10. 验收

### 10.1 字体层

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

### 10.2 网页层

```bash
cd <仓库根>
pnpm -C website run build
pnpm -C website run dev          # 监听 8000，strictPort
curl -sf http://127.0.0.1:8000/
```

Playwright 回归（`e2e/` 里的脚本默认访问 `http://127.0.0.1:8000/`）：

```bash
cd e2e
node sources/verify.mjs
node sources/states.mjs
node sources/axis-1100.mjs
node sources/subpath-links.mjs
```

- `verify.mjs`：字体实际被浏览器采用（CDP `isCustomFont`）、请求失败与控制台错误；
- `states.mjs`：慢网/阻断字体时的加载提示、完整字体延迟时子集顶住 700 字重的宽度校验、移动端 390px 溢出；
- `axis-1100.mjs`：滑杆 100/900、端点画布差异、页面字重跟随；
- `subpath-links.mjs`：隔离预览子路径下字体、下载、LICENSE 链接（需先在 8001
  启动 `node sources/subpath-server.mjs`）。

站点字体不放在 `website/assets/`：开发时 Vite 插件把 `/fonts/<目录>/<文件>` 映射到
仓库根 `targets`，`/fonts/LICENSE` 映射到仓库根 `LICENSE`（`/fonts/OFL.txt`
保留为别名）；构建时
同一份文件被拷进 `website/targets/fonts`。所以 `website/assets/fonts` 已不需要存在。

所有脚本应输出 JSON 结果，关键字段为 `isCustomFont: true`、无
`failed` 请求、`horizontalOverflowPx: 0`、端点差异非零。

---

## 11. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `ModuleNotFoundError: export_fonts` | 从错误目录直接 `python sources/...` | 用 `bash sources/build.sh ...`，或在仓库根执行 `python3 sources/build_*.py` |
| `缺少构建输入` | 源文件被移动/删除 | `bash sources/build.sh check` 看缺哪一项；从上游重新下载对应源字体 |
| 宋体导出被 OOM kill | 九母版 + Brotli 峰值 | 确认 master 完整后 `bash sources/build.sh export-song` |
| 连字丢失 / `glyphNNNNN` | 裁母版时没带 `--glyph-names`，或合并了思源 GSUB | 不要删 `run_subset(..., keep_names=True)`；不要保留思源侧布局表 |
| 可变轴没有变化 | `instantiateVariableFont` 没加 `inplace=True`，或母版被当成默认实例保存 | 检查 `SHS-*.ttf`/`SongSHS-*.ttf` 是否真的去掉了 `fvar/gvar`；检查 designspace 源位置 |
| 符号仍占两列 / 变成彩色 emoji | 母版没经过规范化，或旧 `MergedFull-*` 还在被复用 | 确认 `normalize_glyphs.py` 在 varLib 前运行；`--force` 重跑后删除下游 `MergedFull-*` 与 master 再构建 |
| 网页字体 404 | 用了绝对 `/fonts/...` 或把字体放进网页的 `website/assets/` | 字体 URL 相对 `index.html`，写成 `fonts/<目录>/<目录>-subset.woff2`；dev 由 Vite 插件映射到 `targets`，构建时拷进 `website/targets/fonts` |
| 改名后旧厂商名还在 | 只改了脚本常量，没重跑导出 | `export-hei` / `export-song` 会整表重建 `name` |
| `pyftsubset` 找不到 | 没装 fonttools 或不在 PATH | `python3 -m pip install fonttools[woff]` |

---

## 12. 上游与许可

- Monaspace Argon / Xenon：GitHub Next 及贡献者，SIL OFL 1.1，保留字体名
  `Monaspace`。
- Source Han Sans / Noto Sans CJK SC：Adobe & Google，SIL OFL 1.1。
- Source Han Serif / Noto Serif CJK SC：Adobe & Google，SIL OFL 1.1。
- Fira Code v6.2：Nikita Prokopov 及贡献者，SIL OFL 1.1（仅作 `ϑ`/`ϖ`/`ϱ`
  donor，不是黑体主用西文）。
- TUI 符号补字：黑体 `◍`/`✗`/`⏹` 由 Monaspace Argon 原生提供；黑体与宋体的
  `ϑ`/`ϖ`/`ϱ` 来自 Fira Code；`⏱`/`✎` 为项目内程序化绘制的单色图标，
  不复制第三方图标素材。

合并后的字体以 `Mochuan Project Authors` 名义发布，整体仍为 SIL OFL 1.1。
仓库根 `LICENSE` 是唯一交付许可证：先列出各上游的版权声明与保留字体名
（`Source`、`Monaspace`），再附 OFL 1.1 全文，字体、子集与网页下载共用这一份。
OFL 文本不以 Fira / Source Han / Monaspace 作为主字体名；衍生字体墨川黑、
墨川宋也未把上述保留名称用作自身字体名。
