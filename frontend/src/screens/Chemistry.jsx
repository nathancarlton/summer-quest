import { useEffect, useState } from 'react'
import { api } from '../api.js'
import ElementDrill from './ElementDrill.jsx'

// The Chemistry hub: the lesson course (five questions at a time, like
// music) plus three Element Drills — flash-card games on the periodic
// table that are meant to be replayed for a better score.

const GAMES = [
  { key: 'match', emoji: '🔗', title: 'Match the elements', blurb: 'Draw a line from each name to its symbol.' },
  { key: 'names', emoji: '🔤', title: 'Name that symbol', blurb: 'See the symbol, give the name.' },
  { key: 'symbols', emoji: '🧩', title: 'Symbol for the name', blurb: 'See the name, pick the symbol.' },
]
const gameOf = (key) => GAMES.find((g) => g.key === key)

export default function Chemistry({ player, onPlayer, onLessons, onBack }) {
  const [info, setInfo] = useState(null)
  const [game, setGame] = useState(null) // chosen drill
  const [set, setSet] = useState(null) // chosen set (key)
  const [round, setRound] = useState(null) // a dealt round in play
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const cp = player.chemistry_progress

  const load = () => api.elements(player.id).then(setInfo).catch((e) => setError(e.message))
  useEffect(() => {
    load()
  }, [])

  const begin = async (setKey, input) => {
    setError('')
    setResult(null)
    try {
      setRound({ ...(await api.elementsStart(player.id, setKey, game, input)), run: Date.now() })
      setSet(setKey)
    } catch (e) {
      setError(e.message)
    }
  }

  if (round)
    return (
      <ElementDrill
        key={round.run}
        player={player}
        round={round}
        onQuit={() => setRound(null)}
        onDone={(r) => {
          setResult({ ...r, round })
          setRound(null)
          onPlayer(r.player)
          load()
        }}
      />
    )

  const top = (label, back) => (
    <div className="quest-top">
      <span className="q-count">{label}</span>
      <button className="link" onClick={back}>{back === onBack ? '← Home' : '← Back'}</button>
    </div>
  )

  // ── Result of a drill just played ──
  if (result) {
    const r = result
    const g = gameOf(r.round.game)
    const pct = r.score / r.max_points
    return (
      <div className="shell">
        {top(`${g.emoji} ${g.title}`, () => setResult(null))}
        <div className="card center">
          <h2>{r.new_best ? '🏆 New personal best!' : pct >= 0.8 ? '🎉 Lightning fast!' : pct >= 0.5 ? '👍 Nice work!' : '💪 Keep drilling!'}</h2>
          <p className="muted">{r.round.set.emoji} {r.round.set.title}</p>
          <div className="el-big-score">⭐ {r.score}</div>
          <p className="muted">out of {r.max_points} · {r.right}/{r.total} right · your best: {r.best}</p>
          {r.xp_gained > 0 && (
            <p className="bonus-done">
              +{r.xp_gained} XP {r.first ? '— first time through this set!' : '— for beating your best!'}
            </p>
          )}
          {r.rows.some((x) => !x.correct) && (
            <p className="muted">
              Missed: {r.rows.filter((x) => !x.correct).map((x) => `${x.name} (${x.symbol})`).join(', ')}
            </p>
          )}
          <div className="row">
            <button className="btn grow" onClick={() => begin(r.round.set.key, r.round.input)}>Play again</button>
            {r.next && (
              <button className="btn primary grow" onClick={() => begin(r.next, r.round.input)}>
                Next set →
              </button>
            )}
          </div>
          <button className="link" onClick={() => setResult(null)}>Choose a different set</button>
        </div>
      </div>
    )
  }

  // ── Pick a set (and, for the card games, how to answer) ──
  if (game) {
    const g = gameOf(game)
    const needsInput = game !== 'match'
    // Bests are kept per set, per game and per input mode.
    const bestLine = (s) =>
      game === 'match'
        ? s.best.match != null && `⭐ ${s.best.match}`
        : (s.best[`${game}:mc`] != null || s.best[`${game}:type`] != null) &&
          `🔘 ${s.best[`${game}:mc`] ?? '–'} · ⌨️ ${s.best[`${game}:type`] ?? '–'}`
    return (
      <div className="shell">
        {top(`${g.emoji} ${g.title}`, () => { setGame(null); setSet(null) })}
        <div className="card">
          <p className="muted">{g.blurb} Faster answers score more. Finish a set to open the next one.</p>
          {error && <p className="error">{error}</p>}
          {!info && !error && <p className="muted">Loading sets…</p>}
          <div className="stack">
            {info?.sets.map((s) => (
              <div key={s.key} className={`el-set ${set === s.key ? 'el-set-open' : ''}`}>
                <button
                  className="btn player-row"
                  disabled={!s.unlocked}
                  onClick={() => (needsInput ? setSet(set === s.key ? null : s.key) : begin(s.key, 'mc'))}
                >
                  <span className="player-name">{s.emoji} {s.title}</span>
                  <span className="player-meta">
                    {bestLine(s) || (s.unlocked ? `${s.count} elements` : '🔒')}
                  </span>
                </button>
                {needsInput && set === s.key && (
                  <div className="row el-input-row">
                    <button className="btn grow" onClick={() => begin(s.key, 'mc')}>
                      🔘 Multiple choice{s.best[`${game}:mc`] != null && <span className="muted"> · best {s.best[`${game}:mc`]}</span>}
                    </button>
                    <button className="btn grow" onClick={() => begin(s.key, 'type')}>
                      ⌨️ Type it in{s.best[`${game}:type`] != null && <span className="muted"> · best {s.best[`${game}:type`]}</span>}
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  // ── The hub ──
  return (
    <div className="shell">
      {top('🧪 Chemistry', onBack)}
      <div className="card">
        <button className="btn primary big" onClick={onLessons}>
          📘 Lessons{' '}
          <span className="muted-on-dark">
            {cp?.finished_all ? '— all done! Review ✅' : cp?.sets_done > 0 ? `— lesson ${cp.sets_done + 1} of ${cp.sets}` : '— start at lesson 1'}
          </span>
        </button>
        <p className="muted">Five questions about atoms, matter and reactions, with a boss at the end.</p>
      </div>
      <div className="card">
        <h2>⚗️ Element Drills</h2>
        <p className="muted">
          Flash cards on the periodic table. Score by speed — play them again and again to beat your best.
          {info ? ` +${info.first_xp} XP the first time you finish a set, +${info.best_xp} XP every new personal best.` : ''}
        </p>
        <div className="stack">
          {GAMES.map((g) => (
            <button key={g.key} className="btn big el-game" onClick={() => setGame(g.key)}>
              <span>{g.emoji} {g.title}</span>
              <span className="muted">{g.blurb}</span>
            </button>
          ))}
        </div>
        {error && <p className="error">{error}</p>}
      </div>
    </div>
  )
}
