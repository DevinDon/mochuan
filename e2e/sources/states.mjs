import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import { compare, GATED } from "./compare.mjs"

const URL = "http://127.0.0.1:" + (process.env.PORT || 8000) + "/"
const out = (name) => fileURLToPath(new globalThis.URL("../targets/screenshots/" + name, import.meta.url))
const browser = await chromium.launch({ args: ["--no-sandbox", "--disable-dev-shm-usage"] })
const baselines = []

// 1) 慢网络：确认「正在加载」状态可见
{
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 } })
  const page = await ctx.newPage()
  // 每族只交付一枚完整 woff2，慢网场景拦的就是它本身
  await page.route("**/mochuan-hei.woff2", async (route) => {
    await new Promise((r) => setTimeout(r, 4000))
    await route.continue()
  })
  await page.goto(URL, { waitUntil: "domcontentloaded" })
  await page.waitForTimeout(800)
  const checking = await page.locator("section [aria-live='polite']").first().innerText()
  await page.addStyleTag({ content: "section.border-b { display: none !important; }" })
  await page.screenshot({ path: out("04-loading.png"), clip: { x: 0, y: 0, width: 1200, height: 320 } })
  await page.waitForFunction(
    () => /已加载/.test(document.querySelector("section [aria-live='polite']")?.textContent || ""),
    null,
    { timeout: 30000 },
  )
  console.log(JSON.stringify({ case: "slow-network", checking, after: await page.locator("section [aria-live='polite']").first().innerText() }, null, 2))
  await ctx.close()
}

// 1b) 完整字体延迟：加载期间整页回落系统等宽字体，到位后切换为 Mochuan Hei
{
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 } })
  const page = await ctx.newPage()
  const woff2Requests = []
  page.on("request", (r) => {
    if (/\.woff2?($|\?)/.test(r.url())) woff2Requests.push(r.url())
  })
  await page.route("**/mochuan-hei.woff2", async (route) => {
    await new Promise((r) => setTimeout(r, 4000))
    await route.continue()
  })
  await page.goto(URL, { waitUntil: "domcontentloaded" })
  await page.waitForTimeout(1200)
  const measure = () =>
    page.evaluate(() => {
      const width = (font) => {
        const c = document.createElement("canvas")
        const x = c.getContext("2d")
        x.font = font
        return x.measureText("永AaGg").width
      }
      return {
        fullReady: document.fonts.check('700 96px "Mochuan Hei"', "永AaGg"),
        stack: width('700 96px "Mochuan Hei", monospace'),
        system: width('700 96px monospace'),
      }
    })
  const during = await measure()
  await page.waitForFunction(
    () => /已加载/.test(document.querySelector("section [aria-live='polite']")?.textContent || ""),
    null,
    { timeout: 30000 },
  )
  const after = await measure()
  const noSubsetAsset = woff2Requests.every((url) => !/subset/.test(url))
  const ok =
    during.fullReady === false &&
    Math.abs(during.stack - during.system) < 0.5 &&
    after.fullReady === true &&
    Math.abs(after.stack - after.system) > 0.5 &&
    noSubsetAsset
  console.log(
    JSON.stringify({ case: "full-font-late", ok, during, after, woff2Requests, noSubsetAsset }, null, 2),
  )
  await ctx.close()
}

// 2) 字体请求全部失败：确认红色失败提示
{
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 } })
  const page = await ctx.newPage()
  await page.route("**/*.woff2", (route) => route.abort())
  await page.goto(URL, { waitUntil: "domcontentloaded" })
  await page.waitForFunction(
    () => /没有加载/.test(document.querySelector("section [aria-live='polite']")?.textContent || ""),
    null,
    { timeout: 30000 },
  )
  const failedText = await page.locator("section").first().innerText()
  await page.addStyleTag({ content: "section.border-b { display: none !important; }" })
  await page.screenshot({ path: out("05-failed.png"), clip: { x: 0, y: 0, width: 1200, height: 320 } })
  baselines.push(await compare("05-failed"))
  console.log(JSON.stringify({ case: "blocked-font", failedText }, null, 2))
  await ctx.close()
}

// 3) 移动端宽度：检查自检卡是否溢出
{
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } })
  const page = await ctx.newPage()
  await page.goto(URL, { waitUntil: "domcontentloaded" })
  await page.waitForTimeout(1500)
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  await page.addStyleTag({ content: "section.border-b { display: none !important; }" })
  await page.screenshot({ path: out("06-mobile.png") })
  baselines.push(await compare("06-mobile"))
  console.log(JSON.stringify({ case: "mobile", horizontalOverflowPx: overflow }, null, 2))
  await ctx.close()
}

// 4) 桌面整页
{
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  const page = await ctx.newPage()
  await page.goto(URL, { waitUntil: "networkidle" })
  await page.waitForTimeout(800)
  await page.addStyleTag({ content: "section.border-b { display: none !important; }" })
  await page.screenshot({ path: out("07-full.png"), fullPage: true })
  console.log(JSON.stringify({ case: "full-page", ok: true }, null, 2))
  await ctx.close()
}

console.log(JSON.stringify({ baselines }, null, 2))
if (baselines.some((result) => GATED.has(result.name) && !result.ok)) process.exitCode = 1

await browser.close()
