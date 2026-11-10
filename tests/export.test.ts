import { describe, expect, it } from 'vitest'
import type { ComparisonMatrix } from '../functions/core/matrix'
import type { Paper, PaperStatus } from '../functions/core/paper'
import { createProject } from '../functions/core/project'
import { matrixToCsv, papersToCsv, projectToMarkdown, visiblePapers } from '../functions/core/export'

function paper(id: string, status: PaperStatus, abstract = 'ReAct abstract'): Paper {
  return {
    key: `title:${id}`, id, title: `${id}论文`, abstract, authors: ['A. Author'], year: 2026,
    doi: null, url: `https://arxiv.org/abs/${id}`, source: 'sample', status,
    exclusionReason: status === 'excluded' ? '不相关' : '',
  }
}

const read = paper('已读', 'read')
const excluded = paper('排除', 'excluded')
const noAbstract = paper('无摘要', 'unread', '')
const project = { ...createProject('筛选课题'), papers: [read, excluded, noAbstract] }
const columns = [{ key: 'method', label: '方法' }, { key: 'metric', label: '指标' }]
const matrix: ComparisonMatrix = {
  columns,
  rows: [{
    id: read.id, title: read.title,
    cells: { method: { value: 'ReAct', evidence: 'ReAct abstract' }, metric: { value: '未知', evidence: '' } },
  }],
  filled: 1, total: 2, unknown: 1,
}

describe('visible papers and export consistency', () => {
  it('hides excluded papers by default but keeps papers without abstracts', () => {
    expect(visiblePapers(project, 'all').map(item => item.id)).toEqual([read.id, noAbstract.id])
    expect(visiblePapers(project, 'excluded').map(item => item.id)).toEqual([excluded.id])
    expect(visiblePapers(project, 'read').map(item => item.id)).toEqual([read.id])
  })

  it('exports the same filtered paper array as the UI', () => {
    const visible = visiblePapers(project, 'all')
    const csv = papersToCsv(visible)
    const markdown = projectToMarkdown(project, visible)
    expect(csv.split('\n')).toHaveLength(visible.length + 1)
    expect(csv).toContain(read.title)
    expect(csv).toContain(noAbstract.title)
    expect(csv).not.toContain(excluded.title)
    expect(markdown).toContain(read.title)
    expect(markdown).toContain(noAbstract.title)
    expect(markdown).not.toContain(excluded.title)
    expect(markdown).toContain('不相关')
  })

  it('exports only the current matrix and supplied columns', () => {
    const staleMatrix = { ...matrix, columns: [...columns, { key: 'old', label: '旧列' }] }
    expect(matrixToCsv(staleMatrix, columns)).toBe(
      '"论文","方法","指标"\n"已读论文","ReAct","未知"',
    )
  })

  it('renders Markdown headings and fields as plain text, not CSV-quoted cells', () => {
    const markdown = projectToMarkdown(project, visiblePapers(project, 'all'))
    expect(markdown).toContain('# 筛选课题')
    expect(markdown).toContain('## 已读论文')
    expect(markdown).not.toContain('"筛选课题"')
    expect(markdown).not.toContain('"已读论文"')
  })
})

describe('safe cell escaping', () => {
  it('quotes commas, quotes and newlines in CSV cells', () => {
    const input = { ...read, title: 'A "quoted", title', abstract: 'first line\nsecond line' }
    const csv = papersToCsv([input])
    expect(csv).toContain('"A ""quoted"", title"')
    expect(csv).toContain('"first line\nsecond line"')
  })

  it.each(['=1', '+1', '-1', '@SUM'])('neutralizes the spreadsheet formula prefix %s', payload => {
    const injectedPaper = { ...read, title: payload }
    const injectedMatrix = {
      ...matrix,
      rows: [{ ...matrix.rows[0], cells: { ...matrix.rows[0].cells, method: { value: payload, evidence: '' } } }],
    }
    expect(papersToCsv([injectedPaper])).toContain(`"'${payload}"`)
    expect(matrixToCsv(injectedMatrix, columns)).toContain(`"'${payload}"`)
    expect(projectToMarkdown(project, [injectedPaper])).toContain(`'${payload}`)
  })

  it('neutralizes a HYPERLINK formula and escapes its quotes', () => {
    const visible = visiblePapers(project, 'all')
    const csv = papersToCsv([{ ...visible[0], title: '=HYPERLINK("https://invalid.example")' }])
    expect(csv).toContain("'=HYPERLINK")
    expect(csv).toContain('""https://invalid.example""')
  })
})
