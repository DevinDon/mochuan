# 墨川字体

两款中英合并可变等宽字体的源文件、构建脚本、验收工具与最终交付物都在这里。
网页在本仓库的 `website/`，站点直接根据本仓库根目录的 `targets/` 读取字体文件。

两款字体都把 TUI 使用的 87 个状态、几何、箭头、制表与希腊字母符号统一为
单宽字形：黑体 advance 615、宋体 620，所有字重一致，无彩色字形表。

## 特性

- **中英同度量合并**：中文骨架取思源黑体 / 思源宋体，西文、数字、符号与编程连字取
  Monaspace Argon / Xenon，中英两套度量统一到单宽栅格。
- **一条可变轴 `wght 100–900`**：九个命名实例 Thin…Heavy，默认 400；中文、西文、数字、
  符号在整条轴上都有真实轮廓，端点不折叠成邻档。
- **87 个 TUI 符号单宽化**：状态、几何、箭头、制表、希腊字母等统一占 1 个拉丁格，
  黑体 advance 615、宋体 620，各字重一致。
- **编程连字**：完整继承 Monaspace 的 `liga` 与 `ss01–ss10`；`bar` / `plus` 族另 8 枚
  （`|>` `<|` `<|>` `>>` `<<` `+>` `<+` `<+>`）以 `<>` 为几何母版重画，形态与中英
  度量对齐。
- **字集**：GB2312 一二级 6763 字；西文、希腊、西里尔、标点、箭头、数学、制表、
  几何等区间齐全。
- **单色**：无 `COLR/CPAL/CBDT/sbix/SVG` 彩色或位图表，符号在终端与编辑器里保持单色。

## 预览

在线体验：<https://devindon.github.io/mochuan/>

| 墨川黑 | 墨川宋 |
|---|---|
| <img src="documents/images/showcase-hei.png" alt="墨川黑"> | <img src="documents/images/showcase-song.png" alt="墨川宋"> |

## 交付物

`targets/` 下两族各 4 个文件，合计 8 个，是字体与 CSS 的最终产物；
许可证单独放在工程根目录的 `LICENSE`：

```
targets/
├─ mochuan-hei/
│  ├─ mochuan-hei.ttf / .otf / .woff2   完整可变字体（6763 字 · wght 100–900）
│  └─ mochuan-hei.css                   CSS 声明（单条 @font-face + 类名示例）
└─ mochuan-song/
   ├─ mochuan-song.ttf / .otf / .woff2  完整可变字体（6763 字 · wght 100–900）
   └─ mochuan-song.css                  CSS 声明（单条 @font-face + 类名示例）
```

CSS 里的字体名是这两个：`Mochuan Hei`、`Mochuan Song`。每个 CSS 文件只声明一条
`@font-face`（`font-weight: 100 900`、`font-display: swap`）并给出类名示例：

```css
.my-code {
  font-family: "Mochuan Hei", ui-monospace, monospace;
}
```

完整 VF 是唯一字体族，其后接系统等宽字体兜底：`font-display: swap` 让浏览器在字体
下载期间先用系统等宽字体渲染，字体到位后整页切到墨川的完整字形与真实字重，不再另设
加载期的兜底字体文件。

## 发布

交付物随 GitHub Release 发布，网页下载入口统一走 `/releases/latest` 重定向。

- tag 为 `version-N`（N 取交付版本常量），标题为「版本 N」；
- 版本号与远端已有 Release 相同时跳过发布，不使 CI 变红，并在该次 Actions 运行的
  job summary 里注明「本次未发布字体：版本 N 已存在」；
- 历史 Release 全部保留，不删除、不覆盖；要发新版本时先把
  `sources/build_hei.py` / `sources/build_song.py` 的 `VER` 与
  `sources/export_fonts.py` 的 `VERSION` / `VERSION_NUM` 一并升到新值。

## 使用

### 桌面安装

`targets/<家族>/` 里的 `.ttf` / `.otf` 直接装进操作系统：macOS 双击或拖进「字体册」，
Windows 右键「安装」，Linux 放进 `~/.local/share/fonts/` 后 `fc-cache -f`。
`.woff2` 是 Web 容器格式，系统字体安装不认，装它无效。

### 编辑器与终端

连字挂在 `liga` 与 `ss01–ss10` 下，而编辑器默认只开 `liga` / `calt`：VSCode 要把
`editor.fontLigatures` 写成字符串全量透传 `ss` 特性，布尔 `true` 点不亮它们。
完整配置、终端键名与已知缺陷见 [`documents/questions.md`](documents/questions.md)。

### 连字特性归属

`|>` `<|` `<|>` `>>` `<<` 沿用上游同名字形原有的特性（`|>` `<|` 在 `ss05`）；
`+>` `<+` `<+>` 三枚挂在 `calt` 链尾，随默认特征自动生效。`liga` 与 `calt` 是浏览器
与编辑器的默认特征——不传 `features` 不等于关闭，要验证某枚连字是否真的生效，
必须显式写 `calt=0` / `liga=0` 做对照。

## 目录

```
.
├─ targets/                交付物（8 个文件，见上）+ cache/ 中间产物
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
│  ├─ export_fonts.py      共用导出/命名/CSS/校验
│  ├─ normalize_glyphs.py  87 个 TUI 符号单宽化、补缺字、单色图标
│  ├─ ligature_chevron.py  8 枚 bar / plus 连字重画与 calt 注入
│  ├─ cache_fingerprint.py 产物旁挂内容指纹戳，判定中间产物是否需重建
│  ├─ verify_fonts.py      产物验收
│  ├─ verify_ligs.py       扫 GSUB 连字
│  └─ build.sh             统一入口
├─ documents/              设计、变更与问答文档（见下节导航）
├─ LICENSE                 交付许可证：OFL 正文 + 各上游版权/保留字体名声明
├─ README.md               本文件
├─ e2e/                    Playwright 网页回归
└─ website/                站点源码（React + Vite，见 website/README.md）
```

## 文档导航

本文件只负责介绍与上手；设计原理与实现细节、变更记录、故障排查分别归下面三份文档。

| 文档 | 收录内容 |
|---|---|
| [`documents/design.md`](documents/design.md) | 设计与实现：上游源字体与依赖、字重策略、黑体与宋体构建流程、导出规则、增量构建与缓存失效、内存约束、验收判据（含连字专项断言） |
| [`documents/changelog.md`](documents/changelog.md) | 变更记录与历史注记：按时间倒序，每条带 git 短哈希或原始 `path:line`，便于回查 |
| [`documents/questions.md`](documents/questions.md) | 故障排查与配置排查：VSCode 连字配置、构建与产物故障速查 |

## 常用命令

```bash
cd <仓库根>

bash sources/build.sh check          # 只检查源文件是否就位
bash sources/build.sh export-hei     # 用已有黑体母版重出 4 个交付物
bash sources/build.sh export-song    # 用已有宋体母版重出 4 个交付物
bash sources/build.sh hei            # 从头构建黑体（含端点细化与导出）
bash sources/build.sh song           # 从头构建宋体（含端点细化与导出）
bash sources/build.sh all            # 两族并行全量构建，日志按 [hei] / [song] 前缀拼接
bash sources/build.sh refine-hei     # 端点细化后重建黑体母版并导出
bash sources/build.sh refine-song    # 端点细化后重建宋体母版并导出
bash sources/build.sh verify         # 验收字重轴、覆盖、连字、交付文件
```

全部命令在仓库根目录执行。站点通过 Vite 插件在开发时直接读取
`targets`，构建时把它拷进 `website/targets/fonts`，工程目录与网页各用一份，不产生重复的
源文件。

中间产物都落在 `targets/cache/{hei,song}/`，可整体删除，下次构建按内容指纹自动重建；
`assets/` 与 `sources/` 是构建输入，不要删。

---

## 1. 名称与来历

「墨川」是这套字体的名字，也是它想解决的事：

- **墨**：黑。字形与这份样张都以黑色为主，黑体骨架也落在墨色的底子上。
- **川**：河流。中英两套度量原本各自成体系，合并后要像一条河那样接得上、流得顺；川的三竖也对应等宽栅格的一列列。
- 中文名 **墨川黑** / **墨川宋**，英文名 **Mochuan Hei** / **Mochuan Song**。「黑」「宋」只说明中文骨架来自黑体还是宋体，不是另外两款无关字体。

「川」同时是默认样张里的单字，也是网页首屏右侧那块字板，用来直接看字重变化。

## 2. 构建前检查与依赖

```bash
cd <仓库根>
bash sources/build.sh check
```

它会打印每个源文件的绝对路径，并检查：

- Monaspace Argon VF、Noto Sans SC VF、Noto Serif SC VF、七枚 Monaspace Xenon OTF；
- `LICENSE`；
- 输出目录 `targets/mochuan-hei`、`targets/mochuan-song`（不要求已存在，导出时创建）。

`check` 只做 `Path.exists()`，不加载字体，不消耗大内存。

### 依赖

```bash
python3 -m pip install fonttools[woff] uharfbuzz otf2ttf brotli
```

- `fonttools`：`varLib`、`instancer`、`Merger`、`pyftsubset`
- `uharfbuzz`：`verify_ligatures` 实际排版对比
- `otf2ttf`：宋体 Monaspace CFF → TrueType 二次曲线
- `brotli`：WOFF2 压缩

网页回归另需 Node.js、项目依赖和 `e2e/node_modules` 里的 Playwright。

## 3. 网页层验收

```bash
cd <仓库根>
pnpm -C website run build
pnpm -C website run dev          # 监听 8000，strictPort
curl -sf http://localhost:8000/
```

Playwright 回归（`e2e/` 里的脚本默认访问本机 8000 端口，`PORT` / `SUBPORT` 可覆盖）：

```bash
cd e2e
node sources/verify.mjs
node sources/states.mjs
node sources/axis-1100.mjs
node sources/subpath-links.mjs
```

- `verify.mjs`：字体实际被浏览器采用（CDP `isCustomFont`）、请求失败与控制台错误；
- `states.mjs`：慢网/阻断字体时的加载提示、系统字体回退表现、移动端 390px 溢出；
- `axis-1100.mjs`：滑杆 100/900、端点画布差异、页面字重跟随；
- `subpath-links.mjs`：隔离预览子路径下字体、下载、LICENSE 链接（需先在 8001
  启动 `node sources/subpath-server.mjs`）。

站点字体不放在 `website/assets/`：开发时 Vite 插件把 `/fonts/<目录>/<文件>` 映射到
仓库根 `targets`，`/fonts/LICENSE` 映射到仓库根 `LICENSE`（`/fonts/OFL.txt`
保留为别名）；构建时
同一份文件被拷进 `website/targets/fonts`。所以 `website/assets/fonts` 已不需要存在。

所有脚本应输出 JSON 结果，关键字段为 `isCustomFont: true`、无
`failed` 请求、`horizontalOverflowPx: 0`、端点差异非零。

## 4. 上游与许可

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
（`Source`、`Monaspace`），再附 OFL 1.1 全文，字体与网页下载共用这一份。
OFL 文本不以 Fira / Source Han / Monaspace 作为主字体名；衍生字体墨川黑、
墨川宋也未把上述保留名称用作自身字体名。
