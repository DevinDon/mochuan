# 墨川变更记录

按时间倒序排列，最新在前。每条变更带可追溯前缀（git 提交短哈希或原始出处
`path:line`）；从 `README.md` 迁入的历史注记保留下述原始行号，便于回查原文。
设计原理与实现细节见 [design.md](./design.md)，开放问题见
[questions.md](./questions.md)。

---

## 2026-12-05 · 发布重置：版本重计为 1、资产改为每族一个 zip

前缀：`sources/export_fonts.py:97`（`VERSION` / `VERSION_NUM`）、
`sources/build_hei.py:408`、`sources/build_song.py:379`、
`.github/workflows/release.yml:245`（`TAG=version-*`）

| 改造项 | 落点 | 要点 |
|---|---|---|
| 发布历史重置 | 远端 Releases 与 tags | 删光既有 Release（原 `latest` 改名而来的 `version-2` 一并删除）及其 tag，版本号从 0 起重计 |
| 交付版本重计为 1 | `sources/export_fonts.py`、`sources/build_hei.py`、`sources/build_song.py` | 三处常量同步改为 `Version 1` / `VERSION_NUM = "1"`；name 表 version 与 Unique ID（`Mochuan Hei; 1; MCH; …` / `Mochuan Song; 1; MCS; …`）随之改写，首次发布即 `version-1` |
| 资产合并为每族一个 zip | `.github/workflows/release.yml` | Release 资产由 9 个散文件改为 `mochuan-hei-<ver>.zip` / `mochuan-song-<ver>.zip` 两包，每包含该族 `.ttf` / `.otf` / `.woff2` / `.css` 与 `LICENSE`；woff2 已是压缩格式，打包用 store 不再二次压缩 |
| 站点字体回拉改取 zip | `.github/workflows/release.yml` | 兜底下载由按精确文件名拉两枚 woff2 改为拉对应 zip 后 `unzip` 取出 woff2，woff2 断言维持每族 1 |

备注：站点字体经 `vite` 插件的 `/fonts/*` 路由提供，不引用 Release 资产文件名，故资产由
散文件改 zip 对站点无影响；下载入口仍走 `/releases/latest` 重定向。重置后 `version-1`
为全新起点，后续按 `version-N` 正常顺延。

---

## 2026-12-05 · 交付子集下线与版本化 Release

前缀：`sources/export_fonts.py:34`（`delivery_files`）、`sources/verify_fonts.py:20`
（`DELIVERABLE_SUFFIXES`）、`.github/workflows/release.yml:245`（`TAG=version-*`）

| 改造项 | 落点 | 要点 |
|---|---|---|
| 交付子集下线 | `sources/export_fonts.py`（`delivery_files` / `export`）、`sources/verify_fonts.py` | 每族交付 7 → 4 文件：完整 `.ttf` / `.otf` / `.woff2` 加一枚 `.css`，`mochuan-{hei,song}-subset.*` 三件不再产出。前端子集裁字、钉 400 单档、子集族名表重写整段删除 |
| CSS 收为单条 `@font-face` | `sources/export_fonts.py` | 不再写「全集 + 子集」两套声明，只声明完整 VF（`font-weight: 100 900`、`font-display: swap`），类名字体栈为 `<族名>, ui-monospace, monospace`；站点加载期由系统等宽字体回退，不设子集兜底 |
| 母版裁字保留 | `sources/export_fonts.py`（`run_subset` / `subset_master`） | 第 2.5 步仍把母版裁到 6763 字 + 西文/符号，产出 `MergedFull-{w}.ttf`；删掉会在 `varLib` 前撑爆内存。`keep_names=True` 的用途由「裁前端子集」改为「裁母版」 |
| 导出指纹收窄 | `sources/export_fonts.py`（`export_fingerprint`）、`sources/synth_weights.py` | salt 只剩交付版本常量与连字特性映射；`extra_text` / `layout_features` 参数与三处调用点同步下线 |
| 验收口径平移 | `sources/verify_fonts.py` | GB2312 一级 3755 覆盖、87 个 TUI 符号单宽、19 组连字三项判据由静态子集改判交付的完整 `.ttf`；交付白名单改为 4 个后缀，家族目录多出文件即失败 |
| 版本化 Release | `.github/workflows/release.yml` | tag 由固定 `latest` 改为 `version-N`、标题「版本 N」；同版本已存在时跳过发布、不置红，并在 `$GITHUB_STEP_SUMMARY` 写「本次未发布字体：版本 N 已存在」；新建后 `gh release edit "$TAG" --latest` 标 latest；历史 Release 全部保留 |
| 下载只取完整字体 | `.github/workflows/release.yml` | `gh release download` 的 pattern 收窄为 `mochuan-hei.woff2` / `mochuan-song.woff2` 两枚精确文件名，历史 Release 上的 `-subset.*` 资产不会被拉回站点；woff2 断言由 2 改成每族 1 |

备注：远端已有 Release 由 tag `latest` 改名为 `version-2`（标题仍「版本 2」），15 项旧
资产原样保留，其中 6 个 `-subset.*` 属历史版本产物，不做清理。因同版本号会跳过发布，
要让新口径产物上线须先把三处版本常量一并升到新值；版本号本身不属本轮改动。

---

## 2026-12-04 · 构建管线改造：内容指纹缓存与全链路并行

前缀：`509d521` / `1e264eb` / `d8505aa` / `5b42a84`

| 改造项 | 落点 | 要点 |
|---|---|---|
| 缓存守卫改内容指纹 | `sources/cache_fingerprint.py`（新增）、`build_hei.py`、`build_song.py`、`export_fonts.py` | 产物旁挂 `<out>.stamp`，摘要 = sha256(排序后的输入文件内容 + 生成它的源码内容 + salt) |
| 第 2 步合并为一次 load/save | `build_hei.py`、`build_song.py`、`normalize_glyphs.py`、`ligature_chevron.py` | `merge → normalize_font(2.2) → rebuild_ligatures(2.3)` 原本三次独立存取，改为一次读写；`normalize_glyphs.py` 的 marker 守卫、`ligature_chevron.py` 的 `_calt_already_injected` 随之删除，改由指纹戳判定是否重跑 |
| 导出步整批守卫 | `export_fonts.py`、`build_hei.py`、`build_song.py` | 新增 `delivery_files(slug)` 列出该族 7 个交付文件，整批共用一个戳（戳落在 cache 目录，交付目录不新增旁挂文件）；母版未变时跳过重导。`--export-only` 导出后清戳，保证下一次导出必定执行 |
| `all` 分支两族并行 | `sources/build.sh` | hei / song 两子进程同时跑，各自落独立日志，后按 hei→song 顺序拼接并逐行加 `[hei]` / `[song]` 前缀，避免 stdout 交错；任一子进程失败即整体失败并指名族 |
| 逐档步骤进程池并行 | `build_hei.py`、`build_song.py` | 第 1 / 1.5 / 2 / 2.5 步改 `ProcessPoolExecutor`（fork 上下文，worker = `min(4, max(1, cpu//2))`）；宋体第 0 步保持单进程——7 档联合 `cu2qu` 拆开会破坏母版同构性。各步依赖顺序不变，单档失败带档位中止 |
| 分步计时打点 | `build_hei.py`、`build_song.py`、`export_fonts.py` | 每步一行耗时，导出按产品分别计时 |

耗时（同机实测，改造前为旧守卫口径）：

| 场景 | 改造前 | 改造后 | 倍数 |
|---|---:|---:|---:|
| 冷全量（`cache` 清空） | 452s | 168.3s | 2.7× |
| 幂等重跑（`cache` 完好） | 256s | 48.4s | 5.3× |

其他同批改动：`export_fonts.py` 的两枚 WOFF2 改线程池并发（实测收益仅 2–3s，
brotli 单文件单线程压不动，属该格式硬上限）；`verify_fonts.py`、`verify_ligs.py`
与站点 `specimen/meta.ts` 的连字清单同步。

内容指纹的实现细节（`head` 表时间戳与校验和归零、整批共用一个戳、哪些步不设戳）
见 design.md 第 6 章。

---

## 2026-12-04 · 连字族重构：以 `<>` 为几何母版重画 8 枚

前缀：`75352ae` / `7b60708`

以每档母版自带的 `<>`（`less_greater`）为唯一几何母版，重画 bar 族 5 枚、
新增 plus 族 3 枚，共 8 枚箭头类连字：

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

几何口径（与 design.md 第 3 章第 2.3 步一致）：

- 单格 620u，八枚连字 advance 恒 620；字形原点在最后一格的起点。
- chevron 不带写死的角度与厚度：竖直端面高 `face`、臂厚 `arm`、中缝宽 `seam`、
  腰口高 `waist` 逐档从该档 `<>` 归一化读出，臂的斜率是这些量算出的结果
  （上游 `<>` 臂角实测 33.2°，45° 属 `<->`，故不按 45° 生成）。
- 部件紧贴排布（B2 定案）：不再按格位平铺，也不缩放，全部直接取同档 `<>` 的
  实尺（400 档 hei 中柱宽 84、高 712、端面高 72、臂厚 79.7）。相邻 chevron 共享
  同一列心、臂端面贴列边缘；两枚同向 chevron 之间没有列，后一枚墨迹左缘等于
  前一枚墨迹右缘。相接处目标间隙恒 0——列相接实测为负值（贴合），同向为 0。
- 竖线即同档 `<>` 的中柱本身（不再取同档 `bar` 的 ink 范围）；十字 = 中柱作竖杠
  + 同档 `plus` 本体的横杠（400 档 hei 474 宽 × 81 厚），横杠纵向中心对齐中柱
  中心（整数坐标下允许 0.5u 取整），不加高、不改中柱。
- 居中：三格字形按墨迹包围盒居中于 1860u 格宽内，400 档 hei 墨迹宽 1060u、两侧
  各留约 400u 空白（有意收窄，非缺陷）；两格字形同法居中于 1240u 内。细表见
  design.md §8.2。
- 轮廓拆分随族惯例：hei 用分离轮廓（每枚 chevron 拆两只臂形 + 两块缝帽），
  song 合成单条轮廓。
- 硬约束：15 枚母版（hei 6 档 + song 9 档）里八枚字形的轮廓点数逐档完全一致，
  否则 `varLib` 无法合并。

GSUB 挂载：plus 族 3 枚新挂 `calt`，三层结构照搬母版 `ss03` 的 `less` +
`hyphen` + `greater` 链（type-6 上下文链 → type-4 连字替换 → type-2 多形替换，
多形以 `emptyAdvanceWidth` 打头，占 n 格而非 1 格）；bar 族 5 枚沿用母版既有
特性（`|>` 与 `<|` 在 `ss05`，`>>` / `<<` 一并换成 `<>` 母版形态）。既有
`calt` / `liga` / `ss01–ss10` 的 lookup 一个都不改。

早期版本的自定义连字（`::=`）已移除，见本文历史注记 ②。

## 历史变更（自 README.md 迁入）

以下七条原以散落注记形式嵌在 README 各章内，2026-12-04 的文档重构把它们迁到
本文件集中留档，README 主文不再承载历史口径。行号为迁出时的原文位置。

### ① 上游资产目录的 0 字节占位文件（README.md:132–135）

原文注记：

> 注意：`assets/noto-serif-sc/NotoSerifSC-VF.ttf` 才是 25 MB 的有效源文件。
> 旧工作区根目录曾有一个 0 字节同名占位文件，已删除，不要把它当源。

现状：占位文件已不存在，宋体源字体的路径与体积以 `assets/noto-serif-sc/` 为准。

### ② 早期版本的 `::=` 自定义连字已移除（README.md:298–305）

原文注记后段（第 2.3 步 `ligature_chevron.py` 段落收尾）：

> 新增三枚挂 `calt`，按 ss03 的三层链注入（type-6 上下文链 → type-4 连字 →
> type-2 多形），逐档幂等，早期版本的 `::=` 已移除。

沿革：早期版本曾以 `::=` 作为自定义连字试验，后废弃；现行第 2.3 步改以 `<>`
为几何母版重画 8 枚箭头类连字（见上文 2026-12-04 条）。`::=` 在现行字体的
任何特性下都不存在。

### ③ 宋体连字注入口径变更（README.md:510–514）

原文注记（宋体第 2 步：合并）：

> 宋体**不注入**自定义 `::=`，连字完全来自 Monaspace 的 `liga` 与
> `ss01–ss10`，`calt` 负责 texture healing。

沿革：该口径已作废。现行两族同案注入——宋体第 2 步与黑体同构，同样依次调用
`normalize_font`（2.2 步）与 `rebuild_ligatures`（2.3 步），8 枚连字与黑体
同一套几何与 GSUB 挂载。

### ④ 子集体积实测快照（README.md:645–668）

> 时点数据：以下为某次构建后的实测快照，子集内容与压缩器版本变化后即失效，
> 仅作「还能再减多少」的量级参考，不是恒定口径。

子集里 75–82% 是 `gvar`（可变轴逐字重的轮廓差），`glyf` 只占 17–23%；
GSUB 连字约 17 KB，可忽略。用当时子集实测 woff2：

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

### ⑤ 内存控制措施清单（README.md:678–683，部分已失效）

> 时点记录：这份清单是为 2 GiB 内存上限写的对策，其中两条已因构建并行化与
> 宿主限额口径变化而失效，仅作历史参考；现行口径见 design.md 第 7 章。

原文前提：「构建容器 cgroup 内存上限为 **2 GiB**」，风险点三条：

1. 思源全量 3 万多字形 × 多母版合并；
2. Song 九母版的 `varLib.build`；
3. 从 19 MB 母版生成 19 MB TTF/OTF、9 MB WOFF2 及 11 MB Web 文件时的
   `TTFont.save` / Brotli 压缩。

已做的控制：

- 在 `varLib` 前把每个母版裁到 6763 字 + 西文/符号；
- 黑体 6 母版、宋体 9 母版，均不保留全量 3 万字；
- 导出阶段逐个文件保存，不并行；
- 构建脚本与导出脚本分离：母版保存后，OOM 只影响导出。

失效说明：

- 「2 GiB 上限」不成立——仓内没有 `ulimit` / `systemd-run` / `mem_limit`
  之类代码级限制，限额在宿主容器；构建机实测 cgroup `memory.max` 为 64 GiB。
  该口径已取消，并行化不再受其约束。
- 「导出阶段逐个文件保存，不并行」已被线程池并发取代（见上文 2026-12-04 条）。
- 仍成立的两条是裁母版与分步脚本分离；OOM 后的恢复操作（先 `export-song`，
  再重跑 `song`）作为应急步骤保留在 design.md 第 7 章。

### ⑥ 手工删中间产物表（README.md:710–735，已被内容指纹取代）

> 时点记录：旧守卫口径为「每个阶段都用 `if not os.path.exists(out)` 跳过已有
> 输出」，因而不认内容变化，改源码后必须人工删产物。现已被旁挂内容指纹戳
> （`.stamp`）取代，源码或上游资产一变即自动重建，无需再手工删除；下表仅作
> 历史参考，现行失效判定见 design.md 第 6 章。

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

原文附注：

> 端点细化是幂等的最后一步：母版已是细化后的结果时再跑一次，`refine_vf`
> 会重新实例化、外推，结果稳定。只想改端点方向/幅度就调 `CONFIG` 里的
> `endpoints`，再跑 `refine-*`，不必从头合并九母版。

原文示例：

```bash
cd <仓库根>
rm -rf targets/cache/hei
bash sources/build.sh hei
```

原文结尾：`targets/cache/` 是生成目录，删除安全；`assets/`、`sources/` 和根目录
`LICENSE` 不要删。

### ⑦ FAQ 九行故障速查（README.md:809–824）

原文为「常见问题」章，九行按现象 / 原因 / 处理三段式记录历次事故沉淀。文档
重构定案：这一章迁入 [questions.md](./questions.md)，README 侧改为指向该文件。
本轮仅新建本文件，`questions.md` 的并入与 README 改写另轮执行；下表先在此完整
留档。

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

