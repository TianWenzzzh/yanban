import { afterEach, describe, expect, it } from 'vitest'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const script = join(root, 'dev', 't15-extended-span-impact.mjs')
const scratch: string[] = []

afterEach(() => {
  for (const dir of scratch.splice(0)) rmSync(dir, { recursive: true, force: true })
})

function fixture() {
  const dir = mkdtempSync(join(tmpdir(), 't15-impact-'))
  scratch.push(dir)
  const cloud = join(dir, 'cloud')
  mkdirSync(cloud, { recursive: true })
  return { dir, cloud }
}

function runImpact(cloud: string, output: string) {
  execFileSync(process.execPath, [script, '--cloud-dir', cloud, '--output-dir', output], { cwd: root, encoding: 'utf8' })
  return JSON.parse(readFileSync(join(output, 'impact.json'), 'utf8'))
}

function writeJson(path: string, value: unknown) {
  mkdirSync(resolve(path, '..'), { recursive: true })
  writeFileSync(path, JSON.stringify(value), 'utf8')
}

describe('T15 span-impact corpus extraction', () => {
  it('finds a root matrix and matches abstracts from another JSON in the same stamp', () => {
    const { dir, cloud } = fixture()
    const stamp = join(cloud, '20261129T120000Z')
    const matrix = {
      columns: [{ key: 'metric', label: '指标' }],
      rows: [{ id: 'p1', title: 'Paper', cells: { metric: { value: '91%', evidence: 'accuracy 91 percent' } } }],
    }
    writeJson(join(stamp, 'compare-response.json'), { matrix })
    writeJson(join(stamp, 'search-response.json'), { papers: [{ id: 'p1', abstract: 'accuracy 91 percent' }] })

    const result = runImpact(cloud, join(dir, 'out'))
    expect(result.corpus).toMatchObject({ corpusFiles: 1, matrices: 1, cells: 1, filled: 1, extendedTokens: 1 })
    expect(result.corpus.stateCounts.span).toBe(1)
    expect(result.decision.hypotheticalTighteningFlips).toBe(0)
  })

  it('deduplicates exact copies but keeps matrices with different column definitions', () => {
    const { dir, cloud } = fixture()
    const stamp = join(cloud, '20261129T120100Z')
    const metric = { value: '91%', evidence: 'accuracy 91 percent' }
    const rows = [{ id: 'p1', title: 'Paper', cells: { metric } }]
    writeJson(join(stamp, 'root.json'), { matrix: { columns: [{ key: 'metric' }], rows } })
    writeJson(join(stamp, 'evidence.json'), {
      steps: [{ body: { matrix: { columns: [{ key: 'metric' }], rows } } }],
    })
    writeJson(join(stamp, 'wide.json'), {
      matrix: { columns: [{ key: 'metric' }, { key: 'method' }], rows: [{ ...rows[0], cells: { ...rows[0].cells, method: { value: '未知', evidence: '' } } }] },
    })

    const result = runImpact(cloud, join(dir, 'out'))
    expect(result.corpus.matrices).toBe(2)
    expect(result.corpus.cells).toBe(3)
    expect(result.corpus.extendedTokens).toBe(2)
  })

  it('recurses into nested directories and ignores malformed JSON', () => {
    const { dir, cloud } = fixture()
    const stamp = join(cloud, '20261129T120200Z')
    writeJson(join(stamp, 'nested', 'matrix.json'), {
      matrix: { columns: [{ key: 'metric' }], rows: [{ id: 'p1', cells: { metric: { value: '-5', evidence: 'drop of 5' } } }] },
    })
    writeFileSync(join(stamp, 'broken.json'), '{not json', 'utf8')

    const result = runImpact(cloud, join(dir, 'out'))
    expect(result.corpus.matrices).toBe(1)
    expect(result.corpus.extendedTokens).toBe(1)
    expect(result.decision.explicitMarkingList[0].tokens[0]).toMatchObject({ kind: 'negative', token: '-5', state: 'missing' })
  })
})
