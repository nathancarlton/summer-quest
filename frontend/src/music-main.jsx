import React from 'react'
import ReactDOM from 'react-dom/client'
import MusicApp from './MusicApp.jsx'
import { useTokenKey } from './api.js'
import { applyTheme, savedTheme } from './theme.js'
import { applyFont, savedFont } from './font.js'
import { sfx, unlock } from './audio.js'
import './styles.css'

// The music students' page (/music/). Same look and sound as the game, but
// its own sign-in: kept under a different key so it never collides with a
// game player signed in on the same device.
useTokenKey('sq_music_token')
applyTheme(savedTheme())
applyFont(savedFont())

const firstGesture = () => {
  unlock()
  window.removeEventListener('pointerdown', firstGesture, true)
  window.removeEventListener('keydown', firstGesture, true)
}
window.addEventListener('pointerdown', firstGesture, true)
window.addEventListener('keydown', firstGesture, true)
document.addEventListener(
  'click',
  (e) => {
    if (e.target.closest && e.target.closest('button.btn:not(:disabled)')) sfx('click')
  },
  true,
)

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <MusicApp />
  </React.StrictMode>,
)
