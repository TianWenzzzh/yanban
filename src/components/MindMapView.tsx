import { buildMindmap, mindmapSvg } from '../../functions/core/mindmap'
import type { Paper } from '../../functions/core/paper'

type Props = { papers: Paper[]; center: string }

/** Deterministic literature mind-map (grouped by source), rendered and exportable as SVG. */
export default function MindMapView({ papers, center }: Props) {
  const map = buildMindmap(papers, center)
  const svg = mindmapSvg(map)
  const exportSvg = () => {
    const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml;charset=utf-8' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'literature-mindmap.svg'
    anchor.click()
    URL.revokeObjectURL(url)
  }
  return (
    <div className="mindmap">
      <div className="mindmap__bar">
        <p className="mindmap__hint">按来源分组的确定性导图（零模型），可导出 SVG。</p>
        <button type="button" onClick={exportSvg}>导出导图 SVG</button>
      </div>
      {map.branches.length === 0
        ? <p className="mindmap__empty">暂无文献，先检索或打开示例课题。</p>
        : <div className="mindmap__canvas" dangerouslySetInnerHTML={{ __html: svg }} />}
    </div>
  )
}
