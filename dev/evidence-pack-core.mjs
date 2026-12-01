import { isAbsolute, relative, resolve } from 'node:path'

function outside(root, target) {
  const rel = relative(root, target)
  return rel === '..' || rel.startsWith(`..${process.platform === 'win32' ? '\\' : '/'}`) || isAbsolute(rel)
}

export function resolvePackFiles({ root, candidates, required, io }) {
  const requiredSet = new Set(required)
  const present = []
  const missingOptional = []
  for (const rel of [...new Set(candidates)].sort()) {
    if (typeof rel !== 'string' || rel === '' || rel.includes('\\') || isAbsolute(rel) || /^[A-Za-z]:/.test(rel) || rel.split('/').includes('..')) {
      throw new Error(`evidence path must be repository-relative: ${String(rel)}`)
    }
    const normalized = resolve(root, rel)
    if (outside(root, normalized) || !normalized.startsWith(`${resolve(root)}${process.platform === 'win32' ? '\\' : '/'}`)) {
      throw new Error(`evidence path resolves outside the repository: ${rel}`)
    }
    if (!io.exists(normalized)) {
      if (requiredSet.has(rel)) throw new Error(`required evidence file is missing: ${rel}`)
      missingOptional.push(rel)
      continue
    }
    const real = io.realpath(normalized)
    if (outside(io.realpath(root), real)) throw new Error(`evidence path resolves outside the repository: ${rel}`)
    if (!io.stat(real).isFile()) throw new Error(`evidence path is not a regular file: ${rel}`)
    present.push(rel)
  }
  if (present.length === 0) throw new Error('evidence-pack: no input artefacts found')
  return { present, missingOptional }
}
