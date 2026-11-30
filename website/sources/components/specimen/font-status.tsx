import { useEffect, useState } from "react"
import { FAMILIES, type FamilyMeta } from "@/components/specimen/meta"
import { assetCandidates } from "@/functions"

type Phase = "checking" | "ready" | "fallback" | "mismatch"

interface Props {
  family: FamilyMeta
  fallback: boolean
  onFallback: (on: boolean) => void
}

const PIXEL_TEXT = "永Ag8"
const PIXEL_SIZE = 72
const CANVAS_W = 380
const CANVAS_H = 110
const SAMPLE_TEXT = "永和九年 AaGg 0123"
const SAMPLE_CODE = "=> === != <=>"

const fmtBytes = (n: number) =>
  n >= 1024 * 1024 ? `${(n / 1024 / 1024).toFixed(1)} MB` : `${Math.round(n / 1024)} KB`

const withTimeout = <T,>(promise: Promise<T>, ms: number): Promise<T> =>
  new Promise<T>((resolve, reject) => {
    const timer = window.setTimeout(() => reject(new Error("timeout")), ms)
    promise.then(
      (value) => {
        window.clearTimeout(timer)
        resolve(value)
      },
      (error) => {
        window.clearTimeout(timer)
        reject(error)
      },
    )
  })

/** 把文字画到离屏画布，用于比较「本字体」和「系统回退字体」的像素差。 */
const paint = (fontFamily: string, weight = 400): Uint8ClampedArray | null => {
  const canvas = document.createElement("canvas")
  canvas.width = CANVAS_W
  canvas.height = CANVAS_H
  const ctx = canvas.getContext("2d", { willReadFrequently: true })
  if (!ctx) return null
  ctx.clearRect(0, 0, CANVAS_W, CANVAS_H)
  ctx.fillStyle = "#000"
  ctx.textBaseline = "middle"
  ctx.font = `${weight} ${PIXEL_SIZE}px ${fontFamily}`
  ctx.fillText(PIXEL_TEXT, 8, CANVAS_H / 2)
  return ctx.getImageData(0, 0, CANVAS_W, CANVAS_H).data
}

const diffRatio = (a: Uint8ClampedArray, b: Uint8ClampedArray): number => {
  if (a.length !== b.length) return 0
  let pixels = 0
  for (let i = 0; i < a.length; i += 4) {
    if (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2] || a[i + 3] !== b[i + 3]) {
      pixels += 1
    }
  }
  return pixels / (a.length / 4)
}

/** 资源计时里同一地址可能有多条记录：HEAD 探测留下的是 0 体积条目，真实
 *  下载是 css/fetch 的 GET 条目。取「最大的那条」才是文件真实体积，不能被
 *  HEAD 的 0 抢了先。 */
const resourceBytes = (match: (name: string) => boolean): number | null => {
  let best = 0
  for (const e of performance.getEntriesByType("resource") as PerformanceResourceTiming[]) {
    if (!match(e.name)) continue
    const size = e.encodedBodySize || e.decodedBodySize || 0
    if (size > best) best = size
  }
  return best > 0 ? best : null
}

const injectedFaces = new Map<string, FontFace>()
const pendingFaces = new Map<string, Promise<boolean>>()

/** CSS 里的相对路径若仍被预览代理吃掉，就直接按可选地址注册一份 FontFace 兜底。 */
const installFontFace = (family: FamilyMeta): Promise<boolean> => {
  const cached = injectedFaces.get(family.slug)
  if (cached) {
    return cached
      .load()
      .then(() => true)
      .catch(() => false)
  }
  const pending = pendingFaces.get(family.slug)
  if (pending) return pending

  const task = (async () => {
    if (typeof FontFace === "undefined") return false
    for (const url of assetCandidates(
      `fonts/${family.dir}/${family.dir}-subset.woff2`,
    )) {
      const face = new FontFace(family.subsetFamily, `url("${url}")`, {
        style: "normal",
        weight: "400",
        display: "swap",
      })
      try {
        await withTimeout(face.load(), 20000)
        document.fonts.add(face)
        injectedFaces.set(family.slug, face)
        return true
      } catch {
        /* 这个地址不行，换下一个候选 */
      }
    }
    return false
  })()

  pendingFaces.set(family.slug, task)
  void task.finally(() => pendingFaces.delete(family.slug))
  return task
}

export const FontStatus = ({ family, fallback, onFallback }: Props) => {
  const [nonce, setNonce] = useState(0)

  // 换字体或点「重新检测」时换 key 重挂，状态自然回到「检测中」，省掉在 effect 里同步清零。
  return (
    <FontStatusCard
      key={`${family.slug}:${nonce}`}
      family={family}
      fallback={fallback}
      onFallback={onFallback}
      onRecheck={() => setNonce((n) => n + 1)}
    />
  )
}

interface CardProps extends Props {
  onRecheck: () => void
}

const FontStatusCard = ({ family, fallback, onFallback, onRecheck }: CardProps) => {
  const [phase, setPhase] = useState<Phase>("checking")
  const [ratio, setRatio] = useState<number | null>(null)
  const [bytes, setBytes] = useState<number | null>(null)
  const [elapsed, setElapsed] = useState<number | null>(null)
  const [fileNote, setFileNote] = useState<string | null>(null)
  const [fullReady, setFullReady] = useState(false)
  const [fullBytes, setFullBytes] = useState<number | null>(null)

  useEffect(() => {
    let cancelled = false
    const started = performance.now()
    const path = `fonts/${family.dir}/${family.dir}-subset.woff2`
    const candidates = assetCandidates(path)

    // 文件本身能不能取到：只做 HEAD，不影响真正加载。多个候选地址逐个试，
    // 预览挂在子路径时，根绝对地址可能返回的是首页 HTML。
    const probe = async () => {
      let note: string | null = null
      for (const url of candidates) {
        try {
          const res = await fetch(url, { method: "HEAD" })
          if (cancelled) return
          if (!res.ok) {
            note = `字体文件请求失败（HTTP ${res.status}）`
            continue
          }
          const type = (res.headers.get("content-type") ?? "").toLowerCase()
          if (type && !/font|octet-stream|woff/.test(type)) {
            note = "字体地址返回的不是字体文件"
            continue
          }
          const len = Number(res.headers.get("content-length"))
          if (Number.isFinite(len) && len > 0) setBytes(len)
          setFileNote(null)
          return
        } catch {
          note = "字体文件请求失败，可能被网络或预览地址拦截"
        }
      }
      if (!cancelled) setFileNote(note)
    }
    void probe()

    const run = async () => {
      if (typeof document.fonts?.load !== "function") {
        if (!cancelled) setPhase("fallback")
        return
      }

      // 完整 VF 先注册在字体栈前面，一直在后台下载；等它到位再切标题。
      void withTimeout(
        document.fonts.load(`400 ${PIXEL_SIZE}px "${family.family}"`, "永A8"),
        30000,
      )
        .then((faces) => {
          if (cancelled || faces.length === 0) return
          setFullReady(true)
          // 资源计时条目通常在字体 Promise 之后才补齐，下一帧再读一次。
          window.setTimeout(() => {
            if (cancelled) return
            const full = resourceBytes((n) => n.includes(`/${family.dir}.woff2`))
            if (full) setFullBytes(full)
          }, 0)
        })
        .catch(() => {})

      let loaded: boolean
      try {
        const faces = await withTimeout(
          document.fonts.load(`400 ${PIXEL_SIZE}px "${family.subsetFamily}"`, "永A8"),
          20000,
        )
        loaded = faces.length > 0
      } catch {
        loaded = false
      }
      // 页面里的 @font-face 没取到时，按候选地址补注册一次。
      if (!loaded) {
        loaded = await installFontFace(family)
        if (loaded) {
          // 同一套相对路径坏了，另一款字体大概率也取不到；顺手补上，双体对照才正确。
          for (const other of Object.values(FAMILIES)) {
            if (other.slug !== family.slug) void installFontFace(other)
          }
        }
      }
      if (cancelled) return

      // 真实套用与否，用画布像素差再确认一遍：字体没生效时两边会画得一模一样。
      let measured: number | null = null
      if (loaded) {
        const custom = paint(`"${family.subsetFamily}", monospace`)
        const system = paint("ui-monospace, SFMono-Regular, Menlo, monospace")
        if (custom && system) {
          measured = diffRatio(custom, system)
          setRatio(measured)
        }
      }
      if (cancelled) return

      // HEAD 没带长度时（部分预览代理会去掉），从真实下载记录里补体积。
      // 同名资源里混着 HEAD 的 0 体积条目，取最大的一条；条目常在字体 Promise
      // 之后才补齐，先读一次，下一帧再补读一次。
      const commitSubsetBytes = () => {
        if (cancelled) return
        const measuredBytes = resourceBytes((n) => n.includes(`${family.dir}-subset.woff2`))
        if (measuredBytes) setBytes(measuredBytes)
      }
      commitSubsetBytes()
      window.setTimeout(commitSubsetBytes, 0)

      setElapsed(Math.round(performance.now() - started))
      if (!loaded) {
        setPhase("fallback")
      } else if (measured !== null && measured < 0.002) {
        setPhase("mismatch")
      } else {
        setPhase("ready")
      }
    }

    void run()
    return () => {
      cancelled = true
    }
  }, [family])

  const dot =
    phase === "checking"
      ? "bg-muted-foreground animate-pulse"
      : phase === "ready"
        ? "bg-primary"
        : "bg-destructive"

  const title = fallback
    ? "系统字体对照已开启，整页正在用回退字体显示"
    : phase === "checking"
      ? `正在加载${family.cn}网页字体…`
      : phase === "ready"
        ? fullReady
          ? `${family.cn}完整字体已加载，整页正在使用`
          : `${family.cn}子集已加载，完整字体随后接管`
        : phase === "fallback"
          ? `${family.cn}网页字体没有加载，当前显示系统字体`
          : "字体文件已下载，但字形与系统字体完全相同"

  const time = elapsed === null ? "…" : elapsed < 1000 ? `${elapsed} ms` : `${(elapsed / 1000).toFixed(1)} s`
  const meta = `${family.family} / 子集 ${bytes ? fmtBytes(bytes) : "体积未知"} / ${time}${
    fullBytes ? ` / 完整 ${fmtBytes(fullBytes)}` : ""
  }`

  const compareNote =
    phase === "checking"
      ? "字形比对：等字体加载完自动检测"
      : phase === "fallback"
        ? "字形比对：字体没加载，左右两边会完全一样"
        : phase === "mismatch"
          ? "字形比对：和系统字体像素一致，建议重新检测或检查文件"
          : ratio === null
            ? "字形比对：字体已加载（当前浏览器不支持画布比对）"
            : `字形比对：与系统等宽字体有 ${(ratio * 100).toFixed(1)}% 像素差异，确认用的是本字体`

  const axisNote =
    phase === "fallback"
      ? "字重轴：字体没加载，无法检测"
      : "字重轴：子集先顶住所有档位，完整 VF 到位后换成真实字重"

  return (
    <section className="border-b border-border">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-3 py-3.5">
        <span className="flex min-w-0 items-center gap-2.5 font-hei text-[13px]">
          <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${dot}`} aria-hidden />
          <span className="leading-5" aria-live="polite">
            {title}
          </span>
        </span>

        <span className="font-mochuan text-[11px] tabular-nums text-muted-foreground">
          {meta}
        </span>

        <span className="ml-auto flex items-center gap-2">
          <button
            type="button"
            onClick={onRecheck}
            className="border border-border px-2.5 py-1 font-hei text-[11px] text-muted-foreground transition-colors hover:border-foreground hover:text-foreground active:translate-y-px"
          >
            重新检测
          </button>
          <button
            type="button"
            onClick={() => onFallback(!fallback)}
            aria-pressed={fallback}
            className={`border px-2.5 py-1 font-hei text-[11px] transition-colors active:translate-y-px ${
              fallback
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border text-muted-foreground hover:border-foreground hover:text-foreground"
            }`}
          >
            {fallback ? "恢复网页字体" : "对照系统字体"}
          </button>
        </span>
      </div>

      <div className="grid gap-4 border-t border-border/60 py-4 sm:grid-cols-2 sm:gap-10">
        <div>
          <p className="font-hei text-[10px] text-muted-foreground">本字体 / {family.cn}</p>
          <p
            className="mt-1.5 text-[18px] leading-snug"
            style={{
              fontFamily: `"${family.family}", "${family.subsetFamily}", ui-monospace, monospace`,
              fontWeight: 400,
              fontFeatureSettings: family.featuresOn,
            }}
          >
            {SAMPLE_TEXT}
          </p>
          <p
            className="mt-0.5 text-[18px] leading-snug"
            style={{
              fontFamily: `"${family.family}", "${family.subsetFamily}", ui-monospace, monospace`,
              fontWeight: 400,
              fontFeatureSettings: family.featuresOn,
            }}
          >
            {SAMPLE_CODE}
          </p>
        </div>
        <div className="border-t border-border/60 pt-4 sm:border-l sm:border-t-0 sm:pl-10 sm:pt-0">
          <p className="font-hei text-[10px] text-muted-foreground">回退字体 / 系统等宽</p>
          <p
            className="mt-1.5 text-[18px] leading-snug"
            style={{
              fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
              fontWeight: 400,
              fontFeatureSettings: "normal",
            }}
          >
            {SAMPLE_TEXT}
          </p>
          <p
            className="mt-0.5 text-[18px] leading-snug"
            style={{
              fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
              fontWeight: 400,
              fontFeatureSettings: "normal",
            }}
          >
            {SAMPLE_CODE}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-x-4 gap-y-1 border-t border-border/60 py-2.5 font-hei text-[11px] leading-5 text-muted-foreground">
        <span>{compareNote}</span>
        <span>{axisNote}</span>
        {(phase === "fallback" || phase === "mismatch") && fileNote && (
          <span className="text-destructive">{fileNote}</span>
        )}
      </div>
    </section>
  )
}
