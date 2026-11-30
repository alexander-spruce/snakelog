import { useEffect, useState } from 'react'
import { api } from '../api'

const ROLES = { user: 'użytkownik', moderator: 'moderator', admin: 'administrator' }

export default function AdminUsers() {
  const [users, setUsers] = useState([])
  const [q, setQ] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    const t = setTimeout(() => {
      api(`/admin/users?${new URLSearchParams(q ? { q } : {})}`)
        .then(setUsers)
        .catch((e) => setError(e.message))
    }, 250)
    return () => clearTimeout(t)
  }, [q])

  async function change(u, patch) {
    setError('')
    try {
      const updated = await api(`/admin/users/${u.id}`, { method: 'PATCH', body: patch })
      setUsers((list) => list.map((x) => (x.id === u.id ? updated : x)))
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <h1>Konta i role</h1>
      <div className="card">
        <input placeholder="Szukaj po e-mailu…" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      {error && <p className="error">{error}</p>}
      <div className="card">
        <ul className="list">
          {users.map((u) => (
            <li key={u.id}>
              <span className="grow">
                <strong>{u.email}</strong>{u.is_me && ' (Ty)'}
                <br />
                <span className="muted">
                  węży: {u.snake_count} · od {new Date(u.created_at).toLocaleDateString('pl-PL')}
                </span>
              </span>
              <select value={u.role} disabled={u.is_me}
                      onChange={(e) => change(u, { role: e.target.value })}>
                {Object.entries(ROLES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
              {u.is_blocked ? (
                <button onClick={() => change(u, { is_blocked: false })}>Odblokuj</button>
              ) : (
                <button className="secondary danger" disabled={u.is_me}
                        onClick={() => change(u, { is_blocked: true })}>Zablokuj</button>
              )}
              {u.is_blocked && <span className="badge rejected">zablokowane</span>}
            </li>
          ))}
        </ul>
      </div>
    </>
  )
}