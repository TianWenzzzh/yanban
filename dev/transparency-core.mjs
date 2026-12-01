/**
 * Pure helpers for the transparency payload (the evidence page the forum post links to).
 *
 * Why these are pure and separate: the fill-rate table must be the COMPLETE set of measured rounds,
 * every row must carry the evidence path it was read from, and the reported range must be DERIVED
 * from those rows — never a hand-typed literal that can drift away from the table it sits above.
 * Keeping the logic here (no I/O) lets the unit tests drive it with a synthetic corpus.
 */

export const SAMPLE_KIND = '示例快照'
export const MEASURED_KIND = '真实比较'
export const RECEIPT_RE = /填入\s*(\d+)\s*\/\s*(\d+)\s*格[，,]?\s*未知\s*(\d+)\s*格/g

const pct = rate => `${(rate * 100).toFixed(1)}%`

function parsedValue(source) {
  if (source.value !== undefined) return source.value
  const text = source.text ?? ''
  if (!text.trimStart().startsWith('{')) return null
  try { return JSON.parse(text) } catch { throw new Error(`invalid transparency JSON: ${source.path ?? '<memory>'}`) }
}

function explicitKind(owner) {
  if (owner?.kind === SAMPLE_KIND || owner?.mode === 'sample' || owner?.name === 'sample-flow') return SAMPLE_KIND
  if (owner?.kind === MEASURED_KIND || owner?.mode === 'live' || ['live-compare', 'compare-evidence'].includes(owner?.name) || owner?.id === 'T3-compare') return MEASURED_KIND
  return undefined
}

function receiptKind(owner, fallback, path) {
  const kind = explicitKind(owner) ?? fallback
  if (kind === SAMPLE_KIND || kind === MEASURED_KIND) return kind
  throw new Error(`transparency receipt has no authoritative mode/kind: ${path}`)
}

function receiptTexts(value) {
  if (typeof value === 'string') return [value]
  return Array.isArray(value) ? value.filter(item => typeof item === 'string') : []
}

function roundIdentity(owner, location, compareSection) {
  for (const field of ['roundId', 'id']) {
    if (typeof owner?.[field] === 'string' && owner[field]) return owner[field]
  }
  if (compareSection || ['live-compare', 'compare-evidence'].includes(owner?.name)) return 'compare'
  if (owner?.name === 'sample-flow') return owner.name
  const arrayPosition = /\.(rounds|steps|tasks)\.(\d+)$/.exec(location)
  return arrayPosition ? `${arrayPosition[1]}:${arrayPosition[2]}` : location
}

function receiptEntries(source) {
  const value = parsedValue(source)
  const path = source.path ?? '<memory>'
  if (value === null) return [{
    text: source.text ?? '',
    kind: receiptKind(source, undefined, path),
    roundId: '$',
    receiptLocation: '$',
  }]
  const entries = []
  const walk = (owner, location, fallback, compareSection = false) => {
    if (Array.isArray(owner)) {
      for (const [position, child] of owner.entries()) walk(child, `${location}.${position}`, fallback, compareSection)
      return
    }
    if (!owner || typeof owner !== 'object') return
    const inheritedKind = explicitKind(owner) ?? (compareSection ? MEASURED_KIND : fallback)
    for (const field of ['receipt', 'sampleMatrix']) {
      const texts = receiptTexts(owner[field])
      if (texts.length === 0) continue
      const kind = field === 'sampleMatrix' ? SAMPLE_KIND : receiptKind(owner, inheritedKind, path)
      for (const [position, text] of texts.entries()) {
        entries.push({
          text,
          kind,
          roundId: roundIdentity(owner, location, compareSection),
          receiptLocation: `${location}.${field}[${position}]`,
        })
      }
    }
    for (const [key, child] of Object.entries(owner)) {
      walk(child, `${location}.${key}`, inheritedKind, key === 'compare')
    }
  }
  walk(value, '$', source.kind)
  return entries
}

export function collectRounds(sources) {
  const rows = []
  const seenRounds = new Map()
  for (const source of sources) {
    for (const entry of receiptEntries(source)) {
      for (const match of entry.text.matchAll(RECEIPT_RE)) {
        const filled = Number(match[1])
        const total = Number(match[2])
        const stamp = (/\d{8}T\d{6}Z/.exec(source.path ?? '') ?? [])[0] ?? ''
        const key = `${stamp}|${entry.kind}|${entry.roundId}`
        const previous = seenRounds.get(key)
        if (previous) {
          const signature = `${filled}/${total}/${Number(match[3])}`
          if (previous.signature !== signature) {
            throw new Error(`conflicting receipts for the same round ${stamp}/${entry.roundId}: ${previous.signature} vs ${signature}`)
          }
          continue
        }
        const row = {
          stamp,
          kind: entry.kind,
          filled,
          total,
          unknown: Number(match[3]),
          rate: filled / total,
          receipt: match[0],
          evidencePath: source.path ?? '',
          roundId: entry.roundId,
          receiptLocation: entry.receiptLocation,
        }
        seenRounds.set(key, { signature: `${filled}/${total}/${row.unknown}` })
        rows.push(row)
      }
    }
  }
  return rows
}

export function selectAuditAt(audits, generatedAt) {
  const cutoff = Date.parse(generatedAt)
  if (!Number.isFinite(cutoff)) throw new Error('invalid transparency payload generatedAt')
  const timestamp = audit => {
    const raw = audit?.generatedAt ?? audit?.stamp ?? ''
    const compact = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z$/.exec(raw)
    const iso = compact ? `${compact[1]}-${compact[2]}-${compact[3]}T${compact[4]}:${compact[5]}:${compact[6]}Z` : raw
    const value = Date.parse(iso)
    if (!Number.isFinite(value)) throw new Error('invalid transparency audit timestamp')
    return value
  }
  const selected = (audits ?? [])
    .filter(audit => timestamp(audit) <= cutoff)
    .sort((a, b) => timestamp(a) - timestamp(b))
    .at(-1)
  if (!selected) throw new Error('no transparency audit snapshot exists at payload generation')
  return selected
}

export function emptyAbstractBackfill(acceptances) {
  const latest = [...acceptances].sort((a, b) => a.dir.localeCompare(b.dir)).at(-1)
  if (!latest) return { emptyAbstractsCloud: null, note: '云端 emptyAbstracts 未测量' }
  const value = latest.value ?? {}
  const steps = Array.isArray(value.steps) ? value.steps : []
  const search = steps.find(step => step?.name === 'live-search' || step?.name === 'search')
  const count = search && Number.isInteger(search.emptyAbstracts) && search.emptyAbstracts >= 0
    ? search.emptyAbstracts
    : null
  return {
    emptyAbstractsCloud: count,
    note: count === null
      ? `云端验收 ${latest.dir} 未记录 emptyAbstracts，保留未知，不继承旧读数`
      : `云端验收 ${latest.dir} emptyAbstracts=${count}`,
  }
}

export function validateEvidencePaths(rows, exists) {
  return rows.map(row => {
    const path = row.evidencePath ?? row.path
    if (typeof path !== 'string' || path === '' || path.includes('\\') || path.startsWith('/') || /^[A-Za-z]:/.test(path)) {
      throw new Error(`evidence path must be repository-relative: ${String(path)}`)
    }
    const normalized = new URL(`file:///${path}`, 'https://repository.invalid').pathname.replace(/^\/+/, '')
    if (normalized !== path || normalized.split('/').includes('..') || !normalized.startsWith('artifacts/')) {
      throw new Error(`evidence path resolves outside the evidence directory: ${path}`)
    }
    if (!exists(path)) throw new Error(`required evidence file is missing: ${path}`)
    return path
  })
}

/** The range over REAL comparisons only; a frozen sample snapshot is not a model measurement. */
export function deriveRange(rows) {
  const measured = (rows ?? []).filter(row => row.kind === MEASURED_KIND && row.total > 0)
  if (measured.length === 0) return null
  const min = measured.reduce((a, b) => (b.rate < a.rate ? b : a))
  const max = measured.reduce((a, b) => (b.rate > a.rate ? b : a))
  return {
    rounds: measured.length,
    minRate: min.rate,
    maxRate: max.rate,
    minReceipt: min.receipt,
    maxReceipt: max.receipt,
  }
}

export function fillRateSentence(range) {
  if (!range) return '填格率随课题波动：尚无实测轮次，见证据包。'
  return `填格率随课题波动：已实测 ${range.rounds} 次真实比较，区间 ${pct(range.minRate)}–${pct(range.maxRate)}`
    + `（最低「${range.minReceipt}」，最高「${range.maxReceipt}」）；不以削弱证据防护追填格。`
}

export function auditLayerSentence(audit) {
  if (!audit) return '审计层提示不改变 validateCell 判定（复测产物见证据包）。'
  const honesty = honestySummary(audit)
  return `审计层提示（中文数字/百分号/负号/版本号）不改变 validateCell 判定：按当前判定器复测 ${audit.corpusFiles} 份已存验收矩阵`
    + ` ${audit.cells} 格（${audit.filled} 格已填），判定差异 ${audit.verdictDifferences} 格；`
    + `另有 ${audit.rejectedByCurrentGate} 格在当前判定器下会判未知（旧轮次回执）；`
    + `未知率 ${pct(honesty.unknownRate)}（${honesty.unknown}/${honesty.cells} 格无依据落未知）。复测产物：${audit.artefact}`
}

/** B8: honesty metrics derived from the measured audit layer; never hand-typed. */
export function honestySummary(audit) {
  if (!audit) return null
  const cells = audit.cells ?? 0
  const filled = audit.filled ?? 0
  const unknown = cells - filled
  const spanCovered = audit.spanCovered ?? 0
  return {
    cells,
    filled,
    unknown,
    unknownRate: cells > 0 ? unknown / cells : 0,
    rejectedByCurrentGate: audit.rejectedByCurrentGate ?? 0,
    rejectionGroups: audit.rejectionGroups ?? {},
    spanCovered,
    spanCoverage: filled > 0 ? spanCovered / filled : 0,
  }
}

export function buildPayload({
  rounds,
  range,
  audit = null,
  gateVersion,
  quota,
  recall = null,
  recallProvenance = 'recall eval not yet run',
  retraction = { source: 'OpenAlex is_retracted', crossref: '未核验（源无该字段）', action: '禁选＋徽标＋导出列' },
  backfill,
  evidencePack = 'npm run evidence-pack 生成 zip＋sha256（透明页内链接，不作作品链接）',
}) {
  const knownLimitations = [
    '摘要级核对：证据闸门只覆盖摘要连续原文；标题仅用于识别论文，不作为证据，也不做全文/PDF 解析。',
    fillRateSentence(range),
    auditLayerSentence(audit),
    'Crossref 无撤稿字段，标「未核验」，不冒充已核验。',
    'G1 双调用最坏 ×2 成本；预注册 A/B 决定去留（g1-verify-ab-preregistration.md）。',
    '离线 recall 为合成 fixture，非 live 源检索声明。',
    '数据仅存本机浏览器 localStorage 单条目；无账号/云同步。',
  ]
  return {
    generatedAt: new Date().toISOString(),
    gateVersion,
    quota,
    fillRateTable: (rounds ?? []).map(row => ({
      stamp: row.stamp,
      kind: row.kind,
      filled: row.filled,
      total: row.total,
      unknown: row.unknown,
      rate: row.rate,
      receipt: row.receipt,
      evidencePath: row.evidencePath,
      roundId: row.roundId,
      receiptLocation: row.receiptLocation,
    })),
    fillRateRange: range
      ? {
        measuredRounds: range.rounds,
        minRate: range.minRate,
        maxRate: range.maxRate,
        minReceipt: range.minReceipt,
        maxReceipt: range.maxReceipt,
        note: '仅统计真实比较；示例快照为冻结样例，不计入区间。',
      }
      : null,
    auditLayer: audit
      ? {
        corpusFiles: audit.corpusFiles,
        cells: audit.cells,
        filled: audit.filled,
        verdictDifferences: audit.verdictDifferences,
        rejectedByCurrentGate: audit.rejectedByCurrentGate,
        rejectionGroups: audit.rejectionGroups ?? {},
        spanCovered: audit.spanCovered ?? 0,
        artefact: audit.artefact,
      }
      : null,
    honesty: honestySummary(audit),
    recall: recall ? recall.meanRecall : null,
    recallProvenance: recall ? recall.provenance : recallProvenance,
    retraction,
    backfill,
    knownLimitations,
    evidencePack,
  }
}
