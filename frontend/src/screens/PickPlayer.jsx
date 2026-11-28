import FontPicker from '../FontPicker.jsx'
import GoogleButton, { googleEnabled } from '../GoogleButton.jsx'
import FamilyPhoto from '../FamilyPhoto.jsx'
import SoundToggle from '../SoundToggle.jsx'
import ThemePicker from '../ThemePicker.jsx'

const loginTag = (p) => {
  if (p.has_secret) return '🔐'
  if (p.has_google) return 'via Google'
  return '✨ set up'
}

export default function PickPlayer({ family, roster, notice, onPick, onNew, onGoogle, onAdmin, onLeaveFamily }) {
  return (
    <div className="shell center">
      <h1 className="logo">🗺️ Summer Quest</h1>
      <div className="card">
        {family?.photo_ts && (
          <div className="pick-photo">
            <FamilyPhoto fid={family.id} ts={family.photo_ts} auth={{ code: family.code }} size="lg" name={family.name} />
          </div>
        )}
        {family?.name && <div className="label">👪 {family.name}</div>}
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
          {/* The notice sits directly ABOVE the Google button: it's usually
              "tap the Google button below 👇", so it has to point at it. */}
          {googleEnabled() ? (
            <>
              <div className="or-row">
                <span>or</span>
              </div>
              {notice && <p className="hint-box">{notice}</p>}
              <GoogleButton onCredential={onGoogle} />
            </>
          ) : (
            notice && <p className="hint-box">{notice}</p>
          )}
        </div>
      </div>
      <div className="foot-row">
        <ThemePicker />
        <FontPicker />
        <SoundToggle />
      </div>
      <button className="link" onClick={onAdmin}>
        🔧 Parent zone
      </button>
      <button className="link" onClick={onLeaveFamily}>
        Not your family? Use a different family code
      </button>
      <p className="foot-links">
        <a href="/about.html" target="_blank" rel="noopener">About this game</a>
        <a href="/faq.html" target="_blank" rel="noopener">Parents' FAQ</a>
        <a href="/privacy.html" target="_blank" rel="noopener">Privacy</a>
      </p>
    </div>
  )
}
