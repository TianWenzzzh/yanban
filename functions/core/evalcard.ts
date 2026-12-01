import type { Paper } from './paper.ts'

/** One row of the evaluation card: value + where it came from + how much to trust it.
 *  Missing data is always 「未知」 (or 「未验证」 for silent sources), never an invented number. */
export type EvalDimension = {
  key: string
  label: string
  value: string
  provenance: 'openalex' | 'crossref' | 'arxiv' | 'derived' | 'none'
  confidence: 'official' | 'derived' | 'unverified'
  note?: string
}

const UNKNOWN = '未知'

/** Comparison/recommendation/citation gate: a retraction notice counts as retraction. */
export function isRetractedOrUpdated(paper: Pick<Paper, 'retracted' | 'retractionNotice'>): boolean {
  return paper.retracted === true || (paper.retractionNotice ?? null) !== null
}

export function buildEvalCard(paper: Paper, spanGrade?: string): EvalDimension[] {
  const card: EvalDimension[] = []
  const push = (d: EvalDimension) => card.push(d)

  const designSource = paper.designs && paper.designs.length > 0 ? paper.designs.join('／') : null
  if (designSource !== null && spanGrade !== undefined && spanGrade !== 'unstated') {
    const conservative = /randomized|\bRCT\b/i.test(designSource) && spanGrade !== 'high' ? spanGrade : designSource
    push({
      key: 'design', label: '研究设计', value: `${conservative}（源标注）· span 分级 ${spanGrade}`,
      provenance: 'openalex', confidence: 'official', note: '双源不一致时取更保守者',
    })
  } else if (designSource !== null) {
    push({ key: 'design', label: '研究设计', value: designSource, provenance: 'openalex', confidence: 'official' })
  } else if (spanGrade !== undefined && spanGrade !== 'unstated') {
    push({ key: 'design', label: '研究设计', value: spanGrade, provenance: 'derived', confidence: 'derived', note: '仅由所引 span 设计词派生' })
  } else {
    push({ key: 'design', label: '研究设计', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })
  }

  if (paper.retracted === true) {
    push({ key: 'retraction', label: '撤稿状态', value: '已撤稿', provenance: paper.source === 'crossref' ? 'crossref' : 'openalex', confidence: 'official' })
  } else if ((paper.retractionNotice ?? null) !== null) {
    push({ key: 'retraction', label: '撤稿状态', value: `有撤稿/更正通知 ${paper.retractionNotice}`, provenance: 'crossref', confidence: 'official' })
  } else if (paper.retracted === false) {
    push({ key: 'retraction', label: '撤稿状态', value: '源报告未撤稿', provenance: 'openalex', confidence: 'official', note: 'OpenAlex 每日读 Retraction Watch' })
  } else {
    push({ key: 'retraction', label: '撤稿状态', value: '未验证（源未报告）', provenance: 'none', confidence: 'unverified', note: '未验证≠干净' })
  }

  if (paper.citedBy !== undefined) {
    const caliber = paper.source === 'crossref' ? 'Crossref is-referenced-by-count' : 'OpenAlex cited_by_count'
    push({ key: 'cited-by', label: '被引', value: `${paper.citedBy}（${caliber}）`, provenance: paper.source === 'crossref' ? 'crossref' : 'openalex', confidence: 'official' })
  } else {
    push({ key: 'cited-by', label: '被引', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })
  }

  if (paper.fwci !== undefined && paper.fwci !== null) {
    push({ key: 'fwci', label: '领域归一引用影响', value: paper.fwci.toFixed(2), provenance: 'openalex', confidence: 'official', note: 'OpenAlex 夜更·领域归一；1.0 为世界均值' })
  } else {
    push({ key: 'fwci', label: '领域归一引用影响', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })
  }

  if (paper.percentile !== undefined && paper.percentile !== null) {
    push({ key: 'percentile', label: '引用百分位', value: `${Math.round(paper.percentile * 100)}%`, provenance: 'openalex', confidence: 'official', note: 'OpenAlex 夜更·同领域同年' })
  } else {
    push({ key: 'percentile', label: '引用百分位', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })
  }

  if (paper.citesByYear && paper.citesByYear.length > 0) {
    push({
      key: 'trend', label: '被引趋势', value: paper.citesByYear.map(y => `${y.year}:${y.count}`).join(' '),
      provenance: 'openalex', confidence: 'official',
    })
  } else {
    push({ key: 'trend', label: '被引趋势', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })
  }

  push(paper.venue
    ? { key: 'venue', label: '发表载体', value: paper.venue, provenance: 'openalex', confidence: 'official' }
    : { key: 'venue', label: '发表载体', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })
  push(paper.type
    ? { key: 'type', label: '文献类型', value: paper.type, provenance: paper.source === 'crossref' ? 'crossref' : 'openalex', confidence: 'official' }
    : { key: 'type', label: '文献类型', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })
  push(paper.oa !== undefined
    ? { key: 'oa', label: '开放获取', value: paper.oa ? 'OA' : '非 OA', provenance: 'openalex', confidence: 'official' }
    : { key: 'oa', label: '开放获取', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })
  push(paper.publisher
    ? { key: 'publisher', label: '出版方', value: paper.publisher, provenance: 'crossref', confidence: 'official' }
    : { key: 'publisher', label: '出版方', value: UNKNOWN, provenance: 'none', confidence: 'unverified' })

  push({
    key: 'journal-metrics', label: '期刊 IF/分区/预警/录用率', value: UNKNOWN, provenance: 'none', confidence: 'unverified',
    note: 'JCR 订阅无开放 API；中科院分区表 2026-09-30 已关停；LetPub 录用率为网友经验（PLoS ONE 88% vs PLOS 官方 30.74%），仅供外链人工核',
  })
  return card
}