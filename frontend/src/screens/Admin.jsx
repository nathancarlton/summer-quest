import { useEffect, useState } from 'react'
import { admin, getFamilyCode } from '../api.js'
import FamilyPhoto, { PhotoUploader } from '../FamilyPhoto.jsx'
import GoogleButton, { googleEnabled } from '../GoogleButton.jsx'
import Connections from './Connections.jsx'

// ─── Activity view ───────────────────────────────────────────────────────
// Timestamps are stored UTC and rendered in the parent's local time.

const time = (ts) =>
  new Date(ts).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })

const dayLabel = (ts) => {
  const d = new Date(ts)
  const today = new Date()
  const yesterday = new Date(today)
  yesterday.setDate(today.getDate() - 1)
  if (d.toDateString() === today.toDateString()) return 'Today'
  if (d.toDateString() === yesterday.toDateString()) return 'Yesterday'
  return d.toLocaleDateString([], { weekday: 'long', month: 'short', day: 'numeric' })
}

const sinceLabel = (ts) => {
  if (!ts) return 'never'
  const mins = Math.round((Date.now() - new Date(ts).getTime()) / 60000)
  if (mins < 2) return 'just now'
  if (mins < 60) return `${mins} min ago`
  if (mins < 60 * 24) return `${Math.round(mins / 60)} hr ago`
  return `${Math.round(mins / 1440)} d ago`
}

// One line per thing they did, in plain language a parent can skim.
function describe(e) {
  const d = e.detail || {}
  switch (e.kind) {
    case 'joined':
      return ['🎉', 'Created their profile']
    case 'quest_start':
      return ['⚔️', `Started a quest (${d.questions} questions)`]
    case 'quest_done':
      return ['🏁', `Finished the quest — ${d.score}/${d.total} right, +${d.xp} XP`]
    case 'expedition_start':
      return ['🧭', `Started a ${d.topic} expedition`]
    case 'expedition_done':
      return ['🎖️', `Finished the expedition — ${d.score}/${d.total} right, +${d.sparks} Sparks`]
    case 'reading':
      return ['📖', `Read ${d.book}, chapter ${d.chapter}${d.chapter_title ? ` — ${d.chapter_title}` : ''}`]
    case 'reading_quiz_start':
      return ['📝', `Started the quiz for ${d.book} ch. ${d.chapter}`]
    case 'reading_quiz_done':
      return ['✅', `Finished the ${d.book} quiz — ${d.score}/${d.total} right, +${d.xp} XP`]
    case 'challenge':
      return ['⚖️', d.overturned
        ? 'Challenged a ruling — and won the appeal'
        : 'Challenged a ruling — it was upheld']
    case 'reported_question':
      return ['📮', 'Reported a question to the developers']
    case 'favorites':
      return ['✏️', `Updated favorites${d.changed?.length ? ` (${d.changed.join(', ')})` : ''}`]
    case 'renamed':
      return ['🪪', `Changed their name from ${d.from} to ${d.to}`]
    case 'secret_created':
      return ['🔐', 'Created their secret password']
    case 'secret_changed':
      return ['🔐', 'Changed their secret password']
    case 'google_linked':
      return ['🔗', `Connected a Google account${d.email ? ` (${d.email})` : ''}`]
    case 'music_start':
      return ['🎵', `Started music lesson ${d.set} (${d.unit})`]
    case 'music_done':
      return ['🎶', `Finished music lesson ${d.set} — ${d.score}/${d.total} right, +${d.xp} XP${d.passed ? '' : ' (will repeat it)'}`]
    case 'chemistry_start':
      return ['🧪', `Started chemistry lesson ${d.set} (${d.unit})`]
    case 'chemistry_done':
      return ['⚗️', `Finished chemistry lesson ${d.set} — ${d.score}/${d.total} right, +${d.xp} XP${d.passed ? '' : ' (will repeat it)'}`]
    case 'elements_done':
      return ['⚗️', `Element drill: ${d.set}, ${{ match: 'match the elements', names: 'names from symbols', symbols: 'symbols from names' }[d.game] || d.game}${d.input === 'type' ? ' (typed)' : ''} — ${d.score} points, ${d.right}/${d.total} right${d.best ? ', new personal best' : ''}${d.xp ? `, +${d.xp} XP` : ''}`]
    case 'typing_done':
      return ['⌨️', `Typing practice: ${d.title || `lesson ${d.lesson}`} — ${d.accuracy}% accurate, ${d.wpm} wpm${d.passed ? ', earned extra time' : ''}`]
    case 'mail_sent':
      return ['✉️', `Sent a message to ${d.to || 'someone'}`]
    case 'logout':
      return ['👋', 'Signed out']
    default:
      return ['•', e.kind]
  }
}

function Session({ s }) {
  return (
    <div className="session">
      <div className="rep-head">
        <span className="rep-type">👤 {s.player_name}</span>
        <span className="rep-when">
          {time(s.start) === time(s.end)
            ? time(s.start)
            : `${time(s.start)} – ${time(s.end)}`}
          {s.minutes > 0 && ` · ${s.minutes} min`}
          {s.via === 'google' && ' · via Google'}
          {!s.signed_out && ' · still open'}
        </span>
      </div>
      {s.events.length === 0 ? (
        <p className="rep-detail muted">Signed in, then nothing else.</p>
      ) : (
        <ul className="act-list">
          {s.events.map((e, i) => {
            const [emoji, text] = describe(e)
            return (
              <li key={i}>
                <span className="act-time">{time(e.ts)}</span>
                <span>{emoji} {text}</span>
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

// Every Messages conversation, newest first — a kids' app, so the parent
// can read what's being said.
function MailView({ adminKey, fam }) {
  const [threads, setThreads] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let live = true
    setThreads(null)
    admin
      .mail(adminKey, fam)
      .then((d) => live && setThreads(d))
      .catch((e) => live && setError(e.message))
    return () => { live = false }
  }, [adminKey, fam])

  if (error) return <p className="error">{error}</p>
  if (!threads) return <div className="card"><p className="muted">Loading messages…</p></div>
  if (threads.length === 0)
    return <div className="card"><p className="muted">No messages yet — nobody has written to anyone.</p></div>
  return (
    <div className="stack">
      {threads.map((t) => (
        <div key={t.players[0].id + t.players[1].id} className="card">
          <div className="rep-head">
            <span className="rep-type">
              ✉️ {t.players.map((p) => (p.family ? `${p.name} (${p.family})` : p.name)).join(' ↔ ')}
            </span>
            <span className="rep-when">{t.count} message{t.count === 1 ? '' : 's'}</span>
          </div>
          <ul className="act-list">
            {t.messages.map((m) => (
              <li key={m.id}>
                <span className="act-time">{time(m.ts)}</span>
                <span><strong>{m.from_name}:</strong> {m.text}</span>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  )
}

function Activity({ adminKey, fam }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [days, setDays] = useState(14)

  useEffect(() => {
    let live = true
    setData(null)
    admin
      .activity(adminKey, fam, days)
      .then((d) => live && setData(d))
      .catch((e) => live && setError(e.message))
    return () => { live = false }
  }, [adminKey, fam, days])

  if (error) return <p className="error">{error}</p>
  if (!data) return <div className="card"><p className="muted">Loading activity…</p></div>

  // Sessions arrive newest-first; group them under day headings.
  const groups = []
  for (const s of data.sessions) {
    const label = dayLabel(s.start)
    if (!groups.length || groups[groups.length - 1].label !== label)
      groups.push({ label, sessions: [] })
    groups[groups.length - 1].sessions.push(s)
  }

  return (
    <div className="stack">
      <div className="card">
        <div className="row act-range">
          {[7, 14, 30].map((d) => (
            <button
              key={d}
              className={`btn grow ${d === days ? 'primary' : ''}`}
              onClick={() => setDays(d)}
            >
              {d} days
            </button>
          ))}
        </div>
        <table className="stats-table act-table">
          <thead>
            <tr>
              <th>Player</th>
              <th>Seen</th>
              <th>Visits</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {data.players.map((p) => (
              <tr key={p.id}>
                <td>
                  {p.name}
                  {p.failed_logins > 0 && (
                    <span className="act-warn" title="wrong password attempts">
                      {' '}⚠️ {p.failed_logins}
                    </span>
                  )}
                </td>
                <td>{sinceLabel(p.last_seen)}</td>
                <td>{p.sessions}</td>
                <td>{p.minutes} min</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {groups.length === 0 && (
        <div className="card">
          <p className="muted">Nobody has signed in during this window.</p>
        </div>
      )}
      {groups.map((g) => (
        <div key={g.label} className="stack">
          <div className="act-day">{g.label}</div>
          {g.sessions.map((s, i) => <Session key={i} s={s} />)}
        </div>
      ))}
      {data.failed_logins.length > 0 && (
        <div className="card">
          <div className="label">⚠️ Wrong password attempts</div>
          <ul className="act-list">
            {data.failed_logins.slice(0, 20).map((f, i) => (
              <li key={i}>
                <span className="act-time">{time(f.ts)}</span>
                <span>{f.player_name} — {dayLabel(f.ts).toLowerCase()}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

const TYPE_META = {
  locked_out: { emoji: '🔑', label: 'Locked out', cls: 'rep-locked' },
  challenge_won: { emoji: '⚖️', label: 'AI ruling overturned', cls: 'rep-won' },
  manual: { emoji: '📮', label: 'Reported question', cls: 'rep-manual' },
}

// Reported/overturned questions are auto-blocked for everyone; this puts
// one back after the parent decides it was fine after all.
function RestoreButton({ qid, adminKey, fam }) {
  const [state, setState] = useState('idle')
  const restore = async () => {
    setState('busy')
    try {
      await admin.unblock(qid, adminKey, fam)
      setState('done')
    } catch (e) {
      setState('idle')
      alert(`Restore failed: ${e.message}`)
    }
  }
  if (state === 'done')
    return <p className="bonus-done">✅ Question restored to the rotation.</p>
  return (
    <button className="btn" onClick={restore} disabled={state === 'busy'}>
      {state === 'busy' ? 'Restoring…' : '♻️ This question was fine — restore it'}
    </button>
  )
}

function Report({ r, adminKey, fam, onReset }) {
  const meta = TYPE_META[r.type] || { emoji: '📄', label: r.type, cls: '' }
  const [resetState, setResetState] = useState('idle') // idle -> confirm -> done
  const q = r.question

  const reset = async () => {
    if (resetState === 'idle') {
      setResetState('confirm')
      return
    }
    try {
      await admin.resetSecret(r.player_id, adminKey)
      setResetState('done')
      onReset?.()
    } catch (e) {
      setResetState('idle')
      alert(`Reset failed: ${e.message}`)
    }
  }

  return (
    <div className={`report ${meta.cls}`}>
      <div className="rep-head">
        <span className="rep-type">{meta.emoji} {meta.label}</span>
        <span className="rep-when">
          {r.player_name} · {(r.timestamp || '').slice(0, 16).replace('T', ' ')} UTC
        </span>
      </div>
      {q && (
        <>
          <p className="rep-q">{q.question}</p>
          {q.passage && <p className="rep-detail">📜 {q.passage}</p>}
          {q.options && <p className="rep-detail">{q.options.join(' · ')}</p>}
          <p className="rep-detail">
            Official answer: <strong>{q.answer}</strong>
            {r.student_answer && <> · kid answered: <strong>{r.student_answer}</strong></>}
          </p>
          {r.feedback_shown && <p className="rep-detail">Feedback shown: {r.feedback_shown}</p>}
        </>
      )}
      {r.note && <p className="rep-detail">{r.note}</p>}
      {q?.id && (r.type === 'manual' || r.type === 'challenge_won') && (
        <RestoreButton qid={q.id} adminKey={adminKey} fam={fam} />
      )}
      {r.type === 'locked_out' && resetState !== 'done' && (
        <button className={`btn ${resetState === 'confirm' ? 'boss-btn' : ''}`} onClick={reset}>
          {resetState === 'confirm'
            ? '⚠️ Click again to confirm the reset'
            : `Reset ${r.player_name}'s password`}
        </button>
      )}
      {resetState === 'done' && (
        <p className="bonus-done">
          ✅ Password cleared — {r.player_name} creates a new one at next login.
        </p>
      )}
    </div>
  )
}

// Developer only: how-tos, FAQ and testing notes, fetched from the backend
// behind the developer key (so none of it ships in the public bundle), with
// a live read of the settings the notes keep saying to check.
function Guide({ adminKey }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [find, setFind] = useState('')

  useEffect(() => {
    let live = true
    admin
      .guide(adminKey)
      .then((d) => live && setData(d))
      .catch((e) => live && setError(e.message))
    return () => { live = false }
  }, [adminKey])

  if (error) return <p className="error">{error}</p>
  if (!data) return <div className="card"><p className="muted">Loading the guide…</p></div>

  const st = data.status
  const checks = [
    [st.sync_token_set, 'Developer key (SYNC_TOKEN) is set', 'SYNC_TOKEN is BLANK — this view is open to anyone'],
    [st.ai_key_set, 'MiniMax key is set', 'No MiniMax key — offline question bank only'],
    [st.database === 'Postgres', 'Database: Postgres', `Database: ${st.database} — progress is not durable`],
    [st.cors_locked, 'CORS limited to your site', 'CORS allows any website (set CORS_ORIGINS)'],
    [st.google_signin, 'Google sign-in is on', 'Google sign-in is off (optional)'],
    [st.email_ready, 'Email is on', 'Email is off — the app sends none (see “Email” below)'],
  ]
  const lines = (a) => (Array.isArray(a) ? a : [a])
  const needle = find.trim().toLowerCase()
  const hit = (it) =>
    !needle ||
    [it.q, it.step, it.text, ...lines(it.a || [])].some((t) => t && t.toLowerCase().includes(needle))

  return (
    <div className="stack guide">
      <div className="card">
        <div className="label">🩺 Right now</div>
        <ul className="guide-checks">
          {checks.map(([ok, good, bad]) => (
            <li key={good}>{ok ? '✅' : '⚠️'} {ok ? good : bad}</li>
          ))}
        </ul>
        <p className="muted">
          Backend commit <code>{st.commit}</code> · {st.families} famil{st.families === 1 ? 'y' : 'ies'} ·{' '}
          {st.players} player{st.players === 1 ? '' : 's'}
        </p>
        <input
          value={find}
          onChange={(e) => setFind(e.target.value)}
          placeholder="🔎 Search the guide…"
        />
      </div>
      {data.sections.map((sec) => {
        const items = sec.items.filter(hit)
        if (!items.length) return null
        let n = 0
        return (
          <div key={sec.title} className="card">
            <h3 className="guide-title">{sec.title}</h3>
            {items.map((it, i) => {
              if (it.step)
                return <p key={i} className="guide-step"><strong>{++n}.</strong> {it.step}</p>
              if (it.text) return <p key={i} className="guide-text">{it.text}</p>
              const a = lines(it.a)
              return (
                <details key={i} open={Boolean(needle)}>
                  <summary>{it.q}</summary>
                  {a.length === 1 ? <p>{a[0]}</p> : <ul>{a.map((l) => <li key={l}>{l}</li>)}</ul>}
                </details>
              )
            })}
          </div>
        )
      })}
      {needle && !data.sections.some((s) => s.items.some(hit)) && (
        <div className="card"><p className="muted">Nothing in the guide matches “{find}”.</p></div>
      )}
      {/* The public release notes (RELEASE_NOTES.md in the repo), rendered and
          escaped by the server. Last on the page; hidden while searching. */}
      {!needle && data.release_notes_html && (
        <div className="card">
          <h3 className="guide-title">📣 Release notes (public)</h3>
          <p className="muted">
            This is <code>RELEASE_NOTES.md</code> from the repo, exactly as
            families can read it.
          </p>
          <div className="notes" dangerouslySetInnerHTML={{ __html: data.release_notes_html }} />
        </div>
      )}
    </div>
  )
}

// A button that asks "are you sure?" by making you click twice.
function ConfirmButton({ label, confirmLabel, onConfirm, className = '' }) {
  const [armed, setArmed] = useState(false)
  const [busy, setBusy] = useState(false)
  const click = async () => {
    if (!armed) {
      setArmed(true)
      return
    }
    setBusy(true)
    try {
      await onConfirm()
    } catch (e) {
      alert(e.message)
    }
    setBusy(false)
    setArmed(false)
  }
  return (
    <button
      type="button"
      className={`btn ${armed ? 'boss-btn' : ''} ${className}`}
      onClick={click}
      disabled={busy}
    >
      {armed ? confirmLabel || '⚠️ Click again to confirm' : label}
    </button>
  )
}

// A one-time parent password, shown exactly once (it's stored only hashed).
function OneTimePassword({ familyName, code, password }) {
  return (
    <div className="hint-box">
      <strong>Pass these to the grown-up for {familyName} — the password is shown only once:</strong>
      <div className="family-code">{code}</div>
      <div>Family code (kids type it once per device)</div>
      <div className="family-code">{password}</div>
      <div>Parent password (for the Parent Zone; they can change it there)</div>
    </div>
  )
}

function PlayerRow({ p, adminKey, developer, families, familyId, onMoved }) {
  const [cleared, setCleared] = useState(false)
  const move = async (fid) => {
    if (!fid || fid === familyId) return
    try {
      await admin.movePlayer(adminKey, p.id, fid)
      onMoved()
    } catch (e) {
      alert(`Move failed: ${e.message}`)
    }
  }
  return (
    <div className="family-player">
      <span className="player-name">{p.name}</span>
      <span className="player-meta">
        {p.has_secret ? '🔐 password' : ''}
        {p.has_secret && p.has_google ? ' · ' : ''}
        {p.has_google ? 'Google' : ''}
        {!p.has_secret && !p.has_google ? '✨ not set up yet' : ''}
      </span>
      {cleared ? (
        <span className="bonus-done">✅ New password at next login</span>
      ) : (
        p.has_secret && (
          <ConfirmButton
            label="Reset password"
            onConfirm={async () => {
              await admin.resetSecret(p.id, adminKey)
              setCleared(true)
            }}
          />
        )
      )}
      {developer && (
        <select value="" onChange={(e) => move(e.target.value)} title="Move to another family">
          <option value="">Move to…</option>
          {families.filter((f) => f.id !== familyId).map((f) => (
            <option key={f.id} value={f.id}>→ {f.name}</option>
          ))}
        </select>
      )}
      {developer && familyId && (
        <ConfirmButton
          label="Remove from family"
          confirmLabel="⚠️ Click again to remove"
          onConfirm={async () => {
            await admin.movePlayer(adminKey, p.id, null)
            onMoved()
          }}
        />
      )}
    </div>
  )
}

// The Family tab: the family code, who's in the family, and the parent
// password. The developer also gets "invite a family" and can re-home players.
function FamilyPanel({ adminKey, info, onChanged, onNewKey, onPick }) {
  const fam = info.family
  const [name, setName] = useState('')
  const [invite, setInvite] = useState(null) // {familyName, code, password}
  const [password, setPassword] = useState('')
  const [email, setEmail] = useState(fam?.parent_email || '')
  const [emailNote, setEmailNote] = useState('')
  const [note, setNote] = useState('')
  const [error, setError] = useState('')

  const run = async (fn) => {
    setError('')
    setNote('')
    try {
      await fn()
    } catch (e) {
      setError(e.message)
    }
  }

  const createFamily = (e) => {
    e.preventDefault()
    if (!name.trim()) return
    run(async () => {
      const r = await admin.createFamily(adminKey, name.trim())
      setInvite({ familyName: r.family.name, code: r.family.code, password: r.parent_password })
      setName('')
      onChanged()
    })
  }

  const changePassword = (e) => {
    e.preventDefault()
    run(async () => {
      const r = await admin.setParentPassword(adminKey, fam.id, password)
      setPassword('')
      setNote('✅ Parent password changed. Other devices were signed out of the Parent Zone.')
      if (!info.developer) onNewKey(r.token) // our old token just died
    })
  }

  if (!fam) {
    // Developer, looking at all families.
    return (
      <div className="stack">
        <div className="card">
          <div className="label">👪 Families</div>
          <table className="stats-table act-table">
            <thead>
              <tr><th>Family</th><th>Code</th><th>Players</th><th></th></tr>
            </thead>
            <tbody>
              {info.families.map((f) => (
                <tr key={f.id}>
                  <td>{f.name}{f.home ? ' 🏠' : ''}</td>
                  <td><code>{f.code}</code></td>
                  <td>{f.players}</td>
                  <td><button className="link" onClick={() => onPick(f.id)}>Open</button></td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted">
            🏠 is the home family: everyone who joined before families existed,
            plus anything the CLI syncs.
          </p>
        </div>
        {info.unassigned?.length > 0 && (
          <div className="card">
            <div className="label">🧳 Not in a family yet</div>
            <p className="muted">
              You removed these players from a family. Each one is on their
              own: they keep their progress and can keep playing if they're
              signed in, but they see nobody and nobody sees them. Once
              signed out they can only get back in with Google — until you
              move them into a family and they have its code.
            </p>
            {info.unassigned.map((p) => (
              <PlayerRow
                key={p.id}
                p={p}
                adminKey={adminKey}
                developer
                families={info.families}
                familyId=""
                onMoved={onChanged}
              />
            ))}
          </div>
        )}
        <form className="card" onSubmit={createFamily}>
          <div className="label">✉️ Invite a family</div>
          <p className="muted">
            Creates the family and gives you a family code plus a one-time
            parent password to pass along. Only you can do this — every
            family's kids use your AI credits.
          </p>
          <label>
            Family name
            <input value={name} onChange={(e) => setName(e.target.value)} maxLength={40} placeholder="The Garcias" />
          </label>
          {error && <p className="error">{error}</p>}
          <button className="btn primary" disabled={!name.trim()}>Create family</button>
          {invite && <OneTimePassword {...invite} />}
        </form>
      </div>
    )
  }

  return (
    <div className="stack">
      <div className="card">
        <div className="label">🗝️ Family code</div>
        <div className="family-code">{fam.code}</div>
        <p className="muted">
          Kids type this once on each device to find the players in {fam.name}.
          Anyone with the code can see the players' names and add a new
          player, so share it only with your family. Changing it locks out
          every signed-out device until it has the new code; kids who are
          signed in keep playing.
        </p>
        <ConfirmButton
          label="🔄 Make a new code"
          confirmLabel="⚠️ Click again — the old code stops working"
          onConfirm={async () => {
            await admin.rotateCode(adminKey, fam.id)
            onChanged()
          }}
        />
      </div>

      <div className="card">
        <div className="label">📸 Family photo</div>
        <div className="photo-card">
          <FamilyPhoto fid={fam.id} ts={fam.photo_ts} auth={{ key: adminKey }} size="lg" name={fam.name} />
          <p className="muted">
            {fam.photo_ts
              ? 'Looking good! Your family sees this when they sign in, and so do families you invite or connect with — nobody else.'
              : 'Add a photo of your family! Your kids see it when they sign in, and families you invite or connect with see it next to your name, so they know it\'s really you. Nobody else can see it.'}
          </p>
        </div>
        <PhotoUploader
          hasPhoto={Boolean(fam.photo_ts)}
          onUpload={async (dataUrl) => {
            await admin.setPhoto(adminKey, fam.id, dataUrl)
            onChanged()
          }}
          onRemove={() => run(async () => {
            await admin.clearPhoto(adminKey, fam.id)
            onChanged()
          })}
        />
      </div>

      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault()
          run(async () => {
            await admin.setParentEmail(adminKey, fam.id, email.trim())
            setEmailNote(email.trim() ? '✅ Email saved.' : '✅ Email removed.')
            onChanged()
          })
        }}
      >
        <div className="label">📧 Parent email (optional)</div>
        <p className="muted">
          Where to tell you when another family invites yours to connect, and
          when one of your kids taps “Ask your adult”. Only used for that;
          other families never see it.
        </p>
        <div className="row">
          <input
            className="grow"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            maxLength={254}
            autoComplete="email"
          />
          <button className="btn" disabled={email.trim() === (fam.parent_email || '')}>Save</button>
        </div>
        {emailNote && <p className="bonus-done">{emailNote}</p>}
      </form>

      <div className="card">
        <div className="label">🧒 Players in {fam.name}</div>
        {fam.players.length === 0 && (
          <p className="muted">Nobody yet — enter the family code on a kid's device to add one.</p>
        )}
        {fam.players.map((p) => (
          <PlayerRow
            key={p.id}
            p={p}
            adminKey={adminKey}
            developer={info.developer}
            families={info.families || []}
            familyId={fam.id}
            onMoved={onChanged}
          />
        ))}
      </div>

      <div className="card">
        <div className="label">🔗 Sign in with Google</div>
        <p className="muted">
          Connect your Google account and the Parent Zone opens with one tap —
          no family code, no password. Each grown-up can connect their own.
          Your parent password still works, as a way back in.
        </p>
        {(fam.parent_google || []).map((g) => (
          <div key={g.sub} className="ask-row">
            <span>✅ {g.email || 'Google account'}</span>
            <ConfirmButton
              label="Disconnect"
              onConfirm={async () => {
                const r = await admin.unlinkParentGoogle(adminKey, fam.id, g.sub)
                if (info.developer) onChanged()
                else onNewKey(r.token) // other parent devices were signed out
              }}
            />
          </div>
        ))}
        {googleEnabled() ? (
          <GoogleButton
            text="continue_with"
            onCredential={(credential) => run(async () => {
              await admin.linkParentGoogle(adminKey, fam.id, credential)
              setNote('✅ Google account connected. Next time, just tap “Sign in with Google”.')
              onChanged()
            })}
          />
        ) : (
          <p className="muted">Google sign-in isn't switched on for this game yet.</p>
        )}
      </div>

      <form className="card" onSubmit={changePassword}>
        <div className="label">🔐 Parent password</div>
        {!fam.has_parent_password && (
          <p className="hint-box">
            This family has no parent password yet — only the developer key
            opens its Parent Zone. Set one to let a parent in.
          </p>
        )}
        <label>
          New parent password (8+ characters)
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={8}
            maxLength={128}
            autoComplete="new-password"
          />
        </label>
        <button className="btn" disabled={password.length < 8}>
          {fam.has_parent_password ? 'Change parent password' : 'Set parent password'}
        </button>
        {info.developer && (
          <ConfirmButton
            label="Generate a one-time password instead"
            onConfirm={() => run(async () => {
              const r = await admin.resetParentPassword(adminKey, fam.id)
              setInvite({ familyName: fam.name, code: fam.code, password: r.parent_password })
              onChanged()
            })}
          />
        )}
        {invite && <OneTimePassword {...invite} />}
        {note && <p className="bonus-done">{note}</p>}
        {error && <p className="error">{error}</p>}
      </form>

      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault()
          if (!name.trim()) return
          run(async () => {
            await admin.renameFamily(adminKey, fam.id, name.trim())
            setName('')
            onChanged()
          })
        }}
      >
        <div className="label">✏️ Family name</div>
        <div className="row">
          <input
            className="grow"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={fam.name}
            maxLength={40}
          />
          <button className="btn" disabled={!name.trim()}>Rename</button>
        </div>
      </form>
    </div>
  )
}

// A Parent Zone sign-in doesn't linger. After IDLE_MS without a tap, key
// press or scroll, the parent is signed out — whether the Parent Zone is
// open in front of them or the tab was closed and reopened later. (The
// server also refuses a parent token after 12 hours, whatever the device
// kept.) The same rule covers the developer key saved on a device.
const IDLE_MS = 15 * 60 * 1000
const SEEN_KEY = 'sq_admin_seen'
const savedSession = () => {
  const key = localStorage.getItem('sq_admin') || ''
  const seen = Number(localStorage.getItem(SEEN_KEY) || 0)
  if (key && Date.now() - seen > IDLE_MS) {
    localStorage.removeItem('sq_admin')
    localStorage.removeItem(SEEN_KEY)
    return ''
  }
  return key
}
const touchSession = () => localStorage.setItem(SEEN_KEY, String(Date.now()))
const dropSession = () => {
  localStorage.removeItem('sq_admin')
  localStorage.removeItem(SEEN_KEY)
}

// The Parent Zone. A parent signs in with their family code + parent
// password and sees their own family only. The developer signs in with the
// backend's SYNC_TOKEN and can look at any family, or all of them at once.
export default function Admin({ onBack }) {
  const [key, setKey] = useState(savedSession)
  const [info, setInfo] = useState(null) // {developer, family, families?} once signed in
  const [fam, setFam] = useState('') // developer only: family id in view ('' = all)
  const [devMode, setDevMode] = useState(false)
  const [code, setCode] = useState(getFamilyCode())
  const [password, setPassword] = useState('')
  const [tab, setTab] = useState('activity')
  const [reports, setReports] = useState([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [checking, setChecking] = useState(Boolean(key))
  const [confirmClear, setConfirmClear] = useState(false)
  const [timedOut, setTimedOut] = useState(false)

  const scope = info?.developer ? fam : ''
  // Kids' "ask your adult" requests waiting: from the family payload, kept
  // current by the Connect tab as they're dismissed.
  const [asksPending, setAsksPending] = useState(0)
  useEffect(() => {
    setAsksPending(info?.family?.asks_pending || 0)
  }, [info])

  const open = async (k, f = '') => {
    const i = await admin.info(k, f)
    const list = await admin.reports(k, i.developer ? f : '')
    setInfo(i)
    setReports([...list].reverse()) // newest first
    setKey(k)
    localStorage.setItem('sq_admin', k)
    touchSession()
    setTimedOut(false)
  }

  // Signed in: any tap, key or scroll counts as "still here"; a quiet
  // IDLE_MS signs out. Checked on a timer and whenever the tab comes back
  // to the front (timers are throttled in background tabs).
  const signedIn = Boolean(info)
  useEffect(() => {
    if (!signedIn) return undefined
    let last = Date.now()
    const active = () => {
      const now = Date.now()
      if (now - last > 5000) touchSession() // don't write on every pixel of scroll
      last = now
    }
    const check = () => {
      if (Date.now() - last <= IDLE_MS) return
      dropSession()
      setInfo(null)
      setKey('')
      setPassword('')
      setTimedOut(true)
    }
    const events = ['pointerdown', 'keydown', 'scroll', 'touchstart']
    events.forEach((e) => window.addEventListener(e, active, { passive: true, capture: true }))
    document.addEventListener('visibilitychange', check)
    const timer = setInterval(check, 15000)
    return () => {
      events.forEach((e) => window.removeEventListener(e, active, { capture: true }))
      document.removeEventListener('visibilitychange', check)
      clearInterval(timer)
    }
  }, [signedIn])

  // A saved parent token / developer key signs straight back in.
  useEffect(() => {
    if (!key) return
    open(key)
      .catch(dropSession)
      .finally(() => setChecking(false))
  }, [])

  // Parent sign-in with Google: no family code, no parent password — for an
  // account already connected from the Family tab.
  const googleSignIn = async (credential) => {
    setBusy(true)
    setError('')
    try {
      await open((await admin.parentGoogleLogin(credential)).token)
    } catch (err) {
      setError(
        err.status === 404
          ? "That Google account isn't connected to a Parent Zone yet. Sign in once with your family code and parent password, then connect it on the Family tab."
          : err.message,
      )
    }
    setBusy(false)
  }

  const signIn = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (devMode) await open(password)
      else await open((await admin.parentLogin(code.trim(), password)).token)
      setPassword('')
    } catch (err) {
      setError(
        err.status === 401
          ? devMode
            ? "That key doesn't match the server's SYNC_TOKEN."
            : "That's not the parent password for this family."
          : err.message,
      )
    }
    setBusy(false)
  }

  const refresh = (f = scope) => open(key, f).catch((e) => setError(e.message))

  const pickFamily = (f) => {
    setFam(f)
    refresh(f)
  }

  const clearAll = async () => {
    if (!confirmClear) {
      setConfirmClear(true)
      return
    }
    setConfirmClear(false)
    try {
      await admin.clear(key, scope)
      setReports([])
    } catch (e) {
      setError(e.message)
    }
  }

  if (checking) {
    return (
      <div className="shell center">
        <div className="spinner" />
      </div>
    )
  }

  if (!info) {
    return (
      <div className="shell center">
        <h1 className="logo">🔧 Parent Zone</h1>
        <form className="card" onSubmit={signIn}>
          {timedOut && (
            <p className="hint-box">
              🔒 You were signed out after {IDLE_MS / 60000} minutes without activity, to keep the
              Parent Zone private. Sign in again to carry on.
            </p>
          )}
          {devMode ? (
            <>
              <p className="muted">
                Developer sign-in: the <code>SYNC_TOKEN</code> set on the
                backend. It opens every family. (No token set yet? Leave
                this blank.)
              </p>
              <label>
                Developer key
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  maxLength={128}
                  autoFocus
                />
              </label>
            </>
          ) : (
            <>
              <p className="muted">
                For grown-ups: see what your kids have been up to, read
                their messages, and reset forgotten passwords.
              </p>
              {googleEnabled() && (
                <>
                  <GoogleButton onCredential={googleSignIn} />
                  <p className="muted">
                    One tap, once you've connected your Google account on the
                    Family tab.
                  </p>
                  <div className="or-row">
                    <span>or use your family code</span>
                  </div>
                </>
              )}
              <label>
                Family code
                <input
                  className="code-input"
                  value={code}
                  onChange={(e) => setCode(e.target.value.toUpperCase())}
                  placeholder="OTTER-MAPLE-482"
                  maxLength={40}
                  autoCapitalize="characters"
                  spellCheck={false}
                />
              </label>
              <label>
                Parent password
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  maxLength={128}
                  autoComplete="current-password"
                />
              </label>
            </>
          )}
          {error && <p className="error">{error}</p>}
          <button
            className="btn primary big"
            disabled={busy || (!devMode && (!code.trim() || !password))}
          >
            {busy ? 'Checking…' : 'Open the Parent Zone'}
          </button>
          <button
            type="button"
            className="link"
            onClick={() => {
              setDevMode(!devMode)
              setPassword('')
              setError('')
            }}
          >
            {devMode ? '← Parent sign-in' : "I'm the developer"}
          </button>
          <button type="button" className="btn ghost" onClick={onBack}>
            Back
          </button>
        </form>
      </div>
    )
  }

  const viewing = info.family ? info.family.name : 'All families'

  return (
    <div className="shell">
      <div className="quest-top">
        <span className="q-count">🔧 Parent Zone · {viewing}</span>
        {tab === 'reports' && (
          <button className="link" onClick={() => refresh()}>↻ Refresh</button>
        )}
      </div>
      {info.developer && (
        <label className="family-switch">
          Viewing
          <select value={fam} onChange={(e) => pickFamily(e.target.value)}>
            <option value="">All families</option>
            {info.families.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}{f.home ? ' 🏠' : ''} · {f.players} player{f.players === 1 ? '' : 's'}
              </option>
            ))}
          </select>
        </label>
      )}
      <div className="row tab-row">
        <button
          className={`btn grow ${tab === 'activity' ? 'primary' : ''}`}
          onClick={() => setTab('activity')}
        >
          🕒 Activity
        </button>
        <button
          className={`btn grow ${tab === 'reports' ? 'primary' : ''}`}
          onClick={() => setTab('reports')}
        >
          📮 Reports ({reports.length})
        </button>
        <button
          className={`btn grow ${tab === 'mail' ? 'primary' : ''}`}
          onClick={() => setTab('mail')}
        >
          💬 Messages
        </button>
        <button
          className={`btn grow ${tab === 'family' ? 'primary' : ''}`}
          onClick={() => setTab('family')}
        >
          👪 {info.developer && !info.family ? 'Families' : 'Family'}
        </button>
        {info.family && (
          <button
            className={`btn grow ${tab === 'connect' ? 'primary' : ''}`}
            onClick={() => setTab('connect')}
          >
            🤝 Connect{asksPending > 0 ? ` (${asksPending})` : ''}
          </button>
        )}
        {info.developer && (
          <button
            className={`btn grow ${tab === 'guide' ? 'primary' : ''}`}
            onClick={() => setTab('guide')}
          >
            📘 Guide
          </button>
        )}
      </div>
      {error && <p className="error">{error}</p>}
      {asksPending > 0 && tab !== 'connect' && (
        <button className="btn ask-notice" onClick={() => setTab('connect')}>
          🙋 {asksPending === 1 ? 'One of your kids is asking' : `${asksPending} requests from your kids`} to connect with a friend — see Connect
        </button>
      )}
      {tab === 'guide' && info.developer && <Guide adminKey={key} />}
      {tab === 'connect' && info.family && (
        <Connections
          adminKey={key}
          fam={info.family.id}
          onGoFamily={() => setTab('family')}
          onAsks={setAsksPending}
        />
      )}
      {tab === 'connect' && !info.family && (
        <div className="card"><p className="muted">Choose a family in “Viewing” to manage its connections.</p></div>
      )}
      {tab === 'activity' && <Activity adminKey={key} fam={scope} />}
      {tab === 'mail' && <MailView adminKey={key} fam={scope} />}
      {tab === 'family' && (
        <FamilyPanel
          key={info.family?.id || 'all'}
          adminKey={key}
          info={info}
          onChanged={() => refresh()}
          onNewKey={(k) => open(k).catch((e) => setError(e.message))}
          onPick={pickFamily}
        />
      )}
      {tab === 'reports' && (reports.length === 0 ? (
        <div className="card">
          <p className="muted">
            No reports — the question pipeline is quiet and nobody's locked out. 🎉
          </p>
        </div>
      ) : (
        <div className="stack">
          {reports.map((r, i) => (
            <Report key={i} r={r} adminKey={key} fam={scope} onReset={() => {}} />
          ))}
        </div>
      ))}
      <div className="row">
        {tab === 'reports' && reports.length > 0 && (
          <button className={`btn grow ${confirmClear ? 'boss-btn' : ''}`} onClick={clearAll}>
            {confirmClear
              ? '⚠️ Click again to clear ALL'
              : `🗑 Clear ${info.family ? 'these' : "every family's"} reports`}
          </button>
        )}
        <button
          className="btn grow"
          onClick={() => {
            dropSession()
            onBack()
          }}
        >
          Exit Parent Zone
        </button>
      </div>
    </div>
  )
}
