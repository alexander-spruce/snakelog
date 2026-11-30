import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, getToken } from '../api'
import { PRODUCT_STATUS, stars } from '../labels'

export default function Products() {
  const [items, setItems] = useState([])
  const [mine, setMine] = useState([])
  const [categories, setCategories] = useState([])
  const [category, setCategory] = useState('')
  const [q, setQ] = useState('')
  const [form, setForm] = useState({ name: '', category: '', url: '' })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const loggedIn = !!getToken()

  const label = (id) => categories.find((c) => c.id === id)?.label ?? id
  const loadMine = () => loggedIn && api('/products/mine').then(setMine).catch(() => {})

  useEffect(() => {
    api('/products/categories').then((c) => {
      setCategories(c)
      if (c.length) setForm((f) => ({ ...f, category: c[0].id }))
    })
    loadMine()
  }, [])

  useEffect(() => {
    const params = new URLSearchParams()
    if (category) params.set('category', category)
    if (q) params.set('q', q)
    const t = setTimeout(() => {
      api(`/products?${params}`).then(setItems).catch((e) => setError(e.message))
    }, 250)
    return () => clearTimeout(t)
  }, [category, q])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await api('/products', {
        method: 'POST',
        body: { name: form.name, category: form.category, url: form.url || null },
      })
      setForm({ ...form, name: '', url: '' })
      setMessage('Produkt czeka na zatwierdzenie przez moderatora.')
      loadMine()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <h1>Polecane produkty</h1>
      <div className="card">
        <div className="row filters">
          <input placeholder="Szukaj produktu…" value={q} onChange={(e) => setQ(e.target.value)}
                 style={{ flex: 1, minWidth: 200 }} />
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">wszystkie kategorie</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
          </select>
        </div>
      </div>
      {error && <p className="error">{error}</p>}
      {items.length === 0 && <p className="muted">Brak produktów dla tych kryteriów.</p>}
      {items.map((p) => (
        <Link key={p.id} to={`/products/${p.id}`} className="card snake">
          <strong>{p.name}</strong>
          <div className="row">
            <span className="badge">{label(p.category)}</span>
            {p.review_count > 0 ? (
              <span><span className="stars">{stars(p.avg_rating)}</span> {p.avg_rating} ({p.review_count})</span>
            ) : (
              <span className="muted">brak opinii</span>
            )}
          </div>
        </Link>
      ))}

      {loggedIn ? (
        <>
          <form onSubmit={submit} className="card">
            <h2>Zgłoś produkt</h2>
            <label>Nazwa
              <input value={form.name} onChange={set('name')} maxLength={160} required />
            </label>
            <label>Kategoria
              <select value={form.category} onChange={set('category')}>
                {categories.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
              </select>
            </label>
            <label>Link do produktu (opcjonalnie, http:// lub https://)
              <input value={form.url} onChange={set('url')} maxLength={500} />
            </label>
            {message && <p className="muted">{message}</p>}
            <button type="submit">Zgłoś do zatwierdzenia</button>
          </form>

          {mine.length > 0 && (
            <div className="card">
              <h2>Moje zgłoszenia</h2>
              <ul className="list">
                {mine.map((p) => (
                  <li key={p.id}>
                    <Link to={`/products/${p.id}`} className="grow">{p.name}</Link>
                    <span className={`badge ${p.status}`}>{PRODUCT_STATUS[p.status]}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      ) : (
        <p className="muted"><Link to="/login">Zaloguj się</Link>, żeby zgłosić produkt lub wystawić opinię.</p>
      )}
    </>
  )
}