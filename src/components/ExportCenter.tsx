import { useState } from 'react'
import { matrixToCsv, papersToCsv, papersToBibtex, papersToRis, annotationsToJson, projectToMarkdown, projectToPackage, parseProjectPackage, type MarkdownComparison, type ProjectPackagePayload } from '../../functions/core/export'
import type { ComparisonColumn, ComparisonMatrix } from '../../functions/core/matrix'
import type { Paper } from '../../functions/core/paper'
import type { Project } from '../../functions/core/project'
import { matrixToLatexEvidence, projectToWritingMarkdown } from '../../functions/core/writing'

type Props = {
  project: Project
  papers: Paper[]
  matrix: ComparisonMatrix | null
  columns: ComparisonColumn[]
  onExportMarkdown(): void
  onImportPackage?(payload: ProjectPackagePayload): void
  onExported?(kind: 'papers' | 'matrix' | 'writing'): void
  onBack(): void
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

function exportStem(project: Project): string {
  return (project.query || 'yanban').replace(/[\\/:*?"<>|]/g, '_').slice(0, 60)
    + (project.mode === 'sample' ? '-sample' : '')
}

export function downloadProjectMarkdown(project: Project, papers: Paper[], comparison: MarkdownComparison | null): void {
  download(`${exportStem(project)}.md`, projectToMarkdown(project, papers, comparison), MARKDOWN_MIME)
}

export default function ExportCenter({ project, papers, matrix, columns, onExportMarkdown, onImportPackage, onExported, onBack }: Props) {
  const stem = exportStem(project)
  const [importError, setImportError] = useState<string | null>(null)
  const handleImportFile = async (file: File | undefined) => {
    if (file === undefined) return
    try {
      const payload = await parseProjectPackage(await file.text())
      setImportError(null)
      onImportPackage?.(payload)
    } catch (error) {
      setImportError(`导入失败：${error instanceof Error ? error.message : String(error)}（hash 校验或结构不符，当前数据未改动）`)
    }
  }
  const options: Array<{ title: string; detail: string; label: string; disabled?: boolean; primary?: boolean; run(): void }> = [
    {
      title: '当前文献 CSV', detail: `当前筛选可见的 ${papers.length} 篇题录与摘要，表格软件可直接打开。`, label: '导出当前文献 CSV',
      run: () => { download(`${stem}.csv`, papersToCsv(papers), CSV_MIME); onExported?.('papers') },
    },
    {
      title: 'BibTeX', detail: '.bib 题录文件，供 LaTeX 与 Zotero 等引用管理工具使用。', label: '导出 BibTeX',
      run: () => download(`${stem}.bib`, papersToBibtex(papers), 'application/x-bibtex;charset=utf-8'),
    },
    {
      title: 'RIS', detail: '.ris 题录文件，供 EndNote／NoteExpress 等工具导入。', label: '导出 RIS',
      run: () => download(`${stem}.ris`, papersToRis(papers), 'application/x-research-info-systems;charset=utf-8'),
    },
    {
      title: '批注 JSON', detail: '逐句精读批注与四色分类的开放格式，可迁移到其他工具。', label: '导出批注 JSON',
      run: () => download(`${stem}-annotations.json`, annotationsToJson(project), 'application/json;charset=utf-8'),
    },
    {
      title: '项目包 JSON', detail: '课题、题录、矩阵与批注的哈希校验包；导入可重建，本地文件不上传。', label: '导出项目包 JSON',
      run: () => { void projectToPackage(project, papers, matrix === null ? null : { matrix, papers }).then(text => download(`${stem}-package.json`, text, 'application/json;charset=utf-8')) },
    },
    {
      title: '比较矩阵 CSV', detail: matrix === null ? '尚无矩阵：先完成一次比较，再导出逐格答案与证据。' : `当前矩阵 ${matrix.rows.length} 行逐格答案与证据。`, label: '导出比较矩阵 CSV', disabled: matrix === null,
      run: () => { if (matrix !== null) { download(`${stem}-matrix.csv`, matrixToCsv(matrix, columns, papers), CSV_MIME); onExported?.('matrix') } },
    },
    {
      title: '课题 Markdown', detail: '课题进度、完整题录与比较证据附录，一份可归档的工作记录。', label: '导出课题 Markdown', primary: true,
      run: onExportMarkdown,
    },
    {
      title: '写作工作稿 Markdown', detail: '结构提示、可复现记录与提交前检查；不生成综述正文，不编译 LaTeX。', label: '导出写作工作稿 Markdown',
      run: () => { download(`${stem}-writing.md`, projectToWritingMarkdown(project, papers, matrix), MARKDOWN_MIME); onExported?.('writing') },
    },
    {
      title: 'LaTeX 摘要证据表', detail: matrix === null ? '尚无矩阵：证据表需要逐格摘要引句。' : '未编译的 ctexart／longtable 摘要证据表，需本地编译并人工核对。', label: '导出 LaTeX 摘要证据表', disabled: matrix === null,
      run: () => { if (matrix !== null) { download(`${stem}-evidence.tex`, matrixToLatexEvidence(matrix, papers), 'text/plain;charset=utf-8'); onExported?.('writing') } },
    },
  ]

  return (
    <section className="export-center" aria-labelledby="export-center-title">
      <header className="export-center__head">
        <button type="button" className="export-center__back" onClick={onBack}>返回工作台</button>
        <h1 id="export-center-title">导出中心</h1>
        <p>选择要导出的内容。文件在本机生成，不上传；导出内容就是当前界面看到的内容。</p>
      </header>
      <p className="export-center__count">
        文献 {papers.length} 篇 · 比较列 {columns.length} 个 ·
        {matrix === null ? ' 当前没有可导出的矩阵' : ` 矩阵 ${matrix.rows.length} 行`}
      </p>
      <div className="export-center__grid">
        {options.map(option => (
          <article key={option.label} className="export-center__option">
            <h2>{option.title}</h2>
            <p>{option.detail}</p>
            <button
              type="button"
              className={option.primary ? 'btn--primary' : undefined}
              disabled={option.disabled === true}
              onClick={option.run}
            >
              {option.label}
            </button>
          </article>
        ))}
      </div>
      <section className="export-center__import" aria-label="导入项目包">
        <h2>导入项目包</h2>
        <p>选择此前导出的 -package.json；校验哈希与结构后重建课题。校验失败不会改动当前数据。</p>
        <input
          type="file"
          accept=".json,application/json"
          aria-label="选择项目包文件"
          onChange={event => { void handleImportFile(event.target.files?.[0]); event.target.value = '' }}
        />
        {importError !== null && <p role="alert" className="export-center__import-error">{importError}</p>}
      </section>
    </section>
  )
}
