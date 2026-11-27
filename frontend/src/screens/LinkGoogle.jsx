import { useState } from 'react'
import { api } from '../api.js'

// A Google account just signed in, but no player is connected to it yet.
// The kid claims an existing adventurer — proving it with that player's
// secret password when one exists — or goes off to make a new one. After
// this, the Google button alone signs them in.
export default function LinkGoogle({ ident, roster, onSuccess, onNew, onBack }) {
  const [chosen, setChosen] = useState(null)
  const [secret, setSecret] = useState('')
  const [hint, setHint] = useState(null) // null = not fetched yet
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  // Players already connected to a (different) Google account can't be claimed.
  const candidates = roster.filter((p) => !p.has_google)

  const pick = (p) => {
    setChosen(p)
    setSecret('')
    setHint(null)
    setError('')
  }

  const showHint = async () => {
    try {
      const h = await api.getHint(chosen.id)
      setHint(h.hint || '(no hint was saved)')
    } catch (e) {
      setHint(`(couldn't fetch your hint: ${e.message})`)
    }
  }

  const link = async (e) => {
    e.preventDefault()
    if (!chosen || busy) return
    setBusy(true)
    setError('')
    try {
      const r = await api.linkGoogle(chosen.id, ident.credential, chosen.has_secret ? secret : undefined)
      onSuccess(r.token, r.player)
    } catch (err) {
      const wrongSecret = err.status === 401 && /secret/i.test(err.message)
      setError(wrongSecret ? "That's not it — check your hint and try again!" : err.message)
      if (wrongSecret && hint === null) showHint() // a miss earns the hint
      setBusy(false)
    }
  }

  return (
    <div className="shell center">
      <h1 className="logo">🗺️ Summer Quest</h1>
      <div className="card">
        <h2>Hi {ident.name || 'there'}! 👋</h2>
        <p className="muted">
          You signed in with Google{ident.email ? ` as ${ident.email}` : ''}, but that
          account isn't connected to an adventurer yet. Which one are you?
        </p>
        {!chosen ? (
          <div className="stack">
            {candidates.map((p) => (
              <button key={p.id} className="btn player-row" onClick={() => pick(p)}>
                <span className="player-name">{p.name}</span>
                <span className="player-meta">{p.has_secret ? '🔐' : '✨'}</span>
              </button>
            ))}
            <button className="btn ghost" onClick={onNew}>
              ✨ I'm new — make a new adventurer
            </button>
          </div>
        ) : (
          <form className="stack" onSubmit={link}>
            <p>
              Connect Google to <strong>{chosen.name}</strong>? Next time, one tap on the
              Google button signs you in.
            </p>
            {chosen.has_secret && (
              <>
                <label>
                  Prove it's you — {chosen.name}'s secret password
                  <input
                    type="password"
                    value={secret}
                    onChange={(e) => setSecret(e.target.value)}
                    maxLength={64}
                    autoFocus
                  />
                </label>
                {hint !== null ? (
                  <p className="hint-box">💡 Your hint: {hint}</p>
                ) : (
                  <button type="button" className="link" onClick={showHint}>
                    💡 Show my hint
                  </button>
                )}
              </>
            )}
            {error && <p className="error">{error}</p>}
            <button className="btn primary big" disabled={busy || (chosen.has_secret && !secret)}>
              {busy ? 'Connecting…' : "Yes, that's me! 🔗"}
            </button>
            <button type="button" className="btn ghost" onClick={() => setChosen(null)}>
              Pick someone else
            </button>
          </form>
        )}
      </div>
      <button className="link" onClick={onBack}>
        Back
      </button>
    </div>
  )
}
