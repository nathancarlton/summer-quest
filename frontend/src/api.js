// Thin fetch wrapper around the Summer Quest API, with bearer-token auth.
const BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')
// The game server's host name — shown on the music page's "what to ask your
// IT team" list, since a school filter has to allow it.
export const API_HOST = (() => {
  try {
    return new URL(BASE).host
  } catch {
    return BASE
  }
})()
// "Sign in with Google" OAuth client id — public by nature (it's in every
// page that uses it); blank hides the Google button entirely.
export const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || ''

// Where this page keeps its sign-in. The game uses 'sq_token'; the music
// page (/music) calls useTokenKey('sq_music_token') first, so a music
// student signing in never replaces a game player's sign-in on a shared
// device (and the other way round).
let TOKEN_KEY = 'sq_token'
let TOKEN = localStorage.getItem(TOKEN_KEY) || ''

export function useTokenKey(key) {
  TOKEN_KEY = key
  TOKEN = localStorage.getItem(key) || ''
}

export function setToken(t) {
  TOKEN = t || ''
  if (t) localStorage.setItem(TOKEN_KEY, t)
  else localStorage.removeItem(TOKEN_KEY)
}

// The family code this device belongs to — typed once, then remembered. It's
// what unlocks the family's login roster (names only) on the picker screen.
export const getFamilyCode = () => localStorage.getItem('sq_family') || ''
export function setFamilyCode(code) {
  if (code) localStorage.setItem('sq_family', code)
  else localStorage.removeItem('sq_family')
}

async function req(path, opts = {}) {
  const res = await fetch(`${BASE}${path}`, {
    ...opts,
    headers: {
      'Content-Type': 'application/json',
      ...(TOKEN ? { 'X-Player-Token': TOKEN } : {}),
      ...(opts.headers || {}),
    },
  })
  if (!res.ok) {
    let detail = ''
    try {
      detail = (await res.json()).detail || ''
    } catch { /* non-JSON error body */ }
    const err = new Error(detail || `Request failed (${res.status})`)
    err.status = res.status
    throw err
  }
  return res.json()
}

// A family photo as an object URL (or null when there isn't one / we may not
// see it). Photos need auth, so a plain <img src> can't load them: `auth` is
// {key} for the Parent Zone, {code} on the login screen, or nothing to use
// the signed-in player's token. `ts` busts the cache when the photo changes.
export async function familyPhotoUrl(fid, ts, auth = {}) {
  const q = new URLSearchParams()
  if (auth.code) q.set('code', auth.code)
  if (ts) q.set('v', ts)
  try {
    const res = await fetch(`${BASE}/api/v1/families/${fid}/photo?${q}`, {
      headers: auth.key
        ? { Authorization: `Bearer ${auth.key}` }
        : !auth.code && TOKEN
          ? { 'X-Player-Token': TOKEN }
          : {},
    })
    if (!res.ok) return null
    return URL.createObjectURL(await res.blob())
  } catch {
    return null
  }
}

// The kid's local calendar date — streaks follow their clock, not the server's.
const localDate = () => new Date().toLocaleDateString('en-CA')

// Signaling socket for the family voice chat (auth via the player token).
export const voiceWsUrl = () =>
  `${BASE.replace(/^http/, 'ws')}/api/v1/voice/ws?token=${encodeURIComponent(TOKEN)}`

export const api = {
  aiStatus: (probe) => req(`/api/v1/ai/status${probe ? '?probe=true' : ''}`),
  leaderboard: () => req('/api/v1/leaderboard'),
  // {family: {id, name, code}, players: [roster]} — 404 for an unknown code
  family: (code) => req(`/api/v1/families/lookup?code=${encodeURIComponent(code)}`),
  // auth is {secret, hint} or {google_credential}
  createPlayer: (name, prefs, auth, familyCode) =>
    req('/api/v1/players', {
      method: 'POST',
      body: JSON.stringify({ name, prefs, ...auth, family_code: familyCode }),
    }),
  googleSignIn: (credential) =>
    req('/api/v1/auth/google', {
      method: 'POST',
      body: JSON.stringify({ credential }),
    }),
  // Proof of ownership: the stored player token, or the secret password.
  linkGoogle: (id, credential, secret) =>
    req(`/api/v1/players/${id}/google`, {
      method: 'POST',
      body: JSON.stringify({ credential, ...(secret ? { secret } : {}) }),
    }),
  login: (id, secret) =>
    req(`/api/v1/players/${id}/login`, {
      method: 'POST',
      body: JSON.stringify({ secret }),
    }),
  getHint: (id) => req(`/api/v1/players/${id}/hint`),
  setSecret: (id, secret, hint) =>
    req(`/api/v1/players/${id}/secret`, {
      method: 'POST',
      body: JSON.stringify({ secret, hint }),
    }),
  lockout: (id) => req(`/api/v1/players/${id}/lockout`, { method: 'POST' }),
  logout: (id) => req(`/api/v1/players/${id}/logout`, { method: 'POST' }),
  rename: (id, name) =>
    req(`/api/v1/players/${id}/name`, {
      method: 'POST',
      body: JSON.stringify({ name }),
    }),
  getPlayer: (id) => req(`/api/v1/players/${id}`),
  startQuest: (id) =>
    req(`/api/v1/players/${id}/quest`, {
      method: 'POST',
      body: JSON.stringify({ local_date: localDate() }),
    }),
  // Learning Music / Learning Chemistry: the next five questions of a
  // fixed curriculum (or a review lesson once it's all done).
  startMusic: (id) => req(`/api/v1/players/${id}/music`, { method: 'POST' }),
  startChemistry: (id) => req(`/api/v1/players/${id}/chemistry`, { method: 'POST' }),
  // Element Drills: flash-card games on the periodic table, scored by speed.
  elements: (id) => req(`/api/v1/players/${id}/elements`),
  elementsStart: (id, set, game, input) =>
    req(`/api/v1/players/${id}/elements/${set}/start`, {
      method: 'POST',
      body: JSON.stringify({ game, input }),
    }),
  elementsFinish: (id, set, answers) =>
    req(`/api/v1/players/${id}/elements/${set}/finish`, {
      method: 'POST',
      body: JSON.stringify({ answers }),
    }),
  // The music page (/music): Google is the only way in; lessons are chosen
  // from a list and unlock in order on completion ("classroom" rules).
  musicSignIn: (credential) =>
    req('/api/v1/music/signin', { method: 'POST', body: JSON.stringify({ credential }) }),
  musicLessons: (id) => req(`/api/v1/players/${id}/music/lessons`),
  startMusicLesson: (id, lesson) =>
    req(`/api/v1/players/${id}/music`, {
      method: 'POST',
      body: JSON.stringify({ lesson, classroom: true }),
    }),
  startExpedition: (id, topic) =>
    req(`/api/v1/players/${id}/expedition`, {
      method: 'POST',
      body: JSON.stringify({ topic }),
    }),
  answer: (questId, answer, timedOut = false) =>
    req(`/api/v1/quests/${questId}/answer`, {
      method: 'POST',
      body: JSON.stringify({ answer, timed_out: timedOut }),
    }),
  active: (id) => req(`/api/v1/players/${id}/active`),
  complete: (questId) => req(`/api/v1/quests/${questId}/complete`, { method: 'POST' }),
  challenge: (questId, index) =>
    req(`/api/v1/quests/${questId}/challenge`, {
      method: 'POST',
      body: JSON.stringify({ index }),
    }),
  report: (questId, index) =>
    req(`/api/v1/quests/${questId}/report`, {
      method: 'POST',
      body: JSON.stringify({ index }),
    }),
  updatePrefs: (id, prefs) =>
    req(`/api/v1/players/${id}/prefs`, { method: 'POST', body: JSON.stringify({ prefs }) }),
  mergeProfiles: (id) => req(`/api/v1/players/${id}/merge`, { method: 'POST' }),
  books: (id) => req(`/api/v1/players/${id}/books`),
  chapter: (id, book, ch) => req(`/api/v1/players/${id}/book/${book}/chapter/${ch}`),
  finishChapter: (id, book, ch) =>
    req(`/api/v1/players/${id}/book/${book}/chapter/${ch}/finish`, { method: 'POST' }),
  startReadingQuiz: (id, book, ch) =>
    req(`/api/v1/players/${id}/book/${book}/chapter/${ch}/quiz`, { method: 'POST' }),
  // "Ask your adult": a kid asks their own parents (once a day) to connect
  // with a friend's family.
  askConnect: (id, note) =>
    req(`/api/v1/players/${id}/ask-connect`, {
      method: 'POST',
      body: JSON.stringify({ note }),
    }),
  // Typing Practice — passing a drill earns extra seconds on the clock
  typing: (id) => req(`/api/v1/players/${id}/typing`),
  typingStart: (id, n) => req(`/api/v1/players/${id}/typing/${n}/start`, { method: 'POST' }),
  typingFinish: (id, n, mistakes) =>
    req(`/api/v1/players/${id}/typing/${n}/finish`, {
      method: 'POST',
      body: JSON.stringify({ mistakes }),
    }),
  // Family Mail
  mailInbox: (id) => req(`/api/v1/players/${id}/mail`),
  mailThread: (id, other) => req(`/api/v1/players/${id}/mail/${other}`),
  mailSend: (id, other, text) =>
    req(`/api/v1/players/${id}/mail/${other}`, {
      method: 'POST',
      body: JSON.stringify({ text }),
    }),
}

// Parent Zone. `key` is a parent token (from parentLogin) or the developer
// key (the backend's SYNC_TOKEN). `fam` is a family id and only matters for
// the developer, who can look at one family or — blank — all of them; a
// parent is always pinned to their own family server-side.
const adminHeaders = (key) => (key ? { Authorization: `Bearer ${key}` } : {})
const scoped = (path, fam) =>
  fam ? `${path}${path.includes('?') ? '&' : '?'}family=${encodeURIComponent(fam)}` : path
const adminReq = (path, key, fam, opts = {}) =>
  req(scoped(path, fam), { ...opts, headers: adminHeaders(key) })
const post = (body) => ({ method: 'POST', ...(body ? { body: JSON.stringify(body) } : {}) })

export const admin = {
  parentLogin: (code, password) =>
    req('/api/v1/families/login', post({ code, password })),
  // One tap for a parent whose Google account is connected on the Family tab.
  parentGoogleLogin: (credential) => req('/api/v1/families/google-login', post({ credential })),
  linkParentGoogle: (key, fam, credential) =>
    adminReq('/api/v1/family/google', key, fam, post({ credential })),
  unlinkParentGoogle: (key, fam, sub) =>
    adminReq('/api/v1/family/google/remove', key, fam, post({ sub })),
  info: (key, fam) => adminReq('/api/v1/family', key, fam),
  reports: (key, fam) => adminReq('/api/v1/reports', key, fam),
  activity: (key, fam, days = 14) => adminReq(`/api/v1/activity?days=${days}`, key, fam),
  mail: (key, fam) => adminReq('/api/v1/mail', key, fam),
  clear: (key, fam) => adminReq('/api/v1/reports', key, fam, { method: 'DELETE' }),
  resetSecret: (pid, key) => adminReq(`/api/v1/players/${pid}/secret/reset`, key, '', post()),
  unblock: (qid, key, fam) => adminReq('/api/v1/questions/unblock', key, fam, post({ id: qid })),
  // Family settings (a parent's own family; the developer names one)
  renameFamily: (key, fam, name) => adminReq('/api/v1/family/name', key, fam, post({ name })),
  rotateCode: (key, fam) => adminReq('/api/v1/family/code', key, fam, post()),
  setParentPassword: (key, fam, password) =>
    adminReq('/api/v1/family/password', key, fam, post({ password })),
  setParentEmail: (key, fam, email) => adminReq('/api/v1/family/email', key, fam, post({ email })),
  setPhoto: (key, fam, dataUrl) =>
    adminReq('/api/v1/family/photo', key, fam, { method: 'PUT', body: JSON.stringify({ data_url: dataUrl }) }),
  clearPhoto: (key, fam) => adminReq('/api/v1/family/photo', key, fam, { method: 'DELETE' }),
  // Connections between families (messages + phone for their kids)
  connections: (key, fam) => adminReq('/api/v1/connections', key, fam),
  invite: (key, fam, ids) => adminReq('/api/v1/connections/invite', key, fam, post({ family_ids: ids })),
  accept: (key, fam, ids) => adminReq('/api/v1/connections/accept', key, fam, post({ family_ids: ids })),
  disconnect: (key, fam, ids) => adminReq('/api/v1/connections/remove', key, fam, post({ family_ids: ids })),
  dismissAsk: (key, fam, id) => adminReq('/api/v1/connections/asks/dismiss', key, fam, post({ id })),
  // Developer only
  createFamily: (key, name) => adminReq('/api/v1/families', key, '', post({ name })),
  resetParentPassword: (key, fid) =>
    adminReq(`/api/v1/families/${fid}/password/reset`, key, '', post()),
  guide: (key) => adminReq('/api/v1/dev/guide', key, ''),
  movePlayer: (key, pid, fid) =>
    adminReq(`/api/v1/players/${pid}/family`, key, '', post({ family_id: fid || null })),
}
