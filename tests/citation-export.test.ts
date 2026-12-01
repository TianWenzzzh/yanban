import { describe, expect, it } from 'vitest'
import { papersToBibtex, papersToRis } from '../functions/core/export'
import type { Paper } from '../functions/core/paper'

function paper(id: string, overrides: Partial<Paper> = {}): Paper {
  return {
    key: `doi:${id}`, id, title: 'A Study of RSI', abstract: 'abs',
    authors: ['Ada Lovelace', 'Alan Turing'], year: 2026, doi: `10.1/${id}`, url: `https://example.test/${id}`,
    source: 'crossref', status: 'unread', exclusionReason: '', ...overrides,
  }
}

describe('papersToBibtex', () => {
  it('emits one @article per paper with traceable fields', () => {
    const bib = papersToBibtex([paper('a'), paper('b')])
    expect(bib.match(/@article\{/g)).toHaveLength(2)
    expect(bib).toContain('title = {A Study of RSI}')
    expect(bib).toContain('author = {Ada Lovelace and Alan Turing}')
    expect(bib).toContain('year = {2026}')
    expect(bib).toContain('doi = {10.1/a}')
  })
  it('omits missing year/doi without emitting empty braces', () => {
    const bib = papersToBibtex([paper('c', { year: null, doi: null })])
    expect(bib).not.toContain('year =')
    expect(bib).not.toContain('doi =')
  })
})

describe('papersToRis', () => {
  it('emits TY/AU/ER records importable by reference managers', () => {
    const ris = papersToRis([paper('a')])
    expect(ris).toContain('TY  - JOUR')
    expect(ris).toContain('TI  - A Study of RSI')
    expect(ris).toContain('AU  - Ada Lovelace')
    expect(ris).toContain('AU  - Alan Turing')
    expect(ris).toContain('PY  - 2026')
    expect(ris).toContain('ER  - ')
  })

  it('keeps CRLF-bearing single-line fields inside one record', () => {
    const ris = papersToRis([paper('a', {
      doi: '10.1/a\r\nTY  - BOOK\r\nTI  - Injected',
      url: 'https://example.test/a\r\nUR  - https://evil.test',
      source: 'crossref\r\nN1  - Injected note' as Paper['source'],
    })])
    expect(ris.match(/^TY  - /gm)).toHaveLength(1)
    expect(ris.match(/^ER  - /gm)).toHaveLength(1)
    expect(ris.match(/^TY  - BOOK/gm)).toBeNull()
    expect(ris.match(/^TI  - Injected/gm)).toBeNull()
    expect(ris).toContain('DO  - 10.1/a TY  - BOOK TI  - Injected')
  })
})
