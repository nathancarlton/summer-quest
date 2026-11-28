import { useEffect, useState } from 'react'
import { nextSoundMode, onSoundModeChange, setSoundMode, soundMode } from './audio.js'

const LABEL = { all: 'Sound on', sfx: 'Effects only', off: 'Muted' }
const ICON = { all: '🔊', sfx: '🔉', off: '🔇' }

// Cycles sound on → effects only → muted. Remembered per device.
export default function SoundToggle() {
  const [mode, setMode] = useState(soundMode())
  useEffect(() => onSoundModeChange(setMode), [])
  return (
    <button
      type="button"
      className="sound-toggle"
      title={`${LABEL[mode]} — tap to change`}
      aria-label={`${LABEL[mode]}. Tap to change`}
      onClick={() => setSoundMode(nextSoundMode())}
    >
      {ICON[mode]}
    </button>
  )
}
