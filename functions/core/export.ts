import { UNKNOWN, validateCell, type ComparisonColumn, type ComparisonMatrix } from './matrix.ts'
import type { Paper, PaperStatus } from './paper.ts'
import type { Project } from './project.ts'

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

/** Markdown fields stay plain text; the spreadsheet formula guard is kept, CSV quoting is not. */
function mdCell(value: string): string {
  return /^[=+\-@]/.test(value) ? `'${value}` : value
}

export function papersToCsv(papers: Paper[]): string {
  const rows = [['ID', '标题', '作者', '年份', 'DOI', '链接', '来源', '状态', '排除理由', '撤稿', '摘要']]
  for (const paper of papers) {
    rows.push([
      paper.id, paper.title, paper.authors.join('; '), String(paper.year ?? ''), paper.doi ?? '',
      paper.url, paper.source, paper.status, paper.exclusionReason,
      paper.retracted === true ? '是' : '未核验', paper.abstract,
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

export type MarkdownComparison = { matrix: ComparisonMatrix; papers: Paper[] }

function mdInline(text: string): string {
  return text.replace(/[\r\n]+/g, ' ').replace(/[\\`*_\[\]<>~&#]/g, '\\$&')
}

function abstractQuote(abstract: string, evidence: string): string | undefined {
  const tokens = evidence.split(/\s+/u).map(token => token.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  return abstract.match(new RegExp(tokens.join('\\s+'), 'u'))?.[0]
}

function comparisonToMarkdown({ matrix, papers }: MarkdownComparison): string[] {
  const lines = ['', '## 当前比较的证据', '', '以下来自当前矩阵。无法在摘要中核对的格记为「未知」。']
  const paperById = new Map(papers.map(paper => [paper.id, paper]))
  for (const row of matrix.rows) {
    const paper = paperById.get(row.id)
    if (paper === undefined) continue
    lines.push('', `### ${mdInline(paper.title)}`, '', `- 来源：${mdInline(paper.source)}`, `- 文献 ID：${mdInline(paper.id)}`)
    if (paper.doi) lines.push(`- DOI：${mdInline(paper.doi)}`)
    if (paper.url) lines.push(`- 链接：${mdInline(paper.url)}`)
    for (const column of matrix.columns) {
      const original = row.cells[column.key]
      const cell = validateCell(original && { answer: original.value, evidence: original.evidence }, `${paper.title}\n${paper.abstract}`)
      const quote = cell.value === UNKNOWN ? undefined : abstractQuote(paper.abstract, cell.evidence)
      const value = quote === undefined ? UNKNOWN : cell.value
      const label = mdInline(column.label)
        .replace(/^(\d{1,9})([.)])(?=\s)/u, '$1\\$2')
        .replace(/^([+-])(?=\s)/u, '\\$1')
      lines.push(`- ${label}：${mdInline(value)}`)
      if (quote === undefined) continue
      if (/[\r\n]/u.test(quote)) {
        lines.push('  - 摘要引句：', '', `        ${quote.replace(/\r\n|\r|\n/gu, '$&        ')}`)
      } else {
        lines.push(`  - 摘要引句：${mdInline(quote)}`)
      }
    }
  }
  return lines
}

export function projectToMarkdown(project: Project, papers: Paper[], comparison: MarkdownComparison | null = null): string {
  const lines = [
    `# ${mdCell(project.title)}`,
    '',
    `- 模式：${mdCell(project.mode === 'sample' ? '冻结示例' : '真实课题')}`,
    `- 查询：${mdCell(project.query)}`,
    '- 核对粒度：摘要级（不承诺页码与全文）',
  ]
  if (project.mode === 'sample') lines.push(`- 快照获取时间：${mdCell(project.createdAt)}`)
  for (const paper of papers) {
    lines.push(
      '',
      `## ${mdCell(paper.title)}`,
      '',
      `- 作者：${mdCell(paper.authors.join(', '))}`,
      `- 年份：${mdCell(String(paper.year ?? ''))}`,
      `- DOI：${mdCell(paper.doi ?? '')}`,
      `- 链接：${mdCell(paper.url)}`,
      `- 状态：${mdCell(paper.status)}`,
      `- 排除理由：${mdCell(paper.exclusionReason)}`,
      `- 摘要：${mdCell(paper.abstract || '无摘要')}`,
    )
  }
  const exportedIds = new Set(papers.map(paper => paper.id))
  const omittedReasons = project.papers
    .filter(paper => !exportedIds.has(paper.id) && paper.exclusionReason)
    .map(paper => paper.exclusionReason)
  if (omittedReasons.length) {
    lines.push('', '## 未导出论文的排除理由', '', ...omittedReasons.map(reason => `- ${mdCell(reason)}`))
  }
  if (comparison !== null) lines.push(...comparisonToMarkdown(comparison))
  return lines.join('\n')
}
