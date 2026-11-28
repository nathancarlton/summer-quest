import { useEffect, useState } from 'react'
import { api } from '../api.js'

const MEDALS = ['🥇', '🥈', '🥉']

// Two ways to rank the same players:
//   xp        — how much you've done (rewards showing up every day)
//   accuracy  — how often you're right. 9 of 10 and 900 of 1000 are both
//               90%, so someone new can stand level with a veteran. Equal
//               accuracy shares a rank; it needs a minimum number of
//               answers so one lucky answer isn't "100%".
// Players from families your grown-ups connected appear too, tagged 🤝.
function ranked(rows, mode) {
  if (mode === 'xp') return rows.map((r, i) => ({ ...r, rank: i + 1 }))
  const scored = rows
    .filter((r) => r.accuracy !== null && r.accuracy !== undefined)
    .sort((a, b) => b.accuracy - a.accuracy || b.answered - a.answered || a.name.localeCompare(b.name))
  let rank = 0
  const out = scored.map((r, i) => {
    if (i === 0 || r.accuracy !== scored[i - 1].accuracy) rank = i + 1 // ties share a rank
    return { ...r, rank }
  })
  const waiting = rows
    .filter((r) => r.accuracy === null || r.accuracy === undefined)
    .sort((a, b) => a.name.localeCompare(b.name))
    .map((r) => ({ ...r, rank: null }))
  return [...out, ...waiting]
}

export default function Leaderboard({ player, onBack }) {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')
  const [mode, setMode] = useState('xp')
  const [who, setWho] = useState('all') // all | family

  useEffect(() => {
    api.leaderboard().then(setRows).catch((e) => setError(e.message))
  }, [])

  const hasFriends = rows?.some((r) => r.friend)
  const shown = rows ? ranked(who === 'family' ? rows.filter((r) => !r.friend) : rows, mode) : []
  const min = rows?.[0]?.accuracy_min || 10

  return (
    <div className="shell center">
      <h1 className="logo">🏆 Leaderboard</h1>
      <div className="card">
        {error && <p className="error">{error}</p>}
        {!rows && !error && <p className="muted">Gathering the champions…</p>}
        {rows && rows.length === 0 && (
          <p className="muted">No adventurers yet — be the first!</p>
        )}
        {rows && rows.length > 0 && (
          <>
            <div className="row lb-switch" role="group" aria-label="Rank by">
              <button
                className={`btn grow ${mode === 'xp' ? 'primary' : ''}`}
                onClick={() => setMode('xp')}
              >
                ⭐ XP
              </button>
              <button
                className={`btn grow ${mode === 'accuracy' ? 'primary' : ''}`}
                onClick={() => setMode('accuracy')}
              >
                🎯 Accuracy
              </button>
            </div>
            {hasFriends && (
              <div className="chips lb-who-chips">
                <button className={`chip ${who === 'all' ? 'chip-on' : ''}`} onClick={() => setWho('all')}>
                  Everyone
                </button>
                <button className={`chip ${who === 'family' ? 'chip-on' : ''}`} onClick={() => setWho('family')}>
                  My family
                </button>
              </div>
            )}
            <p className="muted lb-explain">
              {mode === 'xp'
                ? 'XP adds up every time you play.'
                : `How often you're right — 9 out of 10 ties with 900 out of 1,000. Needs ${min} answers.`}
            </p>
            <div className="stack">
              {shown.map((r) => (
                <div
                  key={r.id}
                  className={`lb-row ${r.id === player?.id ? 'lb-you' : ''} ${r.rank === null ? 'lb-waiting' : ''}`}
                >
                  <span className="lb-rank">
                    {r.rank === null ? '–' : MEDALS[r.rank - 1] || `${r.rank}.`}
                  </span>
                  <span className="lb-who">
                    <span className="lb-name">
                      {r.name}
                      {r.id === player?.id && <span className="lb-tag"> (you)</span>}
                      {r.friend && <span className="friend-tag">🤝 {r.family}</span>}
                    </span>
                    <span className="lb-level">
                      Lv {r.level_num} · {r.level_title}
                    </span>
                  </span>
                  <span className="lb-stats">
                    {mode === 'xp' ? (
                      <>
                        <span className="lb-xp">⭐ {r.xp}</span>
                        <span className="lb-small">
                          🎯 {r.accuracy === null ? '—' : `${r.accuracy}%`} · 🔥 {r.streak} · 🏅 {r.badges}
                        </span>
                      </>
                    ) : (
                      <>
                        <span className="lb-xp">
                          {r.accuracy === null ? `${r.answered}/${min} answers` : `🎯 ${r.accuracy}%`}
                        </span>
                        <span className="lb-small">
                          {r.correct} of {r.answered} right · ⭐ {r.xp}
                        </span>
                      </>
                    )}
                  </span>
                </div>
              ))}
            </div>
          </>
        )}
        <button className="btn primary" onClick={onBack}>
          Back
        </button>
      </div>
    </div>
  )
}
