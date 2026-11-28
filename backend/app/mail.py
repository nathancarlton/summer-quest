"""Family Mail: short private text messages between players, read whenever.

The asynchronous sibling of the Family Phone — a kid can leave a note for a
sibling who isn't online, and it waits in their mailbox. Reading is open to
every player (receiving mail is passive); SENDING is a progress reward that
unlocks at config.MAIL_MIN_LEVEL, like the phone at VOICE_CHAT_MIN_LEVEL.

This is a family app for kids, so the parent can read everything from the
Parent Zone (GET /api/v1/mail behind SYNC_TOKEN) — the privacy notice says
so. Every send is logged to the activity trail.

Keys in the kv store:
  mail:{pid}       -> {"threads": {other_pid: {last_ts, last_from, snippet, unread}}}
                      one small summary per player, so the home screen's
                      unread count is a single read
  thread:{a}:{b}   -> [{id, from, text, ts}, ...] oldest first, ids sorted
                      (a < b) so both players hit the same key; capped
"""
import uuid
from datetime import datetime, timezone

from quest import config, profile as profile_mod

from . import families, storage

THREAD_MAX = 300   # messages kept per pair (oldest fall off)
TEXT_MAX = 500     # characters per message
SNIPPET = 60


def unlocked(player):
    return profile_mod.level_info(player["xp"])[0] >= config.MAIL_MIN_LEVEL


def _summary_key(pid):
    return f"mail:{pid}"


def _thread_key(a, b):
    x, y = sorted((a, b))
    return f"thread:{x}:{y}"


def _now():
    return datetime.now(timezone.utc).isoformat()


def get_summary(pid):
    return storage.get_json(_summary_key(pid), {"threads": {}})


def unread_total(pid):
    """One store read — safe to bundle into the player payload."""
    return sum(int(t.get("unread", 0)) for t in get_summary(pid)["threads"].values())


def get_thread(a, b):
    return storage.get_json(_thread_key(a, b), [])


def clean_text(text):
    """Trim, cap, and drop control characters (newlines survive)."""
    text = "".join(ch for ch in str(text) if ch == "\n" or ch >= " ")
    text = "\n".join(line.strip() for line in text.strip().splitlines())
    return text[:TEXT_MAX].strip()


def _touch(owner, other, msg, unread_delta):
    s = get_summary(owner)
    t = s["threads"].setdefault(other, {"unread": 0})
    t["last_ts"] = msg["ts"]
    t["last_from"] = msg["from"]
    t["snippet"] = msg["text"].replace("\n", " ")[:SNIPPET]
    t["unread"] = int(t.get("unread", 0)) + unread_delta
    storage.set_json(_summary_key(owner), s)


def send(sender, recipient, text):
    from . import engine  # lazy: engine imports this module
    text = clean_text(text)
    if not text:
        raise ValueError("write something first")
    if sender["id"] == recipient["id"]:
        raise ValueError("you can't mail yourself")
    msg = {"id": uuid.uuid4().hex[:12], "from": sender["id"],
           "text": text, "ts": _now()}
    key = _thread_key(sender["id"], recipient["id"])
    thread = storage.get_json(key, [])
    thread.append(msg)
    storage.set_json(key, thread[-THREAD_MAX:])
    _touch(sender["id"], recipient["id"], msg, 0)
    _touch(recipient["id"], sender["id"], msg, 1)
    engine.log_activity(sender, "mail_sent", {"to": recipient.get("name", "")})
    return msg


def mark_read(owner, other):
    s = get_summary(owner)
    t = s["threads"].get(other)
    if t and t.get("unread"):
        t["unread"] = 0
        storage.set_json(_summary_key(owner), s)


def inbox(player):
    """Everyone the player may write to: the rest of their family, plus the
    players of any family their parents have connected (marked `friend`,
    with that family's name). Threads with mail come first (newest on top),
    then the rest alphabetically — so a new player always has someone to
    write to."""
    from . import connections, engine
    pid = player["id"]
    fid = families.family_of(player)
    s = get_summary(pid)
    people = [(o, None) for o in engine.list_players(fid)]
    for other_fid in sorted(connections.connected_ids(fid)):
        fam = families.get(other_fid)
        if fam:
            people += [(o, fam["name"]) for o in engine.list_players(other_fid)]
    rows = []
    for o, family_name in people:
        if o["id"] == pid:
            continue
        t = s["threads"].get(o["id"]) or {}
        rows.append({
            "id": o["id"], "name": o.get("name", ""),
            "friend": family_name is not None, "family": family_name,
            "unread": int(t.get("unread", 0)),
            "last_ts": t.get("last_ts"),
            "last_from": t.get("last_from"),
            "snippet": t.get("snippet", ""),
        })
    with_mail = sorted((r for r in rows if r["last_ts"]),
                       key=lambda r: r["last_ts"], reverse=True)
    quiet = sorted((r for r in rows if not r["last_ts"]),
                   key=lambda r: (r["friend"], r["name"].lower()))
    rows = with_mail + quiet
    return {
        "players": rows,
        "unread": sum(r["unread"] for r in rows),
        "unlocked": unlocked(player),
        "min_level": config.MAIL_MIN_LEVEL,
        # Once a day a kid can ask their own parents to connect a friend's family.
        "ask_wait_seconds": connections.ask_wait_seconds(player),
    }


def conversation(player, other):
    """Opening a thread marks it read for the opener."""
    mark_read(player["id"], other["id"])
    return {
        "other": {"id": other["id"], "name": other.get("name", "")},
        "messages": get_thread(player["id"], other["id"]),
        "unlocked": unlocked(player),
        "min_level": config.MAIL_MIN_LEVEL,
    }


def all_threads(family_id=None, limit_per_thread=50):
    """Parent view: every conversation that involves one of this family's
    players — with each other, and with players of connected families
    (labelled with their family). A parent reads their OWN kids' threads;
    two unrelated kids' conversation never appears. None = all families
    (the developer view). Newest activity first."""
    from . import engine
    everyone = {p["id"]: p for p in engine.list_players()}
    mine = {pid for pid, p in everyone.items()
            if family_id is None or families.family_of(p) == family_id}

    def who(pid):
        p = everyone.get(pid)
        if not p:
            return {"id": pid, "name": "(removed player)"}
        out = {"id": pid, "name": p.get("name", "")}
        fid = families.family_of(p)
        if family_id is not None and fid != family_id:
            fam = families.get(fid)
            out["family"] = fam["name"] if fam else None
        return out

    out = []
    for key in storage.store.keys("thread:"):
        try:
            _, a, b = key.split(":", 2)
        except ValueError:
            continue
        if a not in mine and b not in mine:
            continue
        thread = storage.get_json(key, [])
        if not thread:
            continue
        pair = sorted((who(a), who(b)), key=lambda x: x["name"].lower())
        names = {x["id"]: x["name"] for x in pair}
        out.append({
            "players": pair,
            "count": len(thread),
            "last_ts": thread[-1]["ts"],
            "messages": [{**m, "from_name": names.get(m["from"], "?")}
                         for m in thread[-limit_per_thread:]],
        })
    out.sort(key=lambda t: t["last_ts"], reverse=True)
    return out


def merge(src_id, dst_id):
    """Profile merge: fold the retired profile's conversations into the
    survivor's (messages it sent now read as sent by the survivor)."""
    from . import engine
    src_summary = get_summary(src_id)
    dst_summary = get_summary(dst_id)
    for o in engine.list_players():
        oid = o["id"]
        if oid in (src_id, dst_id):
            continue
        src_thread = get_thread(src_id, oid)
        if not src_thread:
            continue
        moved = [{**m, "from": dst_id if m["from"] == src_id else m["from"]}
                 for m in src_thread]
        merged = sorted(get_thread(dst_id, oid) + moved, key=lambda m: m["ts"])
        storage.set_json(_thread_key(dst_id, oid), merged[-THREAD_MAX:])
        storage.store.delete(_thread_key(src_id, oid))
        # The other side's summary pointed at the old profile; repoint it.
        other_summary = get_summary(oid)
        st = other_summary["threads"].pop(src_id, None)
        if st:
            dt = other_summary["threads"].setdefault(dst_id, {"unread": 0})
            dt["unread"] = int(dt.get("unread", 0)) + int(st.get("unread", 0))
            if (st.get("last_ts") or "") > (dt.get("last_ts") or ""):
                dt.update(last_ts=st.get("last_ts"), snippet=st.get("snippet", ""),
                          last_from=dst_id if st.get("last_from") == src_id else st.get("last_from"))
            storage.set_json(_summary_key(oid), other_summary)
        # And the survivor's own summary absorbs the old profile's counters.
        s_t = src_summary["threads"].get(oid, {})
        d_t = dst_summary["threads"].setdefault(oid, {"unread": 0})
        d_t["unread"] = int(d_t.get("unread", 0)) + int(s_t.get("unread", 0))
        if (s_t.get("last_ts") or "") > (d_t.get("last_ts") or ""):
            d_t.update(last_ts=s_t.get("last_ts"), snippet=s_t.get("snippet", ""),
                       last_from=dst_id if s_t.get("last_from") == src_id else s_t.get("last_from"))
    # A conversation between the two merged profiles is now a monologue — drop it.
    storage.store.delete(_thread_key(src_id, dst_id))
    dst_summary["threads"].pop(src_id, None)
    storage.set_json(_summary_key(dst_id), dst_summary)
    storage.store.delete(_summary_key(src_id))
