import { SectionHead } from "@/components/specimen/section-head"

const ROWS: { label: string; glyphs: string }[] = [
  { label: "大写", glyphs: "ABCDEFGHIJKLMNOPQRSTUVWXYZ" },
  { label: "小写", glyphs: "abcdefghijklmnopqrstuvwxyz" },
  { label: "数字", glyphs: "0123456789" },
  { label: "符号", glyphs: "!@#$%^&*()_+-=[]{}|;:,.<>?/~`" },
  { label: "希腊", glyphs: "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ αβγδεζηθικλμνξοπρστυφχψω" },
  { label: "希腊变体", glyphs: "ςϵϑϖϱϕƒ?⊆" },
  { label: "TUI 符号", glyphs: "○◉✓✗◍◐‼●↑↓⇄→←·…$C▶▼⏱⏹✎⌘─│┃╭╮╯╰" },
  { label: "西里尔", glyphs: "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩ абвгдежзийклмнопрстуфхцчшщ" },
  { label: "中文", glyphs: "永和九年岁在癸丑暮春之初会于会稽山阴之兰亭修禊事也群贤毕至少长咸集" },
]

export const GlyphTable = ({ wght = 400 }: { wght?: number }) => {
  return (
    <section id="charset" className="py-16 md:py-20">
      <SectionHead title="字符集" note="字体覆盖的字符范围，逐字列在这里，随当前字重显示。" />

      <div className="space-y-9">
        {ROWS.map((r) => (
          <div key={r.label}>
            <p className="mb-2.5 font-hei text-xs text-muted-foreground">{r.label}</p>
            <div className="font-mochuan flex flex-wrap border-l border-t border-border">
              {[...r.glyphs]
                .filter((g) => g !== " ")
                .map((g, i) => (
                  <span
                    key={`${r.label}-${i}`}
                    className="grid h-12 min-w-[2.9rem] place-items-center border-b border-r border-border px-2 text-xl"
                    style={{ fontWeight: wght }}
                  >
                    {g}
                  </span>
                ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}
