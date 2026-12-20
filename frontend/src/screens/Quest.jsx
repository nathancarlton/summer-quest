import { useEffect, useState } from 'react'
import AiDot from '../AiDot.jsx'
import SoundToggle from '../SoundToggle.jsx'
import { music, sfx } from '../audio.js'
import { api } from '../api.js'
import { CATEGORY_LABELS, CHEERS, ENCOURAGE, pick } from '../constants.js'

// Anticipation interstitial before the boss question (the last question of a
// daily quest or a music lesson): size up the run so far, then unleash the
// boss. It plays out in two beats:
//   ready  (0–2s)  "GET READY!" with the boss already in sight and coming
//                  closer — small at first, full size by the end
//   here   (2s on) the words flip to "THE BOSS APPROACHES…" and the boss
//                  stomps in place, as it always has
// Everything else on the card — the hype line, the stats, the fight button —
// is unchanged and available throughout.
const BOSS_READY_MS = 2000 // also the length of the grow (boss-grow in styles.css)

function BossIntro({ correctSoFar, total, onReady }) {
  const [phase, setPhase] = useState('ready')
  useEffect(() => {
    const t = setTimeout(() => setPhase('here'), BOSS_READY_MS)
    return () => clearTimeout(t)
  }, [])
  const answered = total - 1
  const pct = answered ? correctSoFar / answered : 0
  let hype
  if (correctSoFar === answered)
    hype = `PERFECT RUN — ${correctSoFar}/${answered} so far! One more and you're FLAWLESS.`
  else if (pct >= 0.7)
    hype = "You've been ON FIRE today. Time to finish the job."
  else if (pct >= 0.5)
    hype = 'A hard-fought quest… and heroes finish STRONG.'
  else
    hype = 'This quest has been BRUTAL. But one mighty swing changes everything!'
  return (
    <div className="card boss-card">
      {/* The slot keeps its size in every phase, so nothing below it moves. */}
      <div className="boss-slot">
        <div className={`boss-skull boss-${phase}`}>👹</div>
      </div>
      {/* key = a fresh element per wording, which replays the flip. */}
      <h2 key={phase === 'ready' ? 'ready' : 'boss'} className="boss-title boss-flip">
        {phase === 'ready' ? 'GET READY!' : 'THE BOSS APPROACHES…'}
      </h2>
      <p className="boss-hype">{hype}</p>
      <p className="boss-stats">
        {correctSoFar}/{answered} correct this quest · the boss is worth{' '}
        <strong>DOUBLE XP</strong>
      </p>
      <button className="btn boss-btn big" onClick={onReady}>
        ⚔️ FACE THE BOSS
      </button>
    </div>
  )
}

// The mini-boss: an elevated challenge halfway to the boss (the 3rd question
// of 5, the 6th of 10 — Math.floor(n / 2), matching engine.miniboss_index).
// One beat, not two: it blocks the path, you take it on. Worth 1.5× XP.
function MiniBossIntro({ correctSoFar, answered, onReady }) {
  const hype =
    answered && correctSoFar === answered
      ? `${correctSoFar}/${answered} so far — a mini-boss won't stop a run like this!`
      : correctSoFar >= answered / 2
        ? 'Halfway there, and you have the momentum. Keep it rolling!'
        : 'A rough start — but beating a mini-boss turns the whole quest around.'
  return (
    <div className="card boss-card mini-card">
      <div className="boss-slot">
        <div className="boss-skull boss-here mini-skull">👺</div>
      </div>
      <h2 className="boss-title mini-title boss-flip">A MINI-BOSS BLOCKS THE PATH!</h2>
      <p className="boss-hype">{hype}</p>
      <p className="boss-stats">
        {correctSoFar}/{answered} correct so far · the mini-boss is worth{' '}
        <strong>1.5× XP</strong>
      </p>
      <button className="btn boss-btn mini-btn big" onClick={onReady}>
        ⚔️ TAKE IT ON
      </button>
    </div>
  )
}

// The game loop from session.py: ask -> grade -> reveal -> next. Daily quests
// end in a double-XP boss battle; expeditions are 5 trivia questions paying
// Sparks (⚡) instead of XP.
export default function Quest({ quest, onFinish, onExit, allowChallenge = true }) {
  // Resumed sessions re-enter at the first unanswered question, with the
  // earlier score intact — closing the browser doesn't reset anything.
  const [index, setIndex] = useState(quest.answered || 0)
  const [written, setWritten] = useState('')
  const [result, setResult] = useState(null) // grading reveal for current q
  const [submitted, setSubmitted] = useState('') // what the kid answered, for display
  const [cheer, setCheer] = useState('')
  const [correctSoFar, setCorrectSoFar] = useState(quest.correct_so_far || 0)
  const [bossFaced, setBossFaced] = useState(false)
  const [miniFaced, setMiniFaced] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  // The clock can differ per question: Typing Practice earns extra seconds
  // on a set number of questions, and the server says what the next one gets.
  const [questionSeconds, setQuestionSeconds] = useState(quest.question_seconds || 90)
  const [nextSeconds, setNextSeconds] = useState(null)
  const baseSeconds = quest.base_seconds || questionSeconds
  const [secondsLeft, setSecondsLeft] = useState(questionSeconds)
  // Appeals: null | 'busy' | {overturned, message, xp_awarded} — reset per question
  const [challenge, setChallenge] = useState(null)
  const [reported, setReported] = useState(false)

  const questions = quest.questions
  const q = questions[index]
  const isExpedition = quest.kind === 'expedition'
  const isBoss = !isExpedition && index === questions.length - 1
  // Mini-bosses live where the server pays for them: daily quests and
  // course lessons (not expeditions or reading quizzes), sessions of 4+.
  const isMini =
    !isExpedition &&
    quest.kind !== 'reading' &&
    questions.length >= 4 &&
    index === Math.floor(questions.length / 2)
  const isLastReveal = result && index === questions.length - 1
  const pointsLabel = isExpedition ? '⚡' : 'XP'

  const submit = async (answer, timedOut = false) => {
    if (busy || result) return
    setBusy(true)
    setError('')
    // Remember what they answered in display form — the buttons/textarea
    // disappear at the reveal, but their answer must stay on screen,
    // especially while a challenge is being judged.
    if (timedOut) setSubmitted('(time ran out)')
    else if (q.type === 'mc')
      setSubmitted(q.options['ABCD'.indexOf(answer)] || answer)
    else setSubmitted(answer)
    try {
      const r = await api.answer(quest.quest_id, answer, timedOut)
      sfx(timedOut ? 'timeout' : r.correct ? (isBoss || isMini ? 'boss_hit' : 'correct') : 'incorrect')
      setCheer(timedOut ? "⏰ Time's up!" : pick(r.correct ? CHEERS : ENCOURAGE))
      if (r.correct) setCorrectSoFar((c) => c + 1)
      if (r.next_seconds) setNextSeconds(r.next_seconds)
      setResult(r)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const next = async () => {
    if (isLastReveal) {
      setBusy(true)
      try {
        await onFinish()
      } catch (e) {
        setError(e.message)
        setBusy(false)
      }
      return
    }
    setResult(null)
    setWritten('')
    setSubmitted('')
    setChallenge(null)
    setReported(false)
    // Reset the clock in the SAME batch as the index change — otherwise a
    // just-timed-out question leaves secondsLeft at 0 for one commit and the
    // auto-submit instantly fails the next question.
    const secs = nextSeconds || questionSeconds
    setQuestionSeconds(secs)
    setSecondsLeft(secs)
    setIndex(index + 1)
  }

  const challengeRuling = async () => {
    if (challenge) return
    setChallenge('busy')
    try {
      const c = await api.challenge(quest.quest_id, index)
      setChallenge(c)
      if (c.overturned) setCorrectSoFar((n) => n + 1)
    } catch (e) {
      // A bare "Not Found" means the backend hasn't caught up to this
      // feature yet — say something kinder than an HTTP error.
      const friendly = /not found/i.test(e.message)
        ? "The appeals judge isn't in court right now — ask a grown-up to check this one."
        : e.message
      setChallenge({ overturned: false, message: friendly })
    }
  }

  const reportIssue = async () => {
    if (reported) return
    setReported(true)
    try {
      await api.report(quest.quest_id, index)
    } catch {
      /* fire-and-forget: don't interrupt the kid's flow */
    }
  }

  const header = isExpedition
    ? `${quest.topic.emoji} ${quest.topic.name}`
    : quest.course
      ? `${quest.course.emoji} ${quest.course.label} · Lesson ${quest.course.set}`
    : quest.kind === 'reading'
      ? `${quest.book.emoji} ${quest.book.title} · Ch ${quest.book.chapter + 1}`
      : CATEGORY_LABELS[q.category] || q.category

  const showBossIntro = isBoss && !bossFaced && !result
  const showMiniIntro = isMini && !miniFaced && !result

  // Countdown runs only while a question is live: paused during the reveal
  // and the boss intro. Hitting zero auto-submits as a timeout.
  const timerRunning = !result && !showBossIntro && !showMiniIntro && !busy
  useEffect(() => {
    setSecondsLeft(questionSeconds)
  }, [index, bossFaced, miniFaced, questionSeconds])
  useEffect(() => {
    if (!timerRunning) return
    const t = setInterval(() => setSecondsLeft((s) => Math.max(0, s - 1)), 1000)
    return () => clearInterval(t)
  }, [timerRunning, index])
  useEffect(() => {
    if (secondsLeft === 0 && timerRunning) submit('', true)
    else if (timerRunning && secondsLeft <= 10) sfx('tick')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [secondsLeft, timerRunning])
  // The boss gets its own soundtrack: a build-up on the intro card, then
  // battle music for the question itself (App restores the normal track on
  // the summary screen).
  // The mini-boss borrows the same build-up and battle tracks; the normal
  // track comes back for the question after it.
  useEffect(() => {
    if (isExpedition) return
    if (isBoss) music(showBossIntro ? 'boss_approaches' : 'boss_battle')
    else if (isMini) music(showMiniIntro ? 'boss_approaches' : 'boss_battle')
    else if (index > 0) music('quest')
  }, [showBossIntro, isBoss, showMiniIntro, isMini, isExpedition, index])

  return (
    <div className="shell">
      <div className="quest-top">
        {onExit && (
          <button
            type="button"
            className="link q-pause"
            onClick={onExit}
            disabled={busy}
            title="Your answers so far are saved — come back anytime to finish"
          >
            ⏸ Pause
          </button>
        )}
        <span className="q-count">
          Question {index + 1}/{questions.length}
        </span>
        {timerRunning && (
          <span className={`q-timer ${secondsLeft <= 15 ? 'q-timer-low' : ''}`}>
            ⏱ {secondsLeft}
            {questionSeconds > baseSeconds && (
              <span title="Extra time earned in Typing Practice"> ⌨️+{questionSeconds - baseSeconds}</span>
            )}
          </span>
        )}
        <span className="q-cat">
          {header} <SoundToggle /> <AiDot />
        </span>
      </div>
      <div className="progress slim">
        <div
          className="progress-fill"
          style={{ width: `${((index + (result ? 1 : 0)) / questions.length) * 100}%` }}
        />
      </div>

      {showBossIntro ? (
        <BossIntro
          correctSoFar={correctSoFar}
          total={questions.length}
          onReady={() => {
            setSecondsLeft(questionSeconds) // boss clock starts NOW, same batch
            setBossFaced(true)
          }}
        />
      ) : showMiniIntro ? (
        <MiniBossIntro
          correctSoFar={correctSoFar}
          answered={index}
          onReady={() => {
            setSecondsLeft(questionSeconds)
            setMiniFaced(true)
          }}
        />
      ) : (
        <>
          {isBoss && <div className="boss-banner">👹 BOSS BATTLE — double XP!</div>}
          {isMini && <div className="boss-banner mini-banner">👺 MINI-BOSS — 1.5× XP!</div>}

          <div className="card">
            {q.passage && (
              <div className="passage">
                <div className="passage-title">📜 Read this</div>
                {q.passage}
              </div>
            )}
            <h2 className="question">{q.question}</h2>

            {!result && q.type === 'mc' && (
              <div className="stack">
                {q.options.map((opt, i) => (
                  <button
                    key={i}
                    className="btn option"
                    disabled={busy}
                    onClick={() => submit('ABCD'[i])}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            )}

            {!result && q.type === 'short' && (
              <form
                className="stack"
                onSubmit={(e) => {
                  e.preventDefault()
                  if (written.trim()) submit(written.trim())
                }}
              >
                <textarea
                  value={written}
                  onChange={(e) => setWritten(e.target.value)}
                  placeholder="Type your answer…"
                  rows={3}
                  maxLength={2000}
                  disabled={busy}
                />
                <button className="btn primary" disabled={busy || !written.trim()}>
                  {busy ? '🤔 Evaluating your answer…' : 'Submit answer'}
                </button>
              </form>
            )}

            {busy && q.type === 'mc' && !result && (
              <p className="muted center-text">Checking…</p>
            )}

            {result && (
              <div className={`result ${result.correct ? 'win' : 'lose'}`}>
                <div className="result-head">
                  {result.correct ? '🎉 ✨ ⭐' : '💪 💪 💪'}
                </div>
                <div className="result-cheer">{cheer}</div>
                {result.correct && (
                  <div className="result-xp">
                    CORRECT! +{result.xp_gained} {pointsLabel}
                  </div>
                )}
                <div className="answer-recap">
                  <div>
                    <span className="recap-label">You answered:</span> {submitted}
                  </div>
                  {!result.correct && (
                    <div>
                      <span className="recap-label">Official answer:</span>{' '}
                      {q.type === 'mc'
                        ? q.options.find((o) => o.startsWith(result.answer + '.')) ||
                          result.answer
                        : result.answer}
                    </div>
                  )}
                </div>
                {result.feedback && <p className="result-feedback">{result.feedback}</p>}

                {!result.correct && allowChallenge && (
                  <div className="appeal-zone">
                    {challenge === null && (
                      <button className="btn appeal-btn" onClick={challengeRuling}>
                        ⚖️ Wait — I think I'm right! Challenge it
                      </button>
                    )}
                    {challenge === 'busy' && (
                      <p className="muted center-text">
                        ⚖️ The appeals judge is reviewing your answer…
                      </p>
                    )}
                    {challenge && challenge !== 'busy' && (
                      <div className={`verdict ${challenge.overturned ? 'verdict-win' : ''}`}>
                        {challenge.overturned && (
                          <div className="result-xp">
                            ⚖️ OVERRULED — you were right! +{challenge.xp_awarded}{' '}
                            {pointsLabel}
                          </div>
                        )}
                        <p className="result-feedback">{challenge.message}</p>
                      </div>
                    )}
                    <button
                      className="link"
                      onClick={reportIssue}
                      disabled={reported}
                    >
                      {reported
                        ? '📮 Sent to the game developers ✅'
                        : '📮 Report this question to the game developers'}
                    </button>
                  </div>
                )}

                <button className="btn primary big" onClick={next} disabled={busy || challenge === 'busy'}>
                  {busy
                    ? 'Finishing…'
                    : isLastReveal
                      ? '🏁 Finish'
                      : 'Next question ➜'}
                </button>
              </div>
            )}

            {error && <p className="error">{error}</p>}
          </div>
        </>
      )}
    </div>
  )
}
