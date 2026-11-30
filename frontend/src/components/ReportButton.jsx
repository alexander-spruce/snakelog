import { useState } from 'react'
import { api, getToken } from '../api'

export default function ReportButton({ type, id }) {
  const [msg, setMsg] = useState('')
  if (!getToken()) return null

  async function report() {
    const reason = window.prompt('Dlaczego zgłaszasz tę treść? (min. 3 znaki)')
    if (!reason) return
    try {
      await api('/reports', { method: 'POST', body: { target_type: type, target_id: id, reason } })
      setMsg('Zgłoszenie trafiło do moderatora.')
    } catch (err) {
      setMsg(err.message)
    }
  }

  if (msg) return <span className="muted">{msg}</span>
  return <button type="button" className="link" onClick={report}>Zgłoś</button>
}
