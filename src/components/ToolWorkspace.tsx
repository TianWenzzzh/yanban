import type { KeyboardEvent, ReactNode } from 'react'
import Icon from './Icon'

export type ToolKey =
  | 'screening' | 'matrix' | 'followup' | 'writing' | 'trace'
  | 'dashboard' | 'storyline' | 'mindmap' | 'contrast' | 'overview' | 'assistant'

export type ToolEntry = { key: ToolKey; label: string; hint: string; node: ReactNode; showTitle?: boolean }

type Props = {
  tools: ToolEntry[]
  active: ToolKey
  expanded: boolean
  onSelect(key: ToolKey): void
}

const ICONS: Record<ToolKey, 'search' | 'list' | 'grid' | 'refresh' | 'download' | 'theme' | 'density' | 'command' | 'chart' | 'map' | 'chat' | 'book' | 'flow' | 'columns'> = {
  screening: 'list', matrix: 'grid', followup: 'refresh', writing: 'book', trace: 'chat',
  dashboard: 'chart', storyline: 'flow', mindmap: 'map', contrast: 'columns', overview: 'density',
  assistant: 'command',
}

/**
 * Qoder-style right edge: a slim vertical icon rail that is always present, plus at most one
 * open panel beside it. Collapsed by default; clicking the active icon collapses again.
 */
export default function ToolWorkspace({ tools, active, expanded, onSelect }: Props) {
  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    const last = tools.length - 1
    let next: number | null = null
    if (event.key === 'ArrowDown' || event.key === 'ArrowRight') next = index === last ? 0 : index + 1
    else if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') next = index === 0 ? last : index - 1
    else if (event.key === 'Home') next = 0
    else if (event.key === 'End') next = last
    if (next === null) return
    event.preventDefault()
    onSelect(tools[next].key)
    document.getElementById(`tool-tab-${tools[next].key}`)?.focus()
  }

  return (
    <div className="tool-workspace">
      <div className="tool-rail" role="tablist" aria-label="课题工具板块" aria-orientation="vertical">
        {tools.map((tool, index) => (
          <button
            key={tool.key}
            type="button"
            role="tab"
            id={`tool-tab-${tool.key}`}
            data-tool={tool.key}
            className="tool-rail__tab"
            aria-selected={expanded && active === tool.key}
            aria-controls={tool.key}
            aria-label={tool.label}
            title={tool.label}
            tabIndex={active === tool.key ? 0 : -1}
            onClick={() => onSelect(tool.key)}
            onKeyDown={event => onKeyDown(event, index)}
          >
            <Icon name={ICONS[tool.key]} />
          </button>
        ))}
      </div>
      {expanded && (
        <div className="tool-panel" tabIndex={0}>
          <div className="tool-workspace__panels">
            {tools.map(tool => (
              <section
                key={tool.key}
                id={tool.key}
                data-tool={tool.key}
                role="tabpanel"
                aria-labelledby={`tool-tab-${tool.key}`}
                className={`tool-workspace__section${active === tool.key ? ' reveal is-in' : ''}`}
                hidden={active !== tool.key}
              >
                <header className="tool-workspace__head">
                  {tool.showTitle !== false && <h2>{tool.label}</h2>}
                  <p>{tool.hint}</p>
                </header>
                <div className="tool-module">{tool.node}</div>
              </section>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
