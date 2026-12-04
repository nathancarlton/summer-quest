import { useEffect, useState } from 'react'
import { api, API_HOST, GOOGLE_CLIENT_ID, setToken } from './api.js'
import { stopMusic } from './audio.js'
import GoogleButton, { googleEnabled } from './GoogleButton.jsx'
import Quest from './screens/Quest.jsx'

// The music students' page. One way in — Sign in with Google — then straight
// to the first lesson. Pausing or finishing a lesson lands on the list of
// all lessons: any open lesson can be taken again, and each one opens once
// the lesson before it has been completed (whatever the score).
//
// Screens: loading -> signin -> quest <-> lessons
const STORED_ID = 'sq_music_player'

// Shown on the sign-in screen, before anyone is signed in: what a teacher,
// parent or student should ask the school's IT team for when the page or
// the Google button is blocked at school. The addresses and the Google
// client ID are filled in from this very deployment. (The client ID is
// public by design — it is in every page that shows a Google button.)
function ItHelp() {
  const [copied, setCopied] = useState(false)
  const site = window.location.host
  const lines = [
    'Please allow our class to use this music quiz site.',
    '',
    '1) Allow these web addresses (HTTPS, port 443):',
    `   - ${site}`,
    `   - ${API_HOST}`,
    '   - accounts.google.com',
    '   Optional, for fonts only: fonts.googleapis.com, fonts.gstatic.com',
    '',
    '2) If students sign in with school Google accounts, allow them to use',
    '   "Sign in with Google" for this app in the Google Admin console',
    '   (Security > API controls > App access control).',
    `   Google client ID: ${GOOGLE_CLIENT_ID || '(ask the teacher)'}`,
    '   The app asks only for basic sign-in details (name and email).',
    '   It does not ask for Drive, Gmail, Classroom or contacts.',
  ]
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(lines.join('\n'))
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch { /* no clipboard access: the text below can be selected by hand */ }
  }
  return (
    <details className="card it-help">
      <summary>🏫 Can't get in at school? What to ask your IT team</summary>
      <p>
        School networks often block new sites, and school Google accounts often can't sign
        in to a new app until the school allows it. Teachers, parents and students can send
        this to the school's IT team:
      </p>
      <div className="label">1. Allow these web addresses</div>
      <ul>
        <li><code>{site}</code> — this site</li>
        <li><code>{API_HOST}</code> — where answers are checked</li>
        <li><code>accounts.google.com</code> — Sign in with Google</li>
      </ul>
      <p className="muted">
        Optional, for the lettering only: <code>fonts.googleapis.com</code> and{' '}
        <code>fonts.gstatic.com</code>.
      </p>
      <div className="label">2. Allow “Sign in with Google” for this app</div>
      <ul>
        <li>Only needed for <strong>school</strong> Google accounts. Personal Gmail accounts work as they are.</li>
        <li>
          In the Google Admin console, allow this app for students. Its Google client ID is:
          <code className="it-id">{GOOGLE_CLIENT_ID || '(ask your teacher)'}</code>
        </li>
        <li>It asks only for basic sign-in details — name and email. No Drive, Gmail, Classroom or contacts.</li>
      </ul>
      <button type="button" className="btn" onClick={copy}>
        {copied ? '✅ Copied' : '📋 Copy this as a message for IT'}
      </button>
    </details>
  )
}

export default function MusicApp() {
  const [screen, setScreen] = useState('loading')
  const [player, setPlayer] = useState(null)
  const [data, setData] = useState(null) // {lessons, active, busy_elsewhere}
  const [quest, setQuest] = useState(null)
  const [last, setLast] = useState(null) // {lesson, score, total} just finished
  const [error, setError] = useState('')

  const signOutLocally = () => {
    localStorage.removeItem(STORED_ID)
    setToken(null)
    setPlayer(null)
    setData(null)
    setQuest(null)
    setLast(null)
    setScreen('signin')
  }

  // 401 = the sign-in has ended: back to the Google button.
  const guard = (e) => {
    if (e.status === 401) signOutLocally()
    else setError(e.message)
  }

  const showLessons = async (p = player) => {
    stopMusic()
    setQuest(null)
    setScreen('lessons')
    try {
      setData(await api.musicLessons(p.id))
    } catch (e) {
      guard(e)
    }
  }

  const startLesson = async (n, p = player) => {
    setError('')
    setScreen('loading')
    try {
      const resp = await api.startMusicLesson(p.id, n)
      if (resp.kind !== 'music') {
        // A game player mid-quest: the game makes you finish that first.
        setError('You have an unfinished quest in the main game — finish it there first.')
        await showLessons(p)
        return
      }
      if (resp.resumed && resp.answered >= resp.questions.length) {
        await finish(resp, p) // everything answered before a reload: just wrap up
        return
      }
      setLast(null)
      setQuest(resp)
      setScreen('quest')
    } catch (e) {
      guard(e)
      if (e.status !== 401) await showLessons(p)
    }
  }

  const finish = async (q = quest, p = player) => {
    let s
    try {
      s = await api.complete(q.quest_id)
    } catch (e) {
      if (e.status) throw e
      await new Promise((r) => setTimeout(r, 1500)) // reply lost: finishing is safe to ask twice
      s = await api.complete(q.quest_id)
    }
    setLast({ lesson: s.music.set, score: s.score, total: s.total })
    await showLessons(p)
  }

  // Signed in. A lesson left unfinished resumes; a brand-new student goes
  // straight into lesson 1; anyone else gets the list.
  const enter = async (p) => {
    setPlayer(p)
    try {
      const d = await api.musicLessons(p.id)
      setData(d)
      if (d.active) await startLesson(d.active.lesson, p)
      else if (!d.busy_elsewhere && d.lessons[0] && d.lessons[0].tries === 0 && !d.lessons[0].completed)
        await startLesson(1, p)
      else setScreen('lessons')
    } catch (e) {
      guard(e)
    }
  }

  useEffect(() => {
    const id = localStorage.getItem(STORED_ID)
    if (!id) {
      setScreen('signin')
      return
    }
    api
      .getPlayer(id)
      .then(enter)
      .catch(signOutLocally)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const onGoogle = async (credential) => {
    setError('')
    setScreen('loading')
    try {
      const r = await api.musicSignIn(credential)
      setToken(r.token)
      localStorage.setItem(STORED_ID, r.player.id)
      await enter(r.player)
    } catch (e) {
      setError(e.message)
      setScreen('signin')
    }
  }

  const signOut = async () => {
    try {
      await api.logout(player.id)
    } catch { /* already ended, or offline — sign out here regardless */ }
    signOutLocally()
  }

  if (screen === 'loading')
    return (
      <div className="shell center">
        <div className="spinner" />
        <p className="muted">Tuning up…</p>
      </div>
    )

  if (screen === 'signin')
    return (
      <div className="shell center">
        <h1 className="logo">🎵 Music Lessons</h1>
        <div className="card">
          <h2>Welcome, music students!</h2>
          <p className="muted">
            Short quizzes on the words musicians use — five questions at a time.
            Sign in with your Google account to begin.
          </p>
          {googleEnabled() ? (
            <GoogleButton onCredential={onGoogle} />
          ) : (
            <p className="error">Google sign-in isn't switched on for this site yet.</p>
          )}
          {error && <p className="error">{error}</p>}
        </div>
        <ItHelp />
        <p className="foot-links">
          <a href="/about.html" target="_blank" rel="noopener">About</a>
          <a href="/privacy.html" target="_blank" rel="noopener">Privacy</a>
        </p>
      </div>
    )

  if (screen === 'quest')
    return <Quest quest={quest} onFinish={() => finish()} onExit={() => showLessons()} allowChallenge={false} />

  // ── The lesson list ──
  const lessons = data?.lessons || []
  const active = data?.active
  const done = lessons.filter((l) => l.completed).length
  return (
    <div className="shell">
      <div className="quest-top">
        <span className="q-count">🎵 Music Lessons</span>
        <button className="link" onClick={signOut}>
          Not {player?.name}? Sign out
        </button>
      </div>
      {last && (
        <div className="card lesson-result">
          <h2>
            Lesson {last.lesson} done — {last.score}/{last.total}
            {last.score === last.total ? ' 🎉' : ''}
          </h2>
          <p className="muted">
            {last.score === last.total
              ? 'A perfect score!'
              : 'You can take it again any time to beat your score.'}
          </p>
        </div>
      )}
      {error && <p className="error">{error}</p>}
      <div className="card">
        <h2>Hi {player?.name}! Pick a lesson</h2>
        {!data ? (
          <p className="muted">Loading your lessons…</p>
        ) : (
          <>
            <p className="muted">
              {done} of {lessons.length} lessons completed. Lessons open in order — finish one
              to unlock the next. You can retake any lesson you've opened.
            </p>
            {active && (
              <button className="btn primary big" onClick={() => startLesson(active.lesson)}>
                ▶️ Continue lesson {active.lesson} (question{' '}
                {Math.min(active.answered + 1, active.total)} of {active.total})
              </button>
            )}
            <div className="stack">
              {lessons.map((l) => {
                const isActive = active?.lesson === l.n
                // One lesson at a time: while one is unfinished, the others wait.
                const disabled = !l.unlocked || data.busy_elsewhere || (active && !isActive)
                return (
                  <button
                    key={l.n}
                    className={`btn lesson-row ${l.completed ? 'lesson-done' : ''}`}
                    disabled={disabled}
                    onClick={() => startLesson(l.n)}
                  >
                    <span className="lesson-main">
                      <span className="player-name">
                        {l.n}. {l.unit}
                      </span>
                      <span className="lesson-terms">{l.terms.join(' · ')}</span>
                    </span>
                    <span className="lesson-state">
                      {!l.unlocked ? (
                        '🔒'
                      ) : isActive ? (
                        '▶️ Continue'
                      ) : l.completed ? (
                        <>
                          <strong>✅ Best {l.best}/{l.questions}</strong>
                          <span className="lesson-again">Take again</span>
                        </>
                      ) : l.tries > 0 ? (
                        'Try again'
                      ) : (
                        'Start →'
                      )}
                    </span>
                  </button>
                )
              })}
            </div>
            {active && (
              <p className="muted">Finish lesson {active.lesson} to pick a different one.</p>
            )}
          </>
        )}
      </div>
    </div>
  )
}
