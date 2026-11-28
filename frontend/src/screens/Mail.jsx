import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { sfx } from '../audio.js'
import AskAdult from '../AskAdult.jsx'

// Messages: short private notes between players, waiting in a mailbox until
// they're read — the asynchronous sibling of the Family Phone. Anyone can
// read what they're sent; writing unlocks at a level (the server decides).
// No sockets: the open screen re-fetches every so often, and only touches
// React state when the payload actually changed, so a quiet check never
// re-renders anything. A small "Checking…" line shows while a check runs.

const POLL_MS = 15000
const INDICATOR_MIN_MS = 700 // long enough to read, short enough to ignore

const when = (ts) => {
  const d = new Date(ts)
  const t = d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
  return d.toDateString() === new Date().toDateString()
    ? t
    : `${d.toLocaleDateString([], { month: 'short', day: 'numeric' })} ${t}`
}

// Re-fetch on an interval; setState only when the JSON differs. Returns
// [data, checking, reload]. The first load counts as a check too.
function usePolled(fetcher, deps) {
  const [data, setData] = useState(null)
  const [checking, setChecking] = useState(false)
  const [error, setError] = useState('')
  const last = useRef('')
  const live = useRef(true)

  const run = async (silent = false) => {
    if (!silent) setChecking(true)
    const started = Date.now()
    try {
      const d = await fetcher()
      const json = JSON.stringify(d)
      if (live.current && json !== last.current) {
        last.current = json
        setData(d)
        setError('')
      }
    } catch (e) {
      if (live.current) setError(e.message)
    }
    if (!silent) {
      const wait = Math.max(0, INDICATOR_MIN_MS - (Date.now() - started))
      setTimeout(() => live.current && setChecking(false), wait)
    }
  }

  useEffect(() => {
    live.current = true
    last.current = ''
    setData(null)
    run()
    const timer = setInterval(run, POLL_MS)
    return () => {
      live.current = false
      clearInterval(timer)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  return [data, checking, error, run]
}

function Checking({ on }) {
  return (
    <p className={`mail-checking ${on ? 'on' : ''}`} aria-live="polite">
      <span className="mini-spinner" /> Checking for new messages…
    </p>
  )
}

export default function Mail({ player, onBack }) {
  const [other, setOther] = useState(null) // {id, name} = open conversation
  const [inbox, checking, error, reload] = usePolled(() => api.mailInbox(player.id), [player.id])
  const [local, setLocal] = useState(null) // optimistic unread clears
  const view = local || inbox

  // Opening a thread marks it read server-side; mirror that locally so the
  // badge doesn't linger on the way back while the inbox refetches.
  const open = (p) => {
    if (inbox)
      setLocal({ ...inbox, players: inbox.players.map((r) => (r.id === p.id ? { ...r, unread: 0 } : r)) })
    setOther(p)
  }
  const close = () => {
    setOther(null)
    setLocal(null)
    reload(true)
  }

  useEffect(() => setLocal(null), [inbox])

  if (other) return <Thread player={player} other={other} onBack={close} />

  return (
    <div className="shell center">
      <h1 className="logo">💬 Messages</h1>
      <div className="card">
        <h2>Who do you want to write to?</h2>
        {view && !view.unlocked && (
          <p className="hint-box">
            ✍️ Sending unlocks at Level {view.min_level} — you're Level {player.level.num}.
            You can still read any messages you get!
          </p>
        )}
        {error && <p className="error">{error}</p>}
        {!view ? (
          <p className="muted">Opening your messages…</p>
        ) : view.players.length === 0 ? (
          <p className="muted">Nobody else is here yet.</p>
        ) : (
          <div className="stack">
            {view.players.map((p) => (
              <button key={p.id} className="btn player-row mail-row" onClick={() => open(p)}>
                <span className="mail-main">
                  <span className="player-name">
                    {p.name}
                    {p.friend && <span className="friend-tag">🤝 {p.family}</span>}
                  </span>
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
        <Checking on={checking} />
        {view && <AskAdult player={player} waitSeconds={view.ask_wait_seconds || 0} />}
        <button className="btn primary" onClick={onBack}>
          Back
        </button>
      </div>
    </div>
  )
}

function Thread({ player, other, onBack }) {
  const [data, checking, error, reload] = usePolled(
    () => api.mailThread(player.id, other.id),
    [player.id, other.id],
  )
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [sendError, setSendError] = useState('')
  const endRef = useRef(null)
  const seen = useRef(null) // message count at last render, for the receive sound

  useEffect(() => {
    if (!data) return
    const n = data.messages.length
    if (seen.current !== null && n > seen.current && data.messages[n - 1].from !== player.id)
      sfx('receive')
    seen.current = n
    endRef.current?.scrollIntoView({ block: 'nearest' })
  }, [data, player.id])

  const send = async (e) => {
    e.preventDefault()
    const text = draft.trim()
    if (!text || busy) return
    setBusy(true)
    setSendError('')
    try {
      await api.mailSend(player.id, other.id, text)
      sfx('send')
      setDraft('')
      await reload(true)
    } catch (err) {
      setSendError(err.message)
    }
    setBusy(false)
  }

  const locked = data && !data.unlocked

  return (
    <div className="shell">
      <div className="quest-top">
        <button className="link" onClick={onBack}>
          ← Messages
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
        <Checking on={checking} />
        {(error || sendError) && <p className="error">{sendError || error}</p>}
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
