export type TaskHistoryEntry = {
  id: string
  title: string
  pending: boolean
  paperCount: number
  filled: number | null
  total: number | null
}

type Props = {
  projects: TaskHistoryEntry[]
  currentId: string
  onSwitch(id: string): void
}

export default function TaskHistory({ projects, currentId, onSwitch }: Props) {
  return (
    <section className="task-history" aria-label="任务记录">
      <div className="task-history__heading">
        <h2>任务记录</h2>
        <span>{projects.length}</span>
      </div>
      <ul className="task-history__list">
        {projects.map(project => {
          const current = project.id === currentId
          const title = project.title.trim() || '未命名课题'
          const coverage = project.filled === null || project.total === null
            ? '尚未比较'
            : `证据 ${project.filled}/${project.total}`
          return (
            <li key={project.id}>
              <button
                type="button"
                aria-current={current ? 'page' : undefined}
                disabled={current}
                onClick={() => onSwitch(project.id)}
              >
                <span className="task-history__title">{title}</span>
                <span className="task-history__meta">
                  {project.pending ? '检索未完成 · 可切回继续' : `${project.paperCount} 篇文献`} · {coverage}
                </span>
              </button>
            </li>
          )
        })}
      </ul>
      <p className="task-history__note">仅存本机；清理站点数据前请先导出备份。</p>
    </section>
  )
}
