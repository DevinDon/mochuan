import { useState } from "react"
import type { FamilyMeta } from "@/components/specimen/meta"
import { SectionHead } from "@/components/specimen/section-head"

interface Props {
  family: FamilyMeta
  wght: number
  size: number
}

export const Playground = ({ family, wght, size }: Props) => {
  const [text, setText] = useState(family.codeSample)

  return (
    <section className="py-16 md:py-20">
      <SectionHead
        title="实验台"
        note="直接改输入，渲染区跟着底部控制条的字重与字号实时重排。"
      />

      <div className="grid grid-cols-[minmax(0,1fr)] border-y border-border lg:grid-cols-2 lg:divide-x lg:divide-border">
        <div className="flex min-w-0 flex-col">
          <span className="border-b border-border px-4 py-2 font-hei text-xs text-muted-foreground">
            输入
          </span>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            spellCheck={false}
            aria-label="实验台输入"
            className="font-mochuan min-h-72 w-full min-w-0 flex-1 resize-y bg-transparent p-5 text-sm leading-6 outline-none"
            style={{ fontFeatureSettings: "normal" }}
          />
        </div>
        <div className="flex min-w-0 flex-col border-t border-border lg:border-t-0">
          <span className="border-b border-border px-4 py-2 font-hei text-xs text-muted-foreground">
            渲染
          </span>
          <pre
            className="font-mochuan min-h-72 w-full min-w-0 flex-1 overflow-auto whitespace-pre-wrap break-words bg-card p-5 leading-relaxed"
            style={{ fontWeight: wght, fontSize: size }}
          >
            {text}
          </pre>
        </div>
      </div>
    </section>
  )
}
