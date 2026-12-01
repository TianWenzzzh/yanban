import { useLayoutEffect, useRef, useState } from 'react'
import Icon from './Icon'
import ProjectSwitcher from './ProjectSwitcher'
import TaskHistory, { type TaskHistoryEntry } from './TaskHistory'
import type { ToolKey } from './ToolWorkspace'

type ProjectEntry = TaskHistoryEntry

type Props = {
  productName: string
  projects: ProjectEntry[]
  currentProjectId: string
  onSwitchProject(id: string): void
  onCreateProject(): void
  onDeleteProject(id: string): void
  /** The section the reader is currently in; drives the active marker. */
  activeSection: string
  activeTool: ToolKey
  onOpenTool(key: ToolKey): void
  onOpenExport(): void
  theme: 'light' | 'dark'
  onToggleTheme(): void
  density: 'comfortable' | 'compact'
  onToggleDensity(): void
  onOpenPalette(): void
  onOpenSettings(): void
  /** Build version, shown at the left bottom instead of the topbar. */
  version: string
  /** Mobile drawer state; the desktop rail ignores it. */
  navOpen: boolean
  navDrawer: boolean
  onCloseNav(): void
}

/**
 * The product's four original sections, each mapped to what the workbench really does today.
 * Nothing here is invented: every entry is an anchor to a section of this page or a toggle for a
 * panel that already exists.
 */
const GROUPS: Array<{
  title: string
  items: Array<{ label: string; href?: string; tool?: ToolKey; icon?: 'search' | 'list' | 'grid' | 'refresh' | 'download' | 'command' }>
}> = [
  {
    title: '对话',
    items: [
      { label: '文献库', href: '#library', icon: 'list' },
    ],
  },
  {
    title: '扩展',
    items: [
      { label: '透明页', href: '#/evidence', icon: 'command' },
    ],
  },
]

export default function WorkbenchSidebar(props: Props) {
  const {
    productName, projects, currentProjectId, onSwitchProject, onCreateProject, onDeleteProject,
    activeSection, activeTool, onOpenTool, onOpenExport, theme, onToggleTheme, density, onToggleDensity, onOpenPalette,
    onOpenSettings, navOpen, navDrawer, onCloseNav, version,
  } = props
  const closeButtonRef = useRef<HTMLButtonElement | null>(null)
  const menuWrapRef = useRef<HTMLDivElement | null>(null)
  const gearRef = useRef<HTMLButtonElement | null>(null)
  const [menuOpen, setMenuOpen] = useState(false)
  useLayoutEffect(() => {
    if (navOpen && navDrawer) closeButtonRef.current?.focus()
  }, [navOpen])
  useLayoutEffect(() => {
    if (!menuOpen) return undefined
    const onDown = (event: PointerEvent) => {
      if (menuWrapRef.current !== null && !menuWrapRef.current.contains(event.target as Node)) setMenuOpen(false)
    }
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    document.addEventListener('pointerdown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [menuOpen])

  return (
    <aside className="shell__nav" aria-label="工作台导航" aria-hidden={navDrawer && !navOpen ? true : undefined} inert={navDrawer && !navOpen} data-open={navOpen ? 'true' : 'false'}>
      <button ref={closeButtonRef} type="button" className="shell__close" aria-label="关闭导航" onClick={onCloseNav}>收起导航</button>
      <p className="shell__brand">
        <span className="shell__mark" aria-hidden="true">研</span>
        <span className="shell__brand-text"><strong>{productName}</strong><span>课题跟踪工作台</span></span>
      </p>

      <ProjectSwitcher
        projects={projects}
        currentId={currentProjectId}
        onSwitch={onSwitchProject}
        onCreate={onCreateProject}
        onDelete={onDeleteProject}
      />

      <TaskHistory projects={projects} currentId={currentProjectId} onSwitch={onSwitchProject} />

      <button type="button" className="shell__export-entry" onClick={onOpenExport}>
        <Icon name="download" />
        <span className="shell__label">导出中心</span>
      </button>

      <details className="shell__shortcuts" open>
        <summary>导航与扩展</summary>
      <nav className="shell__groups" aria-label="功能分组">
        {GROUPS.map(group => (
          <section className="shell__group" key={group.title}>
            <h2 className="shell__group-title">{group.title}</h2>
            <ul className="shell__items">
              {group.items.map(item => {
                const pressed = item.tool !== undefined ? activeTool === item.tool : undefined
                return (
                  <li key={item.label}>
                    {item.tool === undefined
                      ? <a href={item.href} aria-current={activeSection === item.label ? 'true' : undefined}>
                        {item.icon !== undefined && <Icon name={item.icon} />}
                        <span className="shell__label">{item.label}</span>
                      </a>
                      : <button type="button" aria-pressed={pressed} onClick={() => onOpenTool(item.tool as ToolKey)}>
                        {item.icon !== undefined && <Icon name={item.icon} />}
                        <span className="shell__label">{item.label}</span>
                      </button>}
                  </li>
                )
              })}
            </ul>
          </section>
        ))}
      </nav>
      </details>

      <div className="shell__utils">
        <span className="shell__version" title="构建版本">v{version}</span>
        <button type="button" className="shell__utils-icon" aria-pressed={theme === 'dark'} aria-label={theme === 'dark' ? '切换浅色模式' : '切换暗色模式'} title={theme === 'dark' ? '切换浅色模式' : '切换暗色模式'} onClick={onToggleTheme}>
          <Icon name="theme" />
        </button>
        <div className="shell__menu-wrap" ref={menuWrapRef}>
          <button ref={gearRef} type="button" className="shell__utils-icon" aria-label="设置" title="设置" aria-haspopup="menu" aria-expanded={menuOpen} onClick={() => setMenuOpen(open => !open)}>
            <Icon name="gear" />
          </button>
          {menuOpen && (
            <div className="shell__menu" role="menu" aria-label="设置菜单">
              <button type="button" role="menuitem" onClick={() => { setMenuOpen(false); gearRef.current?.focus(); onOpenSettings() }}>设置…</button>
              <button type="button" role="menuitem" aria-pressed={density === 'compact'} onClick={onToggleDensity}>{density === 'compact' ? '舒适密度' : '紧凑密度'}</button>
              <button type="button" role="menuitem" onClick={() => { setMenuOpen(false); gearRef.current?.focus(); onOpenPalette() }}>命令面板</button>
              <button type="button" role="menuitem" onClick={() => { setMenuOpen(false); window.location.hash = '#/evidence' }}>透明页</button>
              <p className="shell__menu-fine">状态与排除理由仅存本机；真实比较每日上限 60 · 服务端 fail-closed。</p>
            </div>
          )}
        </div>
      </div>
    </aside>
  )
}
