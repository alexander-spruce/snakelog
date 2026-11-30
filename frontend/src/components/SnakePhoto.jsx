import { useRef, useState } from 'react'
import { api } from '../api'

const MAX_MB = 5

export default function SnakePhoto({ snake, onChanged }) {
  const input = useRef(null)
  const [error, setError] = useState('')

  async function upload(e) {
    const file = e.target.files[0]
    e.target.value = ''
    if (!file) return
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`Zdjęcie może mieć maksymalnie ${MAX_MB} MB`)
      return
    }
    setError('')
    const body = new FormData()
    body.append('file', file)
    try {
      await api(`/snakes/${snake.id}/photo`, { method: 'POST', body })
      onChanged()
    } catch (err) {
      setError(err.message)
    }
  }

  async function remove() {
    if (!window.confirm('Usunąć zdjęcie?')) return
    await api(`/snakes/${snake.id}/photo`, { method: 'DELETE' })
    onChanged()
  }

  return (
    <div className="card photo-box">
      {snake.photo_url ? (
        <img className="photo" src={snake.photo_url} alt={snake.name} />
      ) : (
        <div className="photo placeholder">🐍</div>
      )}
      <div className="row">
        <input ref={input} type="file" accept="image/jpeg,image/png,image/webp"
               onChange={upload} hidden />
        <button type="button" className="secondary" onClick={() => input.current.click()}>
          {snake.photo_url ? 'Zmień zdjęcie' : 'Dodaj zdjęcie'}
        </button>
        {snake.photo_url && (
          <button type="button" className="secondary danger" onClick={remove}>Usuń zdjęcie</button>
        )}
      </div>
      {error && <p className="error">{error}</p>}
    </div>
  )
}