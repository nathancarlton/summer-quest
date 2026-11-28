import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import { applyTheme, savedTheme } from './theme.js'
import { applyFont, savedFont } from './font.js'
import { sfx, unlock } from './audio.js'
import './styles.css'

applyTheme(savedTheme())
applyFont(savedFont())

// Browsers allow sound only after a user gesture — the first tap anywhere
// unlocks it. Every .btn tap also gets the click cue (if the file exists).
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
    <App />
  </React.StrictMode>,
)
