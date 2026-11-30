import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { ARTICLE_STATUS } from '../labels'

export default function MyArticles() {
  const [items, setItems] = useState([])
  useEffect(() => { api('/articles/mine').then(setItems) }, [])
  return (
    <>
      <Link to="/knowledge">← Baza wiedzy</Link>
      <div className="row between">
        <h1>Moje artykuły</h1>
        <Link to="/knowledge/new" className="button-link">Napisz artykuł</Link>
      </div>
      {items.length === 0 && <p className="muted">Nie masz jeszcze artykułów.</p>}
      {items.map((a) => (
        <Link key={a.id} to={`/knowledge/${a.id}`} className="card snake">
          <strong>{a.title}</strong>
          <span className={`badge ${a.status}`}>{ARTICLE_STATUS[a.status]}</span>
        </Link>
      ))}
    </>
  )
}