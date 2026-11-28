import { useEffect, useRef, useState } from 'react'
import { familyPhotoUrl } from './api.js'

// A family's photo (or a friendly placeholder). `auth` is passed straight to
// familyPhotoUrl: {key} in the Parent Zone, {code} on the login screen,
// nothing for a signed-in player.
export default function FamilyPhoto({ fid, ts, auth, size = 'md', name = '' }) {
  const [url, setUrl] = useState(null)
  const authKey = auth?.key || auth?.code || ''

  useEffect(() => {
    let live = true
    let made = null
    setUrl(null)
    if (fid && ts)
      familyPhotoUrl(fid, ts, auth).then((u) => {
        made = u
        if (live) setUrl(u)
        else if (u) URL.revokeObjectURL(u)
      })
    return () => {
      live = false
      if (made) URL.revokeObjectURL(made)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fid, ts, authKey])

  if (!url) return <span className={`fam-photo fam-photo-${size} fam-photo-empty`} aria-hidden="true">👪</span>
  return <img className={`fam-photo fam-photo-${size}`} src={url} alt={name ? `${name} family photo` : 'Family photo'} />
}

// Shrink any picture to a sensible size in the browser, so a 12-megapixel
// phone photo "just works" and nobody is ever told their file is too big.
const MAX_SIDE = 1600

async function toDataUrl(file) {
  let source
  try {
    // Honors the camera's rotation flag, so portraits stay upright.
    source = await createImageBitmap(file, { imageOrientation: 'from-image' })
  } catch {
    source = await new Promise((resolve, reject) => {
      const img = new Image()
      img.onload = () => resolve(img)
      img.onerror = () => reject(new Error("That file isn't a photo this device can open — try another one."))
      img.src = URL.createObjectURL(file)
    })
  }
  const w = source.width
  const h = source.height
  const scale = Math.min(1, MAX_SIDE / Math.max(w, h))
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(w * scale))
  canvas.height = Math.max(1, Math.round(h * scale))
  canvas.getContext('2d').drawImage(source, 0, 0, canvas.width, canvas.height)
  return canvas.toDataURL('image/jpeg', 0.86)
}

// "Choose a photo" opens the phone's own picker (camera roll, files — and on
// most phones "take photo" too); "Take a photo" goes straight to the camera.
export function PhotoUploader({ hasPhoto, onUpload, onRemove }) {
  const pick = useRef(null)
  const snap = useRef(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const chosen = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = '' // let the same file be picked again
    if (!file) return
    setBusy(true)
    setError('')
    try {
      await onUpload(await toDataUrl(file))
    } catch (err) {
      setError(err.message || "That photo didn't work — try another one.")
    }
    setBusy(false)
  }

  return (
    <div className="stack">
      <input ref={pick} type="file" accept="image/*" hidden onChange={chosen} />
      <input ref={snap} type="file" accept="image/*" capture="environment" hidden onChange={chosen} />
      <div className="row">
        <button type="button" className="btn primary grow" disabled={busy} onClick={() => pick.current.click()}>
          {busy ? 'Uploading…' : hasPhoto ? '🖼️ Choose a different photo' : '🖼️ Choose a photo'}
        </button>
        <button type="button" className="btn grow" disabled={busy} onClick={() => snap.current.click()}>
          📷 Take a photo
        </button>
      </div>
      {hasPhoto && (
        <button type="button" className="link" disabled={busy} onClick={onRemove}>
          Remove the photo
        </button>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  )
}
