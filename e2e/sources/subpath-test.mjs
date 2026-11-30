import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import { compare } from "./compare.mjs"

const browser = await chromium.launch({ args: ["--no-sandbox", "--disable-dev-shm-usage"] })
const SUBPORT = process.env.SUBPORT || 8001
const cases = [
  { name: "prefix with slash", url: `http://127.0.0.1:${SUBPORT}/preview/abc/` },
  { name: "prefix no slash", url: `http://127.0.0.1:${SUBPORT}/preview/abc` },
  { name: "prefix + base tag", url: `http://127.0.0.1:${SUBPORT}/preview/abc/?base=1` },
]

const results = []
const baselines = []
for (const c of cases) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } })
  const page = await ctx.newPage()
  const fonts = []
  page.on("response", (r) => {
    if (r.url().includes("woff2")) fonts.push({ url: r.url(), status: r.status(), type: r.headers()["content-type"] })
  })
  await page.goto(c.url, { waitUntil: "domcontentloaded" })
  let text = ""
  try {
    await page.waitForFunction(
      () => /已加载/.test(document.querySelector("section [aria-live='polite']")?.textContent || ""),
      null,
      { timeout: 40000 },
    )
  } catch {
    /* 记录失败时的面板文字 */
  }
  text = await page.locator("section").first().innerText()
  const info = await page.evaluate(() => {
    const el = document.querySelector("h1 .font-mochuan")
    return {
      computed: el ? getComputedStyle(el).fontFamily : null,
      hei: document.fonts.check('400 72px "Mochuan Hei"', "永A8"),
      base: document.baseURI,
    }
  })
  const client = await ctx.newCDPSession(page)
  await client.send("DOM.enable")
  await client.send("CSS.enable")
  const { root } = await client.send("DOM.getDocument", { depth: -1 })
  const { nodeId } = await client.send("DOM.querySelector", { nodeId: root.nodeId, selector: "h1 .font-mochuan" })
  const platform = nodeId ? (await client.send("CSS.getPlatformFontsForNode", { nodeId })).fonts : []
  await page.addStyleTag({ content: "section.border-b { display: none !important; }" })
  await page.screenshot({ path: fileURLToPath(new URL(`../targets/screenshots/subpath-${cases.indexOf(c)}.png`, import.meta.url)), clip: { x: 0, y: 0, width: 1280, height: 320 } })
  baselines.push(await compare(`subpath-${cases.indexOf(c)}`))
  results.push({ case: c.name, panel: text, info, platform, fontResponses: fonts })
  await ctx.close()
}

console.log(JSON.stringify({ results, baselines }, null, 2))
if (baselines.some((result) => !result.ok)) process.exitCode = 1

await browser.close()
