import { abstractQuote, projectToMarkdown } from './export.ts'
import { UNKNOWN, validateCell, type ComparisonColumn, type ComparisonMatrix } from './matrix.ts'
import type { Paper } from './paper.ts'
import type { Project } from './project.ts'

export type WritingStep = {
  id: 'scope' | 'sources' | 'compare' | 'limits' | 'citations' | 'write'
  title: string
  status: 'ready' | 'next' | 'human'
  detail: string
}

export type WritingCounts = {
  papers: number
  abstracts: number
  compared: number
  verified: number
  unknown: number
}

export type WritingGuide = { steps: WritingStep[]; counts: WritingCounts }

type VerifiedRow = {
  paper: Paper
  cells: Array<{ column: ComparisonColumn; value: string; quote?: string }>
}

function verifiedRows(matrix: ComparisonMatrix, papers: Paper[]): VerifiedRow[] {
  const paperById = new Map(papers.map(paper => [paper.id, paper]))
  return matrix.rows.flatMap(row => {
    const paper = paperById.get(row.id)
    if (paper === undefined) return []
    return [{
      paper,
      cells: matrix.columns.map(column => {
        const original = row.cells[column.key]
        const cell = validateCell(original && { answer: original.value, evidence: original.evidence }, paper.abstract)
        const quote = cell.value === UNKNOWN ? undefined : abstractQuote(paper.abstract, cell.evidence)
        return { column, value: quote === undefined ? UNKNOWN : cell.value, quote }
      }),
    }]
  })
}

export function buildWritingGuide(project: Project, papers: Paper[], matrix: ComparisonMatrix | null): WritingGuide {
  const abstracts = papers.filter(paper => paper.abstract.trim() !== '').length
  const rows = matrix === null ? [] : verifiedRows(matrix, papers)
  const verified = rows.reduce((sum, row) => sum + row.cells.filter(cell => cell.value !== UNKNOWN).length, 0)
  const unknown = rows.reduce((sum, row) => sum + row.cells.filter(cell => cell.value === UNKNOWN).length, 0)
  const limitsReady = rows.some(row => row.cells.some(cell => /局限|limitation/iu.test(cell.column.label) && cell.value !== UNKNOWN))
  const comparedPapers = rows.map(row => row.paper)
  const citationsReady = comparedPapers.length > 0 && comparedPapers.every(paper => (paper.doi ?? '').trim() !== '' || paper.url.trim() !== '')
  return {
    counts: { papers: papers.length, abstracts, compared: rows.length, verified, unknown },
    steps: [
      { id: 'scope', title: '定问题', status: project.query.trim() ? 'ready' : 'next', detail: project.query.trim() ? '已记录检索主题；请人工补全研究对象、时间范围与比较边界。' : '先输入一个可检索的研究主题。' },
      { id: 'sources', title: '圈范围', status: abstracts >= 2 ? 'ready' : 'next', detail: abstracts >= 2 ? `当前有 ${abstracts} 篇含摘要文献；排除理由应保留。` : '至少保留两篇含摘要文献，再开始横向比较。' },
      { id: 'compare', title: '建证据表', status: rows.length >= 2 && verified > 0 ? 'ready' : 'next', detail: rows.length >= 2 && verified > 0 ? `已核验 ${verified} 格，未知 ${unknown} 格。` : '选择 2–4 篇有摘要论文进行比较；未知格不得补写。' },
      { id: 'limits', title: '写局限', status: limitsReady ? 'ready' : 'next', detail: limitsReady ? '已有摘要支撑的局限信息；请区分作者自述与你的判断。' : '添加“局限”列并核对摘要；没有支撑就保留未知。' },
      { id: 'citations', title: '核对引用', status: citationsReady ? 'ready' : 'next', detail: citationsReady ? '比较文献均有 DOI 或链接；正文引用仍需人工核对。' : '比较文献缺少 DOI 与链接，先补齐题录信息。' },
      { id: 'write', title: '人工成文', status: 'human', detail: '研伴只提供证据与结构，不自动生成综述正文或结论。' },
    ],
  }
}

export function projectToWritingMarkdown(project: Project, papers: Paper[], matrix: ComparisonMatrix | null): string {
  const guide = buildWritingGuide(project, papers, matrix)
  const base = projectToMarkdown(project, papers, matrix === null ? null : { matrix, papers })
  const lines = [
    base,
    '',
    '## 写作导航',
    '',
    '- 摘要级证据工作稿；不自动生成综述正文，不承诺全文、页码或引用语境。',
    '- 本工作稿不编译 LaTeX；证据表需在本地编译并人工核对目标 venue 要求。',
    '- 写作导出只覆盖当前可见文献；被筛选隐藏的矩阵行不进入工作稿或证据表。',
    `- 已核验证据：${guide.counts.verified} 格`,
    `- 未知：${guide.counts.unknown} 格`,
    '',
    ...guide.steps.map(step => `- ${step.status === 'ready' ? '[x]' : '[ ]'} ${step.title}：${step.detail}`),
    '',
    '### 待你撰写',
    '',
    '#### 研究问题与范围',
    '',
    '> 用一句话写清研究对象、时间范围、纳入标准与排除标准。',
    '',
    '#### 共识与分歧',
    '',
    '> 按比较维度分别整理一致结论、冲突结论与未知；每条事实句附文献 ID。',
    '',
    '#### 局限与未来方向',
    '',
    '> 区分摘要中作者自述的局限与你的方法学判断；不要把未知写成负面结论。',
    '',
    '### 可复现记录（待你填写）',
    '',
    '- 数据来源：',
    '- 参数／随机种子：',
    '- 代码／环境描述：',
    '- 版本日期：',
    '',
    '> 本工作稿不执行代码，也不验证上述记录。',
    '',
    '### 提交前检查',
    '',
    '- [ ] 每个事实句都能回到摘要引句或完整题录',
    '- [ ] 数字、因果词和评价词没有被摘要支撑时已删除或改为未知',
    '- [ ] 同名文献按 ID 区分，没有把标题当作摘要证据',
    '- [ ] 最终引用已打开原文核对；本工作稿不替代全文阅读',
    '- [ ] 已按目标 venue 检查结构、格式与 AI 使用披露要求',
  ]
  return lines.join('\n')
}

function latexText(value: string): string {
  const escaped: Record<string, string> = {
    '\\': '\\textbackslash{}', '{': '\\{', '}': '\\}', '$': '\\$', '&': '\\&', '#': '\\#', '%': '\\%', '_': '\\_',
    '~': '\\textasciitilde{}', '^': '\\textasciicircum{}',
  }
  return value.replace(/[\r\n]+/gu, ' ').replace(/[\\{}$&#%_~^]/gu, character => escaped[character])
}

export function matrixToLatexEvidence(matrix: ComparisonMatrix, papers: Paper[]): string {
  const rows = verifiedRows(matrix, papers)
  const lines = [
    '% 由研伴导出：摘要级证据表；不是综述正文；本文件未编译。',
    '% 需在本地使用 ctexart、longtable、booktabs；提交前请人工核对原文与目标期刊要求。',
    '\\documentclass{ctexart}',
    '\\usepackage{longtable,booktabs}',
    '\\title{研伴摘要级证据表}',
    '\\author{}',
    '\\date{}',
    '\\begin{document}',
    '\\maketitle',
    '\\section*{摘要级比较证据}',
    '本文件由研伴导出，未编译。每个非未知值均重新核对了摘要连续原文；字符串核验不证明语义蕴含、因果强度或引用恰当。',
  ]
  if (rows.length === 0) lines.push('', '当前没有可导出的比较行。')
  for (const row of rows) {
    lines.push('', `\\subsection*{${latexText(row.paper.title)}}`)
    lines.push(`来源：${latexText(row.paper.source)}；文献 ID：${latexText(row.paper.id)}`)
    if (row.paper.doi) lines.push(`DOI：${latexText(row.paper.doi)}`)
    if (row.paper.url) lines.push(`链接：${latexText(row.paper.url)}`)
    lines.push(
      '', '\\begin{longtable}{@{}p{0.18\\linewidth}p{0.76\\linewidth}@{}}', '\\toprule',
      '维度 & 摘要中的证据 \\\\', '\\midrule', '\\endfirsthead',
      '\\toprule', '维度 & 摘要中的证据 \\\\', '\\midrule', '\\endhead',
    )
    for (const cell of row.cells) {
      const value = cell.quote === undefined ? UNKNOWN : `${latexText(cell.value)}；摘要引句：${latexText(cell.quote)}`
      lines.push(`${latexText(cell.column.label)} & ${value} \\\\`)
    }
    lines.push('\\bottomrule', '\\end{longtable}')
  }
  lines.push(
    '', '\\section*{使用边界}',
    '本表只覆盖摘要。未知格不得补写成负面结论；正文引用前必须打开原文核对题录、语境与结论强度。',
    '本表只覆盖当前导出的可见文献；被筛选隐藏的矩阵行不在本表。',
    '研伴不生成综述正文、不执行 LaTeX 编译，也不对期刊录用或格式合规作保证。',
    '', '\\end{document}',
  )
  return lines.join('\n')
}
