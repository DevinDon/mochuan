import { chromium } from "playwright"

const browser = await chromium.launch({ args: ["--no-sandbox", "--disable-dev-shm-usage"] })
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1100 } })
const page = await ctx.newPage()
const failed = []
page.on("requestfailed", (r) => failed.push(`${r.url()} :: ${r.failure()?.errorText}`))
await page.goto("http://127.0.0.1:" + (process.env.PORT || 8000) + "/", { waitUntil: "domcontentloaded" })
await page.waitForFunction(
  () => /已加载/.test(document.querySelector("section [aria-live='polite']")?.textContent || ""),
  null,
  { timeout: 40000 },
)

const diff = await page.evaluate(async () => {
  // 完整 VF 在后台加载；画布不会等字体下载，所以每档先显式 load，
  // 再比较像素差。
  const canvasDiff = async (family, text, w1, w2) => {
    await document.fonts.load(`${w1} 96px "${family}"`, text)
    await document.fonts.load(`${w2} 96px "${family}"`, text)
    const paint = (w) => {
      const c = document.createElement("canvas")
      c.width = 520
      c.height = 140
      const x = c.getContext("2d", { willReadFrequently: true })
      x.textBaseline = "middle"
      x.font = `${w} 96px "${family}", monospace`
      x.fillText(text, 10, 70)
      return x.getImageData(0, 0, 520, 140).data
    }
    const a = paint(w1)
    const b = paint(w2)
    let n = 0
    for (let i = 0; i < a.length; i += 4) {
      if (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2] || a[i + 3] !== b[i + 3]) n++
    }
    return +((n / (a.length / 4)) * 100).toFixed(3)
  }
  return {
    hei: {
      cjk_100_300: await canvasDiff("Mochuan Hei", "永", 100, 300),
      cjk_700_900: await canvasDiff("Mochuan Hei", "永", 700, 900),
      latin_100_300: await canvasDiff("Mochuan Hei", "A", 100, 300),
      latin_700_900: await canvasDiff("Mochuan Hei", "A", 700, 900),
    },
    song: {
      cjk_100_200: await canvasDiff("Mochuan Song", "永", 100, 200),
      cjk_800_900: await canvasDiff("Mochuan Song", "永", 800, 900),
      latin_100_200: await canvasDiff("Mochuan Song", "A", 100, 200),
      latin_800_900: await canvasDiff("Mochuan Song", "A", 800, 900),
    },
  }
})

const sliders = async () =>
  page.evaluate(() => {
    const inputs = [...document.querySelectorAll('input[aria-label="字重"]')]
    return inputs.map((i) => ({ min: i.min, max: i.max, value: i.value }))
  })

const ui = {
  heiSlider: await sliders(),
  heiRows: await page.locator("section", { hasText: "字重梯度" }).innerText().catch(() => ""),
}

// 把黑体滑杆拉到 100 和 900，验证页面确实跟随变化
const setWeight = async (value) => {
  await page.evaluate((v) => {
    const input = document.querySelector('input[aria-label="字重"]')
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set
    setter.call(input, String(v))
    input.dispatchEvent(new Event("input", { bubbles: true }))
  }, value)
  await page.waitForTimeout(250)
  return page.evaluate(() => {
    const h = document.querySelector("h1 .font-mochuan")
    return { wght: getComputedStyle(h).fontWeight, label: document.querySelector('input[aria-label="字重"]').value }
  })
}
ui.hei100 = await setWeight(100)
ui.hei900 = await setWeight(900)

await page.getByRole("button", { name: "墨川宋", exact: true }).click()
await page.waitForTimeout(800)
ui.songSlider = await sliders()
ui.song100 = await setWeight(100)
ui.song900 = await setWeight(900)
ui.songRows = await page.locator("section", { hasText: "字重梯度" }).innerText().catch(() => "")

console.log(JSON.stringify({ diff, ui, failed }, null, 2))
await browser.close()
