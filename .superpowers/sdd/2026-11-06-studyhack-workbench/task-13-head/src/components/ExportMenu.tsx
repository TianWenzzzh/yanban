import { matrixToCsv, papersToCsv, projectToMarkdown } from '../../functions/core/export'
import type { ComparisonColumn, ComparisonMatrix } from '../../functions/core/matrix'
import type { Paper } from '../../functions/core/paper'
import type { Project } from '../../functions/core/project'

type Props = {
  project: Project
  /** The same visible array the library renders, so an export can never diverge from the screen. */
  papers: Paper[]
  /** The matrix currently on screen; `null` disables the matrix export. */
  matrix: ComparisonMatrix | null
  /** The columns currently on screen, in the order the table shows them. */
  columns: ComparisonColumn[]
}

/** One Blob URL per download, always revoked right after the anchor click. */
function download(name: string, text: string, mime: string): void {
  const url = URL.createObjectURL(new Blob([text], { type: mime }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = name
  anchor.click()
  URL.revokeObjectURL(url)
}

const CSV_MIME = 'text/csv;charset=utf-8'
const MARKDOWN_MIME = 'text/markdown;charset=utf-8'

export default function ExportMenu({ project, papers, matrix, columns }: Props) {
  // F9: a frozen sample export must stay identifiable offline, so every sample download name carries
  // the -sample marker; live exports are untouched. The core export algorithms never see this.
  const stem = (project.query || 'yanban').replace(/[\\/:*?"<>|]/g, '_').slice(0, 60)
    + (project.mode === 'sample' ? '-sample' : '')

  return (
    <section className="export" aria-labelledby="export-title">
      <h2 id="export-title">导出</h2>
      <p className="export__hint">导出内容就是当前界面看到的内容，文件在本机生成，不上传。</p>
      <div className="export__actions">
        <button type="button" onClick={() => download(`${stem}.csv`, papersToCsv(papers), CSV_MIME)}>
          导出当前文献 CSV
        </button>
        <button
          type="button"
          disabled={matrix === null}
          onClick={() => {
            if (matrix !== null) download(`${stem}-matrix.csv`, matrixToCsv(matrix, columns), CSV_MIME)
          }}
        >
          导出比较矩阵 CSV
        </button>
        <button type="button" onClick={() => download(`${stem}.md`, projectToMarkdown(project, papers), MARKDOWN_MIME)}>
          导出课题 Markdown
        </button>
      </div>
      <p className="export__count">
        文献 {papers.length} 篇 · 比较列 {columns.length} 个 ·
        {matrix === null ? ' 当前没有可导出的矩阵' : ` 矩阵 ${matrix.rows.length} 行`}
      </p>
    </section>
  )
}
