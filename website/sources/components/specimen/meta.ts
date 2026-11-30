// 字体身份与交付文件的唯一来源：改名/加款只需改这里。
export type FamilyKey = "hei" | "song"

export interface WeightRow {
  w: number
  name: string
  zh: string
  /** 可选的档位备注；各档现均为独立轮廓，默认不填。 */
  note?: string
}

export interface LigatureItem {
  seq: string
  label: string
  custom?: boolean
}

export interface Deliverable {
  group: "完整可变字体" | "前端子集"
  fmt: "TTF" | "OTF" | "WOFF2"
  file: string
  /** 相对站点文档的下载路径，例如 fonts/mochuan-hei/mochuan-hei.otf。 */
  path: string
  /** Release 中的资产文件名，与 targets/<家族目录> 中的交付文件名一致。 */
  asset: string
  note: string
}

export interface FamilyMeta {
  key: FamilyKey
  family: string
  /** 子集以独立族名注册，排在完整 VF 后面作为加载期间的后备。 */
  subsetFamily: string
  cn: string
  slug: string
  /** targets 下的交付目录与文件名主干（全小写，例如 mochuan-hei）。 */
  dir: string
  kicker: string
  tagline: string
  intro: string
  wghtMin: number
  wghtMax: number
  wghtDefault: number
  /** 滑杆旁的覆盖范围提示（现为全档 100-900 全程可调）。 */
  effectiveNote: string
  weightRows: WeightRow[]
  ligatureLabel: string
  featuresOn: string
  featuresOff: string
  ligatures: LigatureItem[]
  ligatureNote: string
  weightSample: string
  mixedZh: string
  codeSample: string
  specs: [string, string][]
  steps: [string, string][]
  deliverables: Deliverable[]
  provenance: string
}

const featureList = (tags: string[], on: boolean) =>
  tags.map((t) => `"${t}" ${on ? 1 : 0}`).join(", ")

// 墨川黑（Argon）与墨川宋（Xenon）同出 Monaspace 家族，
// 编程连字都分布在 liga + ss01-ss10，特性与连字表完全一致。
const MONASPACE_TAGS = [
  "calt",
  "liga",
  ...Array.from({ length: 10 }, (_, i) => `ss${String(i + 1).padStart(2, "0")}`),
]
const HEI_TAGS = MONASPACE_TAGS
const SONG_TAGS = MONASPACE_TAGS

const deliverables = (dir: string): Deliverable[] => {
  const item = (
    group: Deliverable["group"],
    fmt: Deliverable["fmt"],
    file: string,
    note: string,
  ): Deliverable => ({ group, fmt, file, path: `fonts/${dir}/${file}`, asset: file, note })
  return [
    item("完整可变字体", "TTF", `${dir}.ttf`, "6763 字，桌面安装即用"),
    item("完整可变字体", "OTF", `${dir}.otf`, "OpenType 封装"),
    item("完整可变字体", "WOFF2", `${dir}.woff2`, "网页全量加载"),
    item("前端子集", "TTF", `${dir}-subset.ttf`, "3755 字 + 西文 + 符号，固定 400"),
    item("前端子集", "OTF", `${dir}-subset.otf`, "OpenType 封装，固定 400"),
    item("前端子集", "WOFF2", `${dir}-subset.woff2`, "本站完整字体加载期间兜底"),
  ]
}

// Monaspace 家族的编程连字（Argon / Xenon 同集），黑体与宋体共用。
const MONASPACE_LIGATURES: LigatureItem[] = [
  { seq: "->", label: "右箭头" },
  { seq: "=>", label: "赋值箭头" },
  { seq: "==", label: "等于" },
  { seq: "!=", label: "不等" },
  { seq: "<=", label: "小于等于" },
  { seq: ">=", label: "大于等于" },
  { seq: "::", label: "双冒号" },
  { seq: "...", label: "省略号" },
  { seq: "//", label: "双斜杠" },
  { seq: "|>", label: "管道" },
  { seq: "<->", label: "双向箭头" },
  { seq: "<=>", label: "太空船操作符" },
  { seq: "===", label: "三等于" },
  { seq: "!==", label: "恒不等于" },
  { seq: "-->", label: "长箭头" },
  { seq: "<==", label: "左推箭头" },
]

const HEI_LIGATURES = MONASPACE_LIGATURES
const SONG_LIGATURES = MONASPACE_LIGATURES

export const FAMILIES: Record<FamilyKey, FamilyMeta> = {
  hei: {
    key: "hei",
    family: "mochuan-hei",
    subsetFamily: "mochuan-hei-subset",
    cn: "墨川黑",
    slug: "MochuanHei",
    dir: "mochuan-hei",
    kicker: "可变字重 / 等宽 / 中英连字",
    tagline: "把思源黑体的无衬线中文字形与 Monaspace Argon 的等宽西文，缝进同一套可变轮廓。",
    intro:
      "中英落在同一度量网格，字重连续可调；箭头、等号与运算符由 liga 与 ss01-ss10 成组连写。",
    wghtMin: 100,
    wghtMax: 900,
    wghtDefault: 400,
    effectiveNote: "字重轴 100-900 全程可调",
    weightRows: [
      { w: 100, name: "Thin", zh: "极细" },
      { w: 200, name: "ExtraLight", zh: "特细" },
      { w: 300, name: "Light", zh: "细" },
      { w: 400, name: "Regular", zh: "常规" },
      { w: 500, name: "Medium", zh: "中等" },
      { w: 600, name: "SemiBold", zh: "中粗" },
      { w: 700, name: "Bold", zh: "粗" },
      { w: 800, name: "ExtraBold", zh: "特粗" },
      { w: 900, name: "Heavy", zh: "黑" },
    ],
    ligatureLabel: "liga / ss",
    featuresOn: featureList(HEI_TAGS, true),
    featuresOff: featureList(HEI_TAGS, false),
    ligatures: HEI_LIGATURES,
    ligatureNote:
      "Monaspace Argon 的编程连字分布在 liga 与 ss01-ss10，开启后整组生效；calt 负责相邻字形的疏密修补。左列是原始字符，右列是开启后的字形。",
    weightSample: "AaGg Rr67 连字可变 思源骨架 => === !=",
    mixedZh:
      "等宽环境里最怕中英打架：中文取自思源黑体，西文与符号取自 Monaspace Argon。合并前把西文的 2000 格度量等比缩进 1000 格网格，基线、行高与升降部位置统一对齐后再拼合，于是同一行里 0123456789 与「〇一二三四五六七八九」各归其位，谁也不挤谁半格。",
    codeSample: `const build = async (masters: number[]) => {
  // 思源黑体 × Monaspace Argon -> 六档母版
  const merged = await merge(mergedFont, { liga: true, ss01: 1 });
  const vf = buildVariable(merged, { wght: [100, 300, 400, 500, 700, 900] });
  if (vf.wght >= 100 && vf.wght <= 900) {
    console.log("字重轴连续，无断层 <=> OK"); // == 与 != 成组连写
  }
  return vf !== null ? vf : null; // 连字来自 liga 与 ss01-ss10
};`,
    specs: [
      ["字重轴", "wght 100 - 900 / 默认 400"],
      ["度量", "unitsPerEm 1000 / 等宽栅格"],
      ["中文", "完整版 GB2312 一二级 6763 字；网页子集一级 3755 字，单档轮廓兜底所有字重"],
      ["西文", "拉丁 / 希腊 / 西里尔 / 全档 100-900"],
      ["连字", "liga + ss01-ss10（Monaspace）"],
      ["许可证", "SIL Open Font License 1.1"],
    ],
    steps: [
      ["度量对齐", "把 Monaspace Argon 的 2000 格度量整体等比缩放到思源的 1000 格，坐标、字距与可变轴数据一并换算。"],
      ["静态母版", "思源黑体与 Monaspace Argon 同步实例化 100 / 300 / 400 / 500 / 700 / 900 六档；Argon 原生 200-800，两端母版分别取最细 200 与最粗 800，六档网格让全字集 100-900 插值连续。"],
      ["静态合并", "同字重的思源与 Argon 逐一合并，Argon 覆盖全部西文与符号码位，✓ ✗ 等符号同源于 Argon，中文保留思源骨架。"],
      ["保留连字", "合并时只保留 Argon 的布局表，liga 与 ss01-ss10 的连字、calt 的字形修补原样继承。"],
      ["重建可变", "以六档合并母版编写 designspace，用 varLib 重建 100-900 连续字重轴，产出唯一一枚完整可变字体。"],
      ["前端子集", "由这枚完整 VF 派生出网页子集并钉到 400 单档，常用中文 + 拉丁/希腊/西里尔 + 常见符号；完整 VF 下载期间由它顶住全部字重，各出 ttf / otf / woff2。"],
    ],
    deliverables: deliverables("mochuan-hei"),
    provenance:
      "母版来源：Source Han Sans（Adobe & Google，SIL OFL 1.1）与 Monaspace Argon（GitHub Next 及贡献者，SIL OFL 1.1，保留字体名 Monaspace）。二者许可证兼容，",
  },
  song: {
    key: "song",
    family: "mochuan-song",
    subsetFamily: "mochuan-song-subset",
    cn: "墨川宋",
    slug: "MochuanSong",
    dir: "mochuan-song",
    kicker: "可变字重 / 衬线等宽 / 编程连字",
    tagline: "把思源宋体的中文骨架与 Monaspace Xenon 的衬线等宽西文，织进同一套栅格。",
    intro:
      "中文立在宋体的横细竖粗里，西文带板衬线的等宽骨架；箭头、等号与运算符由 liga 与 ss01-ss10 成组连写。",
    wghtMin: 100,
    wghtMax: 900,
    wghtDefault: 400,
    effectiveNote: "字重轴 100-900 全程可调",
    weightRows: [
      { w: 100, name: "Thin", zh: "极细" },
      { w: 200, name: "ExtraLight", zh: "特细" },
      { w: 300, name: "Light", zh: "细" },
      { w: 400, name: "Regular", zh: "常规" },
      { w: 500, name: "Medium", zh: "中等" },
      { w: 600, name: "SemiBold", zh: "中粗" },
      { w: 700, name: "Bold", zh: "粗" },
      { w: 800, name: "ExtraBold", zh: "特粗" },
      { w: 900, name: "Heavy", zh: "黑" },
    ],
    ligatureLabel: "liga / ss",
    featuresOn: featureList(SONG_TAGS, true),
    featuresOff: featureList(SONG_TAGS, false),
    ligatures: SONG_LIGATURES,
    ligatureNote:
      "Monaspace 的编程连字分布在 liga 与 ss01-ss10，开启后整组生效；calt 负责相邻字形的疏密修补。左列是原始字符，右列是开启后的字形。",
    weightSample: "AaGg Rr67 宋体栅格 衬线等宽 => === !=",
    mixedZh:
      "等宽环境里最怕中英打架：中文取自思源宋体，西文与符号取自 Monaspace Xenon。合并前把西文的 2000 格度量等比缩进 1000 格网格，基线、行高与升降部位置统一对齐后再拼合，于是同一行里 0123456789 与「〇一二三四五六七八九」各归其位。",
    codeSample: `const build = async (masters: number[]) => {
  // 思源宋体 × Monaspace Xenon -> 九档母版
  const merged = await merge(mergedFont, { liga: true, ss01: 1 });
  const vf = buildVariable(merged, { wght: [100, 200, 300, 400, 500, 600, 700, 800, 900] });
  if (vf.wght >= 100 && vf.wght <= 900) {
    console.log("字重轴连续，无断层 <=> OK"); // ==> 箭头成组连写
  }
  return vf !== null ? vf : null; // 连字来自 liga 与 ss01-ss10
};`,
    specs: [
      ["字重轴", "wght 100 - 900 / 默认 400"],
      ["度量", "unitsPerEm 1000 / 等宽栅格"],
      ["中文", "完整版 GB2312 一二级 6763 字"],
      ["西文", "拉丁 / 希腊 / 西里尔 / 全档 100-900"],
      ["连字", "liga + ss01-ss10（Monaspace）"],
      ["许可证", "SIL Open Font License 1.1"],
    ],
    steps: [
      ["度量对齐", "把 Monaspace Xenon 的 2000 格度量等比缩放到思源的 1000 格，CFF 轮廓转成二次曲线。"],
      ["静态母版", "西文取 Monaspace 200-800 七档并做插值兼容处理，天生不同构的字形以轮廓法向补全；100 / 900 两端由相邻两档外推。思源宋体实例化 200-900 八档，共九档。"],
      ["静态合并", "同字重的宋体与 Xenon 逐一合并，Xenon 覆盖全部西文与符号码位，中文保留宋体骨架。"],
      ["保留连字", "合并时只保留 Xenon 的布局表，liga 与 ss01-ss10 的连字、calt 的字形修补原样继承。"],
      ["重建可变", "以九档合并母版编写 designspace，用 varLib 重建 100-900 连续字重轴，产出唯一一枚完整可变字体。"],
      ["前端子集", "由这枚完整 VF 派生出网页子集并钉到 400 单档，常用中文 + 拉丁/希腊/西里尔 + 常见符号；完整 VF 下载期间由它顶住全部字重，各出 ttf / otf / woff2。"],
    ],
    deliverables: deliverables("mochuan-song"),
    provenance:
      "母版来源：Source Han Serif（Adobe & Google，SIL OFL 1.1）与 Monaspace Xenon（GitHub Next 及贡献者，SIL OFL 1.1，保留字体名 Monaspace）。",
  },
}

export const FAMILY_ORDER: FamilyKey[] = ["hei", "song"]
