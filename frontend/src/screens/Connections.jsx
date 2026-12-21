import { useEffect, useState } from 'react'
import { admin } from '../api.js'
import FamilyPhoto from '../FamilyPhoto.jsx'

// The Parent Zone's Connect tab. Two families' kids can message and call
// each other only after one parent invites and the other accepts — both
// lists here are multi-select, with "select all". Kids' "ask your adult"
// requests land at the top. `fam` is the family id in view (the developer
// names one; a parent is pinned to their own server-side).

const day = (ts) =>
  ts ? new Date(ts).toLocaleDateString([], { month: 'short', day: 'numeric' }) : ''

// A checklist of families with select-all and one or two actions.
function PickList({ rows, adminKey, picked, setPicked, children }) {
  const all = rows.length > 0 && rows.every((r) => picked.includes(r.id))
  const toggle = (id) =>
    setPicked(picked.includes(id) ? picked.filter((x) => x !== id) : [...picked, id])
  return (
    <div className="stack">
      {rows.length > 1 && (
        <label className="pick-row pick-all">
          <input
            type="checkbox"
            checked={all}
            onChange={() => setPicked(all ? [] : rows.map((r) => r.id))}
          />
          <span>Select all {rows.length}</span>
        </label>
      )}
      {rows.map((r) => (
        <label key={r.id} className="pick-row">
          <input type="checkbox" checked={picked.includes(r.id)} onChange={() => toggle(r.id)} />
          <FamilyPhoto fid={r.id} ts={r.has_photo ? r.since || 'y' : null} auth={{ key: adminKey }} size="sm" name={r.name} />
          <span className="pick-name">{r.name}</span>
          {r.since && <span className="player-meta">{day(r.since)}</span>}
        </label>
      ))}
      {children}
    </div>
  )
}

function About({ info, faqUrl }) {
  return (
    <details className="card about-connect">
      <summary>ℹ️ What connecting means — and what keeps kids safe</summary>
      <p>{info.connecting}</p>
      <div className="label">Safety and privacy</div>
      <ul>
        {info.safety.map((s) => <li key={s}>{s}</li>)}
      </ul>
      <div className="label">What's in the game</div>
      <p>{info.what}</p>
      <ul>
        {info.features.map((f) => <li key={f}>{f}</li>)}
      </ul>
      <p>
        <a href={faqUrl} target="_blank" rel="noopener">Read the full parents' FAQ</a> — a
        public page you can share with another parent.
      </p>
    </details>
  )
}

export default function Connections({ adminKey, fam, onGoFamily, onAsks }) {
  const [data, setData] = useState(null)
  useEffect(() => {
    if (data) onAsks?.(data.asks.length)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [toAccept, setToAccept] = useState([])
  const [toInvite, setToInvite] = useState([])
  const [toDrop, setToDrop] = useState([])
  const [note, setNote] = useState('')

  useEffect(() => {
    let live = true
    setData(null)
    admin
      .connections(adminKey, fam)
      .then((d) => live && setData(d))
      .catch((e) => live && setError(e.message))
    return () => { live = false }
  }, [adminKey, fam])

  const run = async (fn, done) => {
    setBusy(true)
    setError('')
    setNote('')
    try {
      setData(await fn())
      setToAccept([])
      setToInvite([])
      setToDrop([])
      setNote(done)
    } catch (e) {
      setError(e.message)
    }
    setBusy(false)
  }

  if (error && !data) return <p className="error">{error}</p>
  if (!data) return <div className="card"><p className="muted">Loading families…</p></div>

  const by = (status) => data.families.filter((f) => f.status === status)
  const received = by('invite_received')
  const connected = by('connected')
  const sent = by('invited')
  const others = by('none')
  const mine = data.family

  return (
    <div className="stack connect">
      {error && <p className="error">{error}</p>}
      {note && <p className="bonus-done">{note}</p>}

      {data.asks.length > 0 && (
        <div className="card">
          <div className="label">🙋 Your kids are asking</div>
          <p className="muted">
            Kids can't connect families themselves — they can only ask you,
            once a day. If you know the family, invite them below.
          </p>
          {data.asks.map((a) => (
            <div key={a.id} className="ask-row">
              <span>
                <strong>{a.player_name}</strong> would like to connect with: “{a.note}”
                <span className="player-meta"> · {day(a.ts)}</span>
              </span>
              <button
                className="link"
                disabled={busy}
                onClick={() => run(() => admin.dismissAsk(adminKey, fam, a.id), '')}
              >
                Dismiss
              </button>
            </div>
          ))}
        </div>
      )}

      {received.length > 0 && (
        <div className="card">
          <div className="label">📬 Invitations to answer ({received.length})</div>
          <p className="muted">
            These families would like their kids to be able to message and
            call yours. Nothing is shared until you accept.
          </p>
          <PickList rows={received} adminKey={adminKey} picked={toAccept} setPicked={setToAccept}>
            <div className="row">
              <button
                className="btn primary grow"
                disabled={busy || toAccept.length === 0}
                onClick={() =>
                  run(() => admin.accept(adminKey, fam, toAccept),
                    `✅ Connected with ${toAccept.length === 1 ? '1 family' : `${toAccept.length} families`}. Your kids can now message and call each other.`)}
              >
                ✅ Accept {toAccept.length || ''}
              </button>
              <button
                className="btn grow"
                disabled={busy || toAccept.length === 0}
                onClick={() => run(() => admin.disconnect(adminKey, fam, toAccept), 'Invitation declined.')}
              >
                Decline
              </button>
            </div>
          </PickList>
        </div>
      )}

      <div className="card">
        <div className="label">🤝 Connected families ({connected.length})</div>
        {connected.length === 0 ? (
          <p className="muted">
            Not connected with any other family yet. Your kids can message
            and call each other; invite another family below to add friends.
          </p>
        ) : (
          <>
            <p className="muted">
              Kids in these families can message and call yours. You can read
              your own kids' conversations on the Messages tab.
            </p>
            <PickList rows={connected} adminKey={adminKey} picked={toDrop} setPicked={setToDrop}>
              {toDrop.length > 0 && (
                <button
                  className="btn boss-btn"
                  disabled={busy}
                  onClick={() => run(() => admin.disconnect(adminKey, fam, toDrop), 'Disconnected. It took effect immediately.')}
                >
                  ⚠️ Disconnect {toDrop.length}
                </button>
              )}
            </PickList>
          </>
        )}
      </div>

      <div className="card">
        <div className="label">✉️ Invite families ({others.length})</div>
        {others.length === 0 ? (
          <p className="muted">
            {data.families.length === 0
              ? 'No other families are playing yet.'
              : "You've already invited or connected with every other family."}
          </p>
        ) : (
          <>
            <p className="muted">
              Every family playing Summer Quest, by name. Pick the ones you
              know — or all of them. Each family's parent has to accept
              before anything opens up.
            </p>
            <PickList rows={others} adminKey={adminKey} picked={toInvite} setPicked={setToInvite}>
              <button
                className="btn primary"
                disabled={busy || toInvite.length === 0}
                onClick={() =>
                  run(() => admin.invite(adminKey, fam, toInvite),
                    `📨 Invitation${toInvite.length === 1 ? '' : 's'} sent. ${data.email_ready ? 'Families with an email on file were emailed too.' : "Let them know — they'll see it in their Parent Zone under Connect."}`)}
              >
                📨 Invite {toInvite.length || ''}
              </button>
            </PickList>
          </>
        )}
        {sent.length > 0 && (
          <>
            <div className="label sent-label">⏳ Waiting for an answer ({sent.length})</div>
            {sent.map((f) => (
              <div key={f.id} className="ask-row">
                <span>{f.name} <span className="player-meta">· invited {day(f.since)}</span></span>
                <button
                  className="link"
                  disabled={busy}
                  onClick={() => run(() => admin.disconnect(adminKey, fam, [f.id]), 'Invitation cancelled.')}
                >
                  Cancel
                </button>
              </div>
            ))}
          </>
        )}
      </div>

      {!mine.photo_ts && (
        <div className="card nudge">
          <FamilyPhoto size="sm" />
          <span>
            <strong>Add a family photo.</strong> Families you invite see it next to your
            name, so they know it's really you.{' '}
            <button className="link" onClick={onGoFamily}>Add one on the Family tab</button>
          </span>
        </div>
      )}

      <About info={data.info} faqUrl={data.faq_url} />
    </div>
  )
}
