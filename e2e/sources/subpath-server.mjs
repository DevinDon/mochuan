import http from "node:http"
import { readFile } from "node:fs/promises"
import path from "node:path"
import { fileURLToPath } from "node:url"

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..")
const DIST = path.join(ROOT, "website", "targets")
const PUBLIC = path.join(ROOT, "website", "assets")
const TARGETS = path.join(ROOT, "targets")
const LICENSE = path.join(ROOT, "LICENSE")
const PORT = process.env.SUBPORT || 8001

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".woff2": "font/woff2",
  ".svg": "image/svg+xml",
  ".txt": "text/plain; charset=utf-8",
  ".png": "image/png",
}

async function file(res, filePath) {
  try {
    const body = await readFile(filePath)
    res.writeHead(200, { "content-type": MIME[path.extname(filePath)] ?? "application/octet-stream" })
    res.end(body)
  } catch {
    res.writeHead(404, { "content-type": "text/plain" })
    res.end("not found")
  }
}

async function indexHtml(withBase) {
  let html = await readFile(path.join(DIST, "index.html"), "utf8")
  if (withBase) html = html.replace("<head>", '<head>\n    <base href="/preview/abc/">')
  return html
}

http
  .createServer(async (req, res) => {
    const url = new URL(req.url, "http://127.0.0.1")
    const p = decodeURIComponent(url.pathname)

    // 应用挂在 /preview/abc 下
    if (p === "/preview/abc/" || p === "/preview/abc") {
      const html = await indexHtml(url.searchParams.get("base") === "1")
      res.writeHead(200, { "content-type": "text/html; charset=utf-8" })
      res.end(html)
      return
    }

    // 子路径下的字体（真正能取到）
    if (p.startsWith("/preview/abc/fonts/")) {
      const rest = p.slice("/preview/abc/fonts/".length)
      if (rest === "LICENSE") return file(res, LICENSE)
      if (rest === "cache" || rest.startsWith("cache/")) {
        res.writeHead(404, { "content-type": "text/plain" })
        res.end("not found")
        return
      }
      return file(res, path.join(TARGETS, rest))
    }
    if (p.startsWith("/preview/abc/logo.svg")) {
      return file(res, path.join(PUBLIC, "logo.svg"))
    }

    // 子路径下的打包资源（base 改相对 + ?base=1 注入 <base> 后走这里）
    if (p.startsWith("/preview/abc/assets/")) {
      return file(res, path.join(DIST, p.slice("/preview/abc/".length)))
    }
    // 无尾斜杠子路径下 base:'./' 把相对资源解析到 /preview/assets/
    if (p.startsWith("/preview/assets/")) {
      return file(res, path.join(DIST, p.slice("/preview/".length)))
    }

    // 根绝对路径打包资源（未注入 <base> 时）
    if (p.startsWith("/assets/")) {
      return file(res, path.join(DIST, p.slice(1)))
    }
    if (p === "/logo.svg") {
      return file(res, path.join(PUBLIC, "logo.svg"))
    }

    // 模拟平台兜底：根绝对 /fonts 命中首页 HTML，而不是字体
    if (p.startsWith("/fonts/")) {
      const html = await indexHtml(false)
      res.writeHead(200, { "content-type": "text/html; charset=utf-8" })
      res.end(html)
      return
    }

    res.writeHead(404, { "content-type": "text/plain" })
    res.end("not found")
  })
  .listen(PORT, "127.0.0.1", () => console.log(`subpath harness on ${PORT}`))
