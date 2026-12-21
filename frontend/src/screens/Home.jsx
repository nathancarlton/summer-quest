import AiDot from '../AiDot.jsx'
import FontPicker from '../FontPicker.jsx'
import SoundToggle from '../SoundToggle.jsx'
import ThemePicker from '../ThemePicker.jsx'

// The HUD from ui.py: XP, level, streak, badges, progress to next level.
export function Hud({ player }) {
  const { level } = player
  const pct = level.next ? Math.min(100, (player.xp / level.next.threshold) * 100) : 100
  return (
    <div className="hud card">
      <div className="hud-row">
        <span>⭐ {player.xp} XP</span>
        <span>
          Lv {level.num} · {level.title}
        </span>
        <span>🔥 {player.streak}</span>
        <span>🏅 {player.badges.length}</span>
        <span>⚡ {player.sparks || 0}</span>
      </div>
      {level.next && (
        <div className="progress-wrap">
          <div className="progress-label">
            Next: {level.next.title} — {player.xp}/{level.next.threshold} XP
          </div>
          <div className="progress">
            <div className="progress-fill" style={{ width: `${pct}%` }} />
          </div>
        </div>
      )}
    </div>
  )
}

// A fixed-curriculum course button: where the player is, or "all done".
function CourseButton({ emoji, label, progress, onClick }) {
  const mp = progress
  return (
    <button className="btn big" onClick={onClick}>
      {emoji} Begin Learning {label}{' '}
      {mp && mp.sets_done > 0 && (
        <span className="muted">
          {mp.finished_all ? '— all done! Review ✅' : `— lesson ${mp.sets_done + 1} of ${mp.sets}`}
        </span>
      )}
    </button>
  )
}

export default function Home({ player, active, onStart, onMusic, onChemistry, onExpedition, onLibrary, onStats, onBoard, onPhone, onMail, onTyping, onAdmin, onSwitch }) {
  const bonus = player.time_bonus_left || 0
  const unread = player.mail_unread || 0
  const hasActive = active?.active
  return (
    <div className="shell center">
      <h1 className="logo">🗺️ Summer Quest</h1>
      <p className="tagline">Level up your brain. 15 minutes a day.</p>
      <div className="card welcome">
        <h2>Welcome back, {player.name}! 👋</h2>
        <div className="who-row">
          <button className="link" onClick={onSwitch}>
            Not {player.name}? Switch player
          </button>
          <SoundToggle />
        </div>
        <Hud player={player} />
        <div className="stack">
          {active === null ? (
            // Session state unknown (older backend) — hold the CTA slot
            // rather than flashing the wrong button.
            <button className="btn primary big cta-wait" disabled>
              …
            </button>
          ) : hasActive ? (
            // An unfinished session must be finished — no fresh starts.
            <button className="btn primary big" onClick={onStart}>
              ▶️ Finish your{' '}
              {active.kind === 'expedition'
                ? 'expedition'
                : active.kind === 'reading'
                  ? 'chapter quiz'
                  : active.kind === 'music'
                    ? 'music lesson'
                    : active.kind === 'chemistry'
                      ? 'chemistry lesson'
                      : 'quest'}!{' '}
              (Question {Math.min(active.answered + 1, active.total)}/{active.total})
            </button>
          ) : (
            <>
              <button className="btn primary big" onClick={onStart}>
                ⚔️ Start today's quest
              </button>
              <CourseButton emoji="🧪" label="Chemistry" progress={player.chemistry_progress} onClick={onChemistry} />
              <CourseButton emoji="🎵" label="Music" progress={player.music_progress} onClick={onMusic} />
              <div className="row">
                <button className="btn grow" onClick={onExpedition}>
                  🧭 Expedition
                </button>
                <button className="btn grow" onClick={onLibrary}>
                  📖 Reading Room
                </button>
              </div>
            </>
          )}
          <div className="row">
            <button className="btn grow" onClick={onStats}>
              📊 My stats
            </button>
            <button className="btn grow" onClick={onBoard}>
              🏆 Leaderboard
            </button>
          </div>
          <button className="btn big" onClick={onTyping}>
            ⌨️ Typing Practice{' '}
            {bonus > 0 ? (
              <span className="mail-badge">+30s for {bonus} more question{bonus === 1 ? '' : 's'}</span>
            ) : (
              <span className="muted">— earn extra time</span>
            )}
          </button>
          <button className="btn big" onClick={onPhone}>
            📞 Family Phone{' '}
            <span className="muted">
              {player.level.num >= 5 ? '— call the family!' : '— unlocks at Level 5 🔒'}
            </span>
          </button>
          <button className="btn big" onClick={onMail}>
            💬 Messages{' '}
            {unread > 0 ? (
              <span className="mail-badge">{unread} new</span>
            ) : (
              <span className="muted">— write to the family</span>
            )}
          </button>
        </div>
      </div>
      <div className="foot-row">
        <ThemePicker />
        <FontPicker />
        <AiDot />
      </div>
      <p className="foot-links">
        <a href="/about.html" target="_blank" rel="noopener">ℹ️ About this game</a>
        <button className="link foot-link-btn" onClick={onAdmin}>
          🔧 Parent zone
          {player.family_asks > 0 && (
            <span className="mail-badge"> 🙋 {player.family_asks} request{player.family_asks === 1 ? '' : 's'} for a grown-up</span>
          )}
        </button>
      </p>
    </div>
  )
}
