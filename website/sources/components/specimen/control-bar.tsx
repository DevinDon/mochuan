import { FAMILIES, FAMILY_ORDER, type FamilyKey } from "@/components/specimen/meta"

interface Props {
  familyKey: FamilyKey
  onFamily: (k: FamilyKey) => void
  wght: number
  setWght: (n: number) => void
  size: number
  setSize: (n: number) => void
  calt: boolean
  setCalt: (b: boolean) => void
}

export const ControlBar = ({
  familyKey,
  onFamily,
  wght,
  setWght,
  size,
  setSize,
  calt,
  setCalt,
}: Props) => {
  const family = FAMILIES[familyKey]

  return (
    <div className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/90 backdrop-blur-xl">
      <div className="mx-auto max-w-7xl px-5 py-3 lg:px-10">
        <div className="flex flex-col gap-y-3 lg:flex-row lg:items-center lg:gap-x-7">
          <div className="flex items-center gap-x-4">
            <div
              className="flex shrink-0 items-center gap-3"
              role="group"
              aria-label="切换字体"
            >
              <span className="hidden font-hei text-[11px] text-muted-foreground sm:block">
                字体
              </span>
              <div className="flex overflow-hidden border border-border">
                {FAMILY_ORDER.map((k) => {
                  const active = k === familyKey
                  return (
                    <button
                      key={k}
                      type="button"
                      onClick={() => onFamily(k)}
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
            </div>

            <button
              type="button"
              onClick={() => setCalt(!calt)}
              className={`shrink-0 border px-4 py-1.5 font-hei text-xs transition-colors active:translate-y-px ${
                calt
                  ? "border-primary bg-primary text-primary-foreground"
                  : "border-border text-muted-foreground hover:border-foreground hover:text-foreground"
              }`}
              aria-pressed={calt}
            >
              连字 {calt ? "开" : "关"}
            </button>
          </div>

          <div className="flex items-center gap-x-7">
            <label className="flex flex-1 min-w-[120px] flex-col gap-1">
              <span className="flex items-center gap-3">
                <span className="w-8 shrink-0 font-hei text-[11px] text-muted-foreground">
                  字重
                </span>
                <input
                  type="range"
                  min={family.wghtMin}
                  max={family.wghtMax}
                  step={50}
                  value={wght}
                  onChange={(e) => setWght(Number(e.target.value))}
                  className="range-ink flex-1"
                  aria-label="字重"
                />
                <span className="w-9 shrink-0 text-right font-mochuan text-xs tabular-nums">
                  {wght}
                </span>
              </span>
              <span className="hidden pl-11 font-hei text-[10px] leading-4 text-muted-foreground/80 md:block">
                {family.effectiveNote}
              </span>
            </label>

            <label className="flex flex-1 min-w-[120px] items-center gap-3">
              <span className="w-8 shrink-0 font-hei text-[11px] text-muted-foreground">
                字号
              </span>
              <input
                type="range"
                min={8}
                max={96}
                step={1}
                value={size}
                onChange={(e) => setSize(Number(e.target.value))}
                className="range-ink flex-1"
                aria-label="字号"
              />
              <span className="w-10 shrink-0 text-right font-mochuan text-xs tabular-nums">
                {size}
              </span>
            </label>
          </div>
        </div>
      </div>
    </div>
  )
}
