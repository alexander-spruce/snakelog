import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { TOPIC } from '../labels'

export default function ArticleEdit() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [species, setSpecies] = useState([])
  const [form, setForm] = useState({ title: '', body: '', species_id: '', topic: '' })
  const [status, setStatus] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api('/species').then(setSpecies)
    if (id) {
      api(`/articles/${id}`).then((a) => {
        setForm({ title: a.title, body: a.body, species_id: a.species_id ?? '', topic: a.topic ?? '' })
        setStatus(a.status)
      }).catch((e) => setError(e.message))
    }
  }, [id])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function save(submit) {
    setError('')
    const body = {
      title: form.title,
      body: form.body,
      species_id: form.species_id === '' ? null : Number(form.species_id),
      topic: form.topic || null,
      submit,
    }
    try {
      const a = id
        ? await api(`/articles/${id}`, { method: 'PUT', body })
        : await api('/articles', { method: 'POST', body })
      navigate(`/knowledge/${a.id}`)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <Link to="/knowledge">← Baza wiedzy</Link>
      <h1>{id ? 'Edytuj artykuł' : 'Nowy artykuł'}</h1>
      {status === 'published' && (
        <p className="error">
          Zapisanie zmian cofnie opublikowany artykuł do moderacji i na ten czas ukryje go dla gości.
        </p>
      )}
      <form onSubmit={(e) => e.preventDefault()} className="card">
        <label>Tytuł
          <input value={form.title} onChange={set('title')} maxLength={200} required />
        </label>
        <label>Gatunek (opcjonalnie)
          <select value={form.species_id} onChange={set('species_id')}>
            <option value="">dotyczy wszystkich</option>
            {species.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
        </label>
        <label>Temat (po nim wirtualny weterynarz podlinkuje artykuł)
          <select value={form.topic} onChange={set('topic')}>
            <option value="">brak</option>
            {Object.entries(TOPIC).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label>Treść (zwykły tekst, min. 20 znaków)
          <textarea rows={14} value={form.body} onChange={set('body')} maxLength={20000} required />
        </label>
        {error && <p className="error">{error}</p>}
        <div className="row">
          <button type="button" onClick={() => save(true)}>Wyślij do moderacji</button>
          <button type="button" className="secondary" onClick={() => save(false)}>Zapisz jako szkic</button>
        </div>
      </form>
    </>
  )
}