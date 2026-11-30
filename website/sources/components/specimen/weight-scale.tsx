import { FAMILIES, type FamilyMeta } from "@/components/specimen/meta"
import { SectionHead } from "@/components/specimen/section-head"

export const WeightScale = ({ family = FAMILIES.hei }: { family?: FamilyMeta }) => {
  // 完整 VF 从一开始就在后台下载；加载期间子集顶住所有档位，
  // 到位后这里的每一行自动换成真实字重。
  return (
    <section className="py-16 md:py-20">
      <SectionHead
        title="字重梯度"
        note={`wght ${family.wghtMin} - ${family.wghtMax}，连续可变轴。子集加载期间先由单档轮廓顶住，完整字体到位后换成每一档的真实字重。`}
      />
      <div className="divide-y divide-border border-b border-border">
        {family.weightRows.map((r) => (
          <div
            key={r.w}
            className="grid items-baseline gap-3 py-6 md:grid-cols-[11rem_1fr] md:gap-10"
          >
            <p className="font-hei text-sm text-muted-foreground">
              <span className="tabular-nums">{r.w}</span>
              <span className="ml-2">
                {r.zh} {r.name}
              </span>
              {r.note && (
                <span className="mt-0.5 block text-[11px] text-muted-foreground/70">
                  {r.note}
                </span>
              )}
            </p>
            <p
              className="font-mochuan overflow-hidden text-[clamp(1.4rem,2.4vw,2rem)] leading-snug"
              style={{ fontWeight: r.w }}
            >
              {family.weightSample}
            </p>
          </div>
        ))}
      </div>
    </section>
  )
}
