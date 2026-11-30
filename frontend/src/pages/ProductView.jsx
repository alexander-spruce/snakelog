import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import ReportButton from '../components/ReportButton'
import { PRODUCT_STATUS, stars } from '../labels'

export default function ProductView() {
  const { id } = useParams()
  const [p, setP] = useState(null)
  const [categories, setCategories] = useState([])
  const [rating, setRating] = useState(5)
  const [comment, setComment] = useState('')
  const [error, setError] = useState('')

  const load = () =>
    api(`/products/${id}`)
      .then((d) => {
        setP(d)
        const mine = d.reviews.find((r) => r.is_mine)
        if (mine) {
          setRating(mine.rating)
          setComment(mine.comment)
        }
      })
      .catch((e) => setError(e.message))

  useEffect(() => {
    load()
    api('/products/categories').then(setCategories)
  }, [id])

  async function save(e) {
    e.preventDefault()
    setError('')
    try {
      const d = await api(`/products/${id}/review`, { method: 'PUT', body: { rating: Number(rating), comment } })
      setP(d)
    } catch (err) {
      setError(err.message)
    }
  }

  async function removeReview(rid) {
    if (!window.confirm('Usunąć tę opinię?')) return
    await api(`/products/reviews/${rid}`, { method: 'DELETE' })
    setComment('')
    setRating(5)
    load()
  }

  if (!p) return error ? <p className="error">{error} <Link to="/products">Wróć</Link></p> : <p className="muted">Ładowanie…</p>

  const category = categories.find((c) => c.id === p.category)?.label ?? p.category
  const hasMine = p.reviews.some((r) => r.is_mine)

  return (
    <>
      <Link to="/products">← Produkty</Link>
      <h1>{p.name}</h1>
      <div className="row">
        <span className="badge">{category}</span>
        {p.status !== 'approved' && <span className={`badge ${p.status}`}>{PRODUCT_STATUS[p.status]}</span>}
        {p.review_count > 0 && (
          <span><span className="stars">{stars(p.avg_rating)}</span> {p.avg_rating} ({p.review_count})</span>
        )}
        {p.url && <a href={p.url} target="_blank" rel="noopener noreferrer nofollow">Strona produktu</a>}
        {p.status === 'approved' && <ReportButton type="product" id={p.id} />}
      </div>

      <h2>Opinie</h2>
      {p.reviews.length === 0 && <p className="muted">Brak opinii.</p>}
      {p.reviews.map((r) => (
        <div key={r.id} className="card">
          <div className="row between">
            <span><span className="stars">{stars(r.rating)}</span> <strong>{r.author_label}</strong></span>
            <span className="muted">{new Date(r.created_at).toLocaleDateString('pl-PL')}</span>
          </div>
          <div className="article-body">{r.comment}</div>
          <div className="row">
            {!r.is_mine && <ReportButton type="review" id={r.id} />}
            {r.can_delete && (
              <button className="link danger" onClick={() => removeReview(r.id)}>Usuń</button>
            )}
          </div>
        </div>
      ))}

      {p.can_review ? (
        <form onSubmit={save} className="card">
          <h2>{hasMine ? 'Zmień swoją opinię' : 'Twoja opinia'}</h2>
          <label>Ocena
            <select value={rating} onChange={(e) => setRating(e.target.value)}>
              {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} {stars(n)}</option>)}
            </select>
          </label>
          <label>Komentarz
            <textarea rows={4} value={comment} onChange={(e) => setComment(e.target.value)}
                      maxLength={2000} required />
          </label>
          {error && <p className="error">{error}</p>}
          <button type="submit">{hasMine ? 'Zapisz zmiany' : 'Dodaj opinię'}</button>
        </form>
      ) : p.status === 'approved' ? (
        <p className="muted"><Link to="/login">Zaloguj się</Link>, żeby wystawić opinię.</p>
      ) : null}
      <p className="muted disclaimer">Opinie pochodzą od użytkowników. Nie są reklamą ani rekomendacją sklepu.</p>
    </>
  )
}