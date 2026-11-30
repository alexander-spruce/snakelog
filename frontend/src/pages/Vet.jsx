import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import ConsultationView from '../components/ConsultationView'
import { SEVERITY } from '../labels'

export default function Vet() {
  const { id } = useParams()
  const [questions, setQuestions] = useState([])
  const [selected, setSelected] = useState([])
  const [conditions, setConditions] = useState('unknown')
  const [duration, setDuration] = useState('')
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [error, setError] = useState('')

  const loadHistory = () => api(`/snakes/${id}/consultations`).then(setHistory)
  useEffect(() => {
    api('/vet/questions').then(setQuestions)
    loadHistory()
  }, [id])

  const toggle = (sid) =>
    setSelected((s) => (s.includes(sid) ? s.filter((x) => x !== sid) : [...s, sid]))

  async function submit(e) {
    e.preventDefault()
    setError('')
    try {
      const c = await api(`/snakes/${id}/consultations`, {
        method: 'POST',
        body: {
          symptoms: selected,
          conditions_ok: conditions === 'unknown' ? null : conditions === 'yes',
          duration_days: duration === '' ? null : Number(duration),
        },
      })
      setResult(c)
      loadHistory()
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <Link to={`/snakes/${id}`}>← Wróć do karty węża</Link>
      <h1>Wirtualny weterynarz</h1>
      <p className="muted disclaimer">
        Wskazówki mają charakter pomocniczy i nie zastępują wizyty u lekarza weterynarii.
      </p>

      {result && (
        <div className="card">
          <h2>Wynik konsultacji</h2>
          <ConsultationView c={result} />
        </div>
      )}

      <form onSubmit={submit} className="card">
        <h2>Co zauważasz u węża?</h2>
        <p className="muted">Zaznacz wszystko, co pasuje. Oceniamy też dane z dziennika i alerty.</p>
        {questions.map((q) => (
          <label key={q.id} className="inline">
            <input type="checkbox" checked={selected.includes(q.id)} onChange={() => toggle(q.id)} />
            {q.label}
          </label>
        ))}
        <label>Czy temperatura i wilgotność w terrarium zgadzają się z zaleceniami dla gatunku?
          <select value={conditions} onChange={(e) => setConditions(e.target.value)}>
            <option value="unknown">nie wiem</option>
            <option value="yes">tak</option>
            <option value="no">nie</option>
          </select>
        </label>
        <label>Od ilu dni trwają objawy? (opcjonalnie)
          <input type="number" min="0" max="365" value={duration}
                 onChange={(e) => setDuration(e.target.value)} />
        </label>
        {error && <p className="error">{error}</p>}
        <button type="submit">Oceń sytuację</button>
      </form>

      <div className="card">
        <h2>Historia konsultacji</h2>
        {history.length === 0 && <p className="muted">Brak konsultacji.</p>}
        {history.map((c) => (
          <details key={c.id}>
            <summary>
              {new Date(c.created_at).toLocaleString('pl-PL')} · {SEVERITY[c.severity].text}
            </summary>
            <ConsultationView c={c} />
          </details>
        ))}
      </div>
    </>
  )
}