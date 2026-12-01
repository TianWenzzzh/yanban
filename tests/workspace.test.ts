import { describe, expect, test } from 'vitest'
import { classifyFile, listWorkspaceFiles, readWorkspaceText, readImageBase64 } from '../src/lib/workspace.ts'

describe('workspace file classification', () => {
  test('classifies text, image, pdf and other by extension', () => {
    expect(classifyFile('notes.md')).toBe('text')
    expect(classifyFile('data.csv')).toBe('text')
    expect(classifyFile('figure.png')).toBe('image')
    expect(classifyFile('photo.JPEG')).toBe('image')
    expect(classifyFile('paper.pdf')).toBe('pdf')
    expect(classifyFile('app.exe')).toBe('other')
  })
})

const file = (name: string, content: string) => ({
  kind: 'file' as const, name,
  getFile: async () => ({ size: content.length, text: async () => content }),
})
const dir = (name: string, entries: unknown[]) => ({
  kind: 'directory' as const, name,
  values: async function* () { for (const entry of entries) yield entry },
  getDirectoryHandle: async (n: string) => entries.find((e: any) => e.kind === 'directory' && e.name === n),
  getFileHandle: async (n: string) => entries.find((e: any) => e.kind === 'file' && e.name === n),
})

describe('workspace directory traversal (mock handles)', () => {
  test('lists files recursively with virtual paths and kinds', async () => {
    const handle = dir('root', [file('a.md', 'hello'), dir('sub', [file('b.png', 'img')])])
    const files = await listWorkspaceFiles(handle as any)
    expect(files.map(f => f.path)).toEqual(['a.md', 'sub/b.png'])
    expect(files.map(f => f.kind)).toEqual(['text', 'image'])
  })

  test('reads a nested text file by virtual path', async () => {
    const handle = dir('root', [dir('sub', [file('note.txt', 'nested content')])])
    expect(await readWorkspaceText(handle as any, 'sub/note.txt')).toBe('nested content')
  })

  test('reads an image as a base64 data URL', async () => {
    const img = { kind: 'file' as const, name: 'pic.png', getFile: async () => ({ size: 4, type: 'image/png', arrayBuffer: async () => new Uint8Array([1, 2, 3, 4]).buffer }) }
    const handle = dir('root', [img])
    const url = await readImageBase64(handle as any, 'pic.png')
    expect(url.startsWith('data:image/png;base64,')).toBe(true)
  })
})