import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

// Typing Practice: short drills that teach both hands, home row first.
// Passing one earns extra seconds on the next questions (the server decides).
// The cursor only moves on the RIGHT key, so a kid can't mash through; misses
// are counted and sent with the result.

// Which finger owns each key. L/R = hand; 1 pointer … 4 pinky.
const FINGERS = {
  q: 'L4', a: 'L4', z: 'L4', w: 'L3', s: 'L3', x: 'L3', e: 'L2', d: 'L2', c: 'L2',
  r: 'L1', f: 'L1', v: 'L1', t: 'L1', g: 'L1', b: 'L1',
  y: 'R1', h: 'R1', n: 'R1', u: 'R1', j: 'R1', m: 'R1',
  i: 'R2', k: 'R2', ',': 'R2', o: 'R3', l: 'R3', '.': 'R3',
  p: 'R4', ';': 'R4', '/': 'R4',
}
const FINGER_NAMES = { 1: 'pointer', 2: 'middle finger', 3: 'ring finger', 4: 'pinky' }
const ROWS = ['qwertyuiop', 'asdfghjkl;', 'zxcvbnm,./']

const fingerHint = (ch) => {
  if (ch === ' ') return 'Space bar — either thumb'
  const f = FINGERS[ch]
  if (!f) return ''
  return `${f[0] === 'L' ? 'Left' : 'Right'} ${FINGER_NAMES[f[1]]}`
}

function Keyboard({ next, lessonKeys }) {
  return (
    <div className="kb" aria-hidden="true">
      {ROWS.map((row, r) => (
        <div key={row} className="kb-row" style={{ paddingLeft: `${r * 4}%` }}>
          {[...row].map((k) => (
            <span
              key={k}
              className={[
                'kb-key',
                FINGERS[k][0] === 'L' ? 'kb-left' : 'kb-right',
                lessonKeys.includes(k) ? 'kb-new' : '',
                k === next ? 'kb-next' : '',
                k === 'f' || k === 'j' ? 'kb-bump' : '',
              ].join(' ')}
            >
              {k}
            </span>
          ))}
        </div>
      ))}
      <div className="kb-row">
        <span className={`kb-key kb-space ${next === ' ' ? 'kb-next' : ''}`}>space</span>
      </div>
      <div className="kb-legend">
        <span className="kb-key kb-left">left hand</span>
        <span className="kb-key kb-right">right hand</span>
      </div>
    </div>
  )
}

function Drill({ player, lesson, onDone, onQuit }) {
  const [line, setLine] = useState(0)
  const [pos, setPos] = useState(0)
  const [mistakes, setMistakes] = useState(0)
  const [wrong, setWrong] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const input = useRef(null)
  const target = lesson.lines[line]
  const next = target[pos]

  useEffect(() => {
    input.current?.focus()
  }, [line])

  const finish = async (total) => {
    setBusy(true)
    try {
      onDone(await api.typingFinish(player.id, lesson.n, total))
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  // The field stays empty; each keystroke is judged as it arrives. Working
  // from the input event (not keydown) keeps tablets' on-screen keyboards
  // usable, and anything longer than one character (paste, autofill) is ignored.
  const onType = (e) => {
    const v = e.target.value
    if (busy || v.length !== 1) return
    if (v.toLowerCase() === next) {
      setWrong(false)
      if (pos + 1 < target.length) {
        setPos(pos + 1)
      } else if (line + 1 < lesson.lines.length) {
        setLine(line + 1)
        setPos(0)
      } else {
        finish(mistakes)
      }
    } else {
      setWrong(true)
      setMistakes(mistakes + 1)
    }
  }

  return (
    <div className="shell" onClick={() => input.current?.focus()}>
      <div className="quest-top">
        <span className="q-count">⌨️ Lesson {lesson.n + 1} · line {line + 1}/{lesson.lines.length}</span>
        <button className="link" onClick={onQuit}>Stop</button>
      </div>
      <div className="card">
        <h2>{lesson.title}</h2>
        <p className="muted">{lesson.tip}</p>
        <div className={`type-line ${wrong ? 'type-wrong' : ''}`}>
          <span className="type-done">{target.slice(0, pos)}</span>
          <span className="type-next">{next === ' ' ? '␣' : next}</span>
          <span>{target.slice(pos + 1)}</span>
        </div>
        <p className="type-hint">
          {busy ? 'Checking…' : wrong ? `Not that one — ${fingerHint(next)}` : fingerHint(next)}
        </p>
        <input
          ref={input}
          className="type-input"
          value=""
          onChange={onType}
          onPaste={(e) => e.preventDefault()}
          autoCapitalize="none"
          autoCorrect="off"
          autoComplete="off"
          spellCheck={false}
          aria-label={`Type: ${target}`}
          autoFocus
        />
        <Keyboard next={next} lessonKeys={lesson.keys} />
        <p className="muted">Misses so far: {mistakes}</p>
        {error && <p className="error">{error}</p>}
      </div>
    </div>
  )
}

export default function Typing({ player, onPlayer, onBack }) {
  const [info, setInfo] = useState(null)
  const [lesson, setLesson] = useState(null) // the drill in progress
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const load = () => api.typing(player.id).then(setInfo).catch((e) => setError(e.message))
  useEffect(() => {
    load()
  }, [])

  const begin = async (n) => {
    setError('')
    setResult(null)
    try {
      setLesson({ ...(await api.typingStart(player.id, n)), run: Date.now() })
    } catch (e) {
      setError(e.message)
    }
  }

  if (lesson)
    return (
      <Drill
        key={lesson.run}
        player={player}
        lesson={lesson}
        onQuit={() => setLesson(null)}
        onDone={(r) => {
          setResult({ ...r, n: lesson.n })
          setLesson(null)
          onPlayer(r.player)
          load()
        }}
      />
    )

  return (
    <div className="shell">
      <div className="quest-top">
        <span className="q-count">⌨️ Typing Practice</span>
        <button className="link" onClick={onBack}>← Home</button>
      </div>
      {result && (
        <div className="card">
          <h2>{result.passed ? '🎉 Nice typing!' : '💪 So close — try it again'}</h2>
          <p>
            {result.accuracy}% accurate · {result.wpm} words a minute
          </p>
          {result.passed ? (
            <p className="bonus-done">
              ⏱ You earned +{result.bonus_seconds} seconds on your next {result.bonus_left} questions!
            </p>
          ) : (
            <p className="muted">
              You need {result.pass_accuracy}% to earn the extra time. Go slower — every
              right key counts, speed doesn't.
            </p>
          )}
          <div className="row">
            <button className="btn grow" onClick={() => begin(result.n)}>Do it again</button>
            {result.next !== null && (
              <button className="btn primary grow" onClick={() => begin(result.next)}>
                Next lesson →
              </button>
            )}
          </div>
        </div>
      )}
      <div className="card">
        <p>
          Finish any lesson to earn <strong>+30 seconds</strong> on your next{' '}
          <strong>10 questions</strong>. Use both hands — the lessons show which finger
          goes where.
        </p>
        {info && (
          <p className={info.bonus_left > 0 ? 'bonus-done' : 'muted'}>
            {info.bonus_left > 0
              ? `⏱ Extra time is ON for your next ${info.bonus_left} question${info.bonus_left === 1 ? '' : 's'}. Practice again to top it back up to ${info.bonus_questions}.`
              : 'No extra time right now — finish a lesson to switch it on.'}
          </p>
        )}
        {error && <p className="error">{error}</p>}
        {!info && !error && <p className="muted">Loading lessons…</p>}
        <div className="stack">
          {info?.lessons.map((l) => (
            <button
              key={l.n}
              className="btn player-row"
              disabled={!l.unlocked}
              onClick={() => begin(l.n)}
            >
              <span className="player-name">{l.n + 1}. {l.title}</span>
              <span className="player-meta">{l.done ? '✅' : l.unlocked ? '▶️' : '🔒'}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
