import { FAMILIES, FAMILY_ORDER, type FamilyKey, type FamilyMeta } from "@/components/specimen/meta"

export const Hero = ({ family = FAMILIES.hei, wght = 400, onFamily }: { family?: FamilyMeta; wght?: number; onFamily?: (key: FamilyKey) => void }) => {
  const strip =
    [...family.ligatures.map((l) => l.seq), "Aa Gg 0123", "你好世界", "中英混排"].join(" ") +
    " "

  return (
    <div>
      <div className="mx-auto grid max-w-7xl gap-12 px-6 pb-16 pt-10 sm:px-8 lg:grid-cols-[minmax(0,1.2fr)_minmax(300px,0.8fr)] lg:items-end lg:gap-16 lg:px-10 lg:pb-24">
        <div>
          <p className="font-hei text-xs text-muted-foreground">
            当前样张 · {family.cn}
          </p>

          <h1 className="mt-6" style={{ fontWeight: wght }}>
            <span className="font-mochuan block text-[clamp(4.2rem,11vw,9.5rem)] leading-[0.92] tracking-[-0.035em]">
              {family.cn}
            </span>
            <span className="font-hei mt-4 block text-sm tracking-[0.06em] text-muted-foreground">
              {family.family}
            </span>
          </h1>

          <p className="font-song mt-9 max-w-2xl text-balance text-lg leading-8 text-muted-foreground md:text-xl md:leading-9">
            {family.tagline}
          </p>

          <div className="mt-10 flex flex-wrap items-center gap-5">
            <a
              href="#download"
              className="bg-primary px-6 py-3 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/85 active:translate-y-px"
            >
              下载字体
            </a>
            <div
              className="flex overflow-hidden border border-border"
              role="group"
              aria-label="切换字体"
            >
              {FAMILY_ORDER.map((k) => {
                const active = k === family.key
                return (
                  <button
                    key={k}
                    type="button"
                    onClick={() => onFamily?.(k)}
                    aria-pressed={active}
                    className={`px-3 py-1.5 font-hei text-xs transition-colors active:translate-y-px ${
                      active
                        ? "bg-primary font-medium text-primary-foreground"
                        : "text-muted-foreground hover:bg-secondary hover:text-foreground"
                    }`}
                  >
                    {FAMILIES[k].cn}
                  </button>
                )
              })}
            </div>
            <a
              href="#charset"
              className="text-sm text-muted-foreground underline decoration-border underline-offset-4 transition-colors hover:text-foreground hover:decoration-foreground"
            >
              查看字符集
            </a>
          </div>
        </div>

        <div className="border border-border bg-card/50 p-5">
          <div className="flex items-center justify-between font-hei text-[11px] text-muted-foreground">
            <span>单字样张</span>
            <span className="tabular-nums">字重 {wght}</span>
          </div>
          <div className="mt-5 grid h-[clamp(14rem,29vw,23rem)] place-items-center overflow-hidden border border-border/70">
            <span
              className="font-mochuan text-[clamp(8rem,19vw,17rem)] leading-none"
              style={{ fontWeight: wght }}
            >
              川
            </span>
          </div>
          <div className="mt-5 flex items-center justify-between font-hei text-[11px] text-muted-foreground">
            <span>{family.family}</span>
            <span>{family.ligatureLabel}</span>
          </div>
        </div>
      </div>

      <div className="overflow-hidden border-y border-border py-4">
        <div
          className="font-mochuan animate-marquee text-[clamp(0.95rem,1.6vw,1.2rem)] text-muted-foreground/50"
          style={{ fontWeight: wght, whiteSpace: "nowrap" }}
          aria-hidden
        >
          <span className="pr-12">{strip + strip}</span>
          <span className="pr-12">{strip + strip}</span>
        </div>
      </div>
    </div>
  )
}
