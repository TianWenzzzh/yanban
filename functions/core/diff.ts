import { mergePapers, paperKey, type Paper, type PaperSource } from './paper.ts'
import type { Project } from './project.ts'

export function applyCheck(project: Project, found: Paper[], checkedAt: string, failedSources: PaperSource[]) {
  const previouslySeen = new Set(project.seenKeys)
  const previousPapers = new Map(project.papers.map(paper => [paperKey(paper), paper]))
  const scannedKeys = found.map(paperKey).filter((key): key is string => Boolean(key))
  const scanned = new Set(scannedKeys)
  const papers = mergePapers([...project.papers, ...found]).map(paper => {
    const previous = previousPapers.get(paper.key)
    return previous
      ? { ...paper, status: previous.status, exclusionReason: previous.exclusionReason }
      : paper
  })
  const fresh = papers.filter(paper =>
    scanned.has(paper.key) && !previouslySeen.has(paper.key) && paper.status !== 'excluded',
  )

  return {
    project: {
      ...project,
      papers,
      seenKeys: [...new Set([...project.seenKeys, ...scannedKeys])],
      updatedAt: checkedAt,
      lastCheckedAt: checkedAt,
      lastCheckFailedSources: failedSources,
    },
    fresh,
    newTotal: fresh.length,
  }
}
