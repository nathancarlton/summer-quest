// Game audio: short sound effects + looping background music.
//
// Files live in frontend/public/audio/ (see the README there for the exact
// list). Every cue is optional: a missing file is noted once and that cue
// stays silent, so the game works with zero, some, or all of the files.
//
// Browsers refuse to play sound until the user has interacted with the
// page, so `unlock()` is wired to the first pointer/key event (main.jsx);
// music requested before that starts as soon as the unlock happens.
//
// Per-device preference (like theme/font): 'all' | 'sfx' | 'off'.

export const SFX = {
  click: 'sfx/click.mp3',            // any .btn tap
  correct: 'sfx/correct.mp3',        // answer graded right
  incorrect: 'sfx/incorrect.mp3',    // answer graded wrong
  timeout: 'sfx/timeout.mp3',        // the clock hit zero
  tick: 'sfx/tick.mp3',              // each of the last 10 seconds
  boss_hit: 'sfx/boss-hit.mp3',      // boss question answered right
  quest_complete: 'sfx/quest-complete.mp3',
  expedition_complete: 'sfx/expedition-complete.mp3',
  streak: 'sfx/streak.mp3',          // streak bonus paid
  badge: 'sfx/badge.mp3',            // new badge unlocked
  level_up: 'sfx/level-up.mp3',
  sticker: 'sfx/sticker.mp3',        // expedition sticker earned
  send: 'sfx/message-send.mp3',
  receive: 'sfx/message-receive.mp3',
  ring: 'sfx/phone-ring.mp3',        // Family Phone incoming call
}

export const MUSIC = {
  home: 'music/home.mp3',
  quest: 'music/quest.mp3',
  expedition: 'music/expedition.mp3',
  boss_approaches: 'music/boss-approaches.mp3',
  boss_battle: 'music/boss-battle.mp3',
  victory: 'music/victory.mp3',
  reading: 'music/reading-room.mp3',
}

const BASE = `${import.meta.env.BASE_URL || '/'}audio/`
const STORED = 'sq_sound'
const MODES = ['all', 'sfx', 'off']
const SFX_VOLUME = 0.8
const MUSIC_VOLUME = 0.35
const FADE_MS = 600

let mode = (() => {
  try {
    const m = localStorage.getItem(STORED)
    return MODES.includes(m) ? m : 'all'
  } catch {
    return 'all'
  }
})()
let unlocked = false
const missing = new Set()
// Which files exist, from public/audio/manifest.json (generated at build
// time). Until it loads, nothing plays; if it fails to load, everything is
// attempted and 404s are remembered via the error handler.
let available = null
if (typeof fetch === 'function') {
  fetch(`${BASE}manifest.json`, { cache: 'no-cache' })
    .then((r) => (r.ok ? r.json() : { files: null }))
    .then((m) => {
      available = Array.isArray(m.files) ? new Set(m.files) : 'any'
      if (wanted && unlocked) music(wanted)
    })
    .catch(() => { available = 'any' })
}
const present = (rel) => available === 'any' || (available instanceof Set && available.has(rel))
const sfxCache = new Map()
let musicEl = null
let musicName = null
let wanted = null // music requested before unlock
let fadeTimer = null
const listeners = new Set()

export const soundMode = () => mode
export const onSoundModeChange = (fn) => {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

export function setSoundMode(m) {
  if (!MODES.includes(m)) return
  mode = m
  try {
    localStorage.setItem(STORED, m)
  } catch { /* private mode */ }
  if (m !== 'all') stopMusic()
  else if (musicName) music(musicName)
  listeners.forEach((fn) => fn(m))
}

export const nextSoundMode = () => MODES[(MODES.indexOf(mode) + 1) % MODES.length]

const src = (rel) => BASE + rel

function markMissing(rel) {
  if (!missing.has(rel)) missing.add(rel)
}

export function unlock() {
  if (unlocked) return
  unlocked = true
  if (wanted) music(wanted)
}

// Fire-and-forget. Overlapping plays of the same cue are allowed (a rapid
// tick-tick-tick), which is why we clone the cached element.
export function sfx(name) {
  const rel = SFX[name]
  if (!rel || mode === 'off' || !unlocked || missing.has(rel) || !present(rel)) return
  let el = sfxCache.get(rel)
  if (!el) {
    el = new Audio(src(rel))
    el.preload = 'auto'
    el.addEventListener('error', () => markMissing(rel), { once: true })
    sfxCache.set(rel, el)
  }
  const inst = el.cloneNode()
  inst.volume = SFX_VOLUME
  inst.play().catch(() => { /* autoplay blocked or file missing — stay silent */ })
}

function fadeTo(el, target, done) {
  clearInterval(fadeTimer)
  const steps = 12
  const start = el.volume
  let i = 0
  fadeTimer = setInterval(() => {
    i += 1
    el.volume = Math.max(0, Math.min(1, start + ((target - start) * i) / steps))
    if (i >= steps) {
      clearInterval(fadeTimer)
      done && done()
    }
  }, FADE_MS / steps)
}

// Switch the background track (crossfade-ish: fade the old one out, start
// the new one quietly and fade it in). music(null) == stopMusic().
export function music(name) {
  if (name === null) return stopMusic()
  const rel = MUSIC[name]
  if (!rel) return
  musicName = name
  if (mode !== 'all') return
  if (!unlocked || available === null) {
    wanted = name // start as soon as the first tap unlocks audio / manifest lands
    return
  }
  wanted = null
  if (musicEl && musicEl.dataset.name === name && !musicEl.paused) return
  if (missing.has(rel) || !present(rel)) {
    stopMusic(false)
    return
  }
  const old = musicEl
  const el = new Audio(src(rel))
  el.loop = true
  el.volume = 0
  el.dataset.name = name
  el.addEventListener('error', () => {
    markMissing(rel)
    if (musicEl === el) musicEl = null
  }, { once: true })
  musicEl = el
  const start = () => {
    el.play().then(() => fadeTo(el, MUSIC_VOLUME)).catch(() => { /* blocked */ })
  }
  if (old) fadeTo(old, 0, () => { old.pause(); start() })
  else start()
}

export function stopMusic(forget = true) {
  if (forget) musicName = null
  wanted = null
  const el = musicEl
  musicEl = null
  if (el) fadeTo(el, 0, () => el.pause())
}

// Pause music while the tab is hidden; resume when it's back.
if (typeof document !== 'undefined') {
  document.addEventListener('visibilitychange', () => {
    if (!musicEl) return
    if (document.hidden) musicEl.pause()
    else if (mode === 'all') musicEl.play().catch(() => {})
  })
}
