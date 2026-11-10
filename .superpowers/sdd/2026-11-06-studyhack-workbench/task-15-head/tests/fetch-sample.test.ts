import { copyFile, mkdtemp, readFile, readdir, rename, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
// @ts-expect-error The maintenance script is plain JavaScript.
import { replaceSnapshotPair } from '../scripts/fetch-sample.mjs'

describe('sample snapshot pair replacement', () => {
  it('restores both originals and removes artifacts when the second replacement fails', async () => {
    const directory = await mkdtemp(join(tmpdir(), 'studyhack-snapshots-'))
    const papersPath = join(directory, 'papers.json')
    const afterPath = join(directory, 'snapshot-after.json')
    const originalPapers = Buffer.from('original papers\n')
    const originalAfter = Buffer.from('original snapshot after\n')
    try {
      await writeFile(papersPath, originalPapers)
      await writeFile(afterPath, originalAfter)
      let replacements = 0
      const fs = {
        writeFile,
        copyFile,
        rm,
        rename: async (from: string, to: string) => {
          if (from.endsWith('.tmp') && ++replacements === 2) {
            throw new Error('injected_second_replacement_failure')
          }
          await rename(from, to)
        },
      }
      const outputs = [
        ['papers.json', { papers: ['new papers'] }],
        ['snapshot-after.json', { papers: ['new snapshot after'] }],
      ]

      await expect(replaceSnapshotPair(outputs, directory, fs))
        .rejects.toThrow('injected_second_replacement_failure')
      expect(await readFile(papersPath)).toEqual(originalPapers)
      expect(await readFile(afterPath)).toEqual(originalAfter)
      expect(await readdir(directory)).toEqual(['papers.json', 'snapshot-after.json'])
    } finally {
      await rm(directory, { recursive: true, force: true })
    }
  })

  it('surfaces rollback failure instead of claiming the old pair was restored', async () => {
    const directory = await mkdtemp(join(tmpdir(), 'studyhack-snapshots-'))
    const papersPath = join(directory, 'papers.json')
    const afterPath = join(directory, 'snapshot-after.json')
    try {
      await writeFile(papersPath, 'original papers\n')
      await writeFile(afterPath, 'original snapshot after\n')
      let replacements = 0
      const fs = {
        writeFile,
        rm,
        copyFile: async (from: string, to: string) => {
          if (from.endsWith('.backup') && to === papersPath) {
            throw new Error('injected_rollback_failure')
          }
          await copyFile(from, to)
        },
        rename: async (from: string, to: string) => {
          if (from.endsWith('.tmp') && ++replacements === 2) {
            throw new Error('injected_second_replacement_failure')
          }
          await rename(from, to)
        },
      }
      const outputs = [
        ['papers.json', { papers: ['new papers'] }],
        ['snapshot-after.json', { papers: ['new snapshot after'] }],
      ]

      await expect(replaceSnapshotPair(outputs, directory, fs))
        .rejects.toThrow('snapshot_pair_rollback_failed')
    } finally {
      await rm(directory, { recursive: true, force: true })
    }
  })
})
