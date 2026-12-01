import { describe, expect, it } from 'vitest'
import { buildMindmap, mindmapSvg } from '../functions/core/mindmap'
import type { Paper } from '../functions/core/paper'

function paper(id: string, source: Paper['source'], title: string): Paper {
  return { key: `doi:${id}`, id, title, abstract: 'a', authors: [], year: 2026, doi: `10.1/${id}`, url: `https://example.test/${id}`, source, status: 'unread', exclusionReason: '' }
}

describe('buildMindmap', () => {
  it('groups papers by source and omits empty branches', () => {
    const map = buildMindmap([paper('a', 'arxiv', 'A'), paper('b', 'crossref', 'B'), paper('c', 'arxiv', 'C')], 'RSI')
    expect(map.center).toBe('RSI')
    expect(map.branches.map(b => b.source)).toEqual(['crossref', 'arxiv'])
    expect(map.branches.find(b => b.source === 'arxiv')?.leaves).toHaveLength(2)
  })
  it('falls back to a default center label', () => {
    expect(buildMindmap([], '  ').center).toBe('当前课题')
  })
})

describe('mindmapSvg', () => {
  it('renders center, branch labels and escaped titles', () => {
    const svg = mindmapSvg(buildMindmap([paper('a', 'arxiv', 'A <B> & "C"')], 'RSI'))
    expect(svg).toContain('<svg')
    expect(svg).toContain('arXiv·1')
    expect(svg).toContain('&lt;B&gt;')
    expect(svg).not.toContain('<B>')
  })
  it('fits a narrow rail and retains full titles as tooltips', () => {
    const title = 'A very long paper title that must remain available in the exported SVG'
    const svg = mindmapSvg(buildMindmap([paper('a', 'arxiv', title)], 'RSI'))
    expect(svg).toContain('width="340"')
    expect(svg).toContain(`<title>${title}</title>`)
  })
  it('clips Chinese labels to their available node width while preserving full tooltips', () => {
    const center = '课'.repeat(30)
    const title = '文'.repeat(30)
    const svg = mindmapSvg(buildMindmap([paper('a', 'arxiv', title)], center))
    const centerText = /<text x="170"[^>]*>(.*?)<title>/.exec(svg)?.[1]
    const leafText = /<text x="140"[^>]*>(.*?)<title>/.exec(svg)?.[1]
    expect(centerText).toBe(`${'课'.repeat(12)}…`)
    expect(leafText).toBe(`${'文'.repeat(17)}…`)
    expect(svg).toContain(`<title>${center}</title>`)
    expect(svg).toContain(`<title>${title}</title>`)
  })
  it('is deterministic for the same input', () => {
    const papers = [paper('a', 'arxiv', 'A'), paper('b', 'crossref', 'B')]
    expect(mindmapSvg(buildMindmap(papers, 'X'))).toBe(mindmapSvg(buildMindmap(papers, 'X')))
  })
})
