import { UNKNOWN, type ComparisonMatrix, type MatrixCell } from './matrix.ts'
import { DEFAULT_COLUMNS } from './project.ts'

/** Storyline = argdown-style role chain assembled from verbatim evidence spans (open-science arc /
 *  off-arc split). Relations are typed nodes, never prose: no causal connectives are inserted. */
export type StoryNode = { role: string; span: string; status: 'source' | 'unknown' }
export type StoryLine = { paperId: string; title: string; main: StoryNode[]; side: StoryNode[] }

const DEFAULT_KEYS = new Set(DEFAULT_COLUMNS.map(c => c.key))

function node(cell: MatrixCell | undefined, role: string): StoryNode {
  if (cell === undefined || cell.value === UNKNOWN || cell.evidence === '') return { role, span: '', status: 'unknown' }
  return { role, span: cell.evidence, status: 'source' }
}

export function assembleStoryline(matrix: ComparisonMatrix): StoryLine[] {
  const mainCols = matrix.columns.filter(c => DEFAULT_KEYS.has(c.key))
  const sideCols = matrix.columns.filter(c => !DEFAULT_KEYS.has(c.key))
  return matrix.rows.map(row => ({
    paperId: row.id,
    title: row.title,
    main: mainCols.map(c => node(row.cells[c.key], c.label)),
    side: sideCols.map(c => node(row.cells[c.key], c.label)),
  }))
}

export function storylineText(lines: StoryLine[]): string {
  return lines
    .map(l => [l.title, ...l.main.map(n => n.span), ...l.side.map(n => n.span)].filter(s => s !== '').join('\n'))
    .join('\n\n')
}