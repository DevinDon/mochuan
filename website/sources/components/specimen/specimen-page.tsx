import { useEffect, useState, type CSSProperties } from "react"
import { FAMILIES, type FamilyKey } from "@/components/specimen/meta"
import { usePersistentState } from "@/components/specimen/use-persistent-state"
import { Hero } from "@/components/specimen/hero"
import { FontStatus } from "@/components/specimen/font-status"
import { ControlBar } from "@/components/specimen/control-bar"
import { WeightScale } from "@/components/specimen/weight-scale"
import { LigatureGallery } from "@/components/specimen/ligature-gallery"
import { Compare } from "@/components/specimen/compare"
import { Playground } from "@/components/specimen/playground"
import { MixedText } from "@/components/specimen/mixed-text"
import { GlyphTable } from "@/components/specimen/glyph-table"
import { Colophon } from "@/components/specimen/colophon"
import { Reveal } from "@/components/specimen/reveal"

export const SpecimenPage = () => {
  const [familyKey, setFamilyKey] = usePersistentState<FamilyKey>("mochuan.family", "hei")
  const [wght, setWght] = usePersistentState("mochuan.wght", FAMILIES.hei.wghtDefault)
  const [size, setSize] = usePersistentState("mochuan.size", 24)
  const [calt, setCalt] = usePersistentState("mochuan.calt", true)
  // 临时对照：整页切到系统等宽，快速看出网页字体到底有没有生效。
  const [fallback, setFallback] = useState(false)

  const family = FAMILIES[familyKey] ?? FAMILIES.hei

  // 历史存储可能落在另一款字体的字重区间外，进页面时先收拢到合法范围。
  useEffect(() => {
    setWght((w) => Math.round(Math.min(family.wghtMax, Math.max(family.wghtMin, w)) / 50) * 50)
  }, [family, setWght])

  useEffect(() => {
    setSize((s) => Math.min(96, Math.max(8, s)))
  }, [setSize])

  const switchFamily = (key: FamilyKey) => {
    const next = FAMILIES[key]
    setFamilyKey(key)
    setWght((w) => Math.round(Math.min(next.wghtMax, Math.max(next.wghtMin, w)) / 50) * 50)
  }

  const theme = {
    "--specimen-font": fallback
      ? "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
      : `"${family.family}", "${family.subsetFamily}"`,
    "--specimen-features": calt ? family.featuresOn : family.featuresOff,
  } as CSSProperties

  return (
    <div
      id="top"
      className="min-h-screen bg-background pb-28 text-foreground sm:pb-24 lg:pb-20"
      style={theme}
    >
      <header className="border-b border-border">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-6 px-6 py-5 md:px-10">
          <a href="#top" className="flex items-baseline gap-3">
            <span className="font-song text-xl tracking-tight">墨川</span>
            <span className="font-hei text-[11px] text-muted-foreground">
              中英等宽字体
            </span>
          </a>
          <nav className="hidden items-center gap-7 font-hei text-xs text-muted-foreground sm:flex">
            <a href="#compare" className="transition-colors hover:text-foreground">
              双体对照
            </a>
            <a href="#charset" className="transition-colors hover:text-foreground">
              字符集
            </a>
            <a href="#download" className="transition-colors hover:text-foreground">
              下载字体
            </a>
          </nav>
        </div>
      </header>

      <main>
        <Hero family={family} wght={wght} />

        <div className="mx-auto max-w-7xl px-6 md:px-10">
          <FontStatus family={family} fallback={fallback} onFallback={setFallback} />
        </div>

        <div className="mx-auto max-w-7xl px-6 md:px-10">
          <Reveal>
            <WeightScale family={family} />
          </Reveal>
          <Reveal>
            <LigatureGallery family={family} />
          </Reveal>
          <Reveal>
            <Compare wght={wght} size={size} calt={calt} fallback={fallback} />
          </Reveal>
          <Reveal>
            <Playground key={familyKey} family={family} wght={wght} size={size} />
          </Reveal>
          <Reveal>
            <MixedText family={family} wght={wght} />
          </Reveal>
          <Reveal>
            <GlyphTable wght={wght} />
          </Reveal>
          <Reveal>
            <Colophon family={family} onFamily={switchFamily} />
          </Reveal>
        </div>
      </main>

      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-7xl flex-col gap-1.5 px-6 py-10 font-hei text-[11px] text-muted-foreground sm:flex-row sm:items-center sm:justify-between md:px-10">
          <span>
            {family.family} / {family.cn}
          </span>
          <span>{family.kicker}</span>
          <span>SIL Open Font License 1.1</span>
        </div>
      </footer>

      <ControlBar
        familyKey={familyKey}
        onFamily={switchFamily}
        wght={wght}
        setWght={setWght}
        size={size}
        setSize={setSize}
        calt={calt}
        setCalt={setCalt}
      />
    </div>
  )
}
