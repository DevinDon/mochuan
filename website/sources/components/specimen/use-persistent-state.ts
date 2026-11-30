import { useEffect, useState, type Dispatch, type SetStateAction } from "react"

/** 和 useState 一样用，但会把值写进 localStorage，刷新后自动恢复。 */
export const usePersistentState = <T>(
  key: string,
  initial: T,
): [T, Dispatch<SetStateAction<T>>] => {
  const [value, setValue] = useState<T>(() => {
    try {
      const raw = window.localStorage.getItem(key)
      return raw === null ? initial : (JSON.parse(raw) as T)
    } catch {
      return initial
    }
  })

  useEffect(() => {
    try {
      window.localStorage.setItem(key, JSON.stringify(value))
    } catch {
      /* 隐私模式或存储已满时静默降级 */
    }
  }, [key, value])

  return [value, setValue]
}
