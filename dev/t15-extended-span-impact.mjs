import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { extendedCellAttribution } from '../functions/core/attribution.ts'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const UNKNOWN = '未知'

const controls = [
  {
    name: 'percent-abstract-only',
    cell: { value: '91%', evidence: 'pass rate improves' },
    abstract: 'accuracy 91 percent',
    kind: 'percent',
    expected: 'abstract-only',
  },
  {
    name: 'negative-sign-missing',
    cell: { value: '-5', evidence: 'a drop of 5 points' },
    abstract: 'a drop of 5 points',
    kind: 'negative',
    expected: 'missing',
  },
]
for (const control of controls) {
  const token = extendedCellAttribution(control.cell, control.abstract).find(item => item.kind === control.kind)
  if (token?.state !== control.expected) {
    process.stderr.write(`SELFTEST_FAIL ${control.name} expected=${control.expected} got=${token?.state ?? 'missing-token'}\n`)
    process.exit(2)
  }
}

function jsonFiles(dir) {
  return readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name)).flatMap(entry => {
    const path = join(dir, entry.name)
    if (entry.isDirectory()) return jsonFiles(path)
    return entry.isFile() && entry.name.endsWith('.json') ? [path] : []
  })
}

function walk(value, visit) {
  if (Array.isArray(value)) {
    for (const item of value) walk(item, visit)
    return
  }
  if (!value || typeof value !== 'object') return
  visit(value)
  for (const child of Object.values(value)) walk(child, visit)
}

function stable(value) {
  if (Array.isArray(value)) return value.map(stable)
  if (!value || typeof value !== 'object') return value
  return Object.fromEntries(Object.entries(value).sort(([a], [b]) => a.localeCompare(b)).map(([key, child]) => [key, stable(child)]))
}

function collectCorpus(cloudDir) {
  let jsonFilesScanned = 0
  let jsonFilesParsed = 0
  let matrixOccurrences = 0
  let rootMatrices = 0
  let corpusFiles = 0
  let cells = 0
  let filled = 0
  let extendedCells = 0
  let extendedTokens = 0
  let paperRecords = 0
  const stateCounts = { span: 0, 'abstract-only': 0, missing: 0 }
  const flags = []
  const seenMatrices = new Set()

  for (const stamp of readdirSync(cloudDir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    if (!stamp.isDirectory() || !/^\d{8}T\d{6}Z/.test(stamp.name)) continue
    const stampDir = join(cloudDir, stamp.name)
    const documents = []
    for (const path of jsonFiles(stampDir)) {
      jsonFilesScanned++
      let json
      try { json = JSON.parse(readFileSync(path, 'utf8')) } catch { continue }
      jsonFilesParsed++
      const papers = new Map()
      const matrices = []
      walk(json, node => {
        if (Array.isArray(node.papers)) {
          for (const paper of node.papers) {
            if (!paper || typeof paper !== 'object') continue
            paperRecords++
            for (const key of [paper.id, paper.key]) {
              if (key !== undefined && key !== null) papers.set(String(key), paper)
            }
          }
        }
        if (node.matrix && Array.isArray(node.matrix.rows)) matrices.push({ matrix: node.matrix, root: node === json })
      })
      documents.push({ path, papers, matrices })
    }

    const papers = new Map()
    for (const document of documents) for (const [key, paper] of document.papers) papers.set(key, paper)
    corpusFiles += documents.filter(document => document.matrices.length > 0).length

    for (const document of documents) {
      for (const { matrix, root: isRoot } of document.matrices) {
        matrixOccurrences++
        if (isRoot) rootMatrices++
        const evidencePath = relative(root, document.path).replaceAll('\\', '/')
        const abstracts = matrix.rows.map(row => {
          const paper = papers.get(String(row.id ?? row.key ?? ''))
          return { id: row.id ?? row.key ?? '', abstract: paper?.abstract ?? '' }
        })
        const matrixKey = JSON.stringify(stable({ columns: matrix.columns ?? [], rows: matrix.rows, abstracts }))
        if (seenMatrices.has(matrixKey)) continue
        seenMatrices.add(matrixKey)
        for (const row of matrix.rows) {
          const paper = papers.get(String(row.id ?? row.key ?? ''))
          const abstract = paper?.abstract ?? ''
          for (const [column, cell] of Object.entries(row.cells ?? {})) {
            cells++
            if (!cell || cell.value === UNKNOWN || !cell.evidence) continue
            filled++
            const tokens = extendedCellAttribution(cell, abstract)
            if (tokens.length === 0) continue
            extendedCells++
            extendedTokens += tokens.length
            const cellFlags = []
            for (const token of tokens) {
              stateCounts[token.state]++
              if (token.state !== 'span') cellFlags.push(token)
            }
            if (cellFlags.length > 0) {
              flags.push({
                evidencePath,
                paper: row.title ?? row.id ?? '',
                column,
                value: cell.value,
                evidence: cell.evidence,
                sourceAvailable: abstract !== '',
                tokens: cellFlags,
              })
            }
          }
        }
      }
    }
  }

  return {
    corpus: { jsonFilesScanned, jsonFilesParsed, matrixOccurrences, rootMatrices, corpusFiles, matrices: seenMatrices.size, cells, filled, extendedCells, extendedTokens, paperRecords, stateCounts },
    flags,
  }
}

const argv = process.argv.slice(2)
const option = name => {
  const index = argv.indexOf(name)
  return index >= 0 ? argv[index + 1] : undefined
}
const cloudDir = resolve(root, option('--cloud-dir') ?? join('artifacts', 'cloud'))
const { corpus, flags } = collectCorpus(cloudDir)
const now = new Date()
const stamp = now.toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const outDir = option('--output-dir') ? resolve(root, option('--output-dir')) : join(root, 'artifacts', `${stamp}-t15-extended-span-impact`)
mkdirSync(outDir, { recursive: true })
const result = {
  stamp,
  generatedAt: now.toISOString(),
  cloudDir: relative(root, cloudDir).replaceAll('\\', '/'),
  controls: controls.map(control => ({ name: control.name, expected: control.expected, passed: true })),
  corpus,
  decision: {
    validateCellChanged: false,
    productionSurface: 'EvidenceDrawer extended boundary audit',
    hypotheticalTighteningFlips: flags.length,
    explicitMarkingList: flags,
  },
}
writeFileSync(join(outDir, 'impact.json'), JSON.stringify(result, null, 2), 'utf8')
const summary = [
  `# T15 extended boundary span-impact (${stamp})`,
  '',
  `Corpus: ${corpus.jsonFilesScanned} JSON files (${corpus.jsonFilesParsed} parsed) / ${corpus.matrixOccurrences} matrix occurrences (${corpus.rootMatrices} root-level) / ${corpus.corpusFiles} matrix-bearing files / ${corpus.matrices} unique matrices / ${corpus.cells} cells / ${corpus.filled} filled.`,
  `Extended tokens: ${corpus.extendedTokens} across ${corpus.extendedCells} cells; states=${JSON.stringify(corpus.stateCounts)}.`,
  `Hypothetical tighten-to-span flips: ${flags.length}.`,
  '',
  'Decision: keep validateCell unchanged; surface every non-span extended token in EvidenceDrawer as an explicit audit mark.',
  '',
  '| Evidence | Paper | Column | Value | Non-span tokens |',
  '|---|---|---|---|---|',
  ...flags.map(flag => `| ${flag.evidencePath} | ${flag.paper.replace(/\|/g, '\\|').slice(0, 70)} | ${flag.column} | ${flag.value.replace(/\|/g, '\\|')} | ${flag.tokens.map(token => `${token.kind}:${token.token}:${token.state}`).join('<br>')} |`),
  '',
].join('\n')
writeFileSync(join(outDir, 'summary.md'), summary, 'utf8')
process.stdout.write(`T15_IMPACT controls=2/2 files=${corpus.jsonFilesScanned} matrices=${corpus.matrices} cells=${corpus.cells} filled=${corpus.filled} extendedTokens=${corpus.extendedTokens} flags=${flags.length} -> ${outDir}\n`)
