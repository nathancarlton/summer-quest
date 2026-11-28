import { useState } from 'react'
import FontPicker from '../FontPicker.jsx'
import GoogleButton, { googleEnabled } from '../GoogleButton.jsx'
import ThemePicker from '../ThemePicker.jsx'

// First visit on a device: which family is this? The family code (a grown-up
// has it — it's in their Parent Zone) unlocks that family's list of players
// and nothing else. It's remembered, so this screen shows up once per device.
// A player whose Google account is already connected can skip the code.
export default function FamilyGate({ notice, onJoin, onGoogle, onAdmin }) {
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    if (!code.trim() || busy) return
    setBusy(true)
    setError('')
    try {
      await onJoin(code.trim())
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="shell center">
      <h1 className="logo">🗺️ Summer Quest</h1>
      <form className="card" onSubmit={submit}>
        <h2>Find your family 👪</h2>
        <p className="muted">
          Type your family code to see who's playing. Don't have it? Ask your
          grown-up — you only need it once on this device.
        </p>
        <label>
          Family code
          <input
            className="code-input"
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            placeholder="OTTER-MAPLE-482"
            maxLength={40}
            autoCapitalize="characters"
            autoCorrect="off"
            spellCheck={false}
            autoFocus
          />
        </label>
        {notice && <p className="hint-box">{notice}</p>}
        {error && <p className="error">{error}</p>}
        <button className="btn primary big" disabled={!code.trim() || busy}>
          {busy ? 'Looking…' : "That's us! 🗝️"}
        </button>
        {googleEnabled() && (
          <>
            <div className="or-row">
              <span>already play with Google?</span>
            </div>
            <GoogleButton onCredential={onGoogle} />
          </>
        )}
      </form>
      <div className="foot-row">
        <ThemePicker />
        <FontPicker />
      </div>
      <button className="link" onClick={onAdmin}>
        🔧 Parent zone
      </button>
      <p className="foot-links">
        <a href="/about.html" target="_blank" rel="noopener">About this game</a>
        <a href="/faq.html" target="_blank" rel="noopener">Parents' FAQ</a>
        <a href="/privacy.html" target="_blank" rel="noopener">Privacy</a>
      </p>
    </div>
  )
}
