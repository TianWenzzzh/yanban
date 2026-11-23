import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { MAX_COMPARE_PAPERS } from '../functions/shared/config/limits'
import { rankCitations, selectCitationsToAdd, type CitationWork } from '../functions/core/citations'

const read = (relative: string) => readFileSync(fileURLToPath(new URL(relative, import.meta.url)), 'utf8')

function work(overrides: Partial<CitationWork> = {}): CitationWork {
  return {
    id: 'W1', title: 'Work One', citedByCount: 10, year: 2020,
    doi: null, url: 'https://openalex.org/W1', ...overrides,
  }
}

describe('T17 W1 citation ranking: referenced_works sorted by cited_by_count', () => {
  it('sorts descending by cited_by_count', () => {
    const ranked = rankCitations([
      work({ id: 'Wlow', title: 'Low', citedByCount: 3 }),
      work({ id: 'Whigh', title: 'High', citedByCount: 900 }),
      work({ id: 'Wmid', title: 'Mid', citedByCount: 40 }),
    ])
    expect(ranked.map(w => w.id)).toEqual(['Whigh', 'Wmid', 'Wlow'])
  })

  it('dedupes by id, keeping the highest cited_by_count', () => {
    const ranked = rankCitations([
      work({ id: 'Wdup', title: 'Dup', citedByCount: 5 }),
      work({ id: 'Wdup', title: 'Dup', citedByCount: 50 }),
      work({ id: 'Wother', title: 'Other', citedByCount: 20 }),
    ])
    expect(ranked.map(w => w.id)).toEqual(['Wdup', 'Wother'])
    expect(ranked[0].citedByCount).toBe(50)
  })

  it('drops records with no id or no title', () => {
    const ranked = rankCitations([
      work({ id: '', title: 'No id' }),
      work({ id: 'Wblank', title: '   ' }),
      work({ id: 'Wok', title: 'Kept' }),
    ])
    expect(ranked.map(w => w.id)).toEqual(['Wok'])
  })

  it('drops retracted works so they can never be added to a comparison', () => {
    const ranked = rankCitations([
      work({ id: 'Wretracted', title: 'Retracted', citedByCount: 9999, retracted: true }),
      work({ id: 'Wclean', title: 'Clean', citedByCount: 1 }),
    ])
    expect(ranked.map(w => w.id)).toEqual(['Wclean'])
  })

  it('breaks ties deterministically by title', () => {
    const ranked = rankCitations([
      work({ id: 'Wb', title: 'Beta', citedByCount: 7 }),
      work({ id: 'Wa', title: 'Alpha', citedByCount: 7 }),
    ])
    expect(ranked.map(w => w.title)).toEqual(['Alpha', 'Beta'])
  })

  it('normalizes a negative or non-finite count to zero', () => {
    const ranked = rankCitations([
      work({ id: 'Wneg', title: 'Neg', citedByCount: -5 }),
      work({ id: 'Wnan', title: 'Nan', citedByCount: Number.NaN }),
    ])
    expect(ranked.every(w => w.citedByCount === 0)).toBe(true)
  })

  it('negative control: an unsorted input must not survive in input order', () => {
    // The plant is a deliberately ascending input. If the sort is removed the output keeps
    // input order and this assertion fires — the mutation arm for the ranking rule.
    const input = [
      work({ id: 'W1', title: 'A', citedByCount: 1 }),
      work({ id: 'W2', title: 'B', citedByCount: 2 }),
      work({ id: 'W3', title: 'C', citedByCount: 3 }),
    ]
    const ranked = rankCitations(input)
    expect(ranked.map(w => w.id)).not.toEqual(input.map(w => w.id))
    expect(ranked.map(w => w.citedByCount)).toEqual([3, 2, 1])
  })
})

describe('T17 W1 add-to-compare cap: never exceed the contract maximum', () => {
  const six = [1, 2, 3, 4, 5, 6].map(n => work({ id: `W${n}`, title: `Work ${n}`, citedByCount: 100 - n }))

  it('caps the added set at MAX_COMPARE_PAPERS when nothing is selected', () => {
    const added = selectCitationsToAdd(six, [], 0)
    expect(added).toHaveLength(MAX_COMPARE_PAPERS)
    expect(added.map(w => w.id)).toEqual(['W1', 'W2', 'W3', 'W4'])
  })

  it('only fills the remaining slots when some papers are already selected', () => {
    const added = selectCitationsToAdd(six, ['W1', 'W2'], 2)
    expect(added).toHaveLength(MAX_COMPARE_PAPERS - 2)
    expect(added.map(w => w.id)).toEqual(['W3', 'W4'])
  })

  it('skips ids that are already selected', () => {
    const added = selectCitationsToAdd(six, ['W1'], 1)
    expect(added.some(w => w.id === 'W1')).toBe(false)
    expect(added.map(w => w.id)).toEqual(['W2', 'W3', 'W4'])
  })

  it('returns nothing once the selection is full', () => {
    expect(selectCitationsToAdd(six, ['W1', 'W2', 'W3', 'W4'], MAX_COMPARE_PAPERS)).toEqual([])
  })

  it('negative control: a longer ranked list must not overflow the cap', () => {
    // If the slot break is removed the whole list is returned and this assertion fires.
    const added = selectCitationsToAdd(six, [], 0)
    expect(added.length).toBeLessThanOrEqual(MAX_COMPARE_PAPERS)
    expect(added.length).not.toBe(six.length)
  })

  it('imports the cap from the single source and never redeclares it', () => {
    expect(MAX_COMPARE_PAPERS).toBe(4)
    const source = read('../functions/core/citations.ts')
    expect(source).toMatch(/import \{ MAX_COMPARE_PAPERS \} from '\.\.\/shared\/config\/limits\.ts'/)
    expect(source).not.toMatch(/const MAX_COMPARE_PAPERS\s*=\s*\d/)
    expect(source).not.toMatch(/const MAX_SELECTED\s*=\s*\d/)
  })
})