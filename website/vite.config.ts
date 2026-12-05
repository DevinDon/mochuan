import fs from 'node:fs'
import path from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 墨川字体: 交付文件在仓库根的 targets（不属于 assets/）。
// 开发时按 /fonts/ 前缀挂中间件, 构建时拷进 targets/fonts/。
//   /fonts/<family>/<file> -> targets/<family>/<file>
//   /fonts/LICENSE         -> LICENSE
function fontTargetsPlugin() {
  const targets = path.resolve(__dirname, '..', 'targets')
  const license = path.resolve(__dirname, '..', 'LICENSE')
  let outDir = path.resolve(__dirname, 'targets')
  const mime: Record<string, string> = {
    '.woff2': 'font/woff2',
    '.ttf': 'font/ttf',
    '.otf': 'font/otf',
    '.css': 'text/css; charset=utf-8',
    '.txt': 'text/plain; charset=utf-8',
  }
  const resolveFile = (urlPath: string): string | null => {
    const clean = decodeURIComponent((urlPath || '').split('?')[0])
    if (clean === '/LICENSE' || clean === '/OFL.txt') return license
    // cache/ 是中间母版, 不对外提供；/fonts/cache/... 一律 404。
    if (clean.replace(/^\/+/, '').split('/')[0] === 'cache') return null
    const file = path.resolve(targets, clean.replace(/^\/+/, ''))
    return file.startsWith(targets + path.sep) ? file : null
  }
  // 开发与 preview 共用同一套映射；preview 也走这里，LICENSE 才不会
  // 因为文件名没有扩展名而缺 Content-Type。
  const mountFonts = (server: any) => {
    server.middlewares.use('/fonts', (req: any, res: any, next: any) => {
      const file = resolveFile(req.url || '')
      if (!file) {
        res.statusCode = 404
        res.end('not found')
        return
      }
      fs.stat(file, (err, st) => {
        if (err || !st.isFile()) {
          next()
          return
        }
        const type =
          mime[path.extname(file)] ??
          (path.basename(file) === 'LICENSE' ? 'text/plain; charset=utf-8' : 'application/octet-stream')
        res.setHeader('Content-Type', type)
        res.setHeader('Content-Length', String(st.size))
        fs.createReadStream(file).pipe(res)
      })
    })
  }
  return {
    name: 'mochuan-font-targets',
    configResolved(config: any) {
      outDir = path.resolve(config.root, config.build.outDir)
    },
    configureServer: mountFonts,
    configurePreviewServer: mountFonts,
    writeBundle() {
      const dest = path.join(outDir, 'fonts')
      fs.rmSync(dest, { recursive: true, force: true })
      // cache/ 与 .otf/.ttf/.css 不进站点产物, 只保留两家族的 woff2；
      // 每族交付只有一个完整 woff2（-subset 已下线）, 按扩展名过滤即够。
      fs.cpSync(targets, dest, {
        recursive: true,
        filter: (src) => {
          const relativePath = path.relative(targets, src)
          if (relativePath === '') return true
          const segments = relativePath.split(path.sep)
          const familyDir = segments[0]
          if (familyDir !== 'mochuan-hei' && familyDir !== 'mochuan-song') return false
          if (segments.length === 1) return true
          return segments.length === 2 && path.extname(src) === '.woff2'
        },
      })
      fs.copyFileSync(license, path.join(dest, 'LICENSE'))
    },
  }
}

export default defineConfig({
  base: './',
  publicDir: 'assets',
  build: {
    outDir: 'targets',
  },
  plugins: [react(), fontTargetsPlugin()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './sources'),
    },
  },
  server: {
    host: '0.0.0.0',
    port: Number(process.env.PORT) || 8000,
    strictPort: true,
  },
  preview: {
    host: '0.0.0.0',
    port: Number(process.env.PORT) || 8000,
  },
})
