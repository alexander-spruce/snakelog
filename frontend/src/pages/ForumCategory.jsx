import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, getToken } from '../api'

export default function ForumCategory() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [error, setError] = useState('')
  const loggedIn = !!getToken()

  useEffect(() => {
    api(`/forum/categories/${id}/threads`).then(setData).catch((e) => setError(e.message))
  }, [id])

  async function create(e) {
    e.preventDefault()
    setError('')
    try {
      const t = await api(`/forum/categories/${id}/threads`, { method: 'POST', body: { title, body } })
      navigate(`/forum/threads/${t.id}`)
    } catch (err) {
      setError(err.message)
    }
  }

  if (!data) return error ? <p className="error">{error}</p> : <p className="muted">Ładowanie…</p>

  return (
    <>
      <Link to="/forum">← Forum</Link>
      <h1>{data.category.name}</h1>
      {data.threads.length === 0 && <p className="muted">Brak wątków. Załóż pierwszy.</p>}
      {data.threads.map((t) => (
        <Link key={t.id} to={`/forum/threads/${t.id}`} className="card snake">
          <strong>{t.title}{t.is_locked && ' 🔒'}</strong>
          <span className="muted">
            {t.author_label}{t.author_is_staff && ' (moderator)'} · odpowiedzi: {Math.max(t.post_count - 1, 0)} ·
            ostatnia aktywność: {new Date(t.last_activity).toLocaleString('pl-PL')}
          </span>
        </Link>
      ))}

      {loggedIn ? (
        <form onSubmit={create} className="card">
          <h2>Nowy wątek</h2>
          <label>Tytuł
            <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} required />
          </label>
          <label>Treść pierwszego posta
            <textarea rows={6} value={body} onChange={(e) => setBody(e.target.value)} maxLength={5000} required />
          </label>
          {error && <p className="error">{error}</p>}
          <button type="submit">Załóż wątek</button>
        </form>
      ) : (
        <p className="muted"><Link to="/login">Zaloguj się</Link>, żeby założyć wątek.</p>
      )}
    </>
  )
}