import { describe, expect, test } from 'vitest'
import { packSurveyProse, type RawSurveySentence } from '../functions/core/survey.ts'
import type { Paper } from '../functions/core/paper.ts'

const paper = (id: string, title: string, abstract: string): Paper => ({
  key: `doi:10.x/${id}`, id, title, abstract, authors: [], year: 2024,
  doi: `10.x/${id}`, url: `https://doi.org/10.x/${id}`, source: 'crossref',
  status: 'unread', exclusionReason: '',
})
const p1 = paper('p1', 'Paper one', 'We use Method A on 1000 samples and report 25% accuracy.')

describe('survey prose: every sentence is evidence-grounded or explicitly speculation', () => {
  test('a sentence with a contiguous abstract span is evidence', () => {
    const raw: RawSurveySentence[] = [{ text: '方法 A 在千样本上报告 25% 准确率。', support: [{ paperId: 'p1', span: 'Method A on 1000 samples and report 25% accuracy' }] }]
    const [s] = packSurveyProse(raw, [p1])
    expect(s.status).toBe('evidence')
    expect(s.support).toHaveLength(1)
  })

  test('a sentence whose span is fabricated is demoted to speculation and the span dropped', () => {
    const raw: RawSurveySentence[] = [{ text: '方法 A 达到 99% 准确率。', support: [{ paperId: 'p1', span: '99% accuracy on unlimited samples' }] }]
    const [s] = packSurveyProse(raw, [p1])
    expect(s.status).toBe('speculation')
    expect(s.support).toEqual([])
  })

  test('a sentence with no support is speculation', () => {
    const [s] = packSurveyProse([{ text: '该领域未来将走向统一框架。', support: [] }], [p1])
    expect(s.status).toBe('speculation')
  })

  test('a numeric claim unsupported by the cited span is speculation even when the span exists', () => {
    const p = paper('p2', 'Paper two', 'The accuracy improves over time.')
    const raw: RawSurveySentence[] = [{ text: 'Method A fails by 90 percent on Secret Dataset X.', support: [{ paperId: 'p2', span: 'accuracy improves' }] }]
    const [s] = packSurveyProse(raw, [p])
    expect(s.status).toBe('speculation')
    expect(s.support).toEqual([])
  })

  test('a negation absent from the cited span is speculation', () => {
    const p = paper('p3', 'Paper three', 'We use a baseline.')
    const raw: RawSurveySentence[] = [{ text: '该技术完全无法复现。', support: [{ paperId: 'p3', span: 'baseline' }] }]
    const [s] = packSurveyProse(raw, [p])
    expect(s.status).toBe('speculation')
  })
})