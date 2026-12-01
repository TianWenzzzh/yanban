import { useEffect, useRef, useState } from 'react'
import Icon from './Icon'

type ProjectEntry = { id: string; title: string }

type Props = {
  /** All local projects, the open one first. */
  projects: ProjectEntry[]
  currentId: string
  onSwitch(id: string): void
  onCreate(): void
  /** Called only after the native confirmation dialog is accepted. */
  onDelete(id: string): void
}

const label = (title: string) => title === '' ? '未命名课题' : title

/**
 * Local multi-project switching. Switching and creating only restore state — they never search or
 * compare. Deleting the current project asks through a native modal dialog whose default focus is
 * the cancel button, mirroring the evidence drawer's showModal/focus-restore pattern.
 */
export default function ProjectSwitcher({ projects, currentId, onSwitch, onCreate, onDelete }: Props) {
  const [confirmOpen, setConfirmOpen] = useState(false)
  const dialogRef = useRef<HTMLDialogElement>(null)
  const cancelRef = useRef<HTMLButtonElement>(null)
  const originRef = useRef<HTMLElement | null>(null)
  const currentTitle = label(projects.find(project => project.id === currentId)?.title ?? '')

  useEffect(() => {
    if (!confirmOpen) return undefined
    const dialog = dialogRef.current
    if (dialog === null) return undefined
    originRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
    if (!dialog.open) dialog.showModal()
    // Default focus lands on cancel, so a stray Enter never deletes a project.
    cancelRef.current?.focus()
    const handleClose = () => {
      const origin = originRef.current
      if (origin !== null && origin.isConnected) origin.focus()
      setConfirmOpen(false)
    }
    dialog.addEventListener('close', handleClose)
    return () => dialog.removeEventListener('close', handleClose)
  }, [confirmOpen])

  return (
    <section className="switcher" aria-labelledby="switcher-title">
      <h2 id="switcher-title" className="visually-hidden">课题切换</h2>
      <div className="switcher__row">
        <label htmlFor="project-switcher" className="visually-hidden">当前课题</label>
        <select
          id="project-switcher"
          value={currentId}
          onChange={event => onSwitch(event.target.value)}
        >
          {projects.map(project => (
            <option key={project.id} value={project.id}>{label(project.title)}</option>
          ))}
        </select>
        <div className="switcher__actions">
          <button type="button" className="switcher__icon" aria-label="新建课题" title="新建课题" onClick={onCreate}>
            <Icon name="plus" />
          </button>
          <button type="button" className="switcher__icon switcher__delete" aria-label="删除当前课题" title="删除当前课题" onClick={() => setConfirmOpen(true)}>
            <Icon name="trash" />
          </button>
        </div>
      </div>

      {confirmOpen && (
        <dialog ref={dialogRef} className="switcher__dialog" aria-modal="true" aria-labelledby="delete-title">
          <h2 id="delete-title">删除课题</h2>
          <p className="switcher__dialog-text">确认删除当前课题「{currentTitle}」？此操作只影响本机保存，不可撤销。</p>
          <div className="switcher__dialog-actions">
            <button ref={cancelRef} type="button" onClick={() => dialogRef.current?.close()}>取消</button>
            <button
              type="button"
              className="switcher__delete"
              onClick={() => { onDelete(currentId); dialogRef.current?.close() }}
            >
              确认删除
            </button>
          </div>
        </dialog>
      )}
    </section>
  )
}