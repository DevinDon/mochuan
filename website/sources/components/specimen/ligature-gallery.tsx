import { FAMILIES, type FamilyMeta } from "@/components/specimen/meta"
import { SectionHead } from "@/components/specimen/section-head"

export const LigatureGallery = ({ family = FAMILIES.hei }: { family?: FamilyMeta }) => {
  return (
    <section className="py-16 md:py-20">
      <SectionHead
        title="连字现场"
        note={family.ligatureNote}
      />

      <div className="grid grid-cols-2 border-l border-t border-border sm:grid-cols-3 lg:grid-cols-4">
        {family.ligatures.map((l) => (
          <div key={l.seq} className="border-b border-r border-border p-3.5 md:p-4">
            <div className="flex items-center justify-between font-hei text-[11px] text-muted-foreground">
              <span>{l.label}</span>
              {l.custom && <span className="text-primary">新增</span>}
            </div>
            <div className="mt-3 flex items-baseline gap-2.5">
              <span
                className="font-mochuan text-lg text-muted-foreground/65"
                style={{ fontFeatureSettings: "normal" }}
              >
                {l.seq}
              </span>
              <span aria-hidden className="text-xs text-muted-foreground/45">
                →
              </span>
              <span className="font-mochuan text-[1.35rem] leading-none">{l.seq}</span>
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}
