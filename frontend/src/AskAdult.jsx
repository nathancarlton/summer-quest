import { useState } from 'react'
import { api } from './api.js'

// "Ask your adult": a kid can't connect families (that takes two parents),
// but once a day they can ask their own grown-up to invite a friend's
// family. The request shows up in the Parent Zone's Connect tab.
export default function AskAdult({ player, waitSeconds }) {
  const [open, setOpen] = useState(false)
  const [note, setNote] = useState('')
  const [state, setState] = useState(waitSeconds > 0 ? 'waiting' : 'idle') // idle | busy | sent | waiting
  const [error, setError] = useState('')
  const [emailed, setEmailed] = useState(false)

  const send = async (e) => {
    e.preventDefault()
    if (!note.trim() || state === 'busy') return
    setState('busy')
    setError('')
    try {
      const r = await api.askConnect(player.id, note.trim())
      setEmailed(!!r.emailed)
      setState('sent')
    } catch (err) {
      setError(err.message)
      setState(err.status === 409 ? 'waiting' : 'idle')
    }
  }

  if (state === 'sent')
    return (
      <p className="bonus-done">
        📨 Sent to your grown-up! They'll see it in the Parent Zone{emailed ? ' — and we emailed them too' : ''}.
      </p>
    )
  if (state === 'waiting')
    return (
      <p className="muted ask-adult">
        🙋 You already asked your grown-up today — you can ask again tomorrow.
      </p>
    )
  if (!open)
    return (
      <button type="button" className="btn ghost ask-adult" onClick={() => setOpen(true)}>
        🙋 Want to talk with a friend in another family? Ask your adult
      </button>
    )
  return (
    <form className="stack ask-adult" onSubmit={send}>
      <label>
        Who would you like to connect with?
        <input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          maxLength={200}
          placeholder="My friend Sam from school"
          autoFocus
        />
      </label>
      <p className="muted">
        Your grown-up decides. You can ask once a day, so make it count!
      </p>
      {error && <p className="error">{error}</p>}
      <div className="row">
        <button type="button" className="btn ghost" onClick={() => setOpen(false)}>
          Never mind
        </button>
        <button className="btn primary grow" disabled={!note.trim() || state === 'busy'}>
          {state === 'busy' ? 'Sending…' : 'Ask my grown-up 📨'}
        </button>
      </div>
    </form>
  )
}
