interface Props {
  wght: number
  setWght: (n: number) => void
  size: number
  setSize: (n: number) => void
  calt: boolean
  setCalt: (b: boolean) => void
}

export const ControlBar = ({ wght, setWght, size, setSize, calt, setCalt }: Props) => {
  return (
    <div className="mb-10 border-t border-border py-4">
      <div className="grid grid-cols-2 gap-x-4 gap-y-3 lg:grid-cols-3 lg:items-center">
        <button
          type="button"
          onClick={() => setCalt(!calt)}
          aria-pressed={calt}
          className={`col-span-2 w-full border px-4 py-1.5 font-hei text-xs transition-colors active:translate-y-px lg:col-span-1 lg:w-auto ${
            calt
              ? "border-primary bg-primary text-primary-foreground"
              : "border-border text-muted-foreground hover:border-foreground hover:text-foreground"
          }`}
        >
          连字 {calt ? "开" : "关"}
        </button>

        <label className="flex items-center gap-3">
          <span className="w-8 shrink-0 font-hei text-[11px] text-muted-foreground">字重</span>
          <input
            type="range"
            min={100}
            max={900}
            step={50}
            value={wght}
            onChange={(e) => setWght(Number(e.target.value))}
            className="range-ink flex-1"
            aria-label="字重"
          />
          <span className="w-9 shrink-0 text-right font-mochuan text-xs tabular-nums">{wght}</span>
        </label>

        <label className="flex items-center gap-3">
          <span className="w-8 shrink-0 font-hei text-[11px] text-muted-foreground">字号</span>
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
          <span className="w-10 shrink-0 text-right font-mochuan text-xs tabular-nums">{size}</span>
        </label>
      </div>
    </div>
  )
}
