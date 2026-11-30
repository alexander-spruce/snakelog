import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, getToken } from '../api'
import ReportButton from '../components/ReportButton'

export default function ForumThread() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [t, setT] = useState(null)
  const [body, setBody] = useState('')
  const [error, setError] = useState('')
  const loggedIn = !!getToken()

  const load = () => api(`/forum/threads/${id}`).then(setT).catch((e) => setError(e.message))
  useEffect(() => { load() }, [id])

  async function reply(e) {
    e.preventDefault()
    setError('')
    try {
      await api(`/forum/threads/${id}/posts`, { method: 'POST', body: { body } })
      setBody('')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  async function react(pid) {
    await api(`/forum/posts/${pid}/react`, { method: 'POST' })
    load()
  }

  async function removePost(pid) {
    if (!window.confirm('Usunąć ten post?')) return
    await api(`/forum/posts/${pid}`, { method: 'DELETE' })
    load()
  }

  async function toggleLock() {
    await api(`/forum/threads/${id}/lock`, { method: 'POST', body: { locked: !t.is_locked } })
    load()
  }

  async function removeThread() {
    if (!window.confirm('Usunąć cały wątek ze wszystkimi postami?')) return
    await api(`/forum/threads/${id}`, { method: 'DELETE' })
    navigate(`/forum/categories/${t.category_id}`)
  }

  if (!t) return error ? <p className="error">{error} <Link to="/forum">Wróć</Link></p> : <p className="muted">Ładowanie…</p>

  return (
    <>
      <Link to={`/forum/categories/${t.category_id}`}>← {t.category_name}</Link>
      <div className="row between">
        <h1>{t.title}{t.is_locked && ' 🔒'}</h1>
        <div className="row">
          <ReportButton type="thread" id={t.id} />
          {t.can_moderate && (
            <>
              <button className="secondary" onClick={toggleLock}>
                {t.is_locked ? 'Odblokuj wątek' : 'Zamknij wątek'}
              </button>
              <button className="secondary danger" onClick={removeThread}>Usuń wątek</button>
            </>
          )}
        </div>
      </div>

      {t.posts.map((p) => (
        <div key={p.id} className="card post">
          <div className="row between">
            <strong>{p.author_label}{p.author_is_staff && ' (moderator)'}</strong>
            <span className="muted">{new Date(p.created_at).toLocaleString('pl-PL')}</span>
          </div>
          <div className="article-body">{p.body}</div>
          <div className="row">
            <button type="button" className={`secondary ${p.reacted_by_me ? 'reacted' : ''}`}
                    disabled={!loggedIn} onClick={() => react(p.id)}>
              👍 {p.reactions}
            </button>
            <ReportButton type="post" id={p.id} />
            {p.can_delete && (
              <button type="button" className="link danger" onClick={() => removePost(p.id)}>Usuń</button>
            )}
          </div>
        </div>
      ))}

      {t.can_post ? (
        <form onSubmit={reply} className="card">
          <h2>Odpowiedz</h2>
          <textarea rows={5} value={body} onChange={(e) => setBody(e.target.value)} maxLength={5000} required />
          {error && <p className="error">{error}</p>}
          <button type="submit">Wyślij</button>
        </form>
      ) : t.is_locked ? (
        <p className="muted">Wątek jest zamknięty.</p>
      ) : (
        <p className="muted"><Link to="/login">Zaloguj się</Link>, żeby odpowiedzieć.</p>
      )}
    </>
  )
}