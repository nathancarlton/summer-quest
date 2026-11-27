import { useEffect, useRef, useState } from 'react'
import { GOOGLE_CLIENT_ID } from './api.js'

// Google Identity Services — loaded once per page, the first time a button
// mounts. (Not in index.html: devices without a client id never fetch it.)
let gisLoading = null
function loadGis() {
  if (window.google?.accounts?.id) return Promise.resolve()
  if (!gisLoading) {
    gisLoading = new Promise((resolve, reject) => {
      const s = document.createElement('script')
      s.src = 'https://accounts.google.com/gsi/client'
      s.async = true
      s.defer = true
      s.onload = resolve
      s.onerror = () => {
        gisLoading = null // let a later mount retry
        reject(new Error("Google sign-in couldn't load"))
      }
      document.head.appendChild(s)
    })
  }
  return gisLoading
}

export const googleEnabled = () => Boolean(GOOGLE_CLIENT_ID)

// The official "Sign in with Google" button. Renders nothing when the app
// has no VITE_GOOGLE_CLIENT_ID. onCredential receives the ID token (a JWT)
// that the backend verifies — the browser never inspects it.
export default function GoogleButton({ onCredential, text = 'signin_with' }) {
  const host = useRef(null)
  const cb = useRef(onCredential)
  cb.current = onCredential
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return undefined
    let cancelled = false
    loadGis()
      .then(() => {
        if (cancelled || !host.current) return
        window.google.accounts.id.initialize({
          client_id: GOOGLE_CLIENT_ID,
          callback: (resp) => resp?.credential && cb.current(resp.credential),
          auto_select: false, // a shared family tablet must always ask who
          itp_support: true,
        })
        host.current.innerHTML = ''
        window.google.accounts.id.renderButton(host.current, {
          type: 'standard',
          theme: 'outline',
          size: 'large',
          shape: 'pill',
          text,
          logo_alignment: 'left',
          width: 280,
        })
      })
      .catch(() => {
        if (!cancelled) setFailed(true)
      })
    return () => {
      cancelled = true
    }
  }, [text])

  if (!GOOGLE_CLIENT_ID) return null
  if (failed) return <p className="muted">Google sign-in couldn't load — check your connection.</p>
  return <div className="google-btn" ref={host} />
}
