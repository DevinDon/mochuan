interface Props {
  title: string
  note?: string
}

/** 区块抬头：宋体标题在上、说明在下，一条极细的分隔线收住，不做左右分栏。 */
export const SectionHead = ({ title, note }: Props) => {
  return (
    <div className="mb-10 border-t border-border pt-6">
      <h2 className="font-song text-[1.6rem] font-medium leading-snug tracking-tight">
        {title}
      </h2>
      {note && (
        <p className="mt-2 max-w-2xl font-hei text-xs leading-6 text-muted-foreground">
          {note}
        </p>
      )}
    </div>
  )
}
