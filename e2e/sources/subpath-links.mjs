import { chromium } from "playwright"

const browser = await chromium.launch({ args: ["--no-sandbox", "--disable-dev-shm-usage"] })
const SUBPORT = process.env.SUBPORT || 8001
for (const url of [
  `http://127.0.0.1:${SUBPORT}/preview/abc`,
  `http://127.0.0.1:${SUBPORT}/preview/abc/`,
  `http://127.0.0.1:${SUBPORT}/preview/abc/?base=1`,
]) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  const page = await ctx.newPage()
  const got = []
  page.on("response", (r) => {
    if (r.url().includes("woff2")) got.push([r.status(), r.url()])
  })
  await page.goto(url, { waitUntil: "domcontentloaded" })
  let text = ""
  try {
    await page.waitForFunction(
      () => /已加载/.test(document.querySelector("section [aria-live='polite']")?.textContent || ""),
      null,
      { timeout: 40000 },
    )
  } catch {
    /* fallthrough */
  }
  await page.waitForTimeout(1500)
  const info = await page.evaluate(() => ({
    links: [...document.querySelectorAll("a[download]")].slice(0, 2).map((a) => a.href),
    dl: document.querySelector('a[href*="LICENSE"]')?.href,
    base: document.baseURI,
    status: document.querySelector("section [aria-live='polite']")?.textContent,
  }))
  console.log(url, JSON.stringify(info, null, 2), "\nfont requests:", JSON.stringify(got))
  await ctx.close()
}
await browser.close()
