import { useEffect, useState } from 'react'
import { api } from '../api'
import { TOPIC } from '../labels'

export default function Moderation() {
  const [items, setItems] = useState([])
  const [error, setError] = useState('')

  const load = () => api('/moderation/articles').then(setItems).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  async function decide(id, action) {
    setError('')
    try {
      await api(`/moderation/articles/${id}/${action}`, { method: 'POST' })
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <h1>Moderacja: artykuły do zatwierdzenia</h1>
      {error && <p className="error">{error}</p>}
      {items.length === 0 && !error && <p className="muted">Kolejka jest pusta.</p>}
      {items.map((a) => (
        <div key={a.id} className="card">
          <div className="row between">
            <strong>{a.title}</strong>
            <span className="muted">{a.author_email}</span>
          </div>
          {a.topic && <span className="badge">{TOPIC[a.topic] ?? a.topic}</span>}
          <div className="article-body">{a.body}</div>
          <div className="row">
            <button onClick={() => decide(a.id, 'approve')}>Zatwierdź</button>
            <button className="secondary danger" onClick={() => decide(a.id, 'reject')}>Odrzuć</button>
          </div>
        </div>
      ))}
    </>
  )
}