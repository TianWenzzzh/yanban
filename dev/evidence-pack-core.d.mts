export type PackIO = {
  exists(path: string): boolean
  realpath(path: string): string
  stat(path: string): { isFile(): boolean }
}

export declare function resolvePackFiles(input: {
  root: string
  candidates: string[]
  required: string[]
  io: PackIO
}): { present: string[]; missingOptional: string[] }
