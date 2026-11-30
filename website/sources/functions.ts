/** 站点可能挂在子路径下（隔离预览常带前缀）。
 *  静态资源用「相对当前文档」的地址解析，不要写死以 / 开头的根路径。 */

/** 当前文档所在的目录基准。
 *  预览地址可能不带结尾斜杠（/preview/abc），此时资源实际在 /preview/abc/ 下；
 *  带扩展名的地址（/index.html）则按文件处理。 */
const documentBase = (): string => {
  const base = document.baseURI
  const url = new URL(base)
  if (url.pathname.endsWith("/")) return base

  const baseTag = document.querySelector("base[href]")?.getAttribute("href")
  if (baseTag) {
    try {
      return new URL(baseTag, url).href
    } catch {
      /* ignore */
    }
  }

  const last = url.pathname.split("/").pop() ?? ""
  const asDir = last.includes(".")
    ? new URL(".", url)
    : new URL(url.origin + url.pathname + "/")
  return asDir.href
}

export const assetUrl = (path: string): string => {
  return new URL(path.replace(/^\/+/, ""), documentBase()).href
}

/** 交付文件下载地址：设了发布基址则指向最新 Release 资产，否则回退站内相对地址。 */
export const releaseUrl = (sitePath: string, asset: string): string => {
  const baseUrl = import.meta.env.VITE_RELEASE_BASE_URL?.trim()
  if (baseUrl) {
    const withTrailingSlash = baseUrl.endsWith("/") ? baseUrl : `${baseUrl}/`
    return new URL(asset, withTrailingSlash).href
  }
  return assetUrl(sitePath)
}

/** 依次给出可能的资源地址：当前目录 → 文档基准 → 当前地址 → 站点根。
 *  预览环境对前缀的处理不一致，逐个探测，哪个能取到文件就用哪个。 */
export const assetCandidates = (path: string): string[] => {
  const clean = path.replace(/^\/+/, "")
  const out: string[] = []
  const push = (url: URL | string) => {
    try {
      const value = typeof url === "string" ? url : url.href
      if (!out.includes(value)) out.push(value)
    } catch {
      /* ignore */
    }
  }

  try {
    push(new URL(clean, documentBase()))
  } catch {
    /* ignore */
  }

  try {
    push(new URL(clean, document.baseURI))
  } catch {
    /* ignore */
  }

  try {
    push(new URL(clean, window.location.href))
  } catch {
    /* ignore */
  }

  try {
    push(new URL(`/${clean}`, window.location.origin))
  } catch {
    /* ignore */
  }

  return out
}
