import { Link } from 'react-router-dom'
import { SEVERITY, TOPIC } from '../labels'

export default function ConsultationView({ c }) {
  const sev = SEVERITY[c.severity]
  return (
    <div className="consultation">
      <span className={`badge ${sev.cls}`}>{sev.text}</span>
      <p style={{ whiteSpace: 'pre-line' }}>{c.recommendation}</p>
      {c.findings.length > 0 && (
        <>
          <strong>Na czym opiera się ocena</strong>
          <ul>{c.findings.map((f, i) => <li key={i}>{f}</li>)}</ul>
        </>
      )}
      {c.articles?.length > 0 && (
        <>
          <strong>Artykuły z bazy wiedzy</strong>
          <ul>
            {c.articles.map((a) => (
              <li key={a.id}><Link to={`/knowledge/${a.id}`}>{a.title}</Link></li>
            ))}
          </ul>
        </>
      )}
      {c.topics.length > 0 && (
        <>
          <strong>Powiązane tematy</strong>
          <div className="row">
            {c.topics.map((t) => <span key={t} className="badge">{TOPIC[t] ?? t}</span>)}
          </div>
        </>
      )}
    </div>
  )
}