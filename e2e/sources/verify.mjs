import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import { compare, GATED } from "./compare.mjs"

const URL = "http://127.0.0.1:" + (process.env.PORT || 8000) + "/"
const out = (name) => fileURLToPath(new globalThis.URL("../targets/screenshots/" + name, import.meta.url))

const browser = await chromium.launch({
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
})
const context = await browser.newContext({ viewport: { width: 1440, height: 1100 } })
const page = await context.newPage()

const maskHandles = []
const maskFontStatus = async () => {
  maskHandles.push(await page.addStyleTag({ content: "section.border-b { display: none !important; }" }))
}
const unmaskFontStatus = async () => {
  for (const handle of maskHandles.splice(0)) await handle.evaluate((element) => element.remove())
}

const failed = []
const fontResponses = []
const consoleErrors = []
const baselines = []
page.on("requestfailed", (r) => failed.push(`${r.url()} :: ${r.failure()?.errorText}`))
page.on("response", (r) => {
  if (/\.woff2?($|\?)/.test(r.url())) fontResponses.push({ url: r.url(), status: r.status() })
})
page.on("console", (m) => {
  if (m.type() === "error") consoleErrors.push(m.text())
})

await page.goto(URL, { waitUntil: "domcontentloaded" })

// 等自检卡把当前字体判定为已加载
let statusText = ""
try {
  await page.waitForFunction(
    () => {
      const el = document.querySelector("section [aria-live='polite']")
      return el && /已加载/.test(el.textContent || "")
    },
    null,
    { timeout: 30000 },
  )
  statusText = await page.locator("section [aria-live='polite']").first().innerText()
} catch {
  statusText = await page.locator("section").first().innerText()
}

const report = await page.evaluate(async () => {
  const hero = document.querySelector("h1 .font-mochuan")
  const cs = hero ? getComputedStyle(hero) : null
  const panel = document.querySelector("section")
  const canvasDiffLine = [...(panel?.querySelectorAll("span") ?? [])]
    .map((s) => s.textContent || "")
    .find((t) => t.startsWith("字形比对"))

  const paint = (family) => {
    const c = document.createElement("canvas")
    c.width = 380
    c.height = 110
    const ctx = c.getContext("2d")
    ctx.textBaseline = "middle"
    ctx.font = `400 72px ${family}`
    ctx.fillText("永Ag8", 8, 55)
    return ctx.getImageData(0, 0, 380, 110).data
  }
  const a = paint('"Mochuan Hei", monospace')
  const b = paint("ui-monospace, SFMono-Regular, Menlo, monospace")
  let diff = 0
  for (let i = 0; i < a.length; i += 4) if (a[i] !== b[i] || a[i + 3] !== b[i + 3]) diff++
  return {
    fontsStatus: document.fonts.status,
    heiCheck: document.fonts.check('400 72px "Mochuan Hei"', "永A8"),
    songCheck: document.fonts.check('400 72px "Mochuan Song"', "永A8"),
    heroFontFamily: cs?.fontFamily ?? null,
    heroFontWeight: cs?.fontWeight ?? null,
    canvasDiffPct: ((diff / (a.length / 4)) * 100).toFixed(1),
    canvasDiffLine,
    panelText: panel?.innerText ?? "",
  }
})

// CDP：看浏览器实际用哪个平台字体渲染标题
const client = await context.newCDPSession(page)
await client.send("DOM.enable")
await client.send("CSS.enable")
const { root } = await client.send("DOM.getDocument", { depth: -1 })
const { nodeId } = await client.send("DOM.querySelector", {
  nodeId: root.nodeId,
  selector: "h1 .font-mochuan",
})
const platformFonts = nodeId
  ? (await client.send("CSS.getPlatformFontsForNode", { nodeId })).fonts
  : []

await maskFontStatus()
await page.screenshot({ path: out("01-hei-top.png"), clip: { x: 0, y: 0, width: 1440, height: 1000 } })
baselines.push(await compare("01-hei-top"))

// 切到宋体，再等一次加载
await unmaskFontStatus()
await page.getByRole("button", { name: "墨川宋", exact: true }).click()
let songStatus = ""
try {
  await page.waitForFunction(
    () => /已加载/.test(document.querySelector("section [aria-live='polite']")?.textContent || ""),
    null,
    { timeout: 40000 },
  )
  songStatus = await page.locator("section [aria-live='polite']").first().innerText()
} catch {
  songStatus = await page.locator("section").first().innerText()
}
const songInfo = await page.evaluate(() => {
  const hero = document.querySelector("h1 .font-mochuan")
  return {
    fontFamily: hero ? getComputedStyle(hero).fontFamily : null,
    songCheck: document.fonts.check('400 72px "Mochuan Song"', "永A8"),
  }
})
const { nodeId: songNode } = await client.send("DOM.querySelector", {
  nodeId: root.nodeId,
  selector: "h1 .font-mochuan",
})
const songPlatformFonts = songNode
  ? (await client.send("CSS.getPlatformFontsForNode", { nodeId: songNode })).fonts
  : []
await maskFontStatus()
await page.screenshot({ path: out("02-song-top.png"), clip: { x: 0, y: 0, width: 1440, height: 1000 } })
baselines.push(await compare("02-song-top"))

// 系统字体对照开关
await unmaskFontStatus()
await page.getByRole("button", { name: "对照系统字体" }).click()
const fallbackInfo = await page.evaluate(() => {
  const hero = document.querySelector("h1 .font-mochuan")
  return { fontFamily: hero ? getComputedStyle(hero).fontFamily : null }
})
await maskFontStatus()
await page.screenshot({ path: out("03-fallback-top.png"), clip: { x: 0, y: 0, width: 1440, height: 1000 } })
baselines.push(await compare("03-fallback-top"))
await unmaskFontStatus()
await page.getByRole("button", { name: "恢复网页字体" }).click()
const restoredInfo = await page.evaluate(() => {
  const hero = document.querySelector("h1 .font-mochuan")
  return { fontFamily: hero ? getComputedStyle(hero).fontFamily : null }
})

console.log(
  JSON.stringify(
    {
      statusText,
      report,
      platformFonts,
      songStatus,
      songInfo,
      songPlatformFonts,
      fallbackInfo,
      restoredInfo,
      fontResponses,
      failed,
      consoleErrors,
      baselines,
    },
    null,
    2,
  ),
)

if (baselines.some((result) => GATED.has(result.name) && !result.ok)) process.exitCode = 1

await browser.close()
