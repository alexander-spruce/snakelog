import { useEffect, useState } from 'react'
import { api } from '../api'

const empty = { name: '', description: '', sort_order: 0 }

export default function AdminCategories() {
  const [items, setItems] = useState([])
  const [form, setForm] = useState(empty)
  const [editId, setEditId] = useState(null)
  const [error, setError] = useState('')

  const load = () => api('/forum/categories').then(setItems)
  useEffect(() => { load() }, [])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function save(e) {
    e.preventDefault()
    setError('')
    const body = {
      name: form.name,
      description: form.description || null,
      sort_order: Number(form.sort_order),
    }
    try {
      if (editId) await api(`/admin/forum-categories/${editId}`, { method: 'PUT', body })
      else await api('/admin/forum-categories', { method: 'POST', body })
      setForm(empty)
      setEditId(null)
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  function edit(c) {
    setEditId(c.id)
    setForm({ name: c.name, description: c.description ?? '', sort_order: c.sort_order })
  }

  async function remove(c) {
    if (!window.confirm(`Usunąć kategorię „${c.name}”?`)) return
    setError('')
    try {
      await api(`/admin/forum-categories/${c.id}`, { method: 'DELETE' })
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <h1>Kategorie forum</h1>
      {error && <p className="error">{error}</p>}
      <div className="card">
        <ul className="list">
          {items.map((c) => (
            <li key={c.id}>
              <span className="date">#{c.sort_order}</span>
              <strong>{c.name}</strong>
              <span className="grow muted">{c.description} (wątków: {c.thread_count})</span>
              <button className="link" onClick={() => edit(c)}>Edytuj</button>
              <button className="link danger" onClick={() => remove(c)}>Usuń</button>
            </li>
          ))}
        </ul>
      </div>
      <form onSubmit={save} className="card">
        <h2>{editId ? 'Edytuj kategorię' : 'Nowa kategoria'}</h2>
        <label>Nazwa
          <input value={form.name} onChange={set('name')} maxLength={80} required />
        </label>
        <label>Opis
          <input value={form.description} onChange={set('description')} maxLength={500} />
        </label>
        <label>Kolejność
          <input type="number" min="0" max="1000" value={form.sort_order} onChange={set('sort_order')} />
        </label>
        <div className="row">
          <button type="submit">{editId ? 'Zapisz' : 'Dodaj'}</button>
          {editId && (
            <button type="button" className="secondary" onClick={() => { setEditId(null); setForm(empty) }}>
              Anuluj
            </button>
          )}
        </div>
      </form>
    </>
  )
}