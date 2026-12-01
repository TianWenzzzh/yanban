import { createHash } from 'node:crypto'
import {
  readFileSync, writeFileSync, mkdirSync, mkdtempSync, rmSync, existsSync,
  renameSync, unlinkSync, readdirSync, statSync,
} from 'node:fs'
import { dirname, resolve, join } from 'node:path'
import { tmpdir } from 'node:os'
import { fileURLToPath } from 'node:url'
import { buildComparePrompt, compareRawWithGlm, GLM_ERROR_CODES } from '../functions/providers/glm.ts'
import { filterCompareCandidates } from '../functions/core/compare-input.ts'
import { paperKey, PAPER_SOURCES } from '../functions/core/paper.ts'
import { diagnoseMatrixPayload, diagnosisGroup } from '../functions/core/diagnose.ts'
import { DAILY_COMPARE_LIMIT, MAX_OUTPUT_TOKENS } from '../functions/shared/config/limits.ts'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const COLUMNS = [
  { key: 'design', label: '研究设计' },
  { key: 'finding', label: '主要发现' },
  { key: 'limitation', label: '局限' },
]
const DIAGNOSIS_ENDPOINT = 'https://open.bigmodel.cn/api/paas/v4/chat/completions'
const DIAGNOSIS_MODEL = 'glm-4-flash'
const RUN_COMPARE_LIMIT = 8
const CALLS_PER_COMPARISON = 2
const PLUS_TOKEN_LIMIT = 400_000
const PLUS_COST_LIMIT = 2
const PLUS_PRICE_PER_MILLION = 5
const GOLDSET_PATH = 'E:/智能体生产化知识库/10_第一梯队_现在就能学/11_评估与忠实度/samples/raw/records.jsonl'
const FIXTURE_TITLE = 'FIXTURE_TITLE_MUST_NOT_PERSIST'
const TITLE_ONLY_TITLE = 'FIXTURE_TITLE_ONLY_MUST_NOT_PERSIST'
const FIXTURE_ABSTRACT = 'FIXTURE_ABSTRACT_MUST_NOT_PERSIST We use CLIP to embed URLs.'
const FIXTURE_EVIDENCE = 'We use CLIP to embed URLs.'
const FIXTURE_ANSWER = 'use CLIP to embed URLs'

function makePaper(id, overrides = {}) {
  const title = overrides.title ?? `${id} ${FIXTURE_TITLE}`
  return {
    key: paperKey({ doi: overrides.doi ?? null, title }),
    id,
    title,
    abstract: overrides.abstract ?? FIXTURE_ABSTRACT,
    authors: [],
    year: overrides.year ?? null,
    doi: overrides.doi ?? null,
    url: overrides.url ?? `https://example.invalid/p/${id}`,
    source: 'sample',
    status: 'unread',
    exclusionReason: '',
    ...(overrides.retracted === undefined ? {} : { retracted: overrides.retracted }),
  }
}

function sanitizeDiagnosis(entry) {
  return {
    paperId: entry.paperId,
    columnKey: entry.columnKey,
    reason: entry.reason,
    answerLen: entry.answerLen,
    evidenceLen: entry.evidenceLen,
    evidenceInAbstract: entry.evidenceInAbstract,
    evidenceInTitle: entry.evidenceInTitle,
  }
}

function groupCounts(diagnoses) {
  const counts = { format: 0, fidelity: 0, abstention: 0, length: 0, other: 0 }
  for (const entry of diagnoses) {
    if (entry.reason !== null) counts[diagnosisGroup(entry.reason)] += 1
  }
  return counts
}

function assert(condition, message) {
  if (!condition) throw new Error(message)
}

function resultFilled(result) {
  return result.cells.filter(cell => cell.reason === null).length
}

function passGroups(state, arm, pass) {
  const results = Object.values(state.tasks).filter(task => task.arm === arm && task.status === 'completed'
    && task.id.endsWith(`-p${pass}-r${task.result.recordIndex}`))
  return groupCounts(results.flatMap(task => task.result.cells))
}

function armConsistency(state, arm, recordCount) {
  const byRecord = new Map()
  for (const task of Object.values(state.tasks)) {
    if (task.arm !== arm || task.status !== 'completed') continue
    const pass = Number(task.id.match(/-p(\d+)-r/)?.[1])
    byRecord.set(`${pass}:${task.result.recordIndex}`, task.result)
  }
  const filledDeltas = []
  for (let index = 0; index < recordCount; index += 1) {
    const first = byRecord.get(`1:${index}`)
    const second = byRecord.get(`2:${index}`)
    if (first && second) filledDeltas.push(Math.abs(resultFilled(first) - resultFilled(second)))
  }
  const firstGroups = passGroups(state, arm, 1)
  const secondGroups = passGroups(state, arm, 2)
  const firstUnknown = Object.values(firstGroups).reduce((sum, value) => sum + value, 0)
  const secondUnknown = Object.values(secondGroups).reduce((sum, value) => sum + value, 0)
  const groupDeltaPp = Object.fromEntries(Object.keys(firstGroups).map(group => [group,
    firstUnknown && secondUnknown ? Math.abs(firstGroups[group] / firstUnknown - secondGroups[group] / secondUnknown) * 100
      : firstUnknown === 0 && secondUnknown === 0 ? 0 : null]))
  const complete = filledDeltas.length === recordCount && Object.values(groupDeltaPp).every(value => value !== null)
  const stable = complete && filledDeltas.every(value => value <= 1) && Object.values(groupDeltaPp).every(value => value <= 3)
  return { complete, stable, filledDeltas, groupDeltaPp }
}

function decisionPaths(groups, unknown) {
  const share = group => unknown ? groups[group] / unknown * 100 : 0
  const paths = []
  if (share('format') >= 30) paths.push('strict_json_schema')
  if (share('fidelity') >= 30) paths.push('stronger_model')
  if (share('abstention') >= 30) paths.push('column_and_input_design')
  if (share('length') >= 15) paths.push('output_length_budget')
  if (share('other') >= 30) paths.push('parser_raw_shape')
  if (share('format') < 15 && share('fidelity') < 15) paths.push('retrieval_and_column_semantics')
  return paths
}

function exactCellSet(task, entry, columns) {
  const result = entry?.result
  if (result?.before !== task.before || result.retained !== task.input.papers.length
    || !Array.isArray(result.cells) || result.cells.length !== task.input.papers.length * columns.length) return false
  const expected = new Set(task.input.papers.flatMap(paper => columns.map(column => `${paper.id}\u0000${column.key}`)))
  const actual = result.cells.map(cell => `${cell?.paperId}\u0000${cell?.columnKey}`)
  return new Set(actual).size === actual.length && actual.every(key => expected.has(key))
}

function completion(state, goldset) {
  const plan = taskPlan(goldset.inputs)
  const ids = Object.keys(state.tasks)
  const complete = ids.length === plan.length && plan.every(task => {
    const entry = state.tasks[task.id]
    return entry?.arm === task.arm && entry.status === 'completed'
      && entry.result?.recordIndex === task.recordIndex && entry.result.inputSha256 === task.inputSha256
      && exactCellSet(task, entry, goldset.columns) && entry.attempts.some(attempt => attempt.status === 'completed')
  })
  const days = complete ? [...new Set(plan.flatMap(task => state.tasks[task.id].attempts
    .filter(attempt => attempt.status === 'completed').map(attempt => attempt.day)))].sort() : []
  return { complete, crossDay: days.length >= 3, days }
}

function readGateEvidence({ artifactsDir = join(root, 'artifacts'), diagnosePath = join(root, 'functions/core/diagnose.ts') } = {}) {
  const diagnoseBytes = readFileSync(diagnosePath)
  const diagnoseSha256 = createHash('sha256').update(diagnoseBytes).digest('hex')
  const diagnoseMtime = statSync(diagnosePath).mtimeMs
  let verifyPath = null
  let negativePath = null
  let j1 = false
  let j6 = false
  try {
    const verifyDir = readdirSync(artifactsDir, { withFileTypes: true })
      .filter(entry => entry.isDirectory() && entry.name.endsWith('-verify'))
      .map(entry => join(artifactsDir, entry.name, 'manifest.json'))
      .filter(path => existsSync(path)).sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs)[0]
    if (verifyPath = verifyDir) {
      const verify = JSON.parse(readFileSync(verifyPath, 'utf8'))
      const expectedSteps = ['test', 'deno-contract', 'typecheck', 'build', 'checkDist', 'run-all']
      const rawSummary = verify.e2e?.outputDir ? join(verify.e2e.outputDir, 'run-all-summary.json') : null
      const raw = rawSummary && existsSync(rawSummary) ? JSON.parse(readFileSync(rawSummary, 'utf8')) : null
      const normalizeSuites = suites => Array.isArray(suites) ? suites.map(({ name, status, passed, total }) => ({ name, status, passed, total })) : null
      j1 = Date.parse(verify.finishedAt) >= diagnoseMtime && verify.overallRc === 0
        && Array.isArray(verify.steps) && JSON.stringify(verify.steps.map(step => step.name)) === JSON.stringify(expectedSteps)
        && verify.steps.every(step => step.rc === 0 && existsSync(join(dirname(verifyPath), `${step.name}.log`))
          && readFileSync(join(dirname(verifyPath), `${step.name}.log`), 'utf8').startsWith(`command: `)
          && readFileSync(join(dirname(verifyPath), `${step.name}.log`), 'utf8').includes('\nrc: 0\n'))
        && raw?.overallRc === 0 && verify.e2e?.overallRc === 0
        && Number.isSafeInteger(raw.totalPassed) && raw.totalPassed > 0 && raw.totalPassed === raw.totalScenarios
        && verify.e2e.totalPassed === raw.totalPassed && verify.e2e.totalScenarios === raw.totalScenarios
        && JSON.stringify(normalizeSuites(verify.e2e.suites)) === JSON.stringify(normalizeSuites(raw.suites))
        && raw.suites.length > 0 && raw.suites.every(suite => suite.status === 'PASS' && suite.passed === suite.total && suite.total > 0)
        && raw.suites.reduce((sum, suite) => sum + suite.passed, 0) === raw.totalPassed
    }
  } catch { j1 = false }
  try {
    negativePath = readdirSync(artifactsDir).filter(name => name.endsWith('-phase0-j6-negative-control.json'))
      .map(name => join(artifactsDir, name)).sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs)[0] ?? null
    if (negativePath) {
      const negative = JSON.parse(readFileSync(negativePath, 'utf8'))
      const stamp = negativePath.slice(0, -'-phase0-j6-negative-control.json'.length).split(/[\\/]/).pop()
      const log = suffix => readFileSync(join(artifactsDir, `${stamp}-phase0-j6-${suffix}.log`), 'utf8')
      const passed = text => /Test Files\s+1 passed \(1\)/.test(text) && /Tests\s+\d+ passed \(\d+\)/.test(text)
      j6 = statSync(negativePath).mtimeMs >= diagnoseMtime && negative.target === 'functions/core/diagnose.ts'
        && negative.anchorCount === 1 && negative.baselineRc === 0 && negative.mutantRc === 1 && negative.restoredRc === 0
        && negative.expectedFailureObserved === true && negative.byteIdenticalAfterRestore === true && negative.verdict === 'PASS'
        && negative.sha256Before === diagnoseSha256 && negative.sha256After === diagnoseSha256
        && passed(log('baseline')) && /1 failed/.test(log('mutant'))
        && /whitespace-normalized evidence matches the frozen pre-delegation output/.test(log('mutant'))
        && passed(log('restored'))
    }
  } catch { j6 = false }
  return { j1, j6, verifyPath, negativePath }
}

function percent(value, denominator) {
  return denominator ? `${(value / denominator * 100).toFixed(1)}` : 'n/a'
}

function groupRanges(state, arm, inputs) {
  const byPass = [1, 2].map(pass => {
    const results = taskPlan(inputs).filter(task => task.arm === arm && task.pass === pass)
      .map(task => state.tasks[task.id]).filter(task => task?.status === 'completed')
    const cells = results.flatMap(task => task.result.cells.map(cell => ({ ...cell, recordIndex: task.result.recordIndex })))
    return { cells, groups: groupCounts(cells), unknown: cells.filter(cell => cell.reason !== null).length }
  })
  return Object.fromEntries(Object.keys(byPass[0].groups).map(group => {
    const sets = byPass.map(pass => new Set(pass.cells.filter(cell => cell.reason !== null && diagnosisGroup(cell.reason) === group)
      .map(cell => `${cell.recordIndex}\u0000${cell.paperId}\u0000${cell.columnKey}`)))
    const union = new Set([...sets[0], ...sets[1]]).size
    const intersection = [...sets[0]].filter(key => sets[1].has(key)).length
    const values = byPass.map(pass => pass.unknown ? pass.groups[group] / pass.unknown * 100 : null)
    return [group, { union, intersection, min: values.every(value => value !== null) ? Math.min(...values) : null,
      max: values.every(value => value !== null) ? Math.max(...values) : null }]
  }))
}

function summarize(state, snapshot, goldset, invocation) {
  const finished = completion(state, goldset)
  const complete = finished.complete
  const gates = readGateEvidence()
  const lines = [
    '# Phase 0 模型质量上限诊断', '',
    `- 状态：${complete && finished.crossDay ? 'COMPLETE' : 'PARTIAL'}`,
    `- 性质：离线诊断；不是运行时 RSI；未发布、未消耗公网配额。`,
    `- 金标：${goldset.records.length} 条；SHA-256 \`${goldset.goldsetSha256}\``,
    `- 产品路径：abstract-only validator v3；过滤与判定均调用生产函数。`,
    `- 本轮预算：${invocation.reservations} 次 reservation；累计完成 ${snapshot.completed}/${goldset.inputs.length * 4}。`,
    `- UTC 日期：${finished.days.join(', ') || snapshot.daysObserved.join(', ') || '无'}。`, '',
    '## 实测', '',
  ]
  if (!complete) {
    lines.push('尚未完成两臂各两遍，**不出主结论**；已完成单元格仅用于续跑对账。', '')
    return lines.join('\n')
  }
  const arms = ['glm-4-flash', 'glm-4-plus']
  const plan = taskPlan(goldset.inputs)
  const stats = Object.fromEntries(arms.map(arm => {
    const results = plan.filter(task => task.arm === arm).map(task => state.tasks[task.id])
    const cells = results.flatMap(task => task.result.cells)
    return [arm, {
      results, cells, groups: groupCounts(cells), filled: cells.filter(cell => cell.reason === null).length,
      retained: results.reduce((sum, task) => sum + task.result.retained, 0),
      beforeCells: results.reduce((sum, task) => sum + task.result.before, 0) * goldset.columns.length,
    }]
  }))
  const unknown = Object.fromEntries(arms.map(arm => [arm, Object.values(stats[arm].groups).reduce((sum, value) => sum + value, 0)]))
  const perPaper = Object.fromEntries(arms.map(arm => [arm, stats[arm].retained ? stats[arm].filled / stats[arm].retained : null]))
  lines.push('| 臂 | 过滤前格 | 过滤后格 | 填格 | 未知 | 格/篇 |', '|---|---:|---:|---:|---:|---:|')
  for (const arm of arms) lines.push(`| ${arm} | ${stats[arm].beforeCells} | ${stats[arm].cells.length} | ${stats[arm].filled} | ${unknown[arm]} | ${perPaper[arm] === null ? 'n/a' : perPaper[arm].toFixed(3)} |`)
  lines.push('', '| 原因组 | flash n | flash % | plus n | plus % |', '|---|---:|---:|---:|---:|')
  for (const group of Object.keys(stats['glm-4-flash'].groups)) lines.push(`| ${group} | ${stats['glm-4-flash'].groups[group]} | ${percent(stats['glm-4-flash'].groups[group], unknown['glm-4-flash'])} | ${stats['glm-4-plus'].groups[group]} | ${percent(stats['glm-4-plus'].groups[group], unknown['glm-4-plus'])} |`)
  const paired = []
  for (let pass = 1; pass <= 2; pass += 1) {
    for (let index = 0; index < goldset.inputs.length; index += 1) {
      const flash = state.tasks[`glm-4-flash-p${pass}-r${index}`]?.result
      const plus = state.tasks[`glm-4-plus-p${pass}-r${index}`]?.result
      if (flash && plus) paired.push({ pass, recordIndex: index, delta: resultFilled(flash) - resultFilled(plus) })
    }
  }
  const consistency = Object.fromEntries(arms.map(arm => [arm, armConsistency(state, arm, goldset.inputs.length)]))
  const j2 = perPaper['glm-4-flash'] !== null && perPaper['glm-4-flash'] >= 0.5
  const j3 = arms.every(arm => stats[arm].results.length <= goldset.inputs.length * 2)
    && snapshot.plusTokens <= PLUS_TOKEN_LIMIT && snapshot.plusCostCny <= PLUS_COST_LIMIT && !snapshot.plusHalted
  const bothVolatile = arms.every(arm => !consistency[arm].stable)
  const j4 = paired.length === goldset.inputs.length * 2 && arms.every(arm => consistency[arm].complete) && !bothVolatile
  const j5 = plan.every(task => state.tasks[task.id].result.cells
    .every(cell => cell.reason !== null || cell.evidenceInAbstract))
  const crossDay = finished.crossDay
  lines.push('', '## 臂间配对差（实测）', '',
    `- 配对数：${paired.length}/${goldset.inputs.length * 2}。`,
    `- 有符号差均值：${(paired.reduce((sum, item) => sum + item.delta, 0) / paired.length).toFixed(3)} 格。`,
    `- 绝对差均值：${(paired.reduce((sum, item) => sum + Math.abs(item.delta), 0) / paired.length).toFixed(3)} 格。`,
    `- 最大绝对差：${Math.max(...paired.map(item => Math.abs(item.delta)))} 格。`, '',
    '## 臂内两遍一致性（实测）', '')
  for (const arm of arms) {
    const deltas = consistency[arm].filledDeltas
    const groupDeltas = Object.values(consistency[arm].groupDeltaPp).filter(value => value !== null)
    lines.push(`- ${arm}：${consistency[arm].stable ? '一致' : '波动'}；逐记录 filled 最大差 ${deltas.length ? Math.max(...deltas) : 'n/a'}；五组占比最大差 ${groupDeltas.length ? `${Math.max(...groupDeltas).toFixed(2)} pp` : 'n/a'}。`)
    if (!consistency[arm].stable) {
      const ranges = groupRanges(state, arm, goldset.inputs)
      for (const [group, range] of Object.entries(ranges)) lines.push(`  - ${group}：两遍占比 ${range.min === null ? 'n/a' : `${range.min.toFixed(2)}–${range.max.toFixed(2)}%`}；并集 ${range.union} 格，交集 ${range.intersection} 格。`)
    }
  }
  lines.push('', '## J1–J6', '',
    `- J1：${gates.j1 ? 'PASS' : '未验证'}；完整 verify 与 diagnose 源码指纹见 ${gates.verifyPath ? `\`${gates.verifyPath}\`` : '未找到新鲜 verify'}。`,
    `- J2：${j2 ? 'PASS' : 'FAIL'}；flash ${perPaper['glm-4-flash'] === null ? 'n/a' : perPaper['glm-4-flash'].toFixed(3)} 格/篇，阈值 0.50。`,
    `- J3：${j3 ? 'PASS' : 'FAIL'}；plus 保守上界 ${snapshot.plusTokens} tokens / ¥${snapshot.plusCostCny.toFixed(4)}。`,
    `- J4：${j4 ? 'PASS' : 'FAIL'}；五组、配对差、两遍一致性均已产出；${bothVolatile ? '两臂均波动' : '稳定性前提已纳入'}。`,
    `- J5：${j5 ? 'PASS' : 'FAIL'}；所有填格 evidenceInAbstract=true。`,
    `- J6：${gates.j6 ? 'PASS' : '未验证'}；diagnose 字节负控与当前源码指纹绑定，见 ${gates.negativePath ? `\`${gates.negativePath}\`` : '未找到负控证据'}。`,
    `- 跨日前提：${crossDay ? 'PASS' : 'FAIL'}；至少 3 个 UTC 日。`, '')
  const eligible = gates.j1 && gates.j6 && j2 && j3 && j4 && j5 && crossDay && arms.every(arm => consistency[arm].stable)
  lines.push('## 结论边界', '', eligible ? '预注册硬门通过；以下路径是诊断规则输出，不等于线上收益实测。' : '**不出主结论**：至少一项硬门、证据指纹或稳定性前提未通过。', '')
  if (eligible) {
    const paths = Object.fromEntries(arms.map(arm => [arm, decisionPaths(stats[arm].groups, unknown[arm])]))
    const shared = paths['glm-4-flash'].filter(path => paths['glm-4-plus'].includes(path))
    lines.push(`- flash 触发：${paths['glm-4-flash'].join(', ') || '无'}。`)
    lines.push(`- plus 触发：${paths['glm-4-plus'].join(', ') || '无'}。`)
    lines.push(`- 两臂共同路径：${shared.join(', ') || '无；不跨臂挑单边结果下结论'}。`)
  }
  if (arms.some(arm => !consistency[arm].stable)) lines.push('- 稳定性限制：至少一臂波动；只报告两遍区间与并集/交集，不取单遍占比作 Phase 1 决策。')
  lines.push('', '## 推断与未验证', '',
    '- A/B/C/D/E 占比是实测；由占比推断的 Phase 1 收益尚未实测。',
    '- 智谱离线臂不能证明百炼候选模型的线上收益。',
    '- 冻结金标检索分布与今天不同；J2 只检查本次可比性锚。',
    '- Schema 收益只能由格式损失占比间接推断。', '')
  return lines.join('\n')
}

function writeOutputs(runDir, state, snapshot, goldset, invocation) {
  mkdirSync(join(runDir, 'cells'), { recursive: true })
  for (const arm of ['glm-4-flash', 'glm-4-plus']) {
    for (let pass = 1; pass <= 2; pass += 1) {
      const tasks = Object.values(state.tasks).filter(task => task.arm === arm && task.status === 'completed'
        && task.id.includes(`-p${pass}-r`)).sort((a, b) => a.result.recordIndex - b.result.recordIndex)
      const lines = tasks.flatMap(task => task.result.cells.map(cell => JSON.stringify(sanitizeDiagnosis(cell))))
      writeFileSync(join(runDir, 'cells', `${arm}-${pass}.jsonl`), lines.length ? `${lines.join('\n')}\n` : '')
    }
  }
  const finished = completion(state, goldset)
  const manifest = {
    generatedAt: new Date().toISOString(),
    status: finished.complete && finished.crossDay ? 'COMPLETE' : 'PARTIAL',
    provenance: 'offline Phase 0 diagnosis; not runtime RSI; no cloud quota consumed',
    goldset: { path: goldset.path, records: goldset.records.length, sha256: goldset.goldsetSha256, columns: goldset.columns.map(column => column.key) },
    arms: [
      { model: 'glm-4-flash', endpoint: DIAGNOSIS_ENDPOINT, priceCnyPerMillion: 0 },
      { model: 'glm-4-plus', endpoint: DIAGNOSIS_ENDPOINT, priceCnyPerMillion: PLUS_PRICE_PER_MILLION },
    ],
    limits: { dailyComparisons: DAILY_COMPARE_LIMIT, runComparisons: RUN_COMPARE_LIMIT, callsPerComparison: CALLS_PER_COMPARISON, plusTokens: PLUS_TOKEN_LIMIT, plusCostCny: PLUS_COST_LIMIT },
    invocation,
    snapshot,
  }
  writeFileSync(join(runDir, 'manifest.json'), `${JSON.stringify(manifest, null, 2)}\n`)
  writeFileSync(join(runDir, 'summary.md'), summarize(state, snapshot, goldset, invocation))
  return manifest
}

function gateSelftest() {
  const dir = mkdtempSync(join(tmpdir(), 'yanban-diagnosis-gate-'))
  try {
    const diagnosePath = join(dir, 'diagnose.ts')
    const diagnoseSha256 = createHash('sha256').update(readFileSync(join(root, 'functions/core/diagnose.ts'))).digest('hex')
    writeFileSync(diagnosePath, readFileSync(join(root, 'functions/core/diagnose.ts')))
    const verifyDir = join(dir, '20261125T000000Z-verify')
    const e2eDir = join(dir, '20261125T000000Z-e2e')
    mkdirSync(verifyDir)
    mkdirSync(e2eDir)
    const steps = ['test', 'deno-contract', 'typecheck', 'build', 'checkDist', 'run-all'].map(name => ({ name, rc: 0 }))
    const suites = [{ name: 'fixture', status: 'PASS', passed: 1, total: 1 }]
    const manifest = { finishedAt: new Date(Date.now() + 1_000).toISOString(), overallRc: 0, steps,
      e2e: { outputDir: e2eDir, overallRc: 0, totalPassed: 1, totalScenarios: 1, suites } }
    writeFileSync(join(verifyDir, 'manifest.json'), JSON.stringify(manifest))
    for (const step of steps) writeFileSync(join(verifyDir, `${step.name}.log`), `command: fixture ${step.name}\nrc: 0\n`)
    writeFileSync(join(e2eDir, 'run-all-summary.json'), JSON.stringify({ overallRc: 0, totalPassed: 1, totalScenarios: 1, suites }))
    const negative = { target: 'functions/core/diagnose.ts', anchorCount: 1, baselineRc: 0, mutantRc: 1,
      restoredRc: 0, expectedFailureObserved: true, sha256Before: diagnoseSha256, sha256After: diagnoseSha256,
      byteIdenticalAfterRestore: true, verdict: 'PASS' }
    const stamp = '20261125T010000Z'
    writeFileSync(join(dir, `${stamp}-phase0-j6-negative-control.json`), JSON.stringify(negative))
    writeFileSync(join(dir, `${stamp}-phase0-j6-baseline.log`), 'Test Files  1 passed (1)\nTests  53 passed (53)\n')
    writeFileSync(join(dir, `${stamp}-phase0-j6-mutant.log`), 'Tests  53 (52 passed | 1 failed)\nwhitespace-normalized evidence matches the frozen pre-delegation output\n')
    writeFileSync(join(dir, `${stamp}-phase0-j6-restored.log`), 'Test Files  1 passed (1)\nTests  53 passed (53)\n')
    const options = { artifactsDir: dir, diagnosePath }
    const valid = readGateEvidence(options)
    assert(valid.j1 && valid.j6, `gate selftest: valid fresh evidence was rejected: ${JSON.stringify(valid)}`)
    manifest.steps.pop()
    writeFileSync(join(verifyDir, 'manifest.json'), JSON.stringify(manifest))
    assert(!readGateEvidence(options).j1, 'gate selftest: incomplete verify chain passed J1')
    manifest.steps = steps
    writeFileSync(join(verifyDir, 'manifest.json'), JSON.stringify(manifest))
    negative.sha256After = 'wrong-source'
    writeFileSync(join(dir, `${stamp}-phase0-j6-negative-control.json`), JSON.stringify(negative))
    assert(!readGateEvidence(options).j6, 'gate selftest: mismatched source hash passed J6')
    negative.sha256After = diagnoseSha256
    writeFileSync(join(dir, `${stamp}-phase0-j6-negative-control.json`), JSON.stringify(negative))
    unlinkSync(join(dir, `${stamp}-phase0-j6-mutant.log`))
    assert(!readGateEvidence(options).j6, 'gate selftest: missing mutant log passed J6')
    return { status: 'PASS', completeVerifyChain: true, sourceHashBinding: true, rawNegativeLogs: true }
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
}

async function budgetSelftest() {
  const dir = mkdtempSync(join(tmpdir(), 'yanban-diagnosis-budget-'))
  const statePath = join(dir, 'ledger.json')
  let day = '2026-11-25'
  try {
    const ledger = createBudgetLedger({ statePath, goldsetSha256: 'fixture-goldset', now: () => new Date(`${day}T00:00:00Z`) })
    for (let index = 0; index < 8; index += 1) ledger.reserve(`task-${index}`, 'run-1', 'glm-4-flash')
    assertThrows(() => ledger.reserve('task-8', 'run-1', 'glm-4-flash'), 'RUN_LIMIT', 'ninth comparison in one run')
    ledger.settle('task-0', 1, { status: 'completed', result: { usage: { totalTokens: 10 }, cells: [] } })
    assert(ledger.reserve('task-0', 'run-2', 'glm-4-flash').cached === true, 'budget selftest: completed task was not cached')
    day = '2026-11-26'
    for (let index = 0; index < 60; index += 1) ledger.reserve(`day2-task-${index}`, `run-day2-${Math.floor(index / 8)}`, 'glm-4-flash')
    assertThrows(() => ledger.reserve('day2-task-60', 'run-day2-8', 'glm-4-flash'), 'DAILY_LIMIT', 'comparison beyond daily limit')
    day = '2026-11-27'
    for (let attempt = 1; attempt <= 2; attempt += 1) {
      ledger.reserve('retry-task', 'run-9', 'glm-4-flash')
      ledger.settle('retry-task', attempt, { status: 'released', error: 'upstream_timeout' })
    }
    assertThrows(() => ledger.reserve('retry-task', 'run-9', 'glm-4-flash'), 'CALL_LIMIT', 'third model call for one comparison')
    const recoveryPath = join(dir, 'recovery.json')
    const beforeCrash = createBudgetLedger({ statePath: recoveryPath, goldsetSha256: 'fixture-goldset', now: () => new Date('2026-11-28T00:00:00Z') })
    beforeCrash.reserve('interrupted-task', 'run-crash', 'glm-4-flash')
    const afterCrash = createBudgetLedger({ statePath: recoveryPath, goldsetSha256: 'fixture-goldset', now: () => new Date('2026-11-28T00:00:00Z') })
    assert(afterCrash.snapshot().failed === 0 && afterCrash.snapshot().dailyComparisons['2026-11-28'] === 1,
      'budget selftest: interrupted call was not conservatively recovered')
    const retry = afterCrash.reserve('interrupted-task', 'run-resume', 'glm-4-flash')
    assert(retry.cached === false && retry.attempt === 2, 'budget selftest: first interrupted task was not retryable')
    const twiceInterrupted = createBudgetLedger({ statePath: recoveryPath, goldsetSha256: 'fixture-goldset', now: () => new Date('2026-11-28T00:00:00Z') })
    assert(twiceInterrupted.snapshot().failed === 1 && twiceInterrupted.snapshot().dailyComparisons['2026-11-28'] === 2,
      'budget selftest: second interrupted call was not conservatively terminal')
    assertThrows(() => twiceInterrupted.reserve('interrupted-task', 'run-resume-2', 'glm-4-flash'), 'CALL_LIMIT', 'third call after two interruptions')
    const plusPath = join(dir, 'plus.json')
    const plus = createBudgetLedger({ statePath: plusPath, goldsetSha256: 'fixture-goldset', now: () => new Date('2026-11-29T00:00:00Z') })
    plus.reserve('plus-1', 'plus-run', 'glm-4-plus', 1_800)
    plus.settle('plus-1', 1, { status: 'completed', result: { usage: { totalTokens: PLUS_TOKEN_LIMIT }, cells: [] } })
    assertThrows(() => plus.reserve('plus-2', 'plus-run', 'glm-4-plus', 1), 'PLUS_BUDGET_HALTED', 'plus arm beyond token and cost budget')
    const preflightPath = join(dir, 'plus-preflight.json')
    const preflight = createBudgetLedger({ statePath: preflightPath, goldsetSha256: 'fixture-goldset', now: () => new Date('2026-11-29T00:00:00Z') })
    assertThrows(() => preflight.reserve('plus-over-budget', 'plus-run', 'glm-4-plus', PLUS_TOKEN_LIMIT + 1),
      'PLUS_BUDGET_HALTED', 'plus call whose conservative ceiling exceeds budget')
    const failedPath = join(dir, 'plus-failed.json')
    const failed = createBudgetLedger({ statePath: failedPath, goldsetSha256: 'fixture-goldset', now: () => new Date('2026-11-29T00:00:00Z') })
    failed.reserve('plus-failed-call', 'plus-run', 'glm-4-plus', 1_800)
    failed.settle('plus-failed-call', 1, { status: 'failed', error: 'internal_error' })
    assert(failed.snapshot().plusTokens === 1_800, 'budget selftest: failed plus call without usage was not conservatively billed')
    const missingUsagePath = join(dir, 'plus-missing-usage.json')
    const missingUsage = createBudgetLedger({ statePath: missingUsagePath, goldsetSha256: 'fixture-goldset', now: () => new Date('2026-11-29T00:00:00Z') })
    missingUsage.reserve('plus-missing-usage', 'plus-run', 'glm-4-plus', 1_800)
    missingUsage.settle('plus-missing-usage', 1, { status: 'completed', result: { usage: {}, cells: [] } })
    assert(missingUsage.snapshot().plusTokens === 1_800 && missingUsage.snapshot().plusHalted,
      'budget selftest: completed plus call without usage did not fail closed')
    const lockPath = join(dir, 'ledger.lock')
    writeFileSync(lockPath, JSON.stringify({ pid: 999_999_999, runId: 'dead-run' }))
    const release = acquireLedgerLock({ lockPath, runId: 'recovery-run', isAlive: () => false })
    release()
    assert(!existsSync(lockPath), 'budget selftest: released ledger lock remained')
    writeFileSync(lockPath, JSON.stringify({ pid: process.pid, runId: 'live-run' }))
    assertThrows(() => acquireLedgerLock({ lockPath, runId: 'competing-run', isAlive: () => true }),
      'LEDGER_LOCKED', 'live ledger owner')
    writeFileSync(statePath, '{broken json')
    assertThrows(() => createBudgetLedger({ statePath, goldsetSha256: 'fixture-goldset', now: () => new Date() }), 'LEDGER_CORRUPT', 'corrupt ledger')
    return { runLimit: 8, dailyLimit: 60, callsPerComparison: 2, completedCache: true, interruptedRecovery: true, plusBudgetHalt: true, corruptFailClosed: true }
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
}

function httpUrl(value) {
  if (typeof value !== 'string') return null
  try {
    const url = new URL(value)
    return url.protocol === 'https:' || url.protocol === 'http:' ? value : null
  } catch {
    return null
  }
}

function synthesizePaper(paper, record) {
  if (!paper || typeof paper.id !== 'string' || paper.id.trim() === ''
    || typeof paper.title !== 'string' || paper.title.trim() === ''
    || typeof paper.abstract !== 'string' || !PAPER_SOURCES.includes(paper.source)
    || !(paper.doi === null || typeof paper.doi === 'string')) throw new Error('GOLDSET_SHAPE_INVALID')
  const doi = paper.doi?.trim() || ''
  const doiUrl = doi ? httpUrl(doi) ?? `https://doi.org/${doi}` : null
  return {
    key: paperKey({ doi, title: paper.title }),
    id: paper.id,
    title: paper.title,
    abstract: paper.abstract,
    authors: [],
    year: typeof paper.year === 'number' && Number.isInteger(paper.year) ? paper.year : null,
    doi: doi || null,
    url: doiUrl ?? httpUrl(record.source_url) ?? `https://example.invalid/p/${paper.id}`,
    source: paper.source,
    status: 'unread',
    exclusionReason: '',
  }
}

function loadGoldset(path = GOLDSET_PATH) {
  const bytes = readFileSync(path)
  const lines = bytes.toString('utf8').trim().split('\n')
  if (lines.length !== 36 || lines.some(line => line.trim() === '')) throw new Error('GOLDSET_RECORD_COUNT_INVALID')
  const records = lines.map(line => JSON.parse(line))
  const columns = records[0]?.matrix?.columns
  if (!Array.isArray(columns) || columns.length === 0 || columns.some(column =>
    typeof column.key !== 'string' || typeof column.label !== 'string')) throw new Error('GOLDSET_COLUMNS_INVALID')
  const columnSignature = JSON.stringify(columns.map(column => column.key))
  const inputs = records.map((record, recordIndex) => {
    if (!Array.isArray(record.papers) || record.papers.length === 0
      || JSON.stringify(record.matrix?.columns?.map(column => column.key)) !== columnSignature) {
      throw new Error(`GOLDSET_RECORD_INVALID:${recordIndex}`)
    }
    const papers = record.papers.map(paper => synthesizePaper(paper, record))
    const filtered = filterCompareCandidates(papers)
    const input = { requestId: `diagnosis-r${recordIndex}`, papers: filtered.papers, columns }
    return {
      recordIndex,
      input,
      inputSha256: createHash('sha256').update(JSON.stringify({
        papers: filtered.papers.map(({ id, title, abstract }) => ({ id, title, abstract })), columns,
      })).digest('hex'),
      before: papers.length,
    }
  })
  return {
    path,
    records,
    columns,
    inputs,
    goldsetSha256: createHash('sha256').update(bytes).digest('hex'),
  }
}

function taskPlan(inputs) {
  const tasks = []
  for (let pass = 1; pass <= 2; pass += 1) {
    for (const item of inputs) {
      for (const arm of ['glm-4-flash', 'glm-4-plus']) tasks.push({ id: `${arm}-p${pass}-r${item.recordIndex}`, arm, pass, ...item })
    }
  }
  return tasks
}

function compareTokenCeiling(input, model) {
  const prompt = buildComparePrompt(input)
  const body = JSON.stringify({
    model,
    messages: [{ role: 'system', content: prompt.system }, { role: 'user', content: prompt.user }],
    temperature: 0,
    max_tokens: MAX_OUTPUT_TOKENS,
    enable_thinking: false,
  })
  return Buffer.byteLength(body, 'utf8') + MAX_OUTPUT_TOKENS
}

function rawShape(items) {
  const rows = items.filter(item => item && typeof item === 'object' && !Array.isArray(item))
  return {
    itemCount: items.length,
    objectRows: rows.length,
    idStrings: rows.filter(row => typeof row.id === 'string').length,
    cellKeys: rows.reduce((sum, row) => sum + Object.keys(row).filter(key => key !== 'id').length, 0),
  }
}

function utcDay(date) {
  if (!(date instanceof Date) || !Number.isFinite(date.getTime())) throw new Error('INVALID_CLOCK')
  return date.toISOString().slice(0, 10)
}

function processAlive(pid) {
  try {
    process.kill(pid, 0)
    return true
  } catch (error) {
    return error?.code === 'EPERM'
  }
}

function acquireLedgerLock({ lockPath, runId, pid = process.pid, isAlive = processAlive }) {
  const owner = JSON.stringify({ pid, runId, createdAt: new Date().toISOString() })
  try {
    writeFileSync(lockPath, owner, { flag: 'wx' })
  } catch (error) {
    if (error?.code !== 'EEXIST') throw error
    let previous
    try {
      previous = readFileSync(lockPath, 'utf8')
      const parsed = JSON.parse(previous)
      if (!Number.isSafeInteger(parsed.pid) || typeof parsed.runId !== 'string' || isAlive(parsed.pid)) {
        throw new Error('LEDGER_LOCKED')
      }
    } catch {
      throw new Error('LEDGER_LOCKED')
    }
    if (readFileSync(lockPath, 'utf8') !== previous) throw new Error('LEDGER_LOCKED')
    unlinkSync(lockPath)
    try {
      writeFileSync(lockPath, owner, { flag: 'wx' })
    } catch {
      throw new Error('LEDGER_LOCKED')
    }
  }
  return () => {
    try {
      if (readFileSync(lockPath, 'utf8') === owner) unlinkSync(lockPath)
    } catch { /* another owner may already have replaced it */ }
  }
}

function createBudgetLedger({ statePath, goldsetSha256, now = () => new Date() }) {
  const persist = state => {
    mkdirSync(dirname(statePath), { recursive: true })
    const temporary = `${statePath}.${process.pid}.tmp`
    writeFileSync(temporary, `${JSON.stringify(state, null, 2)}\n`)
    renameSync(temporary, statePath)
  }
  const load = () => {
    if (!existsSync(statePath)) {
      const initial = { schema: 1, goldsetSha256, plusHalted: false, tasks: {} }
      persist(initial)
      return initial
    }
    let state
    try {
      state = JSON.parse(readFileSync(statePath, 'utf8'))
    } catch {
      throw new Error('LEDGER_CORRUPT')
    }
    if (state?.schema !== 1 || state.goldsetSha256 !== goldsetSha256
      || typeof state.plusHalted !== 'boolean' || !state.tasks || typeof state.tasks !== 'object' || Array.isArray(state.tasks)) {
      throw new Error('LEDGER_CORRUPT')
    }
    let recovered = false
    for (const task of Object.values(state.tasks)) {
      if (!task || !Array.isArray(task.attempts)) throw new Error('LEDGER_CORRUPT')
      for (const attempt of task.attempts) {
        if (attempt.status === 'running') {
          attempt.status = 'interrupted'
          task.status = task.attempts.length >= CALLS_PER_COMPARISON ? 'failed' : 'pending'
          task.error = task.status === 'failed' ? 'INTERRUPTED' : undefined
          recovered = true
        }
      }
    }
    if (recovered) persist(state)
    return state
  }
  const state = load()
  const allAttempts = () => Object.values(state.tasks).flatMap(task => task.attempts)
  const plusTokens = () => Object.values(state.tasks)
    .filter(task => task.arm === 'glm-4-plus')
    .flatMap(task => task.attempts)
    .reduce((sum, attempt) => sum + (attempt.billableTokens
      ?? (attempt.status === 'completed' ? attempt.usage?.totalTokens : attempt.reservedTokens) ?? 0), 0)
  const reserve = (taskId, runId, arm, reservedTokens = 0) => {
    if (!['glm-4-flash', 'glm-4-plus'].includes(arm)) throw new Error('INVALID_ARM')
    if (!Number.isSafeInteger(reservedTokens) || reservedTokens < 0
      || (arm === 'glm-4-plus' && reservedTokens === 0)) throw new Error('INVALID_TOKEN_RESERVATION')
    let task = state.tasks[taskId]
    if (task === undefined) {
      task = { id: taskId, arm, status: 'pending', attempts: [] }
      state.tasks[taskId] = task
    }
    if (task.arm !== arm) throw new Error('TASK_ARM_MISMATCH')
    if (task.status === 'completed') return { cached: true, result: task.result }
    if (task.attempts.length >= CALLS_PER_COMPARISON) throw new Error('CALL_LIMIT')
    if (task.status === 'failed') throw new Error('TASK_TERMINAL')
    const current = now()
    const day = utcDay(current)
    const runAttempts = allAttempts().filter(attempt => attempt.runId === runId)
    if (runAttempts.length >= RUN_COMPARE_LIMIT) throw new Error('RUN_LIMIT')
    const dailyAttempts = allAttempts().filter(attempt => attempt.day === day && attempt.status !== 'released')
    if (dailyAttempts.length >= DAILY_COMPARE_LIMIT) throw new Error('DAILY_LIMIT')
    const tokens = plusTokens()
    if (arm === 'glm-4-plus' && (state.plusHalted || tokens + reservedTokens > PLUS_TOKEN_LIMIT
      || (tokens + reservedTokens) * PLUS_PRICE_PER_MILLION / 1_000_000 > PLUS_COST_LIMIT)) {
      throw new Error('PLUS_BUDGET_HALTED')
    }
    const attempt = task.attempts.length + 1
    task.attempts.push({ number: attempt, runId, day, startedAt: current.toISOString(), status: 'running', reservedTokens })
    task.status = 'running'
    persist(state)
    return { cached: false, taskId, attempt, day }
  }
  const settle = (taskId, attemptNumber, outcome) => {
    const task = state.tasks[taskId]
    const attempt = task?.attempts.find(item => item.number === attemptNumber)
    if (!attempt || attempt.status !== 'running') throw new Error('ATTEMPT_NOT_RUNNING')
    const finishedAt = now().toISOString()
    if (outcome.status === 'completed') {
      const actualTokens = outcome.result?.usage?.totalTokens
      const usageKnown = Number.isSafeInteger(actualTokens) && actualTokens >= 0
      attempt.status = 'completed'
      attempt.finishedAt = finishedAt
      attempt.billableTokens = usageKnown ? actualTokens : attempt.reservedTokens
      attempt.usage = usageKnown ? { totalTokens: actualTokens } : undefined
      task.status = 'completed'
      task.result = outcome.result
      if (task.arm === 'glm-4-plus' && (!usageKnown || actualTokens > attempt.reservedTokens)) state.plusHalted = true
    } else if (outcome.status === 'released') {
      attempt.status = 'released'
      attempt.finishedAt = finishedAt
      attempt.error = outcome.error
      if (task.attempts.length >= CALLS_PER_COMPARISON) {
        task.status = 'failed'
        task.error = outcome.error
      } else {
        task.status = 'pending'
      }
    } else if (outcome.status === 'failed') {
      attempt.status = 'failed'
      attempt.finishedAt = finishedAt
      attempt.error = outcome.error
      task.status = 'failed'
      task.error = outcome.error
    } else {
      throw new Error('INVALID_OUTCOME')
    }
    persist(state)
  }
  const snapshot = () => ({
    statePath,
    goldsetSha256,
    tasks: Object.keys(state.tasks).length,
    completed: Object.values(state.tasks).filter(task => task.status === 'completed').length,
    failed: Object.values(state.tasks).filter(task => task.status === 'failed').length,
    daysObserved: [...new Set(allAttempts().filter(attempt => attempt.status !== 'released').map(attempt => attempt.day))].sort(),
    dailyComparisons: Object.fromEntries([...new Set(allAttempts().map(attempt => attempt.day))].sort()
      .map(day => [day, allAttempts().filter(attempt => attempt.day === day && attempt.status !== 'released').length])),
    plusTokens: plusTokens(),
    plusCostCny: plusTokens() * PLUS_PRICE_PER_MILLION / 1_000_000,
    plusHalted: state.plusHalted,
  })
  return { reserve, settle, snapshot, state }
}

function assertThrows(callback, code, label) {
  try {
    callback()
  } catch (error) {
    assert(error instanceof Error && error.message === code, `selftest: ${label} failed with wrong error: ${error?.message}`)
    return
  }
  throw new Error(`selftest: ${label} did not fail closed with ${code}`)
}

async function selftest() {
  const budget = await budgetSelftest()
  const papers = [
    makePaper('fixture-honest'),
    makePaper('fixture-paraphrase'),
    makePaper('fixture-wrong-id'),
    makePaper('fixture-title-only', { title: TITLE_ONLY_TITLE }),
    makePaper('fixture-empty', { abstract: '   ' }),
    makePaper('fixture-retracted', { abstract: FIXTURE_ABSTRACT, retracted: true }),
  ]
  const filtered = filterCompareCandidates(papers)
  assert(filtered.papers.length === 4, 'selftest: expected four retained papers')
  assert(filtered.dropped.map(item => item.reason).join(',') === 'empty_abstract,retracted',
    'selftest: product candidate filter reasons changed')
  assert(filterCompareCandidates([papers[0], { ...papers[0], id: 'fixture-duplicate' }]).dropped[0].reason === 'duplicate',
    'selftest: product duplicate filter changed')

  const input = { requestId: 'model-diagnosis-selftest', papers: filtered.papers, columns: COLUMNS }
  const prompt = buildComparePrompt(input)
  const rawItems = [
    {
      id: 'fixture-honest',
      design: { answer: FIXTURE_ANSWER, evidence: FIXTURE_EVIDENCE },
      finding: { answer: '未知', evidence: '' },
      limitation: { answer: FIXTURE_ANSWER, evidence: 'We use CLIP to embed URLx' },
    },
    {
      id: 'fixture-paraphrase',
      design: { answer: FIXTURE_ANSWER, evidence: 'The system embeds URLs with CLIP.' },
    },
    { id: 'fixture-id-typo' },
    {
      id: 'fixture-title-only',
      design: { answer: TITLE_ONLY_TITLE, evidence: TITLE_ONLY_TITLE },
    },
  ]
  const requests = []
  const fakeFetch = async (url, init) => {
    requests.push({ url, body: JSON.parse(init.body) })
    return new Response(JSON.stringify({
      choices: [{ message: { role: 'assistant', content: JSON.stringify(rawItems) }, finish_reason: 'stop' }],
      usage: { prompt_tokens: 100, completion_tokens: 40, total_tokens: 140 },
    }), { status: 200, headers: { 'content-type': 'application/json' } })
  }
  const raw = await compareRawWithGlm(input, {
    fetch: fakeFetch,
    readKey: () => 'selftest-only-not-a-credential',
    endpoint: DIAGNOSIS_ENDPOINT,
    model: DIAGNOSIS_MODEL,
    log: () => {},
  })
  assert(requests.length === 1, 'selftest: fake provider must be called exactly once')
  assert(requests[0].url === DIAGNOSIS_ENDPOINT, 'selftest: diagnostic endpoint was not applied')
  assert(requests[0].body.model === DIAGNOSIS_MODEL, 'selftest: diagnostic model was not applied')
  assert(requests[0].body.messages[0].content === prompt.system, 'selftest: production system prompt changed')
  assert(requests[0].body.messages[1].content === prompt.user, 'selftest: production user prompt changed')
  assert(compareTokenCeiling(input, DIAGNOSIS_MODEL) === Buffer.byteLength(JSON.stringify(requests[0].body), 'utf8') + MAX_OUTPUT_TOKENS,
    'selftest: conservative plus token ceiling does not cover the real request and output cap')
  assert(raw.items.length === rawItems.length && raw.finish_reason === 'stop', 'selftest: raw seam did not preserve model output')
  assert(raw.usage.totalTokens === 140, 'selftest: sanitized token usage missing')

  const diagnosed = diagnoseMatrixPayload(raw.items, filtered.papers, COLUMNS)
  const records = diagnosed.diagnoses.map(sanitizeDiagnosis)
  const serialized = JSON.stringify(records)
  for (const forbidden of [FIXTURE_TITLE, TITLE_ONLY_TITLE, FIXTURE_ABSTRACT, FIXTURE_EVIDENCE, FIXTURE_ANSWER, 'selftest-only-not-a-credential']) {
    assert(!serialized.includes(forbidden), `selftest: forbidden fixture content persisted: ${forbidden}`)
  }
  const allowedKeys = ['paperId', 'columnKey', 'reason', 'answerLen', 'evidenceLen', 'evidenceInAbstract', 'evidenceInTitle']
  for (const record of records) {
    assert(Object.keys(record).join(',') === allowedKeys.join(','), 'selftest: diagnosis record contains an unapproved field')
  }
  const counts = groupCounts(diagnosed.diagnoses)
  assert(counts.fidelity >= 3, 'selftest: paraphrase and title-only evidence must be fidelity losses')
  assert(diagnosed.diagnoses.filter(entry => entry.paperId === 'fixture-wrong-id')
    .every(entry => entry.reason === 'paper_id_not_found'), 'selftest NEGATIVE_CONTROL id_typo did not attribute paper_id_not_found')
  assert(diagnosed.diagnoses.some(entry => entry.paperId === 'fixture-paraphrase' && entry.columnKey === 'design'
    && entry.reason === 'evidence_not_substring'), 'selftest NEGATIVE_CONTROL paraphrase did not attribute evidence_not_substring')
  assert(diagnosed.diagnoses.some(entry => entry.paperId === 'fixture-title-only' && entry.columnKey === 'design'
    && entry.reason === 'evidence_not_substring' && entry.evidenceInTitle && !entry.evidenceInAbstract),
  'selftest: title-only evidence must be rejected and identified without persistence')
  assert(diagnosed.matrix.filled === 1 && diagnosed.matrix.total === 12, 'selftest: v3 matrix counts changed')

  console.log(JSON.stringify({
    status: 'PASS', fetchCalls: requests.length, budget, before: papers.length, retained: filtered.papers.length,
    dropped: filtered.dropped.map(item => item.reason), total: diagnosed.matrix.total, filled: diagnosed.matrix.filled,
    groups: counts, negativeControls: { id_typo: 'paper_id_not_found', paraphrase: 'evidence_not_substring' },
    records,
  }, null, 2))
  console.log('MODEL_DIAGNOSIS_SELFTEST=PASS')
}

async function orchestrationSelftest() {
  const dir = mkdtempSync(join(tmpdir(), 'yanban-diagnosis-orchestration-'))
  try {
    const goldset = loadGoldset()
    const plan = taskPlan(goldset.inputs)
    assert(plan.length === 144 && new Set(plan.map(task => task.id)).size === 144,
      'orchestration selftest: expected 144 unique two-arm tasks')
    for (let index = 0; index < plan.length; index += 2) {
      assert(plan[index].pass === plan[index + 1].pass && plan[index].recordIndex === plan[index + 1].recordIndex
        && plan[index].arm !== plan[index + 1].arm, 'orchestration selftest: arms are not paired within each run window')
    }
    const statePath = join(dir, 'ledger.json')
    let day = '2026-11-25'
    const ledger = createBudgetLedger({ statePath, goldsetSha256: goldset.goldsetSha256,
      now: () => new Date(`${day}T00:00:00Z`) })
    const invocation = { runId: 'orchestration-selftest', reservations: 0, completed: 0, released: 0, errors: {}, stopReason: null }
    for (const [index, task] of plan.entries()) {
      day = `2026-11-${25 + Math.floor(index / 48)}`
      const reservation = ledger.reserve(task.id, `dry-run-${Math.floor(index / 8)}`, task.arm,
        task.arm === 'glm-4-plus' ? 100 : 0)
      const items = task.input.papers.map(paper => ({ id: paper.id, ...Object.fromEntries(goldset.columns.map((column, columnIndex) => {
        const evidence = columnIndex === 0 ? paper.abstract.slice(0, 120) : ''
        return [column.key, columnIndex === 0 ? { answer: evidence, evidence } : { answer: '未知', evidence: '' }]
      })) }))
      const { diagnoses } = diagnoseMatrixPayload(items, task.input.papers, goldset.columns)
      const cells = diagnoses.map(sanitizeDiagnosis)
      ledger.settle(task.id, reservation.attempt, { status: 'completed', result: {
        recordIndex: task.recordIndex, inputSha256: task.inputSha256, before: task.before,
        retained: task.input.papers.length, dropped: [], rawShape: { itemCount: 0, objectRows: 0, idStrings: 0, cellKeys: 0 },
        finishReason: 'stop', usage: { totalTokens: 100 }, cells,
      } })
      invocation.reservations += 1
      invocation.completed += 1
    }
    const snapshot = ledger.snapshot()
    assert(snapshot.completed === 144 && snapshot.failed === 0 && snapshot.daysObserved.length === 3,
      'orchestration selftest: cross-day budget plan did not complete')
    const runDir = join(dir, 'output')
    const manifest = writeOutputs(runDir, ledger.state, snapshot, goldset, invocation)
    assert(manifest.status === 'COMPLETE', 'orchestration selftest: complete plan was not marked COMPLETE')
    const expectedLines = goldset.inputs.reduce((sum, item) => sum + item.input.papers.length, 0) * goldset.columns.length
    for (const arm of ['glm-4-flash', 'glm-4-plus']) {
      for (let pass = 1; pass <= 2; pass += 1) {
        const lines = readFileSync(join(runDir, 'cells', `${arm}-${pass}.jsonl`), 'utf8').trim().split('\n')
        assert(lines.length === expectedLines, `orchestration selftest: wrong cell count for ${arm} pass ${pass}`)
      }
    }
    const summary = readFileSync(join(runDir, 'summary.md'), 'utf8')
    const beforeCells = goldset.inputs.reduce((sum, item) => sum + item.before, 0) * goldset.columns.length * 2
    assert(summary.includes(`| glm-4-flash | ${beforeCells} |`), `orchestration selftest: pre-filter denominator is not cell-based; expected ${beforeCells}; actual ${summary.split('\n').find(line => line.startsWith('| glm-4-flash |'))}`)
    assert(summary.includes('- J2：PASS'), 'orchestration selftest: comparable fixture failed J2')
    const singleVolatile = JSON.parse(JSON.stringify(ledger.state))
    for (const arm of ['glm-4-plus']) {
      const task = singleVolatile.tasks[`${arm}-p2-r0`]
      for (const cell of task.result.cells.filter(entry => entry.reason !== null).slice(0, 2)) {
        cell.reason = null
        cell.evidenceInAbstract = true
      }
    }
    const singleSummary = summarize(singleVolatile, snapshot, goldset, invocation)
    assert(!singleSummary.includes('预注册硬门通过'), 'orchestration selftest: volatile arm fed a single-value decision')
    assert(singleSummary.includes('稳定性限制'), 'orchestration selftest: volatile arm limitation missing')
    const bothVolatile = JSON.parse(JSON.stringify(singleVolatile))
    const task = bothVolatile.tasks['glm-4-flash-p2-r0']
    for (const cell of task.result.cells.filter(entry => entry.reason !== null).slice(0, 2)) {
      cell.reason = null
      cell.evidenceInAbstract = true
    }
    const bothSummary = summarize(bothVolatile, snapshot, goldset, invocation)
    assert(bothSummary.includes('- J4：FAIL') && !bothSummary.includes('预注册硬门通过'),
      'orchestration selftest: two volatile arms did not fail J4')
    const mismatched = JSON.parse(JSON.stringify(ledger.state))
    const removed = mismatched.tasks['glm-4-flash-p1-r0']
    mismatched.tasks['unplanned-task'] = removed
    delete mismatched.tasks['glm-4-flash-p1-r0']
    const mismatchedSnapshot = { ...snapshot, completed: 144 }
    assert(writeOutputs(join(dir, 'mismatched'), mismatched, mismatchedSnapshot, goldset, invocation).status === 'PARTIAL',
      'orchestration selftest: unplanned task substituted for a planned task')
    const sameDay = JSON.parse(JSON.stringify(ledger.state))
    for (const task of Object.values(sameDay.tasks)) for (const attempt of task.attempts) attempt.day = '2026-11-25'
    assert(writeOutputs(join(dir, 'same-day'), sameDay, snapshot, goldset, invocation).status === 'PARTIAL',
      'orchestration selftest: same-day attempts satisfied the cross-day prerequisite')
    const wrongInput = JSON.parse(JSON.stringify(ledger.state))
    wrongInput.tasks['glm-4-flash-p1-r0'].result.inputSha256 = 'wrong-input'
    assert(writeOutputs(join(dir, 'wrong-input'), wrongInput, snapshot, goldset, invocation).status === 'PARTIAL',
      'orchestration selftest: mismatched input identity satisfied exact plan completion')
    const emptyCells = JSON.parse(JSON.stringify(ledger.state))
    emptyCells.tasks['glm-4-flash-p1-r0'].result.cells = []
    assert(writeOutputs(join(dir, 'empty-cells'), emptyCells, snapshot, goldset, invocation).status === 'PARTIAL',
      'orchestration selftest: empty cells satisfied exact plan completion')
    return { status: 'PASS', tasks: plan.length, days: snapshot.daysObserved.length,
      cellLinesPerFile: expectedLines, beforeCells, volatileArmBoundary: true, bothVolatileJ4: true, exactPlanIdentity: true }
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
}

function safeModelError(error) {
  const message = error instanceof Error ? error.message : ''
  return GLM_ERROR_CODES.includes(message) ? message : 'internal_error'
}

async function runDiagnosis() {
  const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
  const runDir = resolve(root, 'artifacts', `${stamp}-model-diagnosis`)
  const statePath = resolve(root, 'artifacts/model-diagnosis-ledger.json')
  const lockPath = `${statePath}.lock`
  const invocation = { runId: stamp, startedAt: new Date().toISOString(), reservations: 0, completed: 0, released: 0, errors: {}, stopReason: null }
  mkdirSync(runDir, { recursive: true })
  const fail = (code, rc = 1) => {
    const failure = { generatedAt: new Date().toISOString(), status: 'BLOCKED', error: code, winner: null, invocation }
    writeFileSync(join(runDir, 'failure.json'), `${JSON.stringify(failure, null, 2)}\n`)
    console.error(`model-diagnosis BLOCKED: ${code}`)
    console.log(`EVIDENCE_DIR=${runDir}`)
    return rc
  }
  const key = process.env.GLM_API_KEY
  if (!key) return fail('GLM_API_KEY_MISSING', 2)
  let goldset
  try {
    goldset = loadGoldset()
  } catch (error) {
    return fail(safeModelError(error) === 'internal_error' && error instanceof Error && error.message.startsWith('GOLDSET_')
      ? error.message : 'GOLDSET_UNAVAILABLE', 2)
  }
  let releaseLock
  try {
    releaseLock = acquireLedgerLock({ lockPath, runId: stamp })
  } catch {
    return fail('LEDGER_LOCKED', 2)
  }
  try {
    const ledger = createBudgetLedger({ statePath, goldsetSha256: goldset.goldsetSha256 })
    const plan = taskPlan(goldset.inputs)
    outer: for (const task of plan) {
      if (invocation.reservations >= RUN_COMPARE_LIMIT) {
        invocation.stopReason = 'RUN_LIMIT'
        break
      }
      if (ledger.state.tasks[task.id]?.status === 'completed') continue
      if (ledger.state.tasks[task.id]?.status === 'failed') continue
      while (invocation.reservations < RUN_COMPARE_LIMIT) {
        let reservation
        try {
          reservation = ledger.reserve(task.id, stamp, task.arm,
            task.arm === 'glm-4-plus' ? compareTokenCeiling(task.input, task.arm) : 0)
        } catch (error) {
          invocation.stopReason = error instanceof Error ? error.message : 'LEDGER_ERROR'
          break outer
        }
        if (reservation.cached) break
        invocation.reservations += 1
        try {
          const raw = await compareRawWithGlm(task.input, {
            readKey: () => key,
            endpoint: DIAGNOSIS_ENDPOINT,
            model: task.arm,
            log: () => {},
          })
          const filtered = filterCompareCandidates(task.input.papers)
          const diagnosed = diagnoseMatrixPayload(raw.items, filtered.papers, goldset.columns)
          const result = {
            recordIndex: task.recordIndex,
            inputSha256: task.inputSha256,
            before: task.before,
            retained: filtered.papers.length,
            dropped: filtered.dropped.map(item => item.reason),
            rawShape: rawShape(raw.items),
            finishReason: raw.finish_reason,
            usage: raw.usage,
            cells: diagnosed.diagnoses.map(sanitizeDiagnosis),
          }
          ledger.settle(task.id, reservation.attempt, { status: 'completed', result })
          invocation.completed += 1
          writeOutputs(runDir, ledger.state, ledger.snapshot(), goldset, invocation)
          break
        } catch (error) {
          const code = safeModelError(error)
          invocation.errors[code] = (invocation.errors[code] ?? 0) + 1
          const transient = ['upstream_rate_limited', 'upstream_timeout', 'internal_error'].includes(code)
          ledger.settle(task.id, reservation.attempt, { status: transient ? 'released' : 'failed', error: code })
          if (transient) invocation.released += 1
          writeOutputs(runDir, ledger.state, ledger.snapshot(), goldset, invocation)
          if (!transient || reservation.attempt >= CALLS_PER_COMPARISON) break
        }
      }
    }
    const snapshot = ledger.snapshot()
    const manifest = writeOutputs(runDir, ledger.state, snapshot, goldset, invocation)
    console.log(JSON.stringify({ status: manifest.status, completed: snapshot.completed, total: goldset.inputs.length * 4,
      invocation, snapshot }, null, 2))
    console.log(`EVIDENCE_DIR=${runDir}`)
    if (snapshot.failed > 0) return 1
    return manifest.status === 'COMPLETE' ? 0 : 2
  } catch (error) {
    return fail(error instanceof Error && ['LEDGER_CORRUPT', 'LEDGER_LOCKED'].includes(error.message)
      ? error.message : 'DIAGNOSIS_INTERNAL_ERROR')
  } finally {
    releaseLock?.()
  }
}

if (process.argv.includes('--selftest')) {
  try {
    await selftest()
  } catch (error) {
    console.error(`MODEL_DIAGNOSIS_SELFTEST=FAIL ${error instanceof Error ? error.message : String(error)}`)
    process.exitCode = 1
  }
} else if (process.argv.includes('--orchestration-selftest')) {
  try {
    const result = await orchestrationSelftest()
    console.log(JSON.stringify(result, null, 2))
    console.log('MODEL_DIAGNOSIS_ORCHESTRATION_SELFTEST=PASS')
  } catch (error) {
    console.error(`MODEL_DIAGNOSIS_ORCHESTRATION_SELFTEST=FAIL ${error instanceof Error ? error.message : String(error)}`)
    process.exitCode = 1
  }
} else if (process.argv.includes('--gate-selftest')) {
  try {
    const result = gateSelftest()
    console.log(JSON.stringify(result, null, 2))
    console.log('MODEL_DIAGNOSIS_GATE_SELFTEST=PASS')
  } catch (error) {
    console.error(`MODEL_DIAGNOSIS_GATE_SELFTEST=FAIL ${error instanceof Error ? error.message : String(error)}`)
    process.exitCode = 1
  }
} else if (process.argv.includes('--gate-status')) {
  const gates = readGateEvidence()
  console.log(JSON.stringify(gates, null, 2))
  console.log(`MODEL_DIAGNOSIS_GATE_STATUS=${gates.j1 && gates.j6 ? 'PASS' : 'FAIL'}`)
  if (!gates.j1 || !gates.j6) process.exitCode = 1
} else if (process.argv.includes('run')) {
  process.exitCode = await runDiagnosis()
} else {
  console.error('model-diagnosis: use --selftest or run.')
  process.exitCode = 2
}
