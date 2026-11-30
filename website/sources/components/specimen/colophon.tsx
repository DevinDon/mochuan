import { useState } from "react"
import {
  FAMILIES,
  FAMILY_ORDER,
  type FamilyKey,
  type FamilyMeta,
} from "@/components/specimen/meta"
import { SectionHead } from "@/components/specimen/section-head"
import { assetUrl, releaseUrl } from "@/functions"

const GROUPS = ["完整可变字体", "前端子集"] as const

interface Props {
  family: FamilyMeta
  onFamily: (k: FamilyKey) => void
}

export const Colophon = ({ family, onFamily }: Props) => {
  const [copied, setCopied] = useState(false)

  // 宋体的编程连字由 liga 与整组 ss01-ss10 协同完成，少开任何一个都会丢连字。
  const features = family.featuresOn

  const css = `@font-face {
  font-family: "${family.family}";
  src: url("./fonts/${family.dir}/${family.dir}.woff2") format("woff2");
  font-weight: 100 900;
  font-display: swap;
}
@font-face {
  font-family: "${family.subsetFamily}";
  src: url("./fonts/${family.dir}/${family.dir}-subset.woff2") format("woff2");
  font-weight: 100 900;            /* 单档轮廓，加载期间顶住所有字重 */
  font-display: swap;
}

.mochuan {
  font-family: "${family.family}", "${family.subsetFamily}", monospace;
  font-feature-settings: ${features};
}`

  const copyCss = async () => {
    try {
      await navigator.clipboard.writeText(css)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch {
      setCopied(false)
    }
  }

  return (
    <section id="download" className="py-16 md:py-24">
      <SectionHead
        title="来历与交付"
        note="一枚完整可变字体，一个 400 固定档网页子集，共 7 个文件。"
      />

      <div className="grid gap-12 lg:grid-cols-[1.15fr_1fr] lg:gap-16">
        <ol className="border-t border-border">
          {family.steps.map(([title, desc]) => (
            <li key={title} className="border-b border-border py-5">
              <p className="font-hei text-sm font-medium">{title}</p>
              <p className="mt-1.5 font-hei text-sm leading-6 text-muted-foreground">
                {desc}
              </p>
            </li>
          ))}
        </ol>

        <dl className="grid grid-cols-2 self-start border-l border-t border-border text-sm">
          {family.specs.map(([k, v]) => (
            <div key={k} className="border-b border-r border-border p-4">
              <dt className="font-hei text-xs text-muted-foreground">{k}</dt>
              <dd className="mt-1.5 font-mochuan text-[13px] leading-5">{v}</dd>
            </div>
          ))}
        </dl>
      </div>

      <div className="mt-16 space-y-8">
        {GROUPS.map((group) => (
          <div key={group}>
            <p className="mb-2 font-hei text-xs text-muted-foreground">{group}</p>
            <ul className="border-t border-border">
              {family.deliverables
                .filter((d) => d.group === group)
                .map((d) => (
                  <li key={d.file} className="border-b border-border">
                    <a
                      href={releaseUrl(d.path)}
                      download
                      className="group flex flex-wrap items-baseline gap-x-4 gap-y-1 py-3 transition-colors hover:text-foreground"
                    >
                      <span className="w-14 shrink-0 font-hei text-[10px] text-muted-foreground">
                        {d.fmt}
                      </span>
                      <span className="font-mochuan text-[13px]">{d.file}</span>
                      <span className="ml-auto text-xs text-muted-foreground">
                        {d.note}
                      </span>
                      <span
                        aria-hidden
                        className="w-4 text-right text-muted-foreground transition-transform group-hover:translate-y-0.5"
                      >
                        ↓
                      </span>
                    </a>
                  </li>
                ))}
            </ul>
          </div>
        ))}
      </div>

      <div className="mt-8 flex flex-wrap items-center gap-3 font-hei text-xs text-muted-foreground">
        <span>需要另一款字体？</span>
        {FAMILY_ORDER.filter((k) => k !== family.key).map((k) => (
          <button
            key={k}
            type="button"
            onClick={() => onFamily(k)}
            className="border border-border px-3 py-1.5 transition-colors hover:border-foreground hover:text-foreground active:translate-y-px"
          >
            切换到{FAMILIES[k].cn}的 6 个文件
          </button>
        ))}
      </div>

      <div className="mt-16">
        <div className="mb-3 flex items-center justify-between gap-4">
          <p className="font-hei text-xs text-muted-foreground">网页接入 · 复制即用</p>
          <button
            type="button"
            onClick={copyCss}
            className="border border-border px-3 py-1.5 font-hei text-xs transition-colors hover:border-foreground hover:text-foreground active:translate-y-px"
            aria-live="polite"
          >
            {copied ? "已复制" : "复制 CSS"}
          </button>
        </div>
        <pre className="overflow-x-auto border border-border bg-card p-5 text-[12px] leading-6">
          <code className="font-mochuan">{css}</code>
        </pre>
        <p className="mt-2 font-hei text-[11px] leading-5 text-muted-foreground">
          完整 VF 适合桌面安装与本地项目；网页端把它排在字体栈第一位，后面接体积更小的
          Web 子集：完整字体下载期间由子集先顶住任意字重，到位后再换成
          {" "}
          {family.wghtMin} - {family.wghtMax} 的真实字重。
        </p>
      </div>

      <div className="mt-10 border-t border-border pt-6">
        <p className="max-w-4xl font-hei text-xs leading-6 text-muted-foreground">
          {family.provenance}
          衍生字体以全新名称「{family.family} / {family.cn}」按 SIL Open Font License 1.1
          发布，随附完整许可证文本，可自由使用、修改与再分发。
          <a
            href={assetUrl("fonts/LICENSE")}
            className="ml-2 underline underline-offset-4 hover:text-foreground"
          >
            查看许可证 LICENSE
          </a>
        </p>
      </div>
    </section>
  )
}
