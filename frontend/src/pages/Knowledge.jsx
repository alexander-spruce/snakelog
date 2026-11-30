import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, getToken } from '../api'
import { TOPIC } from '../labels'

export default function Knowledge() {
  const [items, setItems] = useState([])
  const [species, setSpecies] = useState([])
  const [q, setQ] = useState('')
  const [speciesId, setSpeciesId] = useState('')
  const [topic, setTopic] = useState('')
  const [error, setError] = useState('')
  const loggedIn = !!getToken()

  useEffect(() => { api('/species').then(setSpecies).catch(() => {}) }, [])

  useEffect(() => {
    const params = new URLSearchParams()
    if (q) params.set('q', q)
    if (speciesId) params.set('species_id', speciesId)
    if (topic) params.set('topic', topic)
    const t = setTimeout(() => {
      api(`/articles?${params}`).then(setItems).catch((e) => setError(e.message))
    }, 250)
    return () => clearTimeout(t)
  }, [q, speciesId, topic])

  const speciesName = (id) => species.find((s) => s.id === id)?.name

  return (
    <>
      <div className="row between">
        <h1>Baza wiedzy</h1>
        {loggedIn && (
          <div className="row">
            <Link to="/knowledge/mine" className="button-link secondary-link">Moje artykuły</Link>
            <Link to="/knowledge/new" className="button-link">Napisz artykuł</Link>
          </div>
        )}
      </div>
      <div className="card">
        <div className="row filters">
          <input placeholder="Szukaj w tytułach i treści…" value={q}
                 onChange={(e) => setQ(e.target.value)} style={{ flex: 1, minWidth: 200 }} />
          <select value={speciesId} onChange={(e) => setSpeciesId(e.target.value)}>
            <option value="">wszystkie gatunki</option>
            {species.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <select value={topic} onChange={(e) => setTopic(e.target.value)}>
            <option value="">wszystkie tematy</option>
            {Object.entries(TOPIC).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </div>
      </div>
      {error && <p className="error">{error}</p>}
      {items.length === 0 && <p className="muted">Brak artykułów dla tych kryteriów.</p>}
      {items.map((a) => (
        <Link key={a.id} to={`/knowledge/${a.id}`} className="card snake">
          <strong>{a.title}</strong>
          <div className="row">
            {a.topic && <span className="badge">{TOPIC[a.topic] ?? a.topic}</span>}
            {a.species_id && <span className="badge">{speciesName(a.species_id)}</span>}
          </div>
        </Link>
      ))}
    </>
  )
}