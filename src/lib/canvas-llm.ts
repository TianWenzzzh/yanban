import { completeWithByo, type ByoConfig } from './byo-api'
import {
  packCanvasInsight, packCanvasAnswer, buildCanvasUser,
  CANVAS_INSIGHT_SYSTEM, CANVAS_QA_SYSTEM,
  type CanvasInsight, type CanvasAnswer,
} from '../../functions/core/canvas-ai'
import type { Paper } from '../../functions/core/paper'

const parseJson = (content: string): unknown => JSON.parse(content.trim().replace(/^```(?:json)?\s*|\s*```$/g, ''))

/** Structured paper insight via BYO; every point re-validated against the abstract through
 *  packCanvasInsight (evidence-or-speculation). A failed call or malformed payload degrades honestly. */
export async function runCanvasInsight(
  paper: Paper,
  config: ByoConfig | null,
  fetchImpl: typeof fetch = globalThis.fetch,
): Promise<CanvasInsight> {
  if (config === null) return { tldr: '', points: [], notices: ['未配置模型 Key，无法生成智能解读。请在「科研助手」配置你的 API Key。'] }
  let content: string
  try {
    content = await completeWithByo(
      [{ role: 'system', content: CANVAS_INSIGHT_SYSTEM }, { role: 'user', content: buildCanvasUser(paper) }],
      config, AbortSignal.timeout(45_000), fetchImpl,
    )
  } catch (error) {
    return { tldr: '', points: [], notices: [`模型调用失败（${error instanceof Error ? error.message : 'unknown'}），请稍后重试。`] }
  }
  try {
    return packCanvasInsight(parseJson(content) as { tldr?: string; points?: [] }, paper)
  } catch {
    return { tldr: '', points: [], notices: ['模型输出非 JSON，未能生成解读。'] }
  }
}

/** Grounded Q&A over a single abstract; packCanvasAnswer forces unknown when the abstract does not
 *  cover the question, so the canvas never fabricates an answer beyond the source. */
export async function runCanvasQa(
  paper: Paper,
  question: string,
  config: ByoConfig | null,
  fetchImpl: typeof fetch = globalThis.fetch,
): Promise<CanvasAnswer> {
  if (config === null) return { answer: '', span: '', status: 'unknown', notice: '未配置模型 Key，无法问答。请在「科研助手」配置你的 API Key。' }
  let content: string
  try {
    content = await completeWithByo(
      [{ role: 'system', content: CANVAS_QA_SYSTEM }, { role: 'user', content: buildCanvasUser(paper, question) }],
      config, AbortSignal.timeout(45_000), fetchImpl,
    )
  } catch (error) {
    return { answer: '', span: '', status: 'unknown', notice: `模型调用失败（${error instanceof Error ? error.message : 'unknown'}），请稍后重试。` }
  }
  try {
    return packCanvasAnswer(parseJson(content) as { answer?: string; span?: string; covered?: boolean }, paper)
  } catch {
    return { answer: '', span: '', status: 'unknown', notice: '模型输出非 JSON，未能回答；这不是摘要未覆盖。' }
  }
}