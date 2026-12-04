import { chromium } from "playwright"
import { createHash } from "node:crypto"
import fs from "node:fs"
import { fileURLToPath } from "node:url"

// 交付展示图：两族各截一张站点首屏，落 documents/images/，不进 e2e 基线清单。
// 样张族存在 localStorage（key mochuan.family，JSON 编码），进页面前写死即可切族。
// 出图固定 1440×1000、1x 像素：本站首屏白底为主，同尺寸 PNG 实测约 89 KB；
// 2x 出图可得 2880×2000 / 约 208 KB，但宽度不再等于 1440，故按宽度优先。
const URL = "http://127.0.0.1:" + (process.env.PORT || 8000) + "/"
const VIEWPORT = { width: 1440, height: 1000 }
const MIN_BYTES = 60 * 1024

const CASES = [
  { familyKey: "hei", cn: "墨川黑", fontFamily: "Mochuan Hei", file: "showcase-hei.png" },
  { familyKey: "song", cn: "墨川宋", fontFamily: "Mochuan Song", file: "showcase-song.png" },
]

// 采样点：首屏大字（跟着样张族走）、副标正文（恒为宋体）
const SAMPLES = ["h1 .font-mochuan", "p.font-song"]

const out = (name) => fileURLToPath(new globalThis.URL("../../documents/images/" + name, import.meta.url))

const imageInfo = (buffer) => ({
  width: buffer.readUInt32BE(16),
  height: buffer.readUInt32BE(20),
  bytes: buffer.length,
  md5: createHash("md5").update(buffer).digest("hex"),
})

const platformFontsOf = async (client, selector) => {
  const { root } = await client.send("DOM.getDocument", { depth: -1 })
  const { nodeId } = await client.send("DOM.querySelector", { nodeId: root.nodeId, selector })
  if (!nodeId) return []
  const { fonts } = await client.send("CSS.getPlatformFontsForNode", { nodeId })
  return fonts.filter((font) => font.glyphCount > 0)
}

fs.mkdirSync(fileURLToPath(new globalThis.URL("../../documents/images/", import.meta.url)), { recursive: true })

const browser = await chromium.launch({
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
})

const results = []
let broken = false

for (const item of CASES) {
  const context = await browser.newContext({ viewport: VIEWPORT })
  await context.addInitScript((key) => {
    try {
      window.localStorage.setItem("mochuan.family", JSON.stringify(key))
    } catch {
      /* 隐私模式：保持站点默认族 */
    }
  }, item.familyKey)

  const page = await context.newPage()
  const fontResponses = []
  page.on("response", (r) => {
    if (/\.woff2?($|\?)/.test(r.url())) fontResponses.push({ url: r.url(), status: r.status() })
  })

  await page.goto(URL, { waitUntil: "domcontentloaded" })

  // 自检卡把当前族判定为已加载，才算字体真的到位
  await page.waitForFunction(
    () => /已加载/.test(document.querySelector("section [aria-live='polite']")?.textContent || ""),
    null,
    { timeout: 30000 },
  )

  const info = await page.evaluate(async () => {
    await document.fonts.ready
    const hero = document.querySelector("h1 .font-mochuan")
    return {
      storedFamily: JSON.parse(window.localStorage.getItem("mochuan.family") || "null"),
      heroText: hero?.textContent ?? null,
      computedFamily: hero ? getComputedStyle(hero).fontFamily : null,
      fontsStatus: document.fonts.status,
    }
  })

  // CDP：看采样点实际落到哪个平台字体，排除系统回退
  const client = await context.newCDPSession(page)
  await client.send("DOM.enable")
  await client.send("CSS.enable")
  const platformFonts = {}
  for (const selector of SAMPLES) platformFonts[selector] = await platformFontsOf(client, selector)

  // 首屏走马灯在播动画，截前停住，保证每次出图一致
  await page.addStyleTag({
    content: "*, *::before, *::after { animation-play-state: paused !important; }",
  })

  const path = out(item.file)
  await page.screenshot({ path })
  const image = imageInfo(fs.readFileSync(path))

  const renderedByMochuan = Object.values(platformFonts).every(
    (fonts) => fonts.length > 0 && fonts.every((font) => /^Mochuan /.test(font.familyName)),
  )
  const pageUsesFamily = (info.computedFamily || "").startsWith('"' + item.fontFamily + '"')
  const requestsOk = fontResponses.length > 0 && fontResponses.every((r) => r.status === 200)
  const ok =
    info.heroText === item.cn &&
    info.storedFamily === item.familyKey &&
    pageUsesFamily &&
    info.fontsStatus === "loaded" &&
    renderedByMochuan &&
    requestsOk &&
    image.width === VIEWPORT.width &&
    image.bytes > MIN_BYTES
  if (!ok) broken = true

  results.push({ file: item.file, ok, info, platformFonts, requestsOk, fontResponses, ...image })
  await context.close()
}

results.sort((a, b) => a.file.localeCompare(b.file))
const md5Distinct = new Set(results.map((r) => r.md5)).size === results.length
if (!md5Distinct) broken = true

console.log(JSON.stringify({ url: URL, md5Distinct, results }, null, 2))

await browser.close()

if (broken) process.exitCode = 1
