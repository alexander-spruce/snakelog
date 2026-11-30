import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'

export default function Forum() {
  const [items, setItems] = useState([])
  const [error, setError] = useState('')
  useEffect(() => { api('/forum/categories').then(setItems).catch((e) => setError(e.message)) }, [])

  return (
    <>
      <h1>Forum</h1>
      {error && <p className="error">{error}</p>}
      {items.length === 0 && !error && <p className="muted">Brak kategorii.</p>}
      {items.map((c) => (
        <Link key={c.id} to={`/forum/categories/${c.id}`} className="card snake">
          <strong>{c.name}</strong>
          {c.description && <span className="muted">{c.description}</span>}
          <span className="muted">wątków: {c.thread_count}</span>
        </Link>
      ))}
    </>
  )
}