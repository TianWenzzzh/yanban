import { useRef, useState, type ChangeEvent } from 'react'
import { buildAssistantDraft } from '../../functions/core/assistant'
import { runAssistantLlm, type AssistantLlmResult } from '../lib/assistant-llm'
import { visionWithByo, type ByoConfig } from '../lib/byo-api'
import { directoryPickerSupported, listWorkspaceFiles, pickDirectory, readWorkspaceText, readImageBase64, type WorkspaceFile } from '../lib/workspace'
import type { ComparisonMatrix } from '../../functions/core/matrix'
import type { Paper } from '../../functions/core/paper'
import type { Project } from '../../functions/core/project'

type Props = {
  project: Project
  papers: Paper[]
  matrix: ComparisonMatrix | null
  byoConfig: ByoConfig | null
}

const STATUS_LABEL = { evidence: '引句命中', speculation: '推测', unknown: '未知' } as const
const TOPIC_KIND = { 递进: '递进', 并列: '并列', 依赖: '依赖' } as const

export default function AssistantPanel({ project, papers, matrix, byoConfig }: Props) {
  const [llm, setLlm] = useState<AssistantLlmResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [files, setFiles] = useState<WorkspaceFile[]>([])
  const [dirName, setDirName] = useState('')
  const [wsError, setWsError] = useState('')
  const [opened, setOpened] = useState<{ path: string; text: string } | null>(null)
  const [image, setImage] = useState<{ path: string; url: string } | null>(null)
  const [vision, setVision] = useState<{ path: string; text: string } | null>(null)
  const [visionBusy, setVisionBusy] = useState(false)
  const handleRef = useRef<FileSystemDirectoryHandle | null>(null)
  const projectIdRef = useRef(project.id)
  projectIdRef.current = project.id
  const imageRef = useRef(image)
  imageRef.current = image
  const llmToken = useRef(0)
  const fileToken = useRef(0)
  const imageToken = useRef(0)
  const visionToken = useRef(0)
  const uploadToken = useRef(0)
  const openFolder = async () => {
    setWsError('')
    try {
      const handle = await pickDirectory()
      handleRef.current = handle
      setDirName(handle.name)
      setFiles(await listWorkspaceFiles(handle))
    } catch (error) {
      if (error instanceof Error && error.name === 'AbortError') return
      setWsError('无法打开文件夹：' + (error instanceof Error ? error.message : '未知错误'))
    }
  }
  const openFile = async (path: string) => {
    if (handleRef.current === null) return
    const handle = handleRef.current
    const token = ++fileToken.current
    try {
      const text = await readWorkspaceText(handle, path)
      if (fileToken.current === token && handleRef.current === handle) setOpened({ path, text })
    } catch (error) {
      if (fileToken.current === token) setWsError('无法读取文件：' + (error instanceof Error ? error.message : '未知错误'))
    }
  }
  const openImage = async (path: string) => {
    if (handleRef.current === null) return
    const handle = handleRef.current
    const token = ++imageToken.current
    try {
      const url = await readImageBase64(handle, path)
      if (imageToken.current === token && handleRef.current === handle) { setImage({ path, url }); setVision(null) }
    } catch (error) {
      if (imageToken.current === token) setWsError('无法读取图片：' + (error instanceof Error ? error.message : '未知错误'))
    }
  }
  const interpretImage = async () => {
    if (byoConfig === null || image === null || visionBusy) return
    const currentImage = image
    const token = ++visionToken.current
    setVisionBusy(true)
    try {
      const text = await visionWithByo(currentImage.url, '用中文描述这张图片的可见内容，不要编造看不到的细节。', byoConfig, AbortSignal.timeout(60_000))
      if (visionToken.current === token && imageRef.current?.url === currentImage.url) setVision({ path: currentImage.path, text })
    } catch (error) {
      if (visionToken.current === token) setWsError('图片解读失败：' + (error instanceof Error ? error.message : '未知错误'))
    } finally {
      if (visionToken.current === token) setVisionBusy(false)
    }
  }
  const uploadImage = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (file === undefined) return
    if (!file.type.startsWith('image/')) { setWsError('请选择图片文件（PNG/JPEG/WebP 等）。'); return }
    const token = ++uploadToken.current
    const reader = new FileReader()
    reader.onload = () => {
      if (uploadToken.current !== token) return
      setImage({ path: file.name, url: String(reader.result) }); setVision(null); setWsError('')
    }
    reader.onerror = () => { if (uploadToken.current === token) setWsError('无法读取图片。') }
    reader.readAsDataURL(file)
  }
  const draft = matrix !== null ? buildAssistantDraft(matrix, papers) : null
  const directions = llm?.directions ?? draft?.directions ?? []
  const generate = async () => {
    if (byoConfig === null || busy || matrix === null) return
    const token = ++llmToken.current
    const projectId = project.id
    setBusy(true)
    try {
      const result = await runAssistantLlm({ topic: project.query, papers, matrix }, byoConfig)
      if (llmToken.current === token && projectIdRef.current === projectId) setLlm(result)
    } catch (error) {
      if (llmToken.current === token) setWsError('生成失败：' + (error instanceof Error ? error.message : '未知错误'))
    } finally {
      if (llmToken.current === token) setBusy(false)
    }
  }
  return (
    <section className="assistant" aria-label="科研助手">
      {draft !== null ? (
        <>
      <p className="assistant__note">课题「{project.query}」的摘要级证据工作稿：综述句与研究方向均重新核验摘要原文，无依据处标未知或推测。</p>
      <dl className="assistant__counts">
        <div className="assistant__count"><dt>证据句</dt><dd>{draft.counts.evidenceClaims}</dd></div>
        <div className="assistant__count"><dt>未知</dt><dd>{draft.counts.unknownClaims}</dd></div>
        <div className="assistant__count"><dt>方向 有据/推测</dt><dd>{directions.filter(d => d.status === 'evidence').length} / {directions.filter(d => d.status === 'speculation').length}</dd></div>
      </dl>
      <button type="button" className="assistant__generate" onClick={generate} disabled={byoConfig === null || busy}>
        {busy ? '生成中…' : byoConfig === null ? '配置模型 Key 后可生成方向与学习路径' : '用模型生成方向与学习路径'}
      </button>
      {llm?.notices.map(notice => <p key={notice} className="assistant__notice" role="status">{notice}</p>)}
      {llm && llm.survey.length > 0 && (
        <>
          <h3 className="assistant__heading">综述草稿（模型·引句命中，不证明语义蕴含）</h3>
          <ul className="assistant__list">
            {llm.survey.map((sentence, index) => (
              <li key={index} className={`assistant__item assistant__item--${sentence.status}`}>
                <div className="assistant__item-heading">
                  <span className="assistant__item-status">{STATUS_LABEL[sentence.status]}</span>
                </div>
                <p className="assistant__item-detail">{sentence.text}</p>
              </li>
            ))}
          </ul>
        </>
      )}
      <h3 className="assistant__heading">综述证据句</h3>
      <ul className="assistant__list">
        {draft.survey.map(claim => (
          <li key={`${claim.paperId}-${claim.columnKey}`} className={`assistant__item assistant__item--${claim.status}`}>
            <div className="assistant__item-heading">
              <span className="assistant__item-title">{claim.title} · {claim.columnLabel}</span>
              <span className="assistant__item-status">{STATUS_LABEL[claim.status]}</span>
            </div>
            <p className="assistant__item-detail">{claim.status === 'unknown' ? '摘要未给出可核验依据，保留未知。' : `${claim.value}（引句：${claim.evidence}）`}</p>
          </li>
        ))}
      </ul>
      <h3 className="assistant__heading">研究方向{llm ? '' : '（离线·局限派生）'}</h3>
      {directions.length === 0
        ? <p className="assistant__note">添加「局限」列后，这里会从摘要证据派生研究方向。</p>
        : (
          <ul className="assistant__list">
            {directions.map(direction => (
              <li key={direction.id} className={`assistant__item assistant__item--${direction.status}`}>
                <div className="assistant__item-heading">
                  <span className="assistant__item-title">{direction.title}</span>
                  <span className="assistant__item-status">{STATUS_LABEL[direction.status]}</span>
                </div>
                <p className="assistant__item-detail">{direction.gap}</p>
              </li>
            ))}
          </ul>
        )}
      {llm && llm.knowledge.length > 0 && (
        <>
          <h3 className="assistant__heading">学习路径（先修在前）</h3>
          <ol className="assistant__list assistant__list--ordered">
            {llm.knowledge.map(node => (
              <li key={node.id} className="assistant__item">
                <span className="assistant__item-title">{node.domain}</span>
              </li>
            ))}
          </ol>
        </>
      )}
      {llm && llm.topics.length > 0 && (
        <>
          <h3 className="assistant__heading">课题递进关系</h3>
          <ul className="assistant__list">
            {llm.topics.map((edge, index) => (
              <li key={`${edge.from}-${edge.to}-${index}`} className="assistant__item">
                <span className="assistant__item-title">{edge.from} → {edge.to}</span>
                <span className="assistant__item-status">{TOPIC_KIND[edge.kind]}</span>
              </li>
            ))}
          </ul>
        </>
      )}
        </>
      ) : (
        <p className="tool-workspace__empty">先完成一次比较即可生成综述草稿与研究方向；下方本地工作区与图片解读可随时使用。</p>
      )}
      <h3 className="assistant__heading">多模态 · 图片解读</h3>
      <label className="assistant__generate assistant__upload">
        上传图片（本机预览；点击解读才会发送到模型服务）
        <input type="file" accept="image/*" hidden onChange={uploadImage} />
      </label>
      <h3 className="assistant__heading">本地工作区</h3>
      {directoryPickerSupported()
        ? <button type="button" className="assistant__generate" onClick={openFolder}>打开本地文件夹（仅本机读取，不上云）</button>
        : <p className="assistant__note">当前浏览器不支持文件夹选择（需 Chrome/Edge 桌面版）。</p>}
      {wsError && <p className="assistant__notice" role="status">{wsError}</p>}
      {dirName !== '' && <p className="assistant__note">文件夹「{dirName}」· {files.length} 个文件</p>}
      {files.length > 0 && (
        <ul className="assistant__list">
          {files.slice(0, 50).map(f => (
            <li key={f.path} className="assistant__item">
              <div className="assistant__item-heading">
                {f.kind === 'text' || f.kind === 'image'
                  ? <button type="button" className="assistant__file" onClick={() => f.kind === 'text' ? openFile(f.path) : openImage(f.path)}>{f.path}</button>
                  : <span className="assistant__item-title">{f.path}</span>}
                <span className="assistant__item-status">{f.kind}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
      {opened && (
        <div className="assistant__opened">
          <p className="assistant__note">{opened.path}（本机内容，未上云）</p>
          <pre className="assistant__pre">{opened.text.slice(0, 4000)}</pre>
        </div>
      )}
      {image && (
        <div className="assistant__opened">
          <p className="assistant__note">{image.path}（本机预览；点击解读将把图片发送到你在设置中选择的模型服务）</p>
          <img className="assistant__img" src={image.url} alt={`本地图片 ${image.path}`} />
          {byoConfig !== null && (
            <button type="button" className="assistant__generate" onClick={interpretImage} disabled={visionBusy}>
              {visionBusy ? '解读中…' : '用模型解读图片（发送到所选模型服务）'}
            </button>
          )}
          {vision && <p className="assistant__item-detail">模型解读（推测）：{vision.text}</p>}
        </div>
      )}
      <p className="assistant__boundary">字符串命中只证明逐字来源，不证明语义蕴含或前瞻价值；方向的新颖性判断属推测，需人工与全文核对。</p>
    </section>
  )
}