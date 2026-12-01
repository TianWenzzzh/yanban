import { createHash } from 'node:crypto'
import { cellAttribution, extendedCellAttribution, macroPrecision } from '../functions/core/attribution.ts'
import { DEFAULT_COLUMNS } from '../functions/core/project.ts'

const UNKNOWN = '未知'
const normalize = value => value.replace(/\s+/g, ' ').trim()

export function frozenInputSha256(input) {
  return createHash('sha256').update(JSON.stringify(input)).digest('hex')
}

export function validateFrozenInput(input) {
  const errors = []
  if (typeof input?.query !== 'string' || input.query.trim() === '') errors.push('query is blank')
  if (!Array.isArray(input?.papers) || input.papers.length !== 4) errors.push('frozen input must contain exactly four papers')
  const papers = Array.isArray(input?.papers) ? input.papers : []
  const ids = papers.map(paper => paper?.id)
  if (new Set(ids).size !== ids.length) errors.push('paper ids must be unique')
  for (const [index, paper] of papers.entries()) {
    if (typeof paper?.id !== 'string' || paper.id.trim() === '') errors.push(`paper ${index + 1} has no id`)
    if (typeof paper?.title !== 'string' || paper.title.trim() === '') errors.push(`paper ${index + 1} has no title`)
    if (typeof paper?.abstract !== 'string' || paper.abstract.trim() === '') errors.push(`paper ${index + 1} has no abstract`)
  }
  if (JSON.stringify(input?.columns) !== JSON.stringify(DEFAULT_COLUMNS)) errors.push('columns must match DEFAULT_COLUMNS exactly')
  return { pass: errors.length === 0, errors }
}

export function auditMatrix(matrix, papers, columns) {
  const errors = []
  const paperMap = new Map(papers.map(paper => [paper.id, paper]))
  const columnKeys = columns.map(column => column.key)
  const cells = []
  let countFilled = 0
  let countUnknown = 0
  let countTotal = 0

  if (!Array.isArray(matrix?.rows) || matrix.rows.length !== papers.length) errors.push('matrix row count does not match frozen papers')
  for (const [rowIndex, row] of (matrix?.rows ?? []).entries()) {
    const paper = paperMap.get(row?.id)
    if (!paper) {
      errors.push(`row ${rowIndex + 1} has unknown paper id`)
      continue
    }
    if (row.title !== paper.title) errors.push(`row ${rowIndex + 1} title does not match frozen input`)
    const keys = Object.keys(row.cells ?? {}).sort()
    if (JSON.stringify(keys) !== JSON.stringify([...columnKeys].sort())) errors.push(`row ${rowIndex + 1} cell keys do not match columns`)
    for (const column of columns) {
      const cell = row.cells?.[column.key]
      countTotal += 1
      if (!cell || typeof cell.value !== 'string' || typeof cell.evidence !== 'string') {
        errors.push(`${paper.id}/${column.key} has invalid cell shape`)
        continue
      }
      const isUnknown = cell.value === UNKNOWN
      if (isUnknown) {
        countUnknown += 1
        if (cell.evidence !== '') errors.push(`${paper.id}/${column.key} unknown cell must have empty evidence`)
        cells.push({ id: paper.id, column: column.key, value: cell.value, evidence: cell.evidence, unknown: true, contiguous: false, attribution: null, extended: [] })
        continue
      }
      countFilled += 1
      if (cell.value.trim() === '') errors.push(`${paper.id}/${column.key} filled cell has blank value`)
      const evidence = normalize(cell.evidence)
      const abstract = normalize(paper.abstract)
      const contiguous = evidence !== '' && abstract.includes(evidence)
      if (!contiguous) errors.push(`${paper.id}/${column.key} evidence is not a contiguous abstract substring`)
      const attribution = cellAttribution(cell, paper.abstract)
      const extended = extendedCellAttribution(cell, paper.abstract)
      if (attribution.pSpan !== 1) errors.push(`${paper.id}/${column.key} attribution macroP is below 1`)
      if (extended.some(token => token.state === 'missing')) errors.push(`${paper.id}/${column.key} extended guard has missing token`)
      cells.push({ id: paper.id, column: column.key, value: cell.value, evidence: cell.evidence, unknown: false, contiguous, attribution, extended })
    }
  }

  if (matrix?.filled !== countFilled) errors.push('matrix filled count does not match audited cells')
  if (matrix?.unknown !== countUnknown) errors.push('matrix unknown count does not match audited cells')
  if (matrix?.total !== countTotal) errors.push('matrix total count does not match audited cells')
  const filled = cells.filter(cell => !cell.unknown)
  return {
    pass: errors.length === 0,
    errors,
    filled: countFilled,
    unknown: countUnknown,
    total: countTotal,
    macroPSpan: macroPrecision(filled.map(cell => cell.attribution)),
    extendedMissing: filled.reduce((sum, cell) => sum + cell.extended.filter(token => token.state === 'missing').length, 0),
    cells,
  }
}

export function expectedModelCalls(arm, unknown) {
  if (arm === 'A') return 1
  if (arm === 'B') return unknown > 0 ? 2 : 1
  throw new Error(`unknown arm: ${arm}`)
}

export function summarizeRounds(rounds) {
  const errors = []
  const byArm = { A: [], B: [] }
  const seen = new Set()
  for (const round of rounds) {
    if (!['A', 'B'].includes(round.arm) || ![1, 2].includes(round.round)) errors.push('invalid arm or round')
    const key = `${round.arm}${round.round}`
    if (seen.has(key)) errors.push(`duplicate round ${key}`)
    seen.add(key)
    if (!Number.isInteger(round.filled) || !Number.isInteger(round.total) || round.total <= 0 || round.filled < 0 || round.filled > round.total) errors.push(`invalid counts for ${key}`)
    byArm[round.arm]?.push(round)
  }
  for (const arm of ['A', 'B']) {
    if (byArm[arm].length !== 2 || new Set(byArm[arm].map(round => round.round)).size !== 2) errors.push(`arm ${arm} does not have exactly rounds 1 and 2`)
  }
  const totals = rounds.map(round => round.total)
  if (totals.length > 0 && new Set(totals).size !== 1) errors.push('all rounds must use the same total cell count')
  const complete = errors.length === 0
  const macro = arm => complete ? byArm[arm].reduce((sum, round) => sum + round.filled / round.total, 0) / 2 : null
  const macroA = macro('A')
  const macroB = macro('B')
  const delta = complete ? macroB - macroA : null
  return {
    complete,
    errors,
    rounds,
    macroA,
    macroB,
    delta,
    p2: complete && delta >= 1 / 16 - Number.EPSILON && macroB >= macroA * 0.8,
  }
}

export function auditCost(rounds) {
  const errors = []
  const details = rounds.map(round => {
    const expected = expectedModelCalls(round.arm, round.unknown)
    const quotaDelta = round.quotaBefore - round.quotaAfter
    if (round.modelCalls !== expected) errors.push(`${round.arm}${round.round} model calls ${round.modelCalls} != expected ${expected}`)
    if (quotaDelta !== round.modelCalls) errors.push(`${round.arm}${round.round} quota decrement ${quotaDelta} != model calls ${round.modelCalls}`)
    return { ...round, expectedModelCalls: expected, quotaDelta }
  })
  return { pass: errors.length === 0, errors, rounds: details }
}
