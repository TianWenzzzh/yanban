import { describe, expect, test } from 'vitest'
import { packCanvasInsight, packCanvasAnswer } from '../functions/core/canvas-ai.ts'
import type { Paper } from '../functions/core/paper.ts'

const paper = (abstract: string): Paper => ({
  key: 'doi:10.x/p1', id: 'p1', title: 'Paper one', abstract, authors: [], year: 2024,
  doi: '10.x/p1', url: 'https://doi.org/10.x/p1', source: 'crossref',
  status: 'unread', exclusionReason: '',
})
const p1 = paper('We use Method A on 1000 samples and report 25% accuracy.')

describe('canvas insight: every point is evidence-grounded or explicitly speculation', () => {
  test('a point with a contiguous abstract span is evidence', () => {
    const result = packCanvasInsight({ tldr: '概括', points: [{ label: '方法', text: '使用 Method A。', span: 'Method A on 1000 samples' }] }, p1)
    expect(result.points[0].status).toBe('evidence')
    expect(result.points[0].span).toBe('Method A on 1000 samples')
  })

  test('a fabricated span is demoted to speculation and dropped', () => {
    const result = packCanvasInsight({ points: [{ label: '结果', text: '达到 99%。', span: '99% accuracy on unlimited samples' }] }, p1)
    expect(result.points[0].status).toBe('speculation')
    expect(result.points[0].span).toBe('')
    expect(result.notices.length).toBeGreaterThan(0)
  })

  test('an empty span is speculation', () => {
    const result = packCanvasInsight({ points: [{ label: '贡献', text: '开创性框架。', span: '' }] }, p1)
    expect(result.points[0].status).toBe('speculation')
  })

  test('an unknown label falls back to 要点 and empty text is skipped', () => {
    const result = packCanvasInsight({ points: [{ label: '瞎编', text: 'x', span: '' }, { text: '', span: '' }] }, p1)
    expect(result.points).toHaveLength(1)
    expect(result.points[0].label).toBe('要点')
  })
})

describe('canvas Q&A: honest unknown when the abstract does not cover the question', () => {
  test('a supported answer is evidence', () => {
    const result = packCanvasAnswer({ answer: 'Method A。', span: 'We use Method A', covered: true }, p1)
    expect(result.status).toBe('evidence')
    expect(result.span).toBe('We use Method A')
  })

  test('covered=false forces unknown', () => {
    const result = packCanvasAnswer({ answer: '某种外部知识。', span: '', covered: false }, p1)
    expect(result.status).toBe('unknown')
    expect(result.answer).toBe('')
  })

  test('a fabricated span without coverage claim is speculation', () => {
    const result = packCanvasAnswer({ answer: '推断。', span: 'not in the abstract at all', covered: true }, p1)
    expect(result.status).toBe('speculation')
    expect(result.span).toBe('')
  })

  test('a negation absent from the cited span is speculation, not evidence', () => {
    const p = paper('We use a baseline.')
    const result = packCanvasAnswer({ answer: '该技术完全无法复现。', span: 'baseline', covered: true }, p)
    expect(result.status).toBe('speculation')
    expect(result.span).toBe('')
  })

  test('a numeric claim absent from the cited span is speculation, not evidence', () => {
    const p = paper('We use a baseline.')
    const result = packCanvasAnswer({ answer: '准确率达到99%。', span: 'baseline', covered: true }, p)
    expect(result.status).toBe('speculation')
  })
})