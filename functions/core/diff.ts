import { mergePapers, paperKey, type Paper, type PaperSource } from './paper.ts'
import type { Project } from './project.ts'
import { retainScreening } from './screening.ts'

export type FollowUpGroups = { fresh: Paper[]; stillVisible: Paper[]; excluded: Paper[] }

/** T17 W3: split a re-check into 新增 / 仍可见 / 已排除, relative to the seen set. Pure. */
export function groupFollowUp(project: Project, found: Paper[]): FollowUpGroups {
  const seen = new Set(project.seenKeys)
  const fresh: Paper[] = []
  const stillVisible: Paper[] = []
  for (const paper of found) {
    const key = paperKey(paper)
    if (!key) continue
    if (seen.has(key)) stillVisible.push(paper)
    else fresh.push(paper)
  }
  const excluded = project.papers.filter(paper => paper.status === 'excluded')
  return { fresh, stillVisible, excluded }
}

export function applyCheck(project: Project, found: Paper[], checkedAt: string, failedSources: PaperSource[]) {
  const previouslySeen = new Set(project.seenKeys)
  const scannedKeys = found.map(paperKey).filter((key): key is string => Boolean(key))
  const scanned = new Set(scannedKeys)
  const screened = retainScreening(project, mergePapers([...project.papers, ...found]))
  const fresh = screened.papers.filter(paper =>
    scanned.has(paper.key) && !previouslySeen.has(paper.key) && paper.status !== 'excluded',
  )

  return {
    project: {
      ...project,
      ...screened,
      seenKeys: [...new Set([...project.seenKeys, ...scannedKeys])],
      updatedAt: checkedAt,
      lastCheckedAt: checkedAt,
      lastCheckFailedSources: failedSources,
    },
    fresh,
    newTotal: fresh.length,
  }
}
