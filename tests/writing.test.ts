import { describe, expect, it } from 'vitest'
import type { ComparisonColumn, ComparisonMatrix } from '../functions/core/matrix'
import type { Paper } from '../functions/core/paper'
import { createProject } from '../functions/core/project'
import { buildWritingGuide, matrixToLatexEvidence, projectToWritingMarkdown } from '../functions/core/writing'

function paper(id: string, abstract: string): Paper {
  return {
    key: `title:${id}`, id, title: `${id}论文`, abstract, authors: ['A. Author'], year: 2026,
    doi: null, url: `https://arxiv.org/abs/${id}`, source: 'sample', status: 'unread',
    exclusionReason: '',
  }
}

const first = paper('first', 'ReAct combines reasoning and acting in a trace.')
const second = paper('second', 'A planner evaluates actions before execution.')
const columns: ComparisonColumn[] = [{ key: 'method', label: '方法' }, { key: 'data', label: '数据' }]
const project = { ...createProject('智能体推理方法'), papers: [first, second] }
const matrix: ComparisonMatrix = {
  columns,
  rows: [
    { id: first.id, title: first.title, cells: { method: { value: 'ReAct', evidence: 'ReAct combines reasoning' } } },
    { id: second.id, title: second.title, cells: { method: { value: '规划后执行', evidence: 'evaluates actions before execution' } } },
  ],
  filled: 2, total: 4, unknown: 2,
}

describe('writing guide', () => {
  it('marks only observed prerequisites ready and leaves limitation review and writing to the human', () => {
    const guide = buildWritingGuide(project, [first, second], matrix)
    expect(guide.steps.map(step => [step.id, step.status])).toEqual([
      ['scope', 'ready'], ['sources', 'ready'], ['compare', 'ready'], ['limits', 'next'], ['citations', 'ready'], ['write', 'human'],
    ])
    expect(guide.counts).toEqual({ papers: 2, abstracts: 2, compared: 2, verified: 2, unknown: 2 })
  })
})

describe('writing worksheet', () => {
  it('exports prompts and evidence counts without turning unsupported cached claims into prose', () => {
    const current: ComparisonMatrix = {
      ...matrix,
      rows: [
        matrix.rows[0],
        { ...matrix.rows[1], cells: { ...matrix.rows[1].cells, data: { value: '提高 99%', evidence: second.abstract } } },
      ],
    }
    const markdown = projectToWritingMarkdown(project, [first, second], current)
    expect(markdown).toContain('## 写作导航')
    expect(markdown).toContain('- 已核验证据：2 格')
    expect(markdown).toContain('- 未知：2 格')
    expect(markdown).toContain('### 待你撰写')
    expect(markdown).toContain('- [ ] 每个事实句都能回到摘要引句或完整题录')
    expect(markdown).toContain('不自动生成综述正文')
    expect(markdown).toContain('本工作稿不编译 LaTeX')
    expect(markdown).not.toContain('提高 99%')
  })
})

describe('writing boundaries', () => {
  it('keeps empty projects and zero matrices at zero without using cached counts', () => {
    const empty = createProject('')
    const guide = buildWritingGuide(empty, [], null)
    expect(guide.counts).toEqual({ papers: 0, abstracts: 0, compared: 0, verified: 0, unknown: 0 })
    expect(guide.steps.every(step => step.status === 'next' || step.status === 'human')).toBe(true)
    const zero = { ...matrix, rows: [], filled: 999, total: 999, unknown: 0 }
    expect(buildWritingGuide(project, [first, second], zero).counts).toEqual({ papers: 2, abstracts: 2, compared: 0, verified: 0, unknown: 0 })
  })

  it('ignores matrix rows that are not in the visible papers', () => {
    const current = { ...matrix, rows: [...matrix.rows, { id: 'missing', title: '不可见', cells: { method: { value: '虚构', evidence: first.abstract } } }] }
    const guide = buildWritingGuide(project, [first], current)
    expect(guide.counts).toEqual({ papers: 1, abstracts: 1, compared: 1, verified: 1, unknown: 1 })
    expect(projectToWritingMarkdown(project, [first], current)).not.toContain('不可见')
    expect(projectToWritingMarkdown(project, [first], current)).toContain('被筛选隐藏的矩阵行不进入工作稿或证据表')
  })

  it('does not accept titles as abstract evidence or papers without abstracts', () => {
    const noAbstract = paper('empty', '')
    const current: ComparisonMatrix = {
      columns,
      rows: [
        { id: first.id, title: first.title, cells: { method: { value: 'ReAct', evidence: first.title } } },
        { id: noAbstract.id, title: noAbstract.title, cells: { method: { value: '虚构', evidence: 'ReAct' } } },
      ],
      filled: 2, total: 4, unknown: 0,
    }
    const guide = buildWritingGuide(project, [first, noAbstract], current)
    expect(guide.counts).toEqual({ papers: 2, abstracts: 1, compared: 2, verified: 0, unknown: 4 })
    expect(projectToWritingMarkdown(project, [first, noAbstract], current)).not.toContain('虚构')
  })

  it('recovers the abstract whitespace span rather than echoing stored evidence', () => {
    const spaced = paper('spaced', 'Reasoning and acting are observed together.')
    const current: ComparisonMatrix = {
      columns: [columns[0]],
      rows: [{ id: spaced.id, title: spaced.title, cells: { method: { value: '推理与行动', evidence: 'Reasoning  and acting' } } }],
      filled: 1, total: 1, unknown: 0,
    }
    const latex = matrixToLatexEvidence(current, [spaced])
    expect(latex).toContain('摘要引句：Reasoning and acting')
    expect(latex).not.toContain('Reasoning  and acting')
  })

  it('does not mark citations ready for empty DOI and URL', () => {
    const noLink = { ...paper('nolink', 'ReAct combines reasoning and acting in a trace.'), doi: '', url: '' }
    const current: ComparisonMatrix = {
      columns: [columns[0]],
      rows: [{ id: noLink.id, title: noLink.title, cells: { method: { value: 'ReAct', evidence: 'ReAct combines reasoning' } } }],
      filled: 1, total: 1, unknown: 0,
    }
    const guide = buildWritingGuide(project, [noLink], current)
    expect(guide.steps.find(step => step.id === 'citations')?.status).toBe('next')
  })

  it('recovers a verified quote across CRLF whitespace without counting absent cells', () => {
    const multiline = paper('multiline', 'Reasoning\r\nand acting are observed together.')
    const current: ComparisonMatrix = {
      columns: [columns[0]],
      rows: [{ id: multiline.id, title: multiline.title, cells: { method: { value: '推理与行动', evidence: 'Reasoning and acting' } } }],
      filled: 1, total: 1, unknown: 0,
    }
    expect(buildWritingGuide(project, [multiline], current).counts).toEqual({ papers: 1, abstracts: 1, compared: 1, verified: 1, unknown: 0 })
    expect(projectToWritingMarkdown(project, [multiline], current)).toContain('  - 摘要引句：\n\n        Reasoning\r\n        and acting')
    expect(matrixToLatexEvidence(current, [multiline])).toContain('摘要引句：Reasoning and acting')
  })
})

describe('reproducibility worksheet', () => {
  it('adds four fill-in record prompts without claiming to execute or verify the study', () => {
    const markdown = projectToWritingMarkdown(project, [first, second], matrix)
    expect(markdown).toContain('### 可复现记录（待你填写）')
    expect(markdown).toContain('数据来源')
    expect(markdown).toContain('参数／随机种子')
    expect(markdown).toContain('代码／环境描述')
    expect(markdown).toContain('版本日期')
    expect(markdown).toContain('本工作稿不执行代码，也不验证上述记录')
  })
})

describe('LaTeX evidence export', () => {
  it('escapes user text, revalidates each cell and marks unsupported claims unknown', () => {
    const hostile = { ...first, title: 'A_#%&{}$~^\\end{document}' }
    const current: ComparisonMatrix = {
      columns: [{ key: 'method', label: '方法 & 50%_#' }, { key: 'data', label: '数据' }],
      rows: [
        { id: hostile.id, title: '陈旧标题', cells: { method: { value: 'ReAct', evidence: 'ReAct combines reasoning' } } },
        { id: second.id, title: second.title, cells: { data: { value: '提高 99%', evidence: second.abstract } } },
      ],
      filled: 2, total: 4, unknown: 2,
    }
    const latex = matrixToLatexEvidence(current, [hostile, second])
    expect(latex).toContain('\\documentclass{ctexart}')
    expect(latex).toContain('\\subsection*{A\\_\\#\\%\\&\\{\\}\\$\\textasciitilde{}\\textasciicircum{}\\textbackslash{}end\\{document\\}}')
    expect(latex).toContain('方法 \\& 50\\%\\_\\#')
    expect(latex).toContain('摘要引句：ReAct combines reasoning')
    expect(latex).toContain('& 未知 \\\\')
    expect(latex).not.toContain('提高 99%')
    expect(latex).not.toContain('陈旧标题')
    expect(latex).toContain('未编译')
    expect(latex.match(/\\end\{document\}/gu)).toHaveLength(1)
  })
})
