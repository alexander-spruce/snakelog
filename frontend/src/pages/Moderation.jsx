import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { REPORT_TARGET, TOPIC } from '../labels'

export default function Moderation() {
  const [items, setItems] = useState([])
  const [reports, setReports] = useState([])
  const [products, setProducts] = useState([])
  const [error, setError] = useState('')

  const load = () => {
    api('/moderation/articles').then(setItems).catch((e) => setError(e.message))
    api('/moderation/reports').then(setReports).catch((e) => setError(e.message))
    api('/moderation/products').then(setProducts).catch((e) => setError(e.message))
  }
  useEffect(() => { load() }, [])

  async function act(path) {
    setError('')
    try {
      await api(path, { method: 'POST' })
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <h1>Moderacja</h1>
      {error && <p className="error">{error}</p>}

      <h2>Zgłoszenia nadużyć</h2>
      {reports.length === 0 && <p className="muted">Brak otwartych zgłoszeń.</p>}
      {reports.map((r) => (
        <div key={r.id} className="card">
          <div className="row between">
            <strong>{REPORT_TARGET[r.target_type]}{r.target_title && `: ${r.target_title}`}</strong>
            <span className="muted">zgłosił: {r.reporter_email}</span>
          </div>
          <p style={{ margin: 0 }}><strong>Powód:</strong> {r.reason}</p>
          {r.target_exists ? (
            <>
              {r.target_excerpt && <div className="article-body muted">{r.target_excerpt}</div>}
              <Link to={r.target_link}>Otwórz treść</Link>
            </>
          ) : (
            <p className="muted">Treść została już usunięta.</p>
          )}
          <div className="row">
            {r.target_exists && (
              <button className="secondary danger"
                      onClick={() => act(`/moderation/reports/${r.id}/remove`)}>
                {['article', 'product'].includes(r.target_type) ? 'Odrzuć treść' : 'Usuń treść'}
              </button>
            )}
            <button onClick={() => act(`/moderation/reports/${r.id}/dismiss`)}>Odrzuć zgłoszenie</button>
          </div>
        </div>
      ))}
      
            <h2>Produkty do zatwierdzenia</h2>
      {products.length === 0 && <p className="muted">Brak zgłoszonych produktów.</p>}
      {products.map((p) => (
        <div key={p.id} className="card">
          <div className="row between">
            <strong>{p.name}</strong>
            <span className="muted">{p.submitter_email ?? 'brak zgłaszającego'}</span>
          </div>
          <span className="badge">{p.category}</span>
          {p.url && <a href={p.url} target="_blank" rel="noopener noreferrer nofollow">{p.url}</a>}
          <div className="row">
            <button onClick={() => act(`/moderation/products/${p.id}/approve`)}>Zatwierdź</button>
            <button className="secondary danger"
                    onClick={() => act(`/moderation/products/${p.id}/reject`)}>Odrzuć</button>
          </div>
        </div>
      ))}

      <h2>Artykuły do zatwierdzenia</h2>
      {items.length === 0 && <p className="muted">Kolejka jest pusta.</p>}
      {items.map((a) => (
        <div key={a.id} className="card">
          <div className="row between">
            <strong>{a.title}</strong>
            <span className="muted">{a.author_email}</span>
          </div>
          {a.topic && <span className="badge">{TOPIC[a.topic] ?? a.topic}</span>}
          <div className="article-body">{a.body}</div>
          <div className="row">
            <button onClick={() => act(`/moderation/articles/${a.id}/approve`)}>Zatwierdź</button>
            <button className="secondary danger"
                    onClick={() => act(`/moderation/articles/${a.id}/reject`)}>Odrzuć</button>
          </div>
        </div>
      ))}
    </>
  )
}