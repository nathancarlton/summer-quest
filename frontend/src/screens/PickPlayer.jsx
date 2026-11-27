import FontPicker from '../FontPicker.jsx'
import GoogleButton, { googleEnabled } from '../GoogleButton.jsx'
import ThemePicker from '../ThemePicker.jsx'

const loginTag = (p) => {
  if (p.has_secret) return '🔐'
  if (p.has_google) return 'via Google'
  return '✨ set up'
}

export default function PickPlayer({ roster, notice, onPick, onNew, onGoogle, onAdmin }) {
  return (
    <div className="shell center">
      <h1 className="logo">🗺️ Summer Quest</h1>
      <div className="card">
        <h2>Who's playing today?</h2>
        <div className="stack">
          {roster.map((p) => (
            <button key={p.id} className="btn player-row" onClick={() => onPick(p)}>
              <span className="player-name">{p.name}</span>
              <span className="player-meta">{loginTag(p)}</span>
            </button>
          ))}
          <button className="btn ghost" onClick={onNew}>
            ✨ New adventurer
          </button>
          {googleEnabled() && (
            <>
              <div className="or-row">
                <span>or</span>
              </div>
              <GoogleButton onCredential={onGoogle} />
            </>
          )}
          {notice && <p className="hint-box">{notice}</p>}
        </div>
      </div>
      <div className="foot-row">
        <ThemePicker />
        <FontPicker />
      </div>
      <button className="link" onClick={onAdmin}>
        🔧 Parent zone
      </button>
    </div>
  )
}
