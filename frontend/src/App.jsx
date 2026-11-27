import { useEffect, useState } from 'react'
import { api, setToken } from './api.js'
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
import Library from './screens/Library.jsx'
import Reader from './screens/Reader.jsx'

const STORED_ID = 'sq_player_id'

// Screens: loading -> pick -> login|createSecret -> home -> quest -> summary
//          pick -> onboard (new player, includes secret creation) -> home
//          pick -(Google)-> home, or -> linkGoogle -> home | onboard -> home
export default function App() {
  const [screen, setScreen] = useState('loading')
  const [player, setPlayer] = useState(null)
  const [pending, setPending] = useState(null) // roster entry awaiting login
  const [googleIdent, setGoogleIdent] = useState(null) // {credential, email, name} not yet linked
  const [pickNotice, setPickNotice] = useState('')
  const [roster, setRoster] = useState([])
  const [quest, setQuest] = useState(null)
  const [summary, setSummary] = useState(null)
  const [active, setActive] = useState(null) // unfinished session info
  const [readerPos, setReaderPos] = useState(null) // {book, chapter}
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

  useEffect(() => {
    const boot = async () => {
      const savedId = localStorage.getItem(STORED_ID)
      if (savedId) {
        try {
          const p = await api.getPlayer(savedId) // sends the stored token
          setPlayer(p)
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

  const showPicker = async () => {
    const players = await api.listPlayers()
    setRoster(players)
    setScreen(players.length ? 'pick' : 'onboard')
  }

  const choosePlayer = (entry) => {
    // Roster entries carry has_secret / has_google: password gate for
    // players with a secret, forced secret creation for those with no login
    // method at all — and a nudge toward the Google button for players whose
    // only way in is Google.
    if (!entry.has_secret && entry.has_google) {
      setPickNotice(`${entry.name} signs in with Google — tap the Google button below 👇`)
      return
    }
    setPickNotice('')
    setPending(entry)
    setScreen(entry.has_secret ? 'login' : 'createSecret')
  }

  const onAuthed = (token, p) => {
    setToken(token)
    localStorage.setItem(STORED_ID, p.id)
    setPlayer(p)
    refreshActive(p)
    setPending(null)
    setGoogleIdent(null)
    setPickNotice('')
    setScreen('home')
  }

  // auth: {secret, hint} or {google_credential}
  const createPlayer = async (name, prefs, auth) => {
    const r = await api.createPlayer(name, prefs, auth)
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
      const claimable = roster.some((p) => !p.has_google)
      setScreen(claimable ? 'linkGoogle' : 'onboard')
    } catch (e) {
      setPickNotice(e.message)
      setScreen(roster.length ? 'pick' : 'onboard')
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
    const s = await api.complete(quest.quest_id)
    setSummary(s)
    setPlayer(s.player)
    setQuest(null)
    setActive(null)
    setScreen('summary')
  }

  const goHome = async () => {
    try {
      const p = await api.getPlayer(player.id) // refresh XP/badges
      setPlayer(p)
      refreshActive(p)
    } catch { /* keep the copy we have */ }
    setScreen('home')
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
    return <Admin onBack={switchPlayer} />
  if (screen === 'pick')
    return (
      <PickPlayer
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
        notice={pickNotice}
        onCreate={createPlayer}
        onGoogle={signInWithGoogle}
        onBack={roster.length ? backToPicker : null}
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
    return <Login player={pending} onSuccess={onAuthed} onBack={switchPlayer} />
  if (screen === 'createSecret')
    return <CreateSecret player={pending} onSuccess={onAuthed} onBack={switchPlayer} />
  if (screen === 'quest')
    return <Quest quest={quest} onFinish={finishQuest} />
  if (screen === 'summary')
    return <Summary summary={summary} onHome={goHome} />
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
      onExpedition={() => setScreen('topics')}
      onLibrary={() => setScreen('library')}
      onStats={() => setScreen('stats')}
      onBoard={() => setScreen('board')}
      onPhone={() => setScreen('voice')}
      onMail={() => setScreen('mail')}
      onSwitch={switchPlayer}
    />
  )
}
