export type WorkspaceKind = 'text' | 'image' | 'pdf' | 'other'
export type WorkspaceFile = { name: string; path: string; kind: WorkspaceKind; size: number }

const TEXT_EXT = /\.(txt|md|markdown|csv|json|tex|bib)$/i
const IMAGE_EXT = /\.(png|jpe?g|gif|webp|bmp|svg)$/i

export function classifyFile(name: string): WorkspaceKind {
  if (TEXT_EXT.test(name)) return 'text'
  if (IMAGE_EXT.test(name)) return 'image'
  if (/\.pdf$/i.test(name)) return 'pdf'
  return 'other'
}

/** File System Access API is Chromium-only and needs a user gesture + a top-level (non-iframe) context. */
export function directoryPickerSupported(): boolean {
  return typeof window !== 'undefined' && 'showDirectoryPicker' in window && window.self === window.top
}

export async function pickDirectory(): Promise<FileSystemDirectoryHandle> {
  return (window as unknown as { showDirectoryPicker(opts: { mode: string }): Promise<FileSystemDirectoryHandle> })
    .showDirectoryPicker({ mode: 'read' })
}

/** Recursively walks a directory handle, building virtual paths (the API never exposes real disk paths). */
export async function listWorkspaceFiles(handle: FileSystemDirectoryHandle, prefix = ''): Promise<WorkspaceFile[]> {
  const out: WorkspaceFile[] = []
  const walker = handle as unknown as { values(): AsyncIterable<{ kind: string; name: string; getFile(): Promise<File> }> }
  for await (const entry of walker.values()) {
    const path = prefix ? `${prefix}/${entry.name}` : entry.name
    if (entry.kind === 'file') {
      const file = await entry.getFile()
      out.push({ name: entry.name, path, kind: classifyFile(entry.name), size: file.size })
    } else if (entry.kind === 'directory') {
      const child = await (handle as unknown as { getDirectoryHandle(n: string): Promise<FileSystemDirectoryHandle> }).getDirectoryHandle(entry.name)
      out.push(...await listWorkspaceFiles(child, path))
    }
  }
  return out
}

export async function readWorkspaceText(handle: FileSystemDirectoryHandle, path: string): Promise<string> {
  const parts = path.split('/')
  let dir = handle
  for (let index = 0; index < parts.length - 1; index += 1) {
    dir = await dir.getDirectoryHandle(parts[index])
  }
  const fileHandle = await dir.getFileHandle(parts[parts.length - 1])
  const file = await fileHandle.getFile()
  return file.text()
}

/** Reads an image into a base64 data URL for local preview or a vision model; the bytes never leave the machine unless the user invokes a model. */
export async function readImageBase64(handle: FileSystemDirectoryHandle, path: string): Promise<string> {
  const parts = path.split('/')
  let dir = handle
  for (let index = 0; index < parts.length - 1; index += 1) {
    dir = await dir.getDirectoryHandle(parts[index])
  }
  const fileHandle = await dir.getFileHandle(parts[parts.length - 1])
  const file = await fileHandle.getFile()
  const bytes = new Uint8Array(await file.arrayBuffer())
  let binary = ''
  for (const byte of bytes) binary += String.fromCharCode(byte)
  return `data:${file.type || 'application/octet-stream'};base64,${btoa(binary)}`
}