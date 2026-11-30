# 源字体目录

每个子目录只放一套上游字体，构建脚本从这里读取，不在这里生成文件。

| 子目录 | 构建实际读取 | 用途 |
|---|---|---|
| `noto-sans-sc/` | `NotoSansSC-VF.ttf` | 墨川黑的中文骨架 |
| `noto-serif-sc/` | `NotoSerifSC-VF.ttf` | 墨川宋的中文骨架 |
| `monaspace-argon/` | `MonaspaceArgon-Var.ttf` | 墨川黑的拉丁/符号/`liga`、`ss01–ss10` 连字 |
| `monaspace-xenon/` | `MonaspaceXenon-*.otf` | 墨川宋的拉丁/符号/`liga`、`ss01–ss10` 连字 |
| `fira-code/` | `FiraCode-VF.ttf` | 仅作 donor：为黑体、宋体补 `ϑ`/`ϖ`/`ϱ` 三个 Monaspace / 思源都没有的希腊变体 |

墨川黑与墨川宋的融合逻辑一致：思源黑体 / 思源宋体打中文底，Monaspace
Argon / Xenon 覆盖全部西文与符号（`✓` `✗` `◍` `⏹` 等同源于 Monaspace 家族）。
Argon 与 Xenon 同属 Monaspace、字符集几乎一致，只是衬线与否不同。

每个子目录只保留构建实际读取的字体文件，下载压缩包与上游示例已清理。
不要直接修改源字体；需要换版时替换同名文件，并清理对应的 `targets/cache/`
中间产物后重建。

TUI 的 `⏱` 与 `✎` 不是取自上游，而是在 `sources/normalize_glyphs.py` 里
按字重程序化绘制的单色图标；它们没有彩色层，也不依赖 emoji 字体。
