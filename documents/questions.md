# 常见问题

## VSCode 里装了墨川，连字不显示？

原因不在字体本身，在 VSCode 侧两个默认值：连字开关默认关；且墨川的主力连字（`=>` `->` `|>` `<=` 等）挂在 OpenType **ss01–ss10** 特性下，只有 `!=` `...` `//` 在默认的 liga 里——布尔 `true` 点不亮 ss。

### 前提

系统安装的是 **.ttf / .otf**（每族交付 4 文件里含 ttf 与 otf）。**woff2 是 Web 容器格式，操作系统字体安装不收它**，装 woff2 则 VSCode 解析不到字体本体。

### 配置（settings.json）

```jsonc
// 编辑器：必须用字符串形式全量透传 font-feature-settings（布尔 true 只覆盖 liga/calt）
"editor.fontLigatures": "\"liga\" 1, \"calt\" 1, \"ss01\" 1, \"ss02\" 1, \"ss03\" 1, \"ss04\" 1, \"ss05\" 1, \"ss06\" 1, \"ss07\" 1, \"ss08\" 1, \"ss09\" 1, \"ss10\" 1",

// 终端（VSCode ≥ 1.97；1.96 为实验键 terminal.integrated.fontLigatures）
"terminal.integrated.fontLigatures.enabled": true,
"terminal.integrated.fontLigatures.featureSettings": "\"liga\" 1, \"calt\" 1, \"ss01\" 1, \"ss02\" 1, \"ss03\" 1, \"ss04\" 1, \"ss05\" 1, \"ss06\" 1, \"ss07\" 1, \"ss08\" 1, \"ss09\" 1, \"ss10\" 1",
// 若终端开了 GPU 渲染仍不显示：已知缺陷（Monaspace 系 + ss 特性在 GPU 下失效），取消下行注释
// "terminal.integrated.gpuAcceleration": "off"
```

该字符串与字体随附 css（`mochuan-hei.css` / `mochuan-song.css`）的 `font-feature-settings` 基准一致，Web 端接入直接引用 css 即可。

### 仍不生效时的排查顺序

1. 确认装的是 ttf/otf，且 `editor.fontFamily` 首选写对了族名（如 `'Mochuan Hei'`）；
2. 编辑器确认没被 WebGPU 实验渲染器接管（`experimentalGpuAcceleration` 开启时连字整体失效）；
3. 终端确认 VSCode 版本 ≥ 1.97，旧版连字键名与行为不同。

### 已知局限（upstream open issues）

- `|` 开头的连字序列偶发「选中该行才渲染」（microsoft/vscode#239853）；
- 超长连字换行时不拆分（#309258）；
- markdown 预览无特性设置项：浏览器 CSS 默认 liga/calt 开、ss 关，预览里要开 ss 需经 `markdown.preview.styles` 注入自定义 CSS。

## 构建与产物故障速查

构建、导出与网页接入的常见现象按「现象 → 原因 → 处理」三列速查（自 `README.md` §11 迁入）。

| 现象 | 原因 | 处理 |
|---|---|---|
| `ModuleNotFoundError: export_fonts` | 从错误目录直接 `python sources/...` | 用 `bash sources/build.sh ...`，或在仓库根执行 `python3 sources/build_*.py` |
| `缺少构建输入` | 源文件被移动/删除 | `bash sources/build.sh check` 看缺哪一项；从上游重新下载对应源字体 |
| 宋体导出被 OOM kill | 九母版 + Brotli 峰值 | 确认 master 完整后 `bash sources/build.sh export-song` |
| 连字丢失 / `glyphNNNNN` | 裁母版时没带 `--glyph-names`，或合并了思源 GSUB | 不要删 `run_subset(..., keep_names=True)`（现只用于母版裁字，产物是 `MergedFull-*`，不再裁前端字体）；不要保留思源侧布局表 |
| 可变轴没有变化 | `instantiateVariableFont` 没加 `inplace=True`，或母版被当成默认实例保存 | 检查 `SHS-*.ttf`/`SongSHS-*.ttf` 是否真的去掉了 `fvar/gvar`；检查 designspace 源位置 |
| 符号仍占两列 / 变成彩色 emoji | 母版没经过规范化，或旧 `MergedFull-*` 还在被复用 | 确认 `normalize_glyphs.py` 在 varLib 前运行；`--force` 重跑后删除下游 `MergedFull-*` 与 master 再构建 |
| 网页字体 404 | 用了绝对 `/fonts/...` 或把字体放进网页的 `website/assets/` | 字体 URL 相对 `index.html`，写成 `fonts/<目录>/<目录>.woff2`（交付的完整字体）；dev 由 Vite 插件映射到 `targets`，构建时拷进 `website/targets/fonts` |
| 改名后旧厂商名还在 | 只改了脚本常量，没重跑导出 | `export-hei` / `export-song` 会整表重建 `name` |
| `pyftsubset` 找不到 | 没装 fonttools 或不在 PATH | `python3 -m pip install fonttools[woff]` |

