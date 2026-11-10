import type { ComparisonColumn, ComparisonMatrix } from './matrix'
import type { Paper, PaperStatus } from './paper'
import type { Project } from './project'

export type PaperFilter = 'all' | PaperStatus

export function visiblePapers(project: Project, filter: PaperFilter): Paper[] {
  return project.papers.filter(paper => filter === 'all' ? paper.status !== 'excluded' : paper.status === filter)
}

function csvCell(value: string): string {
  const safe = /^[=+\-@]/.test(value) ? `'${value}` : value
  return `"${safe.replaceAll('"', '""')}"`
}

function csvRow(values: string[]): string {
  return values.map(csvCell).join(',')
}

export function papersToCsv(papers: Paper[]): string {
  const rows = [['ID', '标题', '作者', '年份', 'DOI', '链接', '来源', '状态', '排除理由', '摘要']]
  for (const paper of papers) {
    rows.push([
      paper.id, paper.title, paper.authors.join('; '), String(paper.year ?? ''), paper.doi ?? '',
      paper.url, paper.source, paper.status, paper.exclusionReason, paper.abstract,
    ])
  }
  return rows.map(csvRow).join('\n')
}

export function matrixToCsv(matrix: ComparisonMatrix, columns: ComparisonColumn[]): string {
  const rows = [['论文', ...columns.map(column => column.label)]]
  for (const row of matrix.rows) {
    rows.push([row.title, ...columns.map(column => row.cells[column.key]?.value ?? '未知')])
  }
  return rows.map(csvRow).join('\n')
}

export function projectToMarkdown(project: Project, papers: Paper[]): string {
  const lines = [
    `# ${csvCell(project.title)}`,
    '',
    `- 模式：${csvCell(project.mode === 'sample' ? '冻结示例' : '真实课题')}`,
    `- 查询：${csvCell(project.query)}`,
  ]
  if (project.mode === 'sample') lines.push(`- 快照获取时间：${csvCell(project.createdAt)}`)
  for (const paper of papers) {
    lines.push(
      '',
      `## ${csvCell(paper.title)}`,
      '',
      `- 作者：${csvCell(paper.authors.join(', '))}`,
      `- 年份：${csvCell(String(paper.year ?? ''))}`,
      `- DOI：${csvCell(paper.doi ?? '')}`,
      `- 链接：${csvCell(paper.url)}`,
      `- 状态：${csvCell(paper.status)}`,
      `- 排除理由：${csvCell(paper.exclusionReason)}`,
      `- 摘要：${csvCell(paper.abstract || '无摘要')}`,
    )
  }
  const exportedIds = new Set(papers.map(paper => paper.id))
  const omittedReasons = project.papers
    .filter(paper => !exportedIds.has(paper.id) && paper.exclusionReason)
    .map(paper => paper.exclusionReason)
  if (omittedReasons.length) {
    lines.push('', '## 未导出论文的排除理由', '', ...omittedReasons.map(reason => `- ${csvCell(reason)}`))
  }
  return lines.join('\n')
}
