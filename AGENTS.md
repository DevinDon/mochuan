# 墨川项目约定

## 项目定位

墨川（Mochuan）是中英合并等宽字体项目，字体以 SIL OFL 1.1 发布。仓库同时包含字体构建工程与 React 展示站；根 README.md 是字体工程文档。

## 目录结构

```
.
├─ assets/          上游源字体（5 族，构建输入，必须入库）
├─ sources/         字体构建脚本（Python + build.sh 统一入口）
├─ targets/         交付物与中间产物（已 gitignore）
│  ├─ mochuan-hei/、mochuan-song/   交付物（清单以导出模块为准）
│  └─ cache/{hei,song}/             中间产物，可删可重建
├─ e2e/             Playwright 回归脚本（自带 node_modules）
├─ website/         展示站
│  ├─ sources/      React 源码，别名 @ 指向 ./sources
│  ├─ assets/       站点图标 logo.svg
│  ├─ targets/      站点构建产物（已 gitignore）
│  └─ tsconfig.json 唯一 TS 配置
├─ documents/       项目文档（均入库）
│  ├─ design.md     设计与实现：上游来源、字重策略、两族构建流程、导出规则、缓存失效、验收判据
│  ├─ changelog.md  变更记录与历史注记
│  └─ questions.md  故障排查与编辑器配置手册
├─ LICENSE          唯一字体许可证（OFL 1.1 + 上游版权与保留字体名声明）
└─ README.md        项目介绍与上手（只放介绍、交付物、目录、常用命令、网页层验收、许可）
```

## 通用约定

- 本文件只写方针与稳定接口；会随实现漂移的具体数值（文件数、字形数、版本号、常量位置、图名清单）以源码为准，不在此复述。
- 全拼命名，不用缩写：websocket 不写 ws、message 不写 msg。
- 文件名与目录名一律小写字母 + 中划线（kebab-case），不用下划线、不用大写驼峰；React 组件标识符因 JSX 语法保留 PascalCase。
- React 函数一律用 `const name = () => ...` 声明，不用 `function` 关键字；入口 app.tsx 用 `const App = ...` 加 `export default App`。
- 自研 CLI 参数用介词短语形态（动作 + 位置项 + 介词短语），不用 `--xxx` 前缀；有副作用的自研脚本必须提供 `rehearsal` 预演模式，术语不用 dry-run。pnpm、node、pip 等第三方工具保持原生语法。
- Python 模块文件名当前仍是 snake_case：中划线文件名不能被 `import` 语句解析，改动前须先解决导入方式，不得直接改文件名。

## 字体构建

命令均在仓库根执行：

| 场景 | 命令 |
|---|---|
| 依赖安装 | `uv venv .venv && uv pip install -p .venv/bin/python fonttools[woff] uharfbuzz otf2ttf brotli`（未固定版本，详见「Python 包管理」） |
| 源文件检查 | `bash sources/build.sh check` |
| 全量构建 | `bash sources/build.sh hei` / `song` / `all`（`all` 两族并行、逐档步骤走进程池） |
| 仅重导出 | `bash sources/build.sh export-hei` / `export-song`，可接可选位置母版参数 |
| 端点细化 | `bash sources/build.sh refine-hei` / `refine-song` |
| 交付验收 | `bash sources/build.sh verify` |
| 连字扫描 | `python3 sources/verify_ligs.py targets/cache/hei/MochuanHei-master.ttf`（song 同构） |

- 交付物只放 `targets/<家族目录>`，文件名与数量以导出模块的单一出处于准，文档不写死；中间产物只在 `targets/cache/`。
- `cache/` 不进站点产物、不对外提供 HTTP 路由；字体许可证在根 `LICENSE`，经 `/fonts/LICENSE` 读取。
- 构建缓存由内容指纹自动失效：改 `assets/` 或 `sources/` 后重跑即重建，**不需要手工删 `targets/cache/`**。产物旁挂 `{out}.stamp` 记录输入与源码摘要；第 1.5 步的原地改写与 refine 路径不在守卫范围。
- 交付版本号在多处持有（两族构建脚本与导出模块），升版本须同批同步并重跑导出与验收；取值以源码为准，文档不记具体版本号。
- `assets/` 与 `sources/` 是构建输入，不可删；`targets/cache/` 可删后重建。

## Python 包管理

- 统一用 uv：`uv venv` 建环境、`uv pip install` 装包；不用 conda，不往系统 python3 直装（PEP 668 管控）。
- 字体构建依赖（fonttools[woff] uharfbuzz otf2ttf brotli）装进项目根 `.venv/`（已 gitignore，不入库）。
- PyPI 直连慢时用 `uv pip install -i <镜像>` 指定国内镜像；uv 二进制缺失时先经官方脚本安装。
- 临时工具环境（如 matplotlib 出图的 venv）建在仓库 `scratch/`（已 gitignore，ext4；`/tmp` 是 noexec tmpfs，venv 的 C 扩展无法加载，只能放纯数据）；图像输出可写 /tmp，环境用完即删。
- 构建脚本解释器当前仍是系统 `python3`：迁移过渡期允许临时 `python3 -m pip install` 补齐系统环境依赖；构建切到 `.venv` 解释器属后续施工项，需用户授权后执行。

## 展示站构建

包管理器用 pnpm，所有命令从仓库根执行：

| 场景 | 命令 |
|---|---|
| 安装与构建 | `pnpm -C website install && pnpm -C website run build`（`tsc -b && vite build`，产物 `website/targets/`） |
| 开发 / 预览 / 检查 | `pnpm -C website run dev`（8000，strictPort）、`run preview`、`run lint` |
| e2e | `cd e2e && node sources/verify.mjs && node sources/states.mjs && node sources/axis-1100.mjs`（需先起 8000 dev）；`node sources/subpath-links.mjs`、`node sources/subpath-test.mjs` 需先 `node sources/subpath-server.mjs`（8001） |

- `PORT`/`SUBPORT` 可覆盖默认 8000/8001（dev/preview 与 e2e 脚本读取）；CI 不设即默认。
- 字体通过 website/vite.config.ts 的 `fontTargetsPlugin` 以 `/fonts/*` URL 提供，构建时拷入 `website/targets/fonts/` 且排除 `cache/`；源码中字体 URL 写 `fonts/<家族>/<文件>`，不要放进 `website/assets/`。
- Playwright 装在 `e2e/node_modules`，该目录自带 package.json 与 pnpm-lock.yaml，用 `pnpm -C e2e install` 安装。
- e2e 截图落在 `e2e/targets/screenshots`，被根 `.gitignore` 的 `targets/` 规则忽略，不入库。
- 视觉基线：`node sources/compare.mjs compare` 比对入库基线（可跟图名缩窄；差异占比上限 0.01）；三个出图脚本在每次截图后自动比对，把 `baselines` 结果并入输出，仅脚本内 GATED 清单命中的关键图失败时置退出码 1。03-fallback-top 与 05-failed 为系统字体回退态，06-mobile 为 390×844 整页截图、对渲染环境（字体 hinting、CJK 字族版本）敏感，三者均只记录不阻断：仍截图并写入 JSON compare 结果，但不置退出码；把关由结构性断言（字体请求全 200、无横向溢出、字体加载断言、连字出字形）承担。
- 基线只在 ubuntu 更新（CI 装 `fonts-noto-cjk`），mac/win 只 compare 不 record；更新时先 `node sources/compare.mjs record <图名...> with rehearsal` 预演清单，确认后去掉 `with rehearsal` 执行 `node sources/compare.mjs record <图名...>` 落盘到 `e2e/baselines/` 并提交。
- website/pnpm-workspace.yaml 的 `allowBuilds` 已固定为 false；若安装后缺内建二进制，按需对具体包改为 true。

## 边界

- `targets/`（含 `website/targets/`）、`__pycache__/`、`node_modules`、`.venv/` 已忽略；`assets/`、`sources/`、根 `LICENSE` 必须入库。
- 仓库初始化、推送与 GitHub Actions 配置须经用户明确授权后进行。
