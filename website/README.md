# 墨川字体展示页

墨川是一组中英合并的可变等宽字体，这个站点是它的在线样张与下载页。

## 名称与来历

「墨川」两个字取自这套字体的两件事：

- **墨**：黑。字形以黑色为主，也让黑体的骨架与墨色底子对得上。
- **川**：河流。中文与西文原本来自不同度量体系，合并后要像一条河一样接得上、流得顺。川也是「三竖」的象形，正好落在等宽栅格的一列一列里。

两款字体分别叫 **墨川黑** 与 **墨川宋**，英文名为 **Mochuan Hei** 与 **Mochuan Song**。名字里的「黑」「宋」不是另起炉灶，而是说明中文字形的骨架来自黑体还是宋体。

## 原始字体

两款字体都在 SIL Open Font License 1.1 下，由下列上游字体合并重建：

| 墨川字体 | 中文骨架 | 西文、数字、符号与连字 |
|---|---|---|
| 墨川黑 Mochuan Hei | 思源黑体 / Noto Sans SC（Adobe & Google） | Fira Code v6.2（Nikita Prokopov 及贡献者） |
| 墨川宋 Mochuan Song | 思源宋体 / Noto Serif SC（Adobe & Google） | Monaspace Xenon（GitHub Next 及贡献者） |

合并时统一到 1000 unitsPerEm 的等宽栅格，中文字形保留思源骨架，西文与符号换成对应的编程字体，再把两端字重对齐成 `wght 100-900` 的连续可变轴。完整许可证与各上游版权声明见 [`LICENSE`](../LICENSE)。

## 页面里能做什么

- 在页面底部切换墨川黑 / 墨川宋，拖动字重与字号，整页样张即时变化。
- 查看九档字重梯度、编程连字对照、中英混排、字符集与双体对照。
- 打开或关闭连字，临时切到系统等宽字体做对比。
- 下载完整可变字体与 400 固定档网页子集，复制网页接入用的 CSS。
- 字体加载过程有实时状态：完整 VF 下载期间由子集先顶住任意字重，到位后自动接管。

## 本地运行

```bash
cd <仓库根>
pnpm -C website install
pnpm -C website run dev        # 监听 8000
```

构建与预览：

```bash
pnpm -C website run build
pnpm -C website run preview
```

字体工程、构建脚本、验收工具与上游文件说明在 [`README.md`](../README.md)。

## 目录

```
website/
├─ sources/components/specimen/  样张页组件
├─ sources/main.css             深色墨底主题与字体工具类
└─ index.html                    全网 @font-face 声明，完整 VF 在前、子集在后

仓库根（字体工程）：
├─ sources/   合并、规范化、导出与验收脚本
├─ targets/   最终交付的字体与 CSS
├─ assets/    上游源字体
└─ LICENSE    唯一交付许可证
```

## 许可

站点代码随项目使用；字体以 SIL Open Font License 1.1 发布，可自由使用、修改与再分发。
