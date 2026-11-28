// Thin fetch wrapper around the Summer Quest API, with bearer-token auth.
const BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')
// "Sign in with Google" OAuth client id — public by nature (it's in every
// page that uses it); blank hides the Google button entirely.
export const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || ''

let TOKEN = localStorage.getItem('sq_token') || ''

export function setToken(t) {
  TOKEN = t || ''
  if (t) localStorage.setItem('sq_token', t)
  else localStorage.removeItem('sq_token')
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
  // Developer only
  createFamily: (key, name) => adminReq('/api/v1/families', key, '', post({ name })),
  resetParentPassword: (key, fid) =>
    adminReq(`/api/v1/families/${fid}/password/reset`, key, '', post()),
  guide: (key) => adminReq('/api/v1/dev/guide', key, ''),
  movePlayer: (key, pid, fid) =>
    adminReq(`/api/v1/players/${pid}/family`, key, '', post({ family_id: fid || null })),
}
