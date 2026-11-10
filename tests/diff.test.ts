import { describe, expect, it } from 'vitest'
import { applyCheck } from '../functions/core/diff'
import { createProject } from '../functions/core/project'
import { paperKey, type Paper } from '../functions/core/paper'

const paper = (id: string): Paper => ({
  key: '', id, title: `Paper ${id}`, abstract: 'abstract', authors: [], year: 2026,
  doi: null, url: `https://arxiv.org/abs/${id}`, source: 'arxiv', status: 'unread', exclusionReason: '',
})

describe('visit diff', () => {
  it('marks every scanned key seen, including papers beyond the display limit', () => {
    const project = createProject('topic')
    const found = [paper('1'), paper('2'), paper('3')]
    const first = applyCheck(project, found, '2026-11-06T00:00:00Z', [])
    const second = applyCheck(first.project, found, '2026-11-07T00:00:00Z', [])
    expect(first.newTotal).toBe(3)
    expect(second.newTotal).toBe(0)
    expect(second.project.lastCheckedAt).toBe('2026-11-07T00:00:00Z')
  })

  it('does not report an excluded paper again', () => {
    const project = createProject('topic')
    const excluded = { ...paper('1'), status: 'excluded' as const, exclusionReason: '不相关' }
    const result = applyCheck(project, [excluded], '2026-11-06T00:00:00Z', [])
    expect(result.fresh).toEqual([])
    expect(result.project.papers[0].exclusionReason).toBe('不相关')
  })
})
