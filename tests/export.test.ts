import { describe, expect, it } from 'vitest'
import type { ComparisonMatrix } from '../functions/core/matrix'
import type { Paper, PaperStatus } from '../functions/core/paper'
import { createProject } from '../functions/core/project'
import { matrixToCsv, papersToCsv, projectToMarkdown, visiblePapers, projectToPackage, parseProjectPackage, annotationsToJson } from '../functions/core/export'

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

describe('B1 export evidence span', () => {
  it('prints a recomputable original-abstract span for accepted evidence', () => {
    const md = projectToMarkdown(project, [read], { matrix, papers: [read] })
    expect(md).toContain('证据区间：摘要第 0–14 字符')
    expect(read.abstract.slice(0, 14)).toBe('ReAct abstract')
  })

  it('omits the span line for unknown cells', () => {
    const md = projectToMarkdown(project, [read], { matrix, papers: [read] })
    const metricSection = md.split('- 指标：')[1] ?? ''
    expect(metricSection).not.toContain('证据区间')
  })
})

describe('B3 project package round-trip', () => {
  it('exports a hashed package and re-imports to the same project state', async () => {
    const text = await projectToPackage(project, [read], { matrix, papers: [read] })
    const parsed = await parseProjectPackage(text)
    expect(parsed.project.title).toBe(project.title)
    expect(parsed.papers.map(p => p.id)).toEqual([read.id])
    expect(parsed.comparison?.matrix.filled).toBe(1)
  })

  it('rejects a tampered payload byte (hash mismatch)', async () => {
    const text = await projectToPackage(project, [read], null)
    const obj = JSON.parse(text)
    obj.payload.project.title = 'evil'
    await expect(parseProjectPackage(JSON.stringify(obj))).rejects.toThrow(/hash/)
  })

  it('rejects wrong kind or missing schemaVersion', async () => {
    await expect(parseProjectPackage(JSON.stringify({ kind: 'other', schemaVersion: 1 }))).rejects.toThrow(/kind|schema/)
    await expect(parseProjectPackage(JSON.stringify({ kind: 'yanban-project-package' }))).rejects.toThrow(/schema/)
  })

  it('rejects non-JSON input', async () => {
    await expect(parseProjectPackage('not json')).rejects.toThrow()
  })

  it('rejects hash-valid packages whose project/papers/comparison shape is invalid', async () => {
    const badProject = await projectToPackage({} as never, [read], null)
    const badPapers = await projectToPackage(project, 'not-an-array' as never, null)
    const badComparison = await projectToPackage(project, [read], 42 as never)
    await expect(parseProjectPackage(badProject)).rejects.toThrow(/shape/)
    await expect(parseProjectPackage(badPapers)).rejects.toThrow(/shape/)
    await expect(parseProjectPackage(badComparison)).rejects.toThrow(/shape/)
  })
})

describe('B2 annotation span export', () => {
  it('anchors each annotation to its original-abstract sentence span', () => {
    const annotated = { ...project, annotations: { [read.key]: { 0: '我的批注' } }, annotationCats: { [read.key]: { 0: 'method' } } }
    const out = JSON.parse(annotationsToJson(annotated))
    expect(out[read.key]['0']).toEqual({ note: '我的批注', category: 'method', spanStart: 0, spanEnd: 14 })
  })

  it('leaves span null when the sentence index cannot be located', () => {
    const annotated = { ...project, annotations: { [read.key]: { 5: '越界句' } } }
    const out = JSON.parse(annotationsToJson(annotated))
    expect(out[read.key]['5'].spanStart).toBeNull()
    expect(out[read.key]['5'].spanEnd).toBeNull()
  })
})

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

  it('revalidates cells against papers when papers are supplied, matching Markdown honesty', () => {
    const unvalidated: ComparisonMatrix = {
      ...matrix,
      rows: [{ ...matrix.rows[0], cells: { ...matrix.rows[0].cells, method: { value: 'fabricated claim', evidence: 'not in the abstract' } } }],
    }
    const csv = matrixToCsv(unvalidated, columns, [read])
    expect(csv).toContain('"未知"')
    expect(csv).not.toContain('fabricated claim')
  })

  it('renders Markdown headings and fields as plain text, not CSV-quoted cells', () => {
    const markdown = projectToMarkdown(project, visiblePapers(project, 'all'))
    expect(markdown).toContain('# 筛选课题')
    expect(markdown).toContain('## 已读论文')
    expect(markdown).not.toContain('"筛选课题"')
    expect(markdown).not.toContain('"已读论文"')
  })
})

describe('project Markdown comparison evidence', () => {
  it('exports the displayed columns and binds each quote to its paper ID even when the library is filtered', () => {
    const first = { ...read, source: 'crossref' as const, doi: '10.1234/first' }
    const second = { ...paper('同名', 'favorite', 'A different abstract.'), title: first.title, source: 'openalex' as const }
    const current: ComparisonMatrix = {
      ...matrix,
      columns: [columns[1], columns[0]],
      rows: [
        { ...matrix.rows[0], cells: { ...matrix.rows[0].cells, old: { value: '已移除列的值', evidence: first.abstract } } },
        { id: second.id, title: second.title, cells: { method: { value: '使用其他方法', evidence: second.abstract } } },
      ],
    }
    const markdown = projectToMarkdown(project, [], { matrix: current, papers: [second, first] })
    const appendix = markdown.split('## 当前比较的证据\n')[1]
    expect(appendix).toBeDefined()
    const [firstRow, secondRow] = appendix.split('### 已读论文\n').slice(1)
    expect(firstRow).toContain('- 来源：crossref\n- 文献 ID：已读\n- DOI：10.1234/first\n- 链接：https://arxiv.org/abs/已读')
    expect(firstRow).toContain('- 指标：未知\n- 方法：ReAct\n  - 摘要引句：ReAct abstract')
    expect(secondRow).toContain('- 来源：openalex\n- 文献 ID：同名')
    expect(secondRow).toContain('- 方法：使用其他方法\n  - 摘要引句：A different abstract.')
    expect(secondRow).not.toContain('ReAct abstract')
    expect(appendix).not.toContain('已移除列的值')
  })

  it('marks title-only and unsupported cells as unknown instead of attaching a misleading quote', () => {
    const current: ComparisonMatrix = {
      ...matrix,
      rows: [{
        ...matrix.rows[0],
        cells: {
          method: { value: '标题推断值', evidence: read.title },
          metric: { value: '提高 99%', evidence: 'ReAct abstract' },
        },
      }],
    }
    const markdown = projectToMarkdown(project, [], { matrix: current, papers: [read] })
    expect(markdown).toContain('- 方法：未知\n- 指标：未知')
    expect(markdown).not.toMatch(/摘要引句|标题推断值|提高 99%/)
  })

  it('uses the source span when whitespace differs and keeps Markdown syntax literal', () => {
    const source = { ...read, abstract: 'ReAct  uses [memory] and <notes>.' }
    const current: ComparisonMatrix = {
      ...matrix,
      rows: [{
        ...matrix.rows[0],
        cells: { method: { value: 'ReAct', evidence: 'ReAct uses [memory] and <notes>.' } },
      }],
    }
    const markdown = projectToMarkdown(project, [], { matrix: current, papers: [source] })
    expect(markdown).toContain('  - 摘要引句：ReAct  uses \\[memory\\] and \\<notes\\>.')
  })

  it.each([['LF', '\n'], ['CRLF', '\r\n']])('preserves %s inside a multiline abstract quote', (_name, newline) => {
    const source = { ...read, abstract: `ReAct uses memory.${newline}${newline}It records a trace.` }
    const current: ComparisonMatrix = {
      ...matrix,
      rows: [{
        ...matrix.rows[0],
        cells: { method: { value: 'ReAct', evidence: 'ReAct uses memory. It records a trace.' } },
      }],
    }
    const markdown = projectToMarkdown(project, [], { matrix: current, papers: [source] })
    expect(markdown).toContain(`  - 摘要引句：\n\n        ReAct uses memory.${newline}        ${newline}        It records a trace.\n  - 证据区间：摘要第 0–${source.abstract.length} 字符（slice 可复算）\n- 指标：未知`)
  })

  it('keeps numbered and bulleted column labels at the same list level as other cells', () => {
    const current: ComparisonMatrix = {
      ...matrix,
      columns: [{ key: 'method', label: '1. 方法' }, { key: 'metric', label: '+ 指标' }],
    }
    const markdown = projectToMarkdown(project, [], { matrix: current, papers: [read] })
    expect(markdown).toContain('- 1\\. 方法：ReAct\n  - 摘要引句：ReAct abstract\n  - 证据区间：摘要第 0–14 字符（slice 可复算）\n- \\+ 指标：未知')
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
