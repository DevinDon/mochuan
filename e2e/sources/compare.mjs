import { copyFile, mkdir, readFile, writeFile } from "node:fs/promises"
import { dirname, resolve } from "node:path"
import { fileURLToPath } from "node:url"
import pixelmatch from "pixelmatch"
import { PNG } from "pngjs"

const screenshotPath = (name) => fileURLToPath(new URL(`../targets/screenshots/${name}.png`, import.meta.url))
const baselinePath = (name) => fileURLToPath(new URL(`../baselines/${name}.png`, import.meta.url))
const diffPath = (name) => fileURLToPath(new URL(`../targets/screenshots/diff-${name}.png`, import.meta.url))

export const defaultBaselines = [
  "01-hei-top",
  "03-fallback-top",
  "05-failed",
  "06-mobile",
  "subpath-0",
  "subpath-1",
  "subpath-2",
]

// 门禁图集合：仅这些图参与像素门禁（决定退出码）；其余图只记录不置码
// 06-mobile 为整页截图，对渲染环境（字体 hinting、CJK 字族版本）敏感，只记录不阻断
export const GATED = new Set([
  "01-hei-top",
  "subpath-0",
  "subpath-1",
  "subpath-2",
])

export const compare = async (name, opts = {}) => {
  const { pixelThreshold = 0.1, maxDiffRatio = 0.01 } = opts
  let current
  let baseline
  try {
    current = PNG.sync.read(await readFile(screenshotPath(name)))
  } catch {
    return { name, ok: false, missing: "screenshot" }
  }
  try {
    baseline = PNG.sync.read(await readFile(baselinePath(name)))
  } catch {
    return { name, ok: false, missing: "baseline" }
  }
  const { width, height } = current
  if (width !== baseline.width || height !== baseline.height) {
    return {
      name,
      ok: false,
      sizeMismatch: true,
      current: [width, height],
      baseline: [baseline.width, baseline.height],
    }
  }
  const total = width * height
  const diff = new PNG({ width, height })
  const mismatch = pixelmatch(current.data, baseline.data, diff.data, width, height, { threshold: pixelThreshold })
  const percent = total ? mismatch / total : 0
  const ok = percent <= maxDiffRatio
  let diffFile = null
  if (!ok) {
    await mkdir(dirname(diffPath(name)), { recursive: true })
    await writeFile(diffPath(name), PNG.sync.write(diff))
    diffFile = diffPath(name)
  }
  return { name, ok, mismatch, total, percent: Number(percent.toFixed(6)), diffPath: diffFile }
}

const record = async (name, rehearsal) => {
  const from = screenshotPath(name)
  const to = baselinePath(name)
  if (rehearsal) return { name, rehearsal: true, from, to }
  try {
    await mkdir(dirname(to), { recursive: true })
    await copyFile(from, to)
    return { name, recorded: true, to }
  } catch (error) {
    return { name, recorded: false, error: String(error) }
  }
}

const runCli = async () => {
  const argv = process.argv.slice(2)
  const action = argv[0]
  const rehearsal = argv.includes("with") && argv.includes("rehearsal")
  const names = argv.slice(1).filter((item) => item !== "with" && item !== "rehearsal")

  if (action === "record") {
    const targets = names.length ? names : defaultBaselines
    for (const name of targets) {
      const result = await record(name, rehearsal)
      console.log(JSON.stringify(result))
      if (result.recorded === false) process.exitCode = 1
    }
    return
  }

  if (action === "compare") {
    const targets = names.length ? names : defaultBaselines
    for (const name of targets) {
      const result = await compare(name)
      console.log(JSON.stringify(result))
      if (!result.ok && GATED.has(name)) process.exitCode = 1
    }
    return
  }

  console.error("用法: node sources/compare.mjs compare [<图...>] | record <图...> [with rehearsal]")
  process.exitCode = 1
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await runCli()
}
