/** Vite 构建期注入的发布基址；未注入时交付链接回退到硬编码的 GitHub Releases 最新发布页。 */
interface ImportMetaEnv {
  readonly VITE_RELEASE_BASE_URL?: string
}
