import { useEffect, useState } from 'react'
import { api } from '../api'
import { ALERT_TYPE } from '../labels'

const HINT = {
  weight_drop: ['Próg spadku wagi (%)', 'Okno porównania (dni)'],
  no_growth_young: ['Maks. wiek „młodego” węża (dni)', 'Okno analizy (dni)'],
  feeding_refusal: ['Min. liczba odmów z rzędu', 'Min. dni bez zjedzonego posiłku'],
}

function Rule({ rule, onSaved }) {
  const [threshold, setThreshold] = useState(rule.threshold)
  const [windowDays, setWindowDays] = useState(rule.window_days)
  const [enabled, setEnabled] = useState(rule.enabled)
  const [msg, setMsg] = useState('')
  const [t, w] = HINT[rule.type] ?? ['Próg', 'Okno (dni)']

  async function save(e) {
    e.preventDefault()
    setMsg('')
    try {
      await api(`/admin/alert-rules/${rule.id}`, {
        method: 'PATCH',
        body: { threshold: Number(threshold), window_days: Number(windowDays), enabled },
      })
      setMsg('Zapisano. Zmiana obowiązuje od następnego przebiegu workera.')
      onSaved()
    } catch (err) {
      setMsg(err.message)
    }
  }

  return (
    <form onSubmit={save} className="card">
      <h2>{ALERT_TYPE[rule.type] ?? rule.type}</h2>
      <label>{t}
        <input type="number" step="any" min="0" value={threshold} onChange={(e) => setThreshold(e.target.value)} />
      </label>
      <label>{w}
        <input type="number" min="1" max="365" value={windowDays} onChange={(e) => setWindowDays(e.target.value)} />
      </label>
      <label className="inline">
        <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
        reguła włączona
      </label>
      {msg && <p className="muted">{msg}</p>}
      <button type="submit">Zapisz</button>
    </form>
  )
}

export default function AdminRules() {
  const [rules, setRules] = useState([])
  const load = () => api('/admin/alert-rules').then(setRules)
  useEffect(() => { load() }, [])
  return (
    <>
      <h1>Reguły alertów zdrowotnych</h1>
      <p className="muted">Progi są wartościami przykładowymi. Zweryfikuj je w źródłach weterynaryjnych.</p>
      {rules.map((r) => <Rule key={r.id} rule={r} onSaved={load} />)}
    </>
  )
}