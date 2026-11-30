import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, getToken } from '../api'
import { ARTICLE_STATUS, TOPIC } from '../labels'
import ReportButton from '../components/ReportButton'

export default function ArticleView() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [a, setA] = useState(null)
  const [versions, setVersions] = useState([])
  const [species, setSpecies] = useState([])
  const [error, setError] = useState('')

  const load = () => {
    api(`/articles/${id}`).then(setA).catch((e) => setError(e.message))
    if (getToken()) api(`/articles/${id}/versions`).then(setVersions).catch(() => setVersions([]))
  }
  useEffect(() => {
    load()
    api('/species').then(setSpecies).catch(() => {})
  }, [id])

  async function restore(vid) {
    if (!window.confirm('Przywrócić tę wersję? Artykuł wróci do moderacji.')) return
    await api(`/articles/${id}/versions/${vid}/restore`, { method: 'POST' })
    load()
  }
  async function remove() {
    if (!window.confirm('Usunąć artykuł wraz z historią wersji?')) return
    await api(`/articles/${id}`, { method: 'DELETE' })
    navigate('/knowledge/mine')
  }

  if (error) return <p className="error">{error} <Link to="/knowledge">Wróć</Link></p>
  if (!a) return <p className="muted">Ładowanie…</p>

  const speciesName = species.find((s) => s.id === a.species_id)?.name

  return (
    <>
      <Link to="/knowledge">← Baza wiedzy</Link>
      <h1>{a.title}</h1>
      <div className="row">
        {a.status !== 'published' && (
          <span className={`badge ${a.status}`}>{ARTICLE_STATUS[a.status]}</span>
        )}
        {a.topic && <span className="badge">{TOPIC[a.topic] ?? a.topic}</span>}
        {speciesName && <span className="badge">{speciesName}</span>}
        <span className="muted">
          aktualizacja: {new Date(a.updated_at).toLocaleDateString('pl-PL')}
        </span>
      </div>
      <div className="card article-body">{a.body}</div>
            {!a.is_author && a.status === 'published' && <ReportButton type="article" id={a.id} />}

      {a.is_author && (
        <div className="row">
          <Link to={`/knowledge/${id}/edit`} className="button-link">Edytuj</Link>
          <button className="secondary danger" onClick={remove}>Usuń</button>
        </div>
      )}

      {versions.length > 0 && (
        <div className="card">
          <h2>Historia wersji</h2>
          {versions.map((v, i) => (
            <details key={v.id}>
              <summary>
                {new Date(v.created_at).toLocaleString('pl-PL')}
                {i === 0 && ' (obecna)'}
              </summary>
              <div className="article-body">{v.body}</div>
              {a.is_author && i > 0 && (
                <button className="secondary" onClick={() => restore(v.id)}>Przywróć tę wersję</button>
              )}
            </details>
          ))}
        </div>
      )}
      <p className="muted disclaimer">
        Treści tworzy społeczność. Nie zastępują porady lekarza weterynarii.
      </p>
    </>
  )
}