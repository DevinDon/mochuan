import { FAMILIES, type FamilyMeta } from "@/components/specimen/meta"
import { SectionHead } from "@/components/specimen/section-head"

export const MixedText = ({ family = FAMILIES.hei, wght = 400 }: { family?: FamilyMeta; wght?: number }) => {
  const ops = family.ligatures
    .slice(0, 5)
    .map((l) => l.seq)
    .join("  ")

  return (
    <section className="py-16 md:py-20">
      <SectionHead
        title="中英混排"
        note="同一基线，同一栅格。完整字体到位后按当前字重呈现。"
      />

      <p
        className="font-mochuan max-w-3xl text-[clamp(1.05rem,1.6vw,1.35rem)] leading-[1.95]"
        style={{ fontWeight: wght }}
      >
        {family.mixedZh}
      </p>

      <p
        className="font-mochuan mt-6 max-w-3xl text-[clamp(1rem,1.4vw,1.2rem)] leading-[1.9] text-muted-foreground"
        style={{ fontWeight: wght }}
      >
        The quick brown fox jumps over the lazy dog. Ελληνικά γράμματα. Съешь же ещё этих
        мягких французских булок. {ops}
      </p>
    </section>
  )
}
