import contrast from '../demo/contrast.json'

/** E8 contrast leg (paper-verify-read two-round comparison pattern): a CONSTRUCTED example showing
 *  what a bare model summary loses vs what the audited view keeps. Never presented as real measurement. */
export default function ContrastDemo() {
  return (
    <section className="contrast" aria-label="核对对照演示">
      <h2>对照演示</h2>
      <p className="contrast__label">{contrast.label}</p>
      <p className="contrast__abstract">同一摘要：{contrast.abstract}</p>
      <div className="contrast__cols">
        <div className="contrast__col">
          <h3>{contrast.bare.title}</h3>
          <ul>
            {contrast.bare.claims.map(claim => <li key={claim}>{claim}</li>)}
          </ul>
        </div>
        <div className="contrast__col">
          <h3>{contrast.audited.title}</h3>
          <ul>
            {contrast.audited.rows.map(row => (
              <li key={row.claim}>
                <span className="contrast__claim">{row.claim}</span>
                <span className="contrast__verdict">{row.verdict}</span>
                {row.span === '' ? <span className="contrast__unknown">未知</span> : <mark className="contrast__span">{row.span}</mark>}
                <span className="contrast__note">{row.note}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  )
}