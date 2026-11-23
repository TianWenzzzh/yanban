/** U4: every failure gets a plain-language cause and an honest retry verdict. */
export type FailureInfo = { label: string; retryable: boolean; text: string }

const REASONS: Record<string, { label: string; retryable: boolean; why: string }> = {
  timeout: { label: '请求超时', retryable: true, why: '本地等待超过预算' },
  network: { label: '网络异常', retryable: true, why: '连接未能建立' },
  redirect: { label: '请求被重定向', retryable: false, why: '同源契约被破坏，已中止' },
  invalid_response: { label: '响应格式不正确', retryable: true, why: '返回体未通过契约闸' },
  invalid_input: { label: '请求不被支持', retryable: false, why: '需要减少论文或比较列' },
  payload_too_large: { label: '请求过大', retryable: false, why: '需要减少论文或缩短摘要' },
  unauthorized: { label: '未授权', retryable: false, why: '访问权限不足' },
  forbidden: { label: '访问被拒绝', retryable: false, why: '服务端拒绝了本次访问' },
  upstream_timeout: { label: '模型响应超时', retryable: true, why: '上游未在预算内答复' },
  upstream_rate_limited: { label: '模型限流', retryable: true, why: '上游正在限流' },
  quota_exhausted: { label: '今日配额已用完', retryable: false, why: '服务端 fail-closed，次日恢复' },
  quota_unavailable: { label: '配额无法记录', retryable: true, why: '基线读取失败，剩余未知' },
  llm_invalid_output: { label: '模型输出无法核验', retryable: true, why: '输出未通过证据闸' },
  service_not_configured: { label: '服务尚未配置', retryable: false, why: '服务端缺少可用凭据' },
  internal_error: { label: '服务暂时不可用', retryable: true, why: '服务端内部错误' },
}

export function failureInfo(code: string): FailureInfo {
  const known = REASONS[code]
  const label = known?.label ?? '未归类失败'
  const retryable = known?.retryable ?? true
  const why = known?.why ?? '原因未归类，不推断具体成因'
  const verdict = code === 'quota_exhausted' ? '今日不可重试' : retryable ? '可重试' : '不可重试'
  return { label, retryable, text: `归因：${label}（${code}）· ${why} · ${verdict}` }
}