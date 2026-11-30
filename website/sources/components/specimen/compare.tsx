import { FAMILIES } from "@/components/specimen/meta"
import { SectionHead } from "@/components/specimen/section-head"
import { usePersistentState } from "@/components/specimen/use-persistent-state"
import { ControlBar } from "@/components/specimen/control-bar"

const DEFAULT_TEXT =
  "永和九年，岁在癸丑，暮春之初，会于会稽山阴之兰亭，修禊事也。0123456789 => === != <=>"
const CODE = "const render = (text) => text => === != <=> 0123456789"

interface Props {
  wght: number
  setWght: (n: number) => void
  size: number
  setSize: (n: number) => void
  calt: boolean
  setCalt: (b: boolean) => void
  fallback: boolean
}

export const Compare = ({ wght, setWght, size, setSize, calt, setCalt, fallback }: Props) => {
  const [savedText, setText] = usePersistentState<string>(
    "mochuan.compareText",
    DEFAULT_TEXT,
  )
  const text = typeof savedText === "string" ? savedText : DEFAULT_TEXT
  const px = Math.round(Math.min(34, Math.max(16, size * 0.6)))
  const items = [FAMILIES.hei, FAMILIES.song]

  return (
    <section id="compare" className="py-16 md:py-20">
      <SectionHead
        title="双体对照"
        note={`同文异体并排，当前 ${px}px${fallback ? "，系统字体对照中" : ""}。字号与字重跟随节内控制条。`}
      />
      <p className="mb-8 max-w-2xl font-hei text-sm leading-6 text-muted-foreground">
        同一段文字、同一字号、同一字重并排。墨川黑是几何感的无衬线等宽，墨川宋带宋体的横细竖粗
        与西文板衬线，连字规则也各自成套。
      </p>

      <ControlBar wght={wght} setWght={setWght} size={size} setSize={setSize} calt={calt} setCalt={setCalt} />

      <div className="mb-10">
        <div className="mb-2 flex items-center justify-between gap-4">
          <label htmlFor="compare-text" className="font-hei text-xs text-muted-foreground">
            对照文本 · 可自行改写
          </label>
          <button
            type="button"
            onClick={() => setText(DEFAULT_TEXT)}
            className="border border-border px-2.5 py-1 text-xs text-muted-foreground transition-colors hover:border-foreground hover:text-foreground active:translate-y-px"
          >
            恢复示例
          </button>
        </div>
        <textarea
          id="compare-text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={2}
          spellCheck={false}
          className="font-mochuan w-full resize-y border border-border bg-transparent p-4 text-sm leading-6 outline-none transition-colors focus:border-foreground"
          style={{ fontFeatureSettings: "normal" }}
        />
        <p className="mt-2 font-hei text-[11px] leading-5 text-muted-foreground">
          完整字体加载期间先由子集顶上，子集之外的生僻字暂时回退系统字体。
        </p>
      </div>

      <div className="grid grid-cols-[minmax(0,1fr)] border-y border-border lg:grid-cols-2 lg:divide-x lg:divide-border">
        {items.map((f) => {
          const w = Math.min(f.wghtMax, Math.max(f.wghtMin, wght))
          const feat = calt ? f.featuresOn : f.featuresOff
          const stack = fallback
            ? "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
            : `"${f.family}", "${f.subsetFamily}", ui-monospace, monospace`
          return (
            <div
              key={f.key}
              className="border-t border-border py-7 first:border-t-0 lg:border-t-0 lg:py-9 lg:pr-8 lg:[&:last-child]:pl-8 lg:[&:last-child]:pr-0"
            >
              <div className="mb-7 flex items-baseline justify-between gap-4">
                <div className="flex items-baseline gap-2.5">
                  <span className="font-song text-[1.05rem]">{f.cn}</span>
                  <span className="font-hei text-[11px] text-muted-foreground">
                    {f.family}
                  </span>
                </div>
                <span className="font-mochuan text-[11px] tabular-nums text-muted-foreground">
                  wght {w}
                </span>
              </div>

              <p
                className="min-h-[4.5em] leading-[1.85] tracking-tight"
                style={{
                  fontFamily: stack,
                  fontSize: px,
                  fontWeight: w,
                  fontFeatureSettings: feat,
                }}
              >
                {text.trim() || (
                  <span className="text-muted-foreground">在上方输入一段文字…</span>
                )}
              </p>

              <p
                className="mt-6 overflow-hidden border-t border-border pt-4 text-[0.9rem] leading-relaxed text-muted-foreground"
                style={{
                  fontFamily: stack,
                  fontWeight: 400,
                  fontFeatureSettings: feat,
                }}
              >
                {CODE}
              </p>

              <div className="mt-7 flex items-center justify-between text-xs text-muted-foreground">
                <span>{f.ligatureLabel} 连字</span>
                <span className="tabular-nums">
                  {f.wghtMin} - {f.wghtMax}
                </span>
              </div>
            </div>
          )
        })}
      </div>
    </section>
  )
}
