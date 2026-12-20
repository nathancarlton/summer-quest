import { useEffect, useRef, useState } from 'react'
import { sfx } from '../audio.js'
import { api } from '../api.js'

// Element Drills: three flash-card games on one set of elements, scored by
// speed. The browser runs the round (it holds the pairs so a line can turn
// green the instant it lands); the server re-grades the report and keeps
// the record. Points per item mirror backend/app/elements.py: 1000 for an
// instant answer, 500 at the limit, 0 for wrong, half for a match that took
// more than one try.

export const points = (ms, tries = 1, limit = 10000) => {
  const pts = Math.round(1000 * (1 - Math.min(Math.max(ms, 0), limit) / limit / 2))
  return tries > 1 ? Math.floor(pts / 2) : pts
}

const norm = (s) => String(s || '').toLowerCase().replace(/[^a-z]/g, '')
// Spellings a typed name may use besides the one on the card (mirrors the server).
const ALSO = { aluminum: ['aluminium'], sulfur: ['sulphur'], cesium: ['caesium'] }
const nameOk = (item, given) =>
  [norm(item.name), ...(ALSO[norm(item.name)] || [])].includes(norm(given))

// A periodic-table tile: atomic number top-left, mass bottom-right.
export function ElementBox({ el, size = '', hideSymbol = false, ...rest }) {
  return (
    <div className={`el-box ${size}`} {...rest}>
      <span className="el-num">{el.number}</span>
      <span className="el-sym">{hideSymbol ? '?' : el.symbol}</span>
      {el.mass != null && <span className="el-mass">{el.mass}</span>}
    </div>
  )
}

// The shrinking bar under the live item: how many points are still on offer.
function PointsBar({ startedAt, limit, paused }) {
  const [now, setNow] = useState(Date.now())
  useEffect(() => {
    if (paused) return
    const t = setInterval(() => setNow(Date.now()), 100)
    return () => clearInterval(t)
  }, [paused, startedAt])
  const ms = paused ? 0 : now - startedAt
  const left = Math.max(0, 1 - Math.min(ms, limit) / limit)
  return (
    <div className="el-points">
      <div className="progress slim">
        <div className="progress-fill el-points-fill" style={{ width: `${50 + left * 50}%` }} />
      </div>
      <span className="el-points-label">⚡ {points(ms, 1, limit)}</span>
    </div>
  )
}

function DrillTop({ round, score, done, total, onQuit }) {
  const label = { match: '🔗 Match the elements', names: '🔤 Name that symbol', symbols: '🧩 Symbol for the name' }[round.game]
  return (
    <div className="quest-top">
      <button type="button" className="link q-pause" onClick={onQuit}>✕ Stop</button>
      <span className="q-count">{done}/{total}</span>
      <span className="el-score">⭐ {score}</span>
      <span className="q-cat">{label}</span>
    </div>
  )
}

// ─── Names from symbols / symbols from names ─────────────────────────────────
function CardDrill({ player, round, onDone, onQuit }) {
  const items = round.items
  const limit = round.item_limit * 1000
  const [index, setIndex] = useState(0)
  const [startedAt, setStartedAt] = useState(Date.now())
  const [score, setScore] = useState(0)
  const [reveal, setReveal] = useState(null) // {correct, pts}
  const [typed, setTyped] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const answers = useRef([])
  const input = useRef(null)
  const item = items[index]
  const askName = round.game === 'names'

  useEffect(() => {
    if (round.input === 'type' && !reveal) input.current?.focus()
  }, [index, reveal, round.input])

  const finish = async () => {
    setBusy(true)
    try {
      onDone(await api.elementsFinish(player.id, round.set.key, answers.current))
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  const answer = (given) => {
    if (reveal || busy) return
    const ms = Date.now() - startedAt
    const correct = askName ? nameOk(item, given) : norm(given) === norm(item.symbol)
    const pts = correct ? points(ms, 1, limit) : 0
    answers.current.push({ number: item.number, answer: String(given), ms, tries: 1 })
    setScore((s) => s + pts)
    setReveal({ correct, pts })
    sfx(correct ? 'correct' : 'incorrect')
    setTimeout(() => {
      setReveal(null)
      setTyped('')
      if (index + 1 < items.length) {
        setIndex(index + 1)
        setStartedAt(Date.now())
      } else {
        finish()
      }
    }, correct ? 700 : 1600)
  }

  return (
    <div className="shell">
      <DrillTop round={round} score={score} done={index + (reveal ? 1 : 0)} total={items.length} onQuit={onQuit} />
      <div className="card el-card">
        {askName ? (
          <>
            <p className="muted">What element is this?</p>
            <ElementBox el={item} size="xl" />
          </>
        ) : (
          <>
            <p className="muted">What's the symbol for…</p>
            <h2 className="el-name-prompt">{item.name}</h2>
          </>
        )}
        <PointsBar startedAt={startedAt} limit={limit} paused={!!reveal} />

        {reveal && (
          <div className={`result ${reveal.correct ? 'win' : 'lose'} el-reveal`}>
            {reveal.correct
              ? `✅ ${item.name} (${item.symbol}) — +${reveal.pts}`
              : `❌ It's ${item.name} (${item.symbol})`}
          </div>
        )}

        {!reveal && round.input === 'mc' && askName && (
          <div className="stack">
            {item.choices.map((c) => (
              <button key={c} className="btn option big" onClick={() => answer(c)}>
                {c}
              </button>
            ))}
          </div>
        )}
        {!reveal && round.input === 'mc' && !askName && (
          <div className="el-grid">
            {item.choices.map((c) => (
              <button key={c.symbol} className="btn el-choice" onClick={() => answer(c.symbol)}>
                <ElementBox el={c} size="xl" />
              </button>
            ))}
          </div>
        )}
        {!reveal && round.input === 'type' && (
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault()
              if (typed.trim()) answer(typed.trim())
            }}
          >
            <input
              ref={input}
              className="el-input"
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              placeholder={askName ? 'Type the name…' : 'Type the symbol…'}
              maxLength={askName ? 20 : 2}
              autoCapitalize={askName ? 'words' : 'characters'}
              autoCorrect="off"
              autoComplete="off"
              spellCheck={false}
              autoFocus
            />
            <button className="btn primary" disabled={!typed.trim()}>Go</button>
          </form>
        )}
        {busy && <p className="muted center-text">Adding it up…</p>}
        {error && <p className="error">{error}</p>}
      </div>
    </div>
  )
}

// ─── Match the elements: draw lines from names to symbol boxes ───────────────
function MatchDrill({ player, round, onDone, onQuit }) {
  const limit = round.item_limit * 1000
  const [matched, setMatched] = useState({}) // name number -> true
  const [lines, setLines] = useState([]) // locked {from, to}
  const [wrongLine, setWrongLine] = useState(null)
  const [selected, setSelected] = useState(null)
  const [drag, setDrag] = useState(null) // {x, y} in board coords
  const [score, setScore] = useState(0)
  const [lastPts, setLastPts] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [, bump] = useState(0) // re-render on resize so lines follow the boxes
  const board = useRef(null)
  const nameRefs = useRef({})
  const symRefs = useRef({})
  const tries = useRef({})
  const lastLock = useRef(Date.now())
  const answers = useRef([])
  const total = round.names.length
  const done = Object.keys(matched).length

  useEffect(() => {
    const onResize = () => bump((n) => n + 1)
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  const rel = (r) => {
    const b = board.current?.getBoundingClientRect()
    return b ? { x: r.left - b.left, y: r.top - b.top, w: r.width, h: r.height } : null
  }
  const nameAnchor = (n) => {
    const el = nameRefs.current[n]
    const r = el && rel(el.getBoundingClientRect())
    return r && { x: r.x + r.w, y: r.y + r.h / 2 }
  }
  const symAnchor = (n) => {
    const el = symRefs.current[n]
    const r = el && rel(el.getBoundingClientRect())
    return r && { x: r.x, y: r.y + r.h / 2 }
  }

  const finish = async () => {
    setBusy(true)
    try {
      onDone(await api.elementsFinish(player.id, round.set.key, answers.current))
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  const attempt = (name, sym) => {
    if (matched[name] || busy) return
    tries.current[name] = (tries.current[name] || 0) + 1
    if (name === sym) {
      const ms = Date.now() - lastLock.current
      lastLock.current = Date.now()
      const pts = points(ms, tries.current[name], limit)
      answers.current.push({ number: name, answer: String(sym), ms, tries: tries.current[name] })
      const next = { ...matched, [name]: true }
      setMatched(next)
      setLines((l) => [...l, { from: name, to: sym }])
      setScore((s) => s + pts)
      setLastPts(pts)
      setSelected(null)
      sfx('correct')
      if (Object.keys(next).length === total) setTimeout(finish, 500)
    } else {
      setWrongLine({ from: name, to: sym })
      sfx('incorrect')
      setTimeout(() => setWrongLine(null), 450)
    }
  }

  // Drag from a name: the line follows the finger; letting go over a symbol
  // box is an attempt. Letting go anywhere else keeps the name selected, so
  // tap-the-name-then-tap-the-box works too.
  const onNameDown = (n) => (e) => {
    if (matched[n] || busy) return
    e.preventDefault()
    e.currentTarget.setPointerCapture?.(e.pointerId)
    setSelected(n)
    const b = board.current.getBoundingClientRect()
    setDrag({ x: e.clientX - b.left, y: e.clientY - b.top })
  }
  const onNameMove = (n) => (e) => {
    if (selected !== n || !drag) return
    const b = board.current.getBoundingClientRect()
    setDrag({ x: e.clientX - b.left, y: e.clientY - b.top })
  }
  const onNameUp = (n) => (e) => {
    if (selected !== n) return
    setDrag(null)
    const under = document.elementFromPoint(e.clientX, e.clientY)?.closest('[data-sym]')
    if (under) attempt(n, Number(under.dataset.sym))
  }

  const stroke = (from, to, cls) => {
    const a = nameAnchor(from)
    const b = typeof to === 'number' ? symAnchor(to) : to
    if (!a || !b) return null
    const mx = (a.x + b.x) / 2
    return <path key={`${from}-${cls}-${typeof to === 'number' ? to : 'drag'}`} className={cls} d={`M ${a.x} ${a.y} C ${mx} ${a.y}, ${mx} ${b.y}, ${b.x} ${b.y}`} />
  }

  return (
    <div className="shell wide">
      <DrillTop round={round} score={score} done={done} total={total} onQuit={onQuit} />
      <p className="muted center-text el-hint">
        {lastPts != null ? `+${lastPts} ⚡ ` : ''}
        {selected ? 'Now tap or drag to its symbol →' : 'Drag a name to its symbol (or tap one, then the other).'}
      </p>
      <div className="card el-board" ref={board}>
        <svg className="el-lines" aria-hidden="true">
          {lines.map((l) => stroke(l.from, l.to, 'el-line-ok'))}
          {wrongLine && stroke(wrongLine.from, wrongLine.to, 'el-line-bad')}
          {selected != null && drag && stroke(selected, drag, 'el-line-drag')}
        </svg>
        <div className="el-col el-names">
          {round.names.map((n) => (
            <button
              key={n.number}
              ref={(el) => (nameRefs.current[n.number] = el)}
              data-name={n.number}
              className={`btn el-name ${matched[n.number] ? 'el-done' : ''} ${selected === n.number ? 'el-selected' : ''}`}
              disabled={!!matched[n.number]}
              onPointerDown={onNameDown(n.number)}
              onPointerMove={onNameMove(n.number)}
              onPointerUp={onNameUp(n.number)}
              onPointerCancel={() => setDrag(null)}
            >
              {n.name}
            </button>
          ))}
        </div>
        <div className="el-col el-syms">
          {round.symbols.map((s) => {
            const taken = lines.some((l) => l.to === s.number)
            return (
              <button
                key={s.number}
                ref={(el) => (symRefs.current[s.number] = el)}
                data-sym={s.number}
                className={`btn el-target ${taken ? 'el-done' : ''}`}
                disabled={taken}
                onClick={() => selected != null && attempt(selected, s.number)}
              >
                <ElementBox el={s} />
              </button>
            )
          })}
        </div>
      </div>
      {busy && <p className="muted center-text">Adding it up…</p>}
      {error && <p className="error">{error}</p>}
    </div>
  )
}

// A phone held upright gets a nudge to turn sideways first: the line-drawing
// board wants width. A web page can't rotate the device itself.
function RotateNudge({ onSkip }) {
  return (
    <div className="shell center">
      <div className="card center">
        <div className="el-rotate">🔄</div>
        <h2>Turn your device sideways</h2>
        <p className="muted">The matching board is wider than it is tall — bigger targets for your finger.</p>
        <button className="btn big" onClick={onSkip}>Play like this instead</button>
      </div>
    </div>
  )
}

export default function ElementDrill(props) {
  const [portraitOk, setPortraitOk] = useState(false)
  const [portrait, setPortrait] = useState(() => window.matchMedia('(orientation: portrait)').matches)
  useEffect(() => {
    const mq = window.matchMedia('(orientation: portrait)')
    const on = () => setPortrait(mq.matches)
    mq.addEventListener?.('change', on)
    return () => mq.removeEventListener?.('change', on)
  }, [])
  if (props.round.game === 'match') {
    if (portrait && window.innerWidth < 700 && !portraitOk)
      return <RotateNudge onSkip={() => setPortraitOk(true)} />
    return <MatchDrill {...props} />
  }
  return <CardDrill {...props} />
}
