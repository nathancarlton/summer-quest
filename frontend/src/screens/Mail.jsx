import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

// Family Mail: short private notes between players, waiting in a mailbox
// until they're read — the asynchronous sibling of the Family Phone.
// Anyone can read what they're sent; writing unlocks at a level (server
// decides). No sockets: the open screen simply re-fetches every so often.

const POLL_MS = 15000

const when = (ts) => {
  const d = new Date(ts)
  const t = d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
  return d.toDateString() === new Date().toDateString()
    ? t
    : `${d.toLocaleDateString([], { month: 'short', day: 'numeric' })} ${t}`
}

export default function Mail({ player, onBack }) {
  const [inbox, setInbox] = useState(null)
  const [other, setOther] = useState(null) // {id, name} = open conversation
  const [error, setError] = useState('')

  useEffect(() => {
    if (other) return undefined
    let live = true
    const load = () =>
      api.mailInbox(player.id)
        .then((d) => live && setInbox(d))
        .catch((e) => live && setError(e.message))
    load()
    const timer = setInterval(load, POLL_MS)
    return () => {
      live = false
      clearInterval(timer)
    }
  }, [player.id, other])

  // Opening a thread marks it read server-side; mirror that locally so the
  // badge doesn't linger on the way back while the inbox refetches.
  const open = (p) => {
    setInbox((cur) =>
      cur && { ...cur, players: cur.players.map((r) => (r.id === p.id ? { ...r, unread: 0 } : r)) },
    )
    setOther(p)
  }

  if (other) return <Thread player={player} other={other} onBack={() => setOther(null)} />

  return (
    <div className="shell center">
      <h1 className="logo">📬 Family Mail</h1>
      <div className="card">
        <h2>Who do you want to write to?</h2>
        {inbox && !inbox.unlocked && (
          <p className="hint-box">
            ✍️ Sending unlocks at Level {inbox.min_level} — you're Level {player.level.num}.
            You can still read any mail you get!
          </p>
        )}
        {error && <p className="error">{error}</p>}
        {!inbox ? (
          <p className="muted">Opening your mailbox…</p>
        ) : inbox.players.length === 0 ? (
          <p className="muted">Nobody else is in the family yet.</p>
        ) : (
          <div className="stack">
            {inbox.players.map((p) => (
              <button key={p.id} className="btn player-row mail-row" onClick={() => open(p)}>
                <span className="mail-main">
                  <span className="player-name">{p.name}</span>
                  {p.snippet && (
                    <span className="mail-snippet">
                      {p.last_from === player.id ? 'You: ' : ''}
                      {p.snippet}
                    </span>
                  )}
                </span>
                <span className="player-meta">
                  {p.unread > 0 ? (
                    <span className="mail-badge">{p.unread} new</span>
                  ) : p.last_ts ? (
                    when(p.last_ts)
                  ) : (
                    '✉️'
                  )}
                </span>
              </button>
            ))}
          </div>
        )}
        <button className="btn primary" onClick={onBack}>
          Back
        </button>
      </div>
    </div>
  )
}

function Thread({ player, other, onBack }) {
  const [data, setData] = useState(null) // {messages, unlocked, min_level}
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const endRef = useRef(null)

  const load = () =>
    api.mailThread(player.id, other.id).then(setData).catch((e) => setError(e.message))

  useEffect(() => {
    let live = true
    const tick = () =>
      api.mailThread(player.id, other.id)
        .then((d) => live && setData(d))
        .catch((e) => live && setError(e.message))
    tick()
    const timer = setInterval(tick, POLL_MS)
    return () => {
      live = false
      clearInterval(timer)
    }
  }, [player.id, other.id])

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'end' })
  }, [data?.messages.length])

  const send = async (e) => {
    e.preventDefault()
    const text = draft.trim()
    if (!text || busy) return
    setBusy(true)
    setError('')
    try {
      await api.mailSend(player.id, other.id, text)
      setDraft('')
      await load()
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  const locked = data && !data.unlocked

  return (
    <div className="shell">
      <div className="quest-top">
        <button className="link" onClick={onBack}>
          ← Mailbox
        </button>
        <span className="q-count">✉️ {other.name}</span>
      </div>
      <div className="card mail-thread">
        {!data ? (
          <p className="muted">Loading…</p>
        ) : data.messages.length === 0 ? (
          <p className="muted center-text">No messages yet. Say hi! 👋</p>
        ) : (
          <div className="bubbles">
            {data.messages.map((m) => (
              <div key={m.id} className={`bubble ${m.from === player.id ? 'mine' : ''}`}>
                <div className="bubble-text">{m.text}</div>
                <div className="bubble-meta">
                  {m.from === player.id ? 'You' : other.name} · {when(m.ts)}
                </div>
              </div>
            ))}
            <div ref={endRef} />
          </div>
        )}
        {error && <p className="error">{error}</p>}
        {locked ? (
          <p className="hint-box">
            ✍️ Writing back unlocks at Level {data.min_level} — you're Level {player.level.num}.
            Keep questing!
          </p>
        ) : (
          <form className="composer" onSubmit={send}>
            <textarea
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  send(e)
                }
              }}
              maxLength={500}
              rows={2}
              placeholder={`Write to ${other.name}…`}
              aria-label="Message"
            />
            <button className="btn primary" disabled={busy || !draft.trim()}>
              {busy ? '…' : 'Send ✉️'}
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
