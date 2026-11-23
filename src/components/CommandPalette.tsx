import { useEffect, useMemo, useRef, useState } from 'react'

export type PaletteAction = { id: string; label: string; hint: string; run(): void }

type Props = { open: boolean; onClose(): void; actions: PaletteAction[] }

/** Ctrl+K command palette: real actions, keyboard navigable (cmdk loop/Home/End), honest empty state. */
export default function CommandPalette({ open, onClose, actions }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return q === '' ? actions : actions.filter(a => (a.label + a.hint).toLowerCase().includes(q))
  }, [actions, query])

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog === null) return undefined
    if (open && !dialog.open) {
      setQuery('')
      setActive(0)
      dialog.showModal()
      inputRef.current?.focus()
    } else if (!open && dialog.open) {
      dialog.close()
    }
    return undefined
  }, [open])

  useEffect(() => { setActive(0) }, [query])

  const run = (index: number) => {
    const action = filtered[index]
    if (action === undefined) return
    onClose()
    action.run()
  }

  return (
    <dialog
      ref={dialogRef}
      className="palette"
      aria-label="命令面板"
      onCancel={event => { event.preventDefault(); onClose() }}
      onKeyDown={event => {
        if (filtered.length === 0) return
        if (event.key === 'ArrowDown') { event.preventDefault(); setActive(i => (i + 1) % filtered.length) }
        else if (event.key === 'ArrowUp') { event.preventDefault(); setActive(i => (i - 1 + filtered.length) % filtered.length) }
        else if (event.key === 'Home') { event.preventDefault(); setActive(0) }
        else if (event.key === 'End') { event.preventDefault(); setActive(filtered.length - 1) }
        else if (event.key === 'Enter') { event.preventDefault(); run(active) }
      }}
    >
      <div className="palette__head">
        <input
          ref={inputRef}
          type="text"
          role="combobox"
          aria-expanded={filtered.length > 0}
          aria-controls="palette-listbox"
          aria-label="搜索命令"
          aria-activedescendant={filtered.length === 0 ? undefined : `palette-opt-${active}`}
          placeholder="输入命令或关键词…"
          value={query}
          onChange={event => setQuery(event.target.value)}
        />
        <kbd className="palette__kbd">Esc</kbd>
      </div>
      {filtered.length === 0
        ? <p className="palette__empty">没有匹配的命令。</p>
        : (
          <ul className="palette__list" id="palette-listbox" role="listbox" aria-label="命令列表">
            {filtered.map((a, i) => (
              <li
                key={a.id}
                id={`palette-opt-${i}`}
                role="option"
                aria-selected={i === active}
                className={`palette__item${i === active ? ' palette__item--active' : ''}`}
                onMouseEnter={() => setActive(i)}
                onClick={() => run(i)}
              >
                <span className="palette__label">{a.label}</span>
                <span className="palette__hint">{a.hint}</span>
              </li>
            ))}
          </ul>
        )}
      <p className="palette__foot">↑↓ 循环选择 · Home/End 首尾 · Enter 执行 · Esc 关闭</p>
    </dialog>
  )
}