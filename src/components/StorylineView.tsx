import { assembleStoryline } from '../../functions/core/storyline'
import type { ComparisonMatrix } from '../../functions/core/matrix'

/** Storyline = verbatim evidence spans in role order (argdown chain / open-science arc). Relations are
 *  typed nodes, never prose: no causal connectives are inserted. Unknown roles stay empty. */
export default function StorylineView({ matrix }: { matrix: ComparisonMatrix }) {
  const lines = assembleStoryline(matrix)
  return (
    <section className="storyline" aria-label="论文故事线">
      <h2>故事线</h2>
      <p className="storyline__note">原文环节组装·非生成：每节为摘要连续原文，环节间不写因果连接词；未知留空。</p>
      {lines.map(line => (
        <article key={line.paperId} className="storyline__paper">
          <h3>{line.title}</h3>
          {line.main.length === 0 && <p className="storyline__note">当前为审读视角列：不属于默认主线，见侧枝。</p>}
          <ol className="storyline__line">
            {line.main.map(node => (
              <li key={node.role} className="storyline__node" data-role={node.role} data-status={node.status}>
                <span className="storyline__role">{node.role}</span>
                {node.status === 'unknown' ? <span className="storyline__unknown">未知</span> : <span className="storyline__span">{node.span}</span>}
              </li>
            ))}
          </ol>
          {line.side.length > 0 && (
            <details className="storyline__side">
              <summary>侧枝（自定义列）</summary>
              <ul>
                {line.side.map(node => (
                  <li key={node.role} className="storyline__node" data-role={node.role} data-status={node.status}>
                    <span className="storyline__role">{node.role}</span>
                    {node.status === 'unknown' ? <span className="storyline__unknown">未知</span> : <span className="storyline__span">{node.span}</span>}
                  </li>
                ))}
              </ul>
            </details>
          )}
        </article>
      ))}
    </section>
  )
}