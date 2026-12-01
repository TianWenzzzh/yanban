import type { Paper } from './paper.ts'

export type MindmapLeaf = { id: string; title: string }
export type MindmapBranch = { source: string; label: string; color: string; leaves: MindmapLeaf[] }
export type Mindmap = { center: string; branches: MindmapBranch[] }

const SOURCE_META: Record<string, { label: string; color: string }> = {
  crossref: { label: 'Crossref', color: '#3b82c4' },
  openalex: { label: 'OpenAlex', color: '#3f9a5a' },
  arxiv: { label: 'arXiv', color: '#c9a227' },
  sample: { label: '冻结示例', color: '#8a8a97' },
}

/** Deterministic grouping of the current library by source; zero-model, reproducible. */
export function buildMindmap(papers: Paper[], center: string): Mindmap {
  const branches: MindmapBranch[] = []
  for (const [source, meta] of Object.entries(SOURCE_META)) {
    const leaves = papers.filter(p => p.source === source).map(p => ({ id: p.key, title: p.title }))
    if (leaves.length > 0) branches.push({ source, label: meta.label, color: meta.color, leaves })
  }
  return { center: center.trim() === '' ? '当前课题' : center.trim(), branches }
}

function esc(value: string): string {
  return value.replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] as string))
}

function clip(value: string, maxUnits: number): string {
  let units = 0
  let end = value.length
  for (let index = 0; index < value.length; index += 1) {
    units += value.charCodeAt(index) < 128 ? 0.55 : 1
    if (units > maxUnits) { end = index; break }
  }
  return end < value.length ? `${value.slice(0, end)}…` : value
}

/** Pure SVG serialization so the map can be rendered and exported identically. */
export function mindmapSvg(map: Mindmap): string {
  const leafCount = map.branches.reduce((n, b) => n + b.leaves.length, 0)
  const height = Math.max(130, leafCount * 34 + map.branches.length * 24 + 76)
  const width = 340
  const parts: string[] = []
  parts.push(`<svg id="mindmap-svg" xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" font-family="system-ui,'PingFang SC','Microsoft YaHei',sans-serif">`)
  parts.push(`<rect width="${width}" height="${height}" fill="transparent"/>`)
  parts.push(`<rect x="70" y="16" width="200" height="44" rx="12" fill="#0b6b4f"/>`)
  parts.push(`<text x="170" y="43" text-anchor="middle" fill="#ffffff" font-size="14" font-weight="600">${esc(clip(map.center, 12))}<title>${esc(map.center)}</title></text>`)
  let y = 76
  for (const branch of map.branches) {
    const branchHeight = branch.leaves.length * 34 + 8
    const branchCy = y + branchHeight / 2
    parts.push(`<path d="M170 60 V ${branchCy} H 124" fill="none" stroke="${branch.color}" stroke-width="1.5" opacity="0.7"/>`)
    parts.push(`<rect x="28" y="${branchCy - 14}" width="96" height="28" rx="8" fill="${branch.color}" opacity="0.15"/>`)
    parts.push(`<text x="76" y="${branchCy + 4}" text-anchor="middle" fill="${branch.color}" font-size="12" font-weight="600">${esc(branch.label)}·${branch.leaves.length}</text>`)
    for (const [index, leaf] of branch.leaves.entries()) {
      const ly = y + 17 + index * 34
      parts.push(`<path d="M124 ${branchCy} C 130 ${branchCy}, 128 ${ly}, 136 ${ly}" fill="none" stroke="${branch.color}" stroke-width="1" opacity="0.5"/>`)
      parts.push(`<text x="140" y="${ly + 4}" fill="currentColor" font-size="11">${esc(clip(leaf.title, 17))}<title>${esc(leaf.title)}</title></text>`)
    }
    y += branchHeight + 16
  }
  parts.push('</svg>')
  return parts.join('')
}
