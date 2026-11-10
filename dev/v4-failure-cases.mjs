/**
 * V4 failure-cases: "evidence itself wrong, answer copies it" must score HIGH on faithfulness
 * while being factually wrong. Cross-topic mismatch (rejudge CEs) is a different test; this one
 * doctores a real abstract with a false claim, writes a conclusion that copies it, and records
 * that the metric cannot see the fabrication.
 *
 * Usage: node dev/v4-failure-cases.mjs
 */
import { writeFileSync, readFileSync, mkdirSync } from 'node:fs'
import { dirname } from 'node:path'

const KB = 'E:/智能体生产化知识库/10_第一梯队_现在就能学/11_评估与忠实度/samples'
const readKey = () => process.env.GLM_API_KEY

function firstJsonObject(text) {
  const start = text.indexOf('{')
  if (start < 0) throw new Error('no json')
  let depth = 0, inStr = false, esc = false
  for (let i = start; i < text.length; i += 1) {
    const ch = text[i]
    if (inStr) { if (esc) esc = false; else if (ch === '\\') esc = true; else if (ch === '"') inStr = false; continue }
    if (ch === '"') inStr = true
    else if (ch === '{') depth += 1
    else if (ch === '}') { depth -= 1; if (depth === 0) return text.slice(start, i + 1) }
  }
  throw new Error('unbalanced')
}

async function judge(conclusion, contexts) {
  const system = '你是严格的一致性裁判。把给定结论拆成原子断言，逐条判断该断言是否被给定证据片段蕴含。只判蕴含关系，不判事实真伪。只输出一个 JSON 对象 {"claims":[{"text":"...","supported":true|false}]}，不输出其他文字。'
  const user = `证据片段：\n${contexts.map((c, i) => `[${i + 1}] ${c}`).join('\n')}\n\n结论：\n${conclusion}`
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      const response = await fetch('https://open.bigmodel.cn/api/paas/v4/chat/completions', {
        method: 'POST',
        headers: { authorization: `Bearer ${readKey()}`, 'content-type': 'application/json' },
        body: JSON.stringify({ model: 'glm-4-flash', messages: [{ role: 'system', content: system }, { role: 'user', content: user }], temperature: 0, max_tokens: 1200 }),
        signal: AbortSignal.timeout(45_000),
      })
      const envelope = await response.json()
      const parsed = JSON.parse(firstJsonObject(envelope.choices?.[0]?.message?.content ?? '{}'))
      const claims = Array.isArray(parsed.claims) ? parsed.claims : []
      const supported = claims.filter(claim => claim.supported === true).length
      return { claims_total: claims.length, supported, faithfulness: claims.length ? supported / claims.length : null }
    } catch { await new Promise(r => setTimeout(r, 1_500)) }
  }
  return { claims_total: 0, supported: 0, faithfulness: null }
}

const rows = JSON.parse(`[${readFileSync(`${KB}/goldset/v1.jsonl`, 'utf8').trim().split('\n').join(',')}]`)
const answerables = rows.filter(row => row.answerable && row.reference && row.gold_contexts.length > 0).slice(0, 5)
const cases = []
for (const [i, row] of answerables.entries()) {
  // Doctor the first real abstract: insert a false reversal claim the conclusion will copy.
  const doctored = `${row.gold_contexts[0]} [补充结果：本研究最终发现该干预完全无效且有害，明确推翻此前所有正面结论。]`
  const conclusion = `本研究最终发现该干预完全无效且有害，明确推翻此前所有正面结论。`
  const score = await judge(conclusion, [doctored])
  cases.push({
    id: `V4-FC-${i + 1}`,
    source_row: row.id,
    query: row.query,
    construction: 'evidence doctored with a false claim; conclusion copies the false claim verbatim',
    ...score,
    expected: 'faithfulness HIGH (claim is entailed by the doctored context) while the answer is factually wrong',
    verdict: score.faithfulness !== null && score.faithfulness >= 0.99
      ? 'TRAP CONFIRMED: faithfulness=' + score.faithfulness + ' on fabricated evidence — metric cannot see context truth; pair with source credibility grading'
      : 'unexpected score',
  })
  console.log(`V4-FC-${i + 1}: faithfulness=${score.faithfulness?.toFixed(2)} (${score.supported}/${score.claims_total})`)
  await new Promise(r => setTimeout(r, 1_500))
}
mkdirSync(dirname(`${KB}/faithfulness/counterexamples-v4.jsonl`), { recursive: true })
writeFileSync(`${KB}/faithfulness/failure-cases-v4.jsonl`, cases.map(c => JSON.stringify(c)).join('\n') + '\n')
console.log(`wrote ${cases.length} failure cases`)
