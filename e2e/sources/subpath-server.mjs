import http from "node:http"
import { readFile } from "node:fs/promises"
import path from "node:path"
import { fileURLToPath } from "node:url"

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..")
const DIST = path.join(ROOT, "website", "targets")
const PUBLIC = path.join(ROOT, "website", "assets")
const TARGETS = path.join(ROOT, "targets")
const LICENSE = path.join(ROOT, "LICENSE")
const PORT = 8001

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

    // 打包资源仍是根绝对路径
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
