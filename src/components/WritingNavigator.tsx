import { buildWritingGuide } from '../../functions/core/writing'
import type { ComparisonMatrix } from '../../functions/core/matrix'
import type { Paper } from '../../functions/core/paper'
import type { Project } from '../../functions/core/project'

type Props = {
  project: Project
  papers: Paper[]
  matrix: ComparisonMatrix | null
}

const STATUS_LABEL = { ready: '就绪', next: '下一步', human: '待你完成' } as const

export default function WritingNavigator({ project, papers, matrix }: Props) {
  const guide = buildWritingGuide(project, papers, matrix)
  return (
    <section className="writing" aria-label="写作导航">
      <p className="writing__note">检索主题不等于研究问题。以下状态来自当前项目与重新核验的摘要证据，不调用模型。</p>
      <dl className="writing__counts">
        <div className="writing__count"><dt>已比较</dt><dd>{guide.counts.compared} 篇</dd></div>
        <div className="writing__count"><dt>已核验</dt><dd>{guide.counts.verified} 格</dd></div>
        <div className="writing__count"><dt>未知</dt><dd>{guide.counts.unknown} 格</dd></div>
      </dl>
      <ol className="writing__steps">
        {guide.steps.map((step, index) => (
          <li key={step.id} className={`writing__step writing__step--${step.status}`}>
            <span className="writing__step-number" aria-hidden="true">{index + 1}</span>
            <div className="writing__step-body">
              <div className="writing__step-heading">
                <span className="writing__step-title">{step.title}</span>
                <span className="writing__step-status">{STATUS_LABEL[step.status]}</span>
              </div>
              <p className="writing__step-detail">{step.detail}</p>
            </div>
          </li>
        ))}
      </ol>
      <p className="writing__boundary">字符串命中只证明逐字来源，不证明语义蕴含或引用恰当；正文由你撰写并核对。</p>
    </section>
  )
}
