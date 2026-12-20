import { useEffect, useState } from 'react'
import { api, getFamilyCode, setFamilyCode, setToken } from './api.js'
import FamilyGate from './screens/FamilyGate.jsx'
import { googleEnabled } from './GoogleButton.jsx'
import { music, sfx, stopMusic } from './audio.js'
import PickPlayer from './screens/PickPlayer.jsx'
import Onboarding from './screens/Onboarding.jsx'
import Login from './screens/Login.jsx'
import CreateSecret from './screens/CreateSecret.jsx'
import Home from './screens/Home.jsx'
import Quest from './screens/Quest.jsx'
import Summary from './screens/Summary.jsx'
import Stats from './screens/Stats.jsx'
import Leaderboard from './screens/Leaderboard.jsx'
import Topics from './screens/Topics.jsx'
import Admin from './screens/Admin.jsx'
import Favorites from './screens/Favorites.jsx'
import VoiceChat from './screens/VoiceChat.jsx'
import LinkGoogle from './screens/LinkGoogle.jsx'
import Mail from './screens/Mail.jsx'
import Typing from './screens/Typing.jsx'
import Chemistry from './screens/Chemistry.jsx'
import Library from './screens/Library.jsx'
import Reader from './screens/Reader.jsx'

const STORED_ID = 'sq_player_id'

// Screens: loading -> family (first visit on this device: enter the family
//          code) -> pick -> login|createSecret -> home -> quest -> summary
//          pick -> onboard (new player, includes secret creation) -> home
//          pick -(Google)-> home, or -> linkGoogle -> home | onboard -> home
export default function App() {
  const [screen, setScreen] = useState('loading')
  const [player, setPlayer] = useState(null)
  const [pending, setPending] = useState(null) // roster entry awaiting login
  const [googleIdent, setGoogleIdent] = useState(null) // {credential, email, name} not yet linked
  const [pickNotice, setPickNotice] = useState('')
  const [roster, setRoster] = useState([])
  const [family, setFamily] = useState(null) // {id, name, code} this device belongs to
  const [quest, setQuest] = useState(null)
  const [summary, setSummary] = useState(null)
  const [active, setActive] = useState(null) // unfinished session info
  const [readerPos, setReaderPos] = useState(null) // {book, chapter}

  // Background music follows the screen. The boss moments override this
  // from inside Quest; calls, messages and the Parent Zone are silent.
  useEffect(() => {
    if (screen === 'quest')
      music(quest?.kind === 'expedition' ? 'expedition' : 'quest')
    else if (screen === 'summary') music('victory')
    else if (screen === 'library' || screen === 'reader') music('reading')
    else if (screen === 'voice' || screen === 'mail' || screen === 'admin') stopMusic()
    else if (screen !== 'loading' && screen !== 'error') music('home')
  }, [screen, quest?.kind])
  const [error, setError] = useState('')

  const refreshActive = (p) => {
    // active_info rides along in the player payload — set synchronously so
    // the home screen shows the right button on its very first render. The
    // fetch fallback only covers an older backend without the field.
    if (p.active_info) {
      setActive(p.active_info)
      return
    }
    setActive(null)
    api.active(p.id).then(setActive).catch(() => setActive({ active: false }))
  }

  // Every player payload names its family; keeping the code fresh here means
  // the picker still works after sign-out, even if a parent rotated the code.
  const rememberFamily = (p) => {
    if (p?.family?.code) {
      setFamilyCode(p.family.code)
      setFamily(p.family)
    } else if (p && p.family === null) {
      // Removed from their family and not placed yet: forget the old code so
      // this device stops showing a roster the player no longer belongs to.
      setFamilyCode('')
      setFamily(null)
    }
  }

  useEffect(() => {
    const boot = async () => {
      const savedId = localStorage.getItem(STORED_ID)
      if (savedId) {
        try {
          const p = await api.getPlayer(savedId) // sends the stored token
          if (p.music_only) {
            toMusicPage()
            return
          }
          setPlayer(p)
          rememberFamily(p)
          refreshActive(p)
          setScreen('home')
          return
        } catch {
          // profile gone, or token expired/reset — back through the picker
          localStorage.removeItem(STORED_ID)
          setToken(null)
        }
      }
      await showPicker()
    }
    boot().catch((e) => {
      setError(e.message)
      setScreen('error')
    })
  }, [])

  // The login roster belongs to ONE family, unlocked by the family code this
  // device remembers. No code yet (or a parent changed it) -> ask for it.
  // Returns the roster, or null when it sent the device to the family gate.
  const showPicker = async () => {
    const code = getFamilyCode()
    if (!code) {
      setScreen('family')
      return null
    }
    let r
    try {
      r = await api.family(code)
    } catch (e) {
      if (e.status !== 404) throw e
      setFamilyCode('')
      setFamily(null)
      setPickNotice('That family code stopped working — ask your grown-up for the new one.')
      setScreen('family')
      return null
    }
    setFamily(r.family)
    setRoster(r.players)
    setScreen(r.players.length ? 'pick' : 'onboard')
    return r.players
  }

  // The family gate: a code was typed. Throws (for the form to show) when
  // it's wrong. A Google sign-in that was waiting on a family continues.
  const joinFamily = async (code) => {
    const r = await api.family(code)
    setFamilyCode(r.family.code)
    setFamily(r.family)
    setRoster(r.players)
    setPickNotice('')
    if (googleIdent)
      setScreen(r.players.some((p) => !p.has_google) ? 'linkGoogle' : 'onboard')
    else setScreen(r.players.length ? 'pick' : 'onboard')
  }

  const leaveFamily = () => {
    setFamilyCode('')
    setFamily(null)
    setRoster([])
    setGoogleIdent(null)
    setPickNotice('')
    setScreen('family')
  }

  const choosePlayer = (entry) => {
    // Roster entries carry has_secret / has_google: password gate for
    // players with a secret, forced secret creation for those with no login
    // method at all — and a nudge toward the Google button for players whose
    // only way in is Google.
    if (!entry.has_secret && entry.has_google) {
      setPickNotice(
        googleEnabled()
          ? `${entry.name} signs in with Google — tap the Google button below 👇`
          : `${entry.name} signs in with Google, but Google sign-in isn't available right now — ask your grown-up.`,
      )
      return
    }
    setPickNotice('')
    setPending(entry)
    setScreen(entry.has_secret ? 'login' : 'createSecret')
  }

  // An account made on the music page can only do music lessons — the server
  // refuses it everything else — so send it to its own page.
  const toMusicPage = () => {
    localStorage.removeItem(STORED_ID)
    setToken(null)
    window.location.replace('/music/')
  }

  const onAuthed = (token, p) => {
    if (p.music_only) {
      toMusicPage()
      return
    }
    setToken(token)
    localStorage.setItem(STORED_ID, p.id)
    setPlayer(p)
    rememberFamily(p)
    refreshActive(p)
    setPending(null)
    setGoogleIdent(null)
    setPickNotice('')
    setScreen('home')
  }

  // auth: {secret, hint} or {google_credential}
  const createPlayer = async (name, prefs, auth) => {
    const r = await api.createPlayer(name, prefs, auth, family?.code || getFamilyCode())
    onAuthed(r.token, r.player)
  }

  const backToPicker = () => {
    setGoogleIdent(null)
    setScreen(roster.length ? 'pick' : 'onboard')
  }

  // The Google button handed us an ID token. The server verifies it: a
  // linked account is signed in on the spot; otherwise the kid picks which
  // adventurer they are (or makes a new one), re-sending the same token.
  const signInWithGoogle = async (credential) => {
    setPickNotice('')
    setScreen('loading')
    try {
      const r = await api.googleSignIn(credential)
      if (r.linked) {
        onAuthed(r.token, r.player)
        return
      }
      setGoogleIdent({ credential, email: r.email, name: r.name })
      if (!getFamilyCode()) {
        // Signed in, but not connected to a player and this device has no
        // family yet — the code tells us whose roster to offer.
        setPickNotice(
          `You're signed in with Google${r.email ? ` as ${r.email}` : ''}, but that account isn't connected to a player yet. Enter your family code to finish.`,
        )
        setScreen('family')
        return
      }
      const claimable = roster.some((p) => !p.has_google)
      setScreen(claimable ? 'linkGoogle' : 'onboard')
    } catch (e) {
      setPickNotice(e.message)
      setScreen(!getFamilyCode() ? 'family' : roster.length ? 'pick' : 'onboard')
    }
  }

  const enterSession = async (resp) => {
    // A resumed session where everything was already answered just needs
    // its finale — go straight to the summary.
    if (resp.resumed && resp.answered >= resp.questions.length) {
      const s = await api.complete(resp.quest_id)
      setSummary(s)
      setPlayer(s.player)
      setActive(null)
      setScreen('summary')
      return
    }
    setQuest(resp)
    setScreen('quest')
  }

  const startQuest = async () => {
    setScreen('loading')
    try {
      await enterSession(await api.startQuest(player.id))
    } catch (e) {
      setError(e.message)
      setScreen('error')
    }
  }

  const startMusic = async () => {
    setScreen('loading')
    try {
      await enterSession(await api.startMusic(player.id))
    } catch (e) {
      setError(e.message)
      setScreen('error')
    }
  }

  const startChemistry = async () => {
    setScreen('loading')
    try {
      await enterSession(await api.startChemistry(player.id))
    } catch (e) {
      setError(e.message)
      setScreen('error')
    }
  }

  // "Next lesson →" on a course summary starts the same course again.
  const startCourse = (course) => (course === 'chemistry' ? startChemistry() : startMusic())

  const startExpedition = async (topic) => {
    setScreen('loading')
    try {
      await enterSession(await api.startExpedition(player.id, topic))
    } catch (e) {
      setError(e.message)
      setScreen('error')
    }
  }

  const finishQuest = async () => {
    const levelBefore = player?.level?.num || 0
    let s
    try {
      try {
        s = await api.complete(quest.quest_id)
      } catch (e) {
        // No HTTP status = the reply never arrived (weak signal, the server
        // restarting). Finishing is safe to ask twice, so quietly ask again
        // before showing the kid an error.
        if (e.status) throw e
        await new Promise((r) => setTimeout(r, 1500))
        s = await api.complete(quest.quest_id)
      }
    } catch (e) {
      // The session is gone on the server and it has no summary for us
      // either — never leave a kid stuck on the Finish button. Home shows
      // their up-to-date progress.
      if (e.status !== 404) throw e
      setQuest(null)
      setActive(null)
      await goHome()
      return
    }
    if (s.player?.level?.num > levelBefore) setTimeout(() => sfx('level_up'), 1800)
    setSummary(s)
    setPlayer(s.player)
    setQuest(null)
    setActive(null)
    setScreen('summary')
  }

  // Go home NOW, then refresh in the background. It used to wait for the
  // server first — and after a quiet hour the free backend is asleep and
  // takes up to half a minute to answer, so the Home link looked dead.
  // While the refresh is out, the main button shows its "…" placeholder
  // (active = null) rather than guessing start-vs-resume. If the server
  // says the sign-in has ended, go back to the sign-in screen.
  const goHome = async () => {
    const before = active
    setActive(null)
    setScreen('home')
    try {
      const p = await api.getPlayer(player.id) // refresh XP/badges
      setPlayer(p)
      rememberFamily(p)
      refreshActive(p)
    } catch (e) {
      if (e.status === 401 || e.status === 404) {
        signedOut()
        return
      }
      setActive(before || { active: false }) // offline: keep the copy we have
    }
  }

  // The server no longer accepts this device's sign-in (signed out
  // elsewhere, password reset, profile removed): back to "who's playing?".
  const signedOut = () => {
    localStorage.removeItem(STORED_ID)
    setToken(null)
    setPlayer(null)
    setQuest(null)
    setScreen('loading')
    showPicker().catch((err) => {
      setError(err.message)
      setScreen('error')
    })
  }

  const switchPlayer = async () => {
    // Tell the server first (revokes this device's token and closes the
    // session in the parent view), then clear locally either way — a failed
    // logout call must never trap a kid in someone else's account.
    if (player) {
      try {
        await api.logout(player.id)
      } catch { /* offline or already expired — local sign-out still stands */ }
    }
    localStorage.removeItem(STORED_ID)
    setToken(null)
    setPlayer(null)
    setGoogleIdent(null)
    setScreen('loading')
    showPicker().catch((e) => {
      setError(e.message)
      setScreen('error')
    })
  }

  if (screen === 'loading') {
    return (
      <div className="shell center">
        <div className="spinner" />
        <p className="muted">Summoning your quest…</p>
      </div>
    )
  }
  if (screen === 'error') {
    return (
      <div className="shell center">
        <div className="card">
          <h2>😴 The quest world is napping</h2>
          <p className="muted">{error || "Couldn't reach the server."}</p>
          <button className="btn primary" onClick={() => window.location.reload()}>
            Try again
          </button>
        </div>
      </div>
    )
  }
  if (screen === 'admin')
    // From the home screen, leaving the Parent Zone goes back home — it must
    // not sign the kid out. From the sign-in screens it returns to the picker.
    return <Admin onBack={player ? goHome : switchPlayer} />
  if (screen === 'family')
    return (
      <FamilyGate
        notice={pickNotice}
        onJoin={joinFamily}
        onGoogle={signInWithGoogle}
        onAdmin={() => setScreen('admin')}
      />
    )
  if (screen === 'pick')
    return (
      <PickPlayer
        family={family}
        onLeaveFamily={leaveFamily}
        roster={roster}
        notice={pickNotice}
        onPick={choosePlayer}
        onNew={() => setScreen('onboard')}
        onGoogle={signInWithGoogle}
        onAdmin={() => setScreen('admin')}
      />
    )
  if (screen === 'onboard')
    return (
      <Onboarding
        google={googleIdent}
        family={family}
        notice={pickNotice}
        onCreate={createPlayer}
        onGoogle={signInWithGoogle}
        onBack={roster.length ? backToPicker : leaveFamily}
      />
    )
  if (screen === 'linkGoogle')
    return (
      <LinkGoogle
        ident={googleIdent}
        roster={roster}
        onSuccess={onAuthed}
        onNew={() => setScreen('onboard')}
        onBack={backToPicker}
      />
    )
  if (screen === 'login')
    return <Login player={pending} onSuccess={onAuthed} onGoogle={signInWithGoogle} onBack={switchPlayer} />
  if (screen === 'createSecret')
    return <CreateSecret player={pending} onSuccess={onAuthed} onBack={switchPlayer} />
  if (screen === 'quest')
    return <Quest quest={quest} onFinish={finishQuest} onExit={goHome} />
  if (screen === 'summary')
    return <Summary summary={summary} onHome={goHome} onCourse={startCourse} />
  if (screen === 'stats')
    return (
      <Stats
        player={player}
        onEditFavorites={() => setScreen('favorites')}
        onRenamed={setPlayer}
        onBack={() => setScreen('home')}
      />
    )
  if (screen === 'favorites')
    return (
      <Favorites
        player={player}
        onSaved={(p) => {
          setPlayer(p)
          setScreen('stats')
        }}
        onBack={() => setScreen('stats')}
      />
    )
  if (screen === 'board')
    return <Leaderboard player={player} onBack={() => setScreen('home')} />
  if (screen === 'topics')
    return <Topics onPick={startExpedition} onBack={() => setScreen('home')} />
  if (screen === 'voice')
    return <VoiceChat player={player} onBack={() => setScreen('home')} />
  if (screen === 'mail')
    return <Mail player={player} onBack={goHome} /> // goHome refreshes the unread badge
  if (screen === 'typing')
    return <Typing player={player} onPlayer={setPlayer} onBack={goHome} />
  if (screen === 'chemistry')
    return <Chemistry player={player} onPlayer={setPlayer} onLessons={startChemistry} onBack={goHome} />
  if (screen === 'library')
    return (
      <Library
        player={player}
        onOpen={(book, chapter) => {
          setReaderPos({ book, chapter })
          setScreen('reader')
        }}
        onBack={goHome}
      />
    )
  if (screen === 'reader')
    return (
      <Reader
        player={player}
        book={readerPos.book}
        chapter={readerPos.chapter}
        onNavigate={(chapter) => setReaderPos({ ...readerPos, chapter })}
        onQuiz={(resp) => enterSession(resp)}
        onBack={() => setScreen('library')}
      />
    )
  return (
    <Home
      player={player}
      active={active}
      onStart={startQuest}
      onMusic={startMusic}
      onChemistry={() => setScreen('chemistry')}
      onExpedition={() => setScreen('topics')}
      onLibrary={() => setScreen('library')}
      onStats={() => setScreen('stats')}
      onBoard={() => setScreen('board')}
      onPhone={() => setScreen('voice')}
      onMail={() => setScreen('mail')}
      onTyping={() => setScreen('typing')}
      onAdmin={() => setScreen('admin')}
      onSwitch={switchPlayer}
    />
  )
}
