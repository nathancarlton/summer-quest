"""Family connections: two families agree that their kids may message and
call each other.

Families are the privacy boundary (families.py). A connection is the one
deliberate door through it, and it takes BOTH families' parents to open:
one invites, the other accepts. Either can close it at any time.

What a connection opens — and all it opens:
  Messages + Family Phone between the two families' players (always both),
  and each other on the leaderboard (name, level, XP, streak, badges,
  accuracy).
What it never opens:
  login rosters, activity, reports, password resets, or the other family's
  Parent Zone. Each parent still reads their OWN kids' conversations.

Also here: the kids' "ask your adult" requests (a kid can ask their own
parents, once a day, to connect with a friend's family — kids never see the
list of other families), the family photo, and the wording parents see when
they're invited (INFO), which the invite email and the public FAQ repeat.

Keys in the kv store:
  conn:{a}:{b}        -> {status: "pending"|"connected", by, invited_at,
                          accepted_at}  — family ids sorted, a < b
  asks:{fid}          -> [{id, player_id, player_name, note, ts}] newest last
  familyphoto:{fid}   -> {mime, b64, ts}
"""
import base64
import threading
import uuid
from datetime import datetime, timedelta, timezone

from . import families, storage

ASK_EVERY = timedelta(hours=24)
ASKS_MAX = 50
ASK_NOTE_MAX = 200

# Photos are shrunk in the browser before upload, so the person choosing a
# picture never meets a size limit; this is only the ceiling on what arrives.
PHOTO_MAX_BYTES = 3 * 1024 * 1024
PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp"}

# What parents are told when invited. One source for the in-app invite card
# and the invite email; frontend/public/faq.html says the same in long form.
INFO = {
    "what": "Summer Quest is a daily 15-minute learning game for kids going "
            "into 6th grade: reading, grammar, writing and math questions "
            "that adapt to each child.",
    "features": [
        "A short daily quest of questions that adjust to your child's level",
        "A Reading Room with eight classic books and a quiz for each chapter",
        "Trivia expeditions, badges, streaks and a family leaderboard",
        "Typing practice that teaches two-handed typing",
        "Messages and voice calls with family — and with families you connect to",
    ],
    "connecting": "Connecting two families lets their kids message and call "
                  "each other, and see each other on the leaderboard. "
                  "Nothing else is shared.",
    "safety": [
        "It takes two parents: one family invites, the other accepts. Kids "
        "can ask, but they can't connect families themselves.",
        "Kids can only message or call their own family and families their "
        "parent has connected. There is no public chat and no strangers.",
        "You can read every message your own kids send and receive, from "
        "your Parent Zone.",
        "Voice calls go directly between the two devices and are never "
        "recorded or stored.",
        "Connected kids see each other's leaderboard line — name, level, "
        "score, streak and accuracy. The other family never sees your kids' "
        "activity, their other messages, or your Parent Zone.",
        "Either parent can disconnect at any time, and it takes effect "
        "immediately.",
        "No ads, no tracking, nothing sold. Passwords are stored scrambled; "
        "question answers never leave the server.",
    ],
}

_lock = threading.Lock()
_conns = None  # {(a, b): record} — loaded once; single uvicorn process


def _pair(a, b):
    return tuple(sorted((a, b)))


def _key(pair):
    return f"conn:{pair[0]}:{pair[1]}"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _all():
    global _conns
    if _conns is None:
        with _lock:
            if _conns is None:
                import json
                loaded = {}
                for key, raw in storage.store.items("conn:"):
                    _, a, b = key.split(":", 2)
                    loaded[(a, b)] = json.loads(raw)
                _conns = loaded
    return _conns


def _put(pair, rec):
    storage.set_json(_key(pair), rec)
    _all()[pair] = rec


def _drop(pair):
    storage.store.delete(_key(pair))
    _all().pop(pair, None)


def _real(fid):
    """Only real families connect — never an unplaced player's family of one."""
    return (bool(fid) and not str(fid).startswith("solo:")
            and families.get(fid) is not None and not families.is_music(fid))


def status(fid, other):
    """none | invited (we asked them) | invite_received | connected."""
    rec = _all().get(_pair(fid, other))
    if not rec:
        return "none"
    if rec["status"] == "connected":
        return "connected"
    return "invited" if rec["by"] == fid else "invite_received"


def connected_ids(fid):
    """Family ids connected to this one. In-memory — safe on hot paths."""
    out = set()
    for (a, b), rec in _all().items():
        if rec["status"] == "connected":
            if a == fid:
                out.add(b)
            elif b == fid:
                out.add(a)
    return out


def can_talk(fid_a, fid_b):
    """May players of these two families message / call each other?"""
    if fid_a == fid_b:
        return True
    rec = _all().get(_pair(fid_a, fid_b))
    return bool(rec and rec["status"] == "connected")


def invite(fid, others):
    """Invite several families at once. Inviting a family that has already
    invited you is a yes from both sides, so it connects. Returns
    {invited: [...], connected: [...]} of family ids."""
    out = {"invited": [], "connected": []}
    for other in dict.fromkeys(others):
        if other == fid or not _real(fid) or not _real(other):
            continue
        pair = _pair(fid, other)
        rec = _all().get(pair)
        if rec is None:
            _put(pair, {"status": "pending", "by": fid, "invited_at": _now()})
            out["invited"].append(other)
        elif rec["status"] == "pending" and rec["by"] != fid:
            _put(pair, {**rec, "status": "connected", "accepted_at": _now()})
            out["connected"].append(other)
    return out


def accept(fid, others):
    """Accept several pending invitations at once. Only the INVITED side can
    accept. Returns the family ids now connected."""
    done = []
    for other in dict.fromkeys(others):
        pair = _pair(fid, other)
        rec = _all().get(pair)
        if rec and rec["status"] == "pending" and rec["by"] != fid:
            _put(pair, {**rec, "status": "connected", "accepted_at": _now()})
            done.append(other)
    return done


def remove(fid, others):
    """Decline an invitation, cancel one you sent, or disconnect — either
    family may, and it takes effect at once."""
    done = []
    for other in dict.fromkeys(others):
        pair = _pair(fid, other)
        if pair in _all():
            _drop(pair)
            done.append(other)
    return done


def overview(fid):
    """Every OTHER family by name, with where things stand between us."""
    rows = []
    for fam in families.all_families():
        if fam["id"] == fid or fam.get("music"):  # the music class isn't a family to connect with
            continue
        st = status(fid, fam["id"])
        rec = _all().get(_pair(fid, fam["id"])) or {}
        rows.append({
            "id": fam["id"], "name": fam["name"], "status": st,
            "since": rec.get("accepted_at") or rec.get("invited_at"),
            # A face to the name — but only once the two families have
            # something between them (an invitation either way, or a
            # connection). Strangers browsing the list see names only.
            "has_photo": st != "none" and has_photo(fam["id"]),
        })
    order = {"invite_received": 0, "connected": 1, "invited": 2, "none": 3}
    rows.sort(key=lambda r: (order[r["status"]], r["name"].lower()))
    return rows


# ─── "Ask your adult" ────────────────────────────────────────────────────────

def ask_wait_seconds(player):
    """Seconds until this player may ask again (0 = now)."""
    last = player.get("asked_connect_at")
    if not last:
        return 0
    try:
        ready = datetime.fromisoformat(last) + ASK_EVERY
    except ValueError:
        return 0
    return max(0, int((ready - datetime.now(timezone.utc)).total_seconds()))


def ask(player, note):
    """A kid asks their own parents to connect with a friend's family. Once
    a day. ValueError when it's too soon or there's nothing to ask."""
    from . import engine
    note = " ".join(str(note or "").split())[:ASK_NOTE_MAX]
    if not note:
        raise ValueError("say who you'd like to connect with")
    if ask_wait_seconds(player):
        raise ValueError("you can ask once a day — try again tomorrow")
    fid = families.family_of(player)
    asks = storage.get_json(f"asks:{fid}", [])
    asks.append({"id": uuid.uuid4().hex[:10], "player_id": player["id"],
                 "player_name": player.get("name", ""), "note": note,
                 "ts": _now()})
    storage.set_json(f"asks:{fid}", asks[-ASKS_MAX:])
    player["asked_connect_at"] = datetime.now(timezone.utc).isoformat()
    engine.save_player(player)
    engine.log_activity(player, "asked_connect", {"note": note})


def asks_for(fid):
    return list(reversed(storage.get_json(f"asks:{fid}", [])))


def dismiss_ask(fid, ask_id):
    asks = storage.get_json(f"asks:{fid}", [])
    kept = [a for a in asks if a["id"] != ask_id]
    if len(kept) != len(asks):
        storage.set_json(f"asks:{fid}", kept)


# ─── Family photo ────────────────────────────────────────────────────────────

def _photo_key(fid):
    return f"familyphoto:{fid}"


def has_photo(fid):
    fam = families.get(fid)
    return bool(fam and fam.get("photo_ts"))


def set_photo(fam, mime, data):
    if mime not in PHOTO_TYPES:
        raise ValueError("that isn't a photo we can use — try a JPEG or PNG")
    if not data or len(data) > PHOTO_MAX_BYTES:
        raise ValueError("that photo is too large — try another one")
    ts = _now()
    storage.set_json(_photo_key(fam["id"]), {
        "mime": mime, "b64": base64.b64encode(data).decode("ascii"), "ts": ts})
    fam["photo_ts"] = ts
    families._save(fam)


def clear_photo(fam):
    storage.store.delete(_photo_key(fam["id"]))
    fam.pop("photo_ts", None)
    families._save(fam)


def get_photo(fid):
    """(mime, bytes) or None."""
    rec = storage.get_json(_photo_key(fid))
    if not rec:
        return None
    return rec["mime"], base64.b64decode(rec["b64"])


def may_see_photo(viewer_fid, fid):
    """A family's photo is for itself and for families it has an invitation
    or connection with — not for everyone."""
    return viewer_fid == fid or status(viewer_fid, fid) != "none"
