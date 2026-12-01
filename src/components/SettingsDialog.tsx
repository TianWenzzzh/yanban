import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { PROVIDERS, type ByoConfig, type ProviderId } from '../lib/byo-api'

const ACCENTS = [
  { id: 'default', label: '松绿' },
  { id: 'mint', label: '薄荷' },
  { id: 'navy', label: '藏青' },
  { id: 'gold', label: '律金' },
  { id: 'aurora', label: '极光' },
  { id: 'ink', label: '墨夜' },
] as const
type AccentId = typeof ACCENTS[number]['id']

function savedAccent(): AccentId {
  try {
    const saved = sessionStorage.getItem('yanban-accent')
    return (ACCENTS.some(a => a.id === saved) ? saved : 'default') as AccentId
  } catch { return 'default' }
}

export function restoreAccent(): void {
  document.documentElement.dataset.accent = savedAccent()
}

type Props = {
  config: ByoConfig | null
  onSave(config: ByoConfig): void
  onClear(): void
  onClose(): void
}

export default function SettingsDialog({ config, onSave, onClear, onClose }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [provider, setProvider] = useState<ProviderId>(config?.provider ?? 'bailian')
  const [model, setModel] = useState(config?.model ?? PROVIDERS.bailian.defaultModel)
  const [apiKey, setApiKey] = useState(config?.apiKey ?? '')
  const [error, setError] = useState<string | null>(null)
  const [accent, setAccent] = useState<AccentId>(savedAccent)

  useEffect(() => {
    document.documentElement.dataset.accent = accent
    try { sessionStorage.setItem('yanban-accent', accent) } catch { /* session-only */ }
  }, [accent])

  useLayoutEffect(() => {
    const dialog = dialogRef.current
    if (dialog === null) return undefined
    dialog.showModal()
    const handleCancel = (event: Event) => { event.preventDefault(); onClose() }
    dialog.addEventListener('cancel', handleCancel)
    return () => {
      dialog.removeEventListener('cancel', handleCancel)
      dialog.close()
    }
  }, [])

  return (
    <dialog ref={dialogRef} className="settings-dialog" aria-labelledby="settings-title">
      <h2 id="settings-title">设置</h2>
      <section aria-labelledby="byo-title">
        <h3 id="byo-title">使用自己的模型 API</h3>
        <p>配置后，比较请求从浏览器直接发往所选提供方，不经过本站 Function，也不占用本站每日比较配额。检索仍使用本站文献 Function。</p>
        <form onSubmit={event => {
          event.preventDefault()
          if (model.trim() === '' || apiKey.trim() === '') { setError('请填写模型名称和 API Key。'); return }
          onSave({ provider, model: model.trim(), apiKey: apiKey.trim() })
        }}>
          <label htmlFor="byo-provider">模型提供方</label>
          <select id="byo-provider" value={provider} onChange={event => {
            const next = event.target.value as ProviderId
            setProvider(next)
            setModel(PROVIDERS[next].defaultModel)
          }}>
            {Object.entries(PROVIDERS).map(([id, item]) => <option key={id} value={id}>{item.label}</option>)}
          </select>
          <label htmlFor="byo-model">模型名称</label>
          <input id="byo-model" value={model} maxLength={120} autoComplete="off" onChange={event => setModel(event.target.value)} />
          <label htmlFor="byo-key">API Key</label>
          <input id="byo-key" type="password" value={apiKey} autoComplete="off" onChange={event => setApiKey(event.target.value)} />
          <p className="settings-dialog__security">Key 仅保存在当前标签页的 sessionStorage，关闭标签页即清除；不会写入 localStorage、课题、导出文件或日志。仅支持上方固定提供方，不接受自定义请求地址。</p>
          <p className="shell__fine">状态与排除理由仅存本机浏览器；真实比较每日上限 60 · 服务端 fail-closed。</p>
          {error !== null && <p role="alert" className="alert">{error}</p>}
          <div className="settings-dialog__actions">
            <button type="submit" className="btn--primary">保存并启用</button>
            {config !== null && <button type="button" onClick={onClear}>停用并清除</button>}
            <button type="button" onClick={onClose}>关闭设置</button>
          </div>
        </form>
      </section>
      <section aria-labelledby="accent-title">
        <h3 id="accent-title">外观主题</h3>
        <p>选择强调色系（与明暗模式独立组合），仅存于当前标签页。</p>
        <div className="settings-dialog__accents" role="group" aria-label="强调色系">
          {ACCENTS.map(a => (
            <button key={a.id} type="button" className={`accent-swatch accent-swatch--${a.id}${accent === a.id ? ' on' : ''}`} aria-pressed={accent === a.id} onClick={() => setAccent(a.id)}>
              {a.label}
            </button>
          ))}
        </div>
      </section>
      <details>
        <summary>术语与指标说明</summary>
        <dl>
          <dt>未知</dt><dd>摘要里没有连续原文可支撑该格，留空而不是猜测。</dd>
          <dt>证据填格</dt><dd>有逐字摘要证据的格子数 ÷ 当前矩阵总格数；它不是论文质量评分。</dd>
          <dt>撤稿</dt><dd>文献来源标记该论文已撤回；没有标记不等于已核验未撤稿。</dd>
        </dl>
      </details>
    </dialog>
  )
}
