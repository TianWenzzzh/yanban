/**
 * 🛑F usability aggregator: per-task success rate / median seconds + SUS mean (dev/sus-score.mjs).
 * Usage: node dev/usability-report.mjs <dir-with-pN.json>
 * Emits full table (no cherry-picking): every participant, every task, lowest SUS included.
 */
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { scoreSus, meanSus } from './sus-score.mjs'

const dir = resolve(process.argv[2] ?? '.')
const files = readdirSync(dir).filter(f => /^p\d+\.json$/.test(f)).sort()
if (files.length === 0) throw new Error(`no pN.json records in ${dir}`)
const records = files.map(f => JSON.parse(readFileSync(join(dir, f), 'utf8')))

const taskIds = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6']
const median = (xs) => {
  if (xs.length === 0) return null
  const s = [...xs].sort((a, b) => a - b)
  const m = Math.floor(s.length / 2)
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2
}
const tasks = taskIds.map(id => {
  const rows = records.map(r => {
    const t = (r.tasks ?? []).find(t => t.id === id)
    return t ? { ...t, participant: t.participant ?? r.participant ?? '?' } : null
  }).filter(Boolean)
  const ok = rows.filter(t => t.success === 1)
  return {
    id,
    n: rows.length,
    successRate: rows.length ? ok.length / rows.length : null,
    medianSeconds: median(ok.map(t => t.seconds)),
    failures: rows.filter(t => t.success !== 1).map(t => ({ participant: t.participant ?? '?', notes: t.notes ?? '' })),
  }
})
const susScores = records.map(r => scoreSus(r.sus))
const report = {
  dir,
  n: records.length,
  generatedAt: new Date().toISOString(),
  tasks,
  sus: { perParticipant: susScores, mean: meanSus(susScores), min: Math.min(...susScores) },
  fullTable: records.map((r, i) => ({ participant: r.participant ?? `p${i + 1}`, experience: r.experience ?? '', sus: susScores[i], tasks: r.tasks })),
}
writeFileSync(join(dir, 'usability-report.json'), JSON.stringify(report, null, 2))
console.log('N=' + report.n)
for (const t of tasks) console.log(`${t.id} success=${t.successRate === null ? 'NA' : t.successRate.toFixed(2)} medianS=${t.medianSeconds ?? 'NA'} n=${t.n}`)
console.log('SUS mean=' + (report.sus.mean === null ? 'NA' : report.sus.mean.toFixed(1)) + ' min=' + report.sus.min)
console.log('REPORT=' + join(dir, 'usability-report.json'))
console.log('USABILITY_RC=0')