import { useEffect, useState } from 'react'
import { api } from '../api'

const empty = { name: '', feed_interval_days: 7, care_notes: '' }

export default function AdminSpecies() {
  const [items, setItems] = useState([])
  const [form, setForm] = useState(empty)
  const [editId, setEditId] = useState(null)
  const [error, setError] = useState('')

  const load = () => api('/species').then(setItems)
  useEffect(() => { load() }, [])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function save(e) {
    e.preventDefault()
    setError('')
    const body = {
      name: form.name,
      feed_interval_days: Number(form.feed_interval_days),
      care_notes: form.care_notes || null,
    }
    try {
      if (editId) await api(`/admin/species/${editId}`, { method: 'PUT', body })
      else await api('/admin/species', { method: 'POST', body })
      setForm(empty)
      setEditId(null)
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  function edit(s) {
    setEditId(s.id)
    setForm({ name: s.name, feed_interval_days: s.feed_interval_days, care_notes: s.care_notes ?? '' })
  }

  async function remove(s) {
    if (!window.confirm(`Usunąć gatunek „${s.name}”?`)) return
    setError('')
    try {
      await api(`/admin/species/${s.id}`, { method: 'DELETE' })
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <h1>Słownik gatunków</h1>
      {error && <p className="error">{error}</p>}
      <div className="card">
        <ul className="list">
          {items.map((s) => (
            <li key={s.id}>
              <strong>{s.name}</strong>
              <span className="grow muted">karmienie co {s.feed_interval_days} dni{s.care_notes && ` · ${s.care_notes.slice(0, 60)}`}</span>
              <button className="link" onClick={() => edit(s)}>Edytuj</button>
              <button className="link danger" onClick={() => remove(s)}>Usuń</button>
            </li>
          ))}
        </ul>
      </div>
      <form onSubmit={save} className="card">
        <h2>{editId ? 'Edytuj gatunek' : 'Nowy gatunek'}</h2>
        <label>Nazwa
          <input value={form.name} onChange={set('name')} maxLength={120} required />
        </label>
        <label>Zalecany odstęp karmienia (dni)
          <input type="number" min="1" max="90" value={form.feed_interval_days}
                 onChange={set('feed_interval_days')} required />
        </label>
        <label>Uwagi o opiece
          <textarea rows={4} value={form.care_notes} onChange={set('care_notes')} maxLength={5000} />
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