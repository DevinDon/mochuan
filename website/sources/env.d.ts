/** Vite 构建期注入的发布基址；未注入时交付链接回退站内相对地址。 */
interface ImportMetaEnv {
  readonly VITE_RELEASE_BASE_URL?: string
}
