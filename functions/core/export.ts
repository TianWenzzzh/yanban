import { UNKNOWN, validateCell, isComparisonMatrix, type ComparisonColumn, type ComparisonMatrix } from './matrix.ts'
import { evidenceSpan } from './diagnose.ts'
import { splitSentences } from './deepread.ts'
import { isPaper, type Paper, type PaperStatus } from './paper.ts'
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

export function matrixToCsv(matrix: ComparisonMatrix, columns: ComparisonColumn[], papers?: Paper[]): string {
  const paperById = papers === undefined ? null : new Map(papers.map(paper => [paper.id, paper]))
  const rows = [['论文', ...columns.map(column => column.label)]]
  for (const row of matrix.rows) {
    rows.push([row.title, ...columns.map(column => {
      const original = row.cells[column.key]
      if (paperById === null) return original?.value ?? UNKNOWN
      const paper = paperById.get(row.id)
      if (paper === undefined) return UNKNOWN
      const cell = validateCell(original && { answer: original.value, evidence: original.evidence }, paper.abstract)
      return cell.value
    })])
  }
  return rows.map(csvRow).join('\n')
}

function bibKey(paper: Paper, index: number): string {
  const first = (paper.authors[0] ?? 'anon').split(/\s+/).pop() ?? 'anon'
  return `${first.toLowerCase().replace(/[^a-z0-9]/g, '')}${paper.year ?? 'nd'}${index}`
}

function bibField(value: string): string {
  return value.replace(/[{}]/g, '').replace(/[\r\n]+/g, ' ')
}

/** Traceable citation export (BibTeX), borrowed from reference-manager workflows. */
export function papersToBibtex(papers: Paper[]): string {
  return papers.map((paper, index) => {
    const lines = [`@article{${bibKey(paper, index)},`]
    lines.push(`  title = {${bibField(paper.title)}},`)
    if (paper.authors.length > 0) lines.push(`  author = {${paper.authors.map(bibField).join(' and ')}},`)
    if (paper.year !== null) lines.push(`  year = {${paper.year}},`)
    if (paper.doi) lines.push(`  doi = {${bibField(paper.doi)}},`)
    if (paper.url) lines.push(`  url = {${bibField(paper.url)}},`)
    lines.push(`  note = {来源：${bibField(paper.source)}}`)
    lines.push('}')
    return lines.join('\n')
  }).join('\n\n')
}

/** Traceable citation export (RIS), importable by EndNote/Zotero/NoteExpress. */
export function papersToRis(papers: Paper[]): string {
  const lines: string[] = []
  for (const paper of papers) {
    lines.push('TY  - JOUR')
    lines.push(`TI  - ${bibField(paper.title)}`)
    for (const author of paper.authors) lines.push(`AU  - ${bibField(author)}`)
    if (paper.year !== null) lines.push(`PY  - ${paper.year}`)
    if (paper.doi) lines.push(`DO  - ${bibField(paper.doi)}`)
    if (paper.url) lines.push(`UR  - ${bibField(paper.url)}`)
    lines.push(`N1  - 来源：${bibField(paper.source)}`)
    lines.push('ER  - ')
    lines.push('')
  }
  return lines.join('\n')
}

/** Open, portable export of human annotations (note + anchored category + original-abstract span), local-first. */
export function annotationsToJson(project: Project): string {
  const out: Record<string, Record<number, { note: string; category: string; spanStart: number | null; spanEnd: number | null }>> = {}
  const annotations = project.annotations ?? {}
  const cats = project.annotationCats ?? {}
  const abstractByKey = new Map(project.papers.map(paper => [paper.key, paper.abstract]))
  for (const [paperKey, byIndex] of Object.entries(annotations)) {
    const entries = Object.entries(byIndex).filter(([, note]) => note.trim() !== '')
    if (entries.length === 0) continue
    const sentences = splitSentences(abstractByKey.get(paperKey) ?? '')
    out[paperKey] = Object.fromEntries(entries.map(([idx, note]) => {
      const sentence = sentences[Number(idx)]
      const start = sentence === undefined ? -1 : (abstractByKey.get(paperKey) ?? '').indexOf(sentence)
      return [
        Number(idx),
        {
          note,
          category: cats[paperKey]?.[Number(idx)] ?? 'view',
          spanStart: start >= 0 ? start : null,
          spanEnd: start >= 0 ? start + sentence.length : null,
        },
      ]
    }))
  }
  return JSON.stringify(out, null, 2)
}

export const PACKAGE_KIND = 'yanban-project-package'
export const PACKAGE_SCHEMA_VERSION = 1

export type ProjectPackagePayload = { project: Project; papers: Paper[]; comparison: MarkdownComparison | null }

async function sha256Hex(text: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return [...new Uint8Array(digest)].map(byte => byte.toString(16).padStart(2, '0')).join('')
}

/** B3: open, hashed project package. Local file only; no cloud sync, no PDF parsing. */
export async function projectToPackage(project: Project, papers: Paper[], comparison: MarkdownComparison | null): Promise<string> {
  const payload: ProjectPackagePayload = { project, papers, comparison }
  const sha256 = await sha256Hex(JSON.stringify(payload))
  return JSON.stringify({ kind: PACKAGE_KIND, schemaVersion: PACKAGE_SCHEMA_VERSION, exportedAt: new Date().toISOString(), sha256, payload }, null, 2)
}

export async function parseProjectPackage(text: string): Promise<ProjectPackagePayload> {
  let obj: unknown
  try { obj = JSON.parse(text) } catch { throw new Error('package_invalid_json') }
  if (!obj || typeof obj !== 'object') throw new Error('package_invalid_shape')
  const rec = obj as Record<string, unknown>
  if (rec.kind !== PACKAGE_KIND) throw new Error('package_kind_mismatch')
  if (rec.schemaVersion !== PACKAGE_SCHEMA_VERSION) throw new Error('package_schema_mismatch')
  const payload = rec.payload as ProjectPackagePayload | undefined
  if (!payload || typeof payload !== 'object' || !payload.project) throw new Error('package_payload_missing')
  const expected = await sha256Hex(JSON.stringify(payload))
  if (rec.sha256 !== expected) throw new Error('package_hash_mismatch')
  const projectShape = payload.project as unknown
  if (!projectShape || typeof projectShape !== 'object'
    || (projectShape as { schemaVersion?: unknown }).schemaVersion !== 1) throw new Error('package_invalid_shape')
  if (!Array.isArray(payload.papers) || !payload.papers.every(isPaper)) throw new Error('package_invalid_shape')
  if (payload.comparison !== null) {
    const comparison = payload.comparison as unknown
    if (!comparison || typeof comparison !== 'object'
      || !isComparisonMatrix((comparison as MarkdownComparison).matrix)
      || !Array.isArray((comparison as MarkdownComparison).papers)) throw new Error('package_invalid_shape')
  }
  return payload
}

export type MarkdownComparison = { matrix: ComparisonMatrix; papers: Paper[] }

function mdInline(text: string): string {
  return text.replace(/[\r\n]+/g, ' ').replace(/[\\`*_\[\]<>~&#]/g, '\\$&')
}

export function abstractQuote(abstract: string, evidence: string): string | undefined {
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
      const cell = validateCell(original && { answer: original.value, evidence: original.evidence }, paper.abstract)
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
      const span = evidenceSpan(paper.abstract, cell.evidence)
      if (span !== null) lines.push(`  - 证据区间：摘要第 ${span.start}–${span.end} 字符（slice 可复算）`)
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
