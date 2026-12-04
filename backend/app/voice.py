"""Family voice chat: a tiny WebRTC switchboard.

Players who've reached config.VOICE_CHAT_MIN_LEVEL connect over a WebSocket;
the server tracks who's online and relays call requests, accept/decline,
SDP offers/answers, and ICE candidates between two players. The audio itself
flows browser-to-browser over WebRTC — it never touches this server, and the
only people reachable are the caller's OWN family and families their parents
have connected (connections.py). Each side must be a logged-in player past
the unlock level; presence and every relayed message stop there.

The registry is in-memory, which is correct for the single-process uvicorn
we deploy; a restart just drops everyone back to the lobby.
"""
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from quest import config, profile as profile_mod

from . import connections, engine, families

router = APIRouter()

_clients = {}  # pid -> WebSocket
_names = {}    # pid -> display name
_fams = {}     # pid -> family id
_seen = {}     # pid -> the roster last sent to them (skip no-change sends)
_lock = asyncio.Lock()

# Client -> server -> peer message types we relay verbatim (plus from/name).
_RELAYED = {"call", "accept", "decline", "signal", "hangup"}


def unlocked(player):
    return profile_mod.level_info(player["xp"])[0] >= config.VOICE_CHAT_MIN_LEVEL


async def _send(ws, payload):
    try:
        await ws.send_json(payload)
        return True
    except Exception:
        return False


def _reachable(fid_a, fid_b):
    return bool(fid_a and fid_b) and connections.can_talk(fid_a, fid_b)


async def _broadcast_roster():
    """Each client gets ITS OWN view of who's online: its family, plus the
    families its parents connected. (Per recipient, not per family: A may be
    connected to B and to C while B and C can't see each other.) Players
    from a connected family carry that family's name."""
    for pid, ws in list(_clients.items()):
        mine = _fams.get(pid)
        online = []
        for other in list(_clients):
            theirs = _fams.get(other)
            if not _reachable(mine, theirs):
                continue
            entry = {"id": other, "name": _names.get(other, "?")}
            if theirs != mine:
                fam = families.get(theirs)
                entry["family"] = fam["name"] if fam else None
            online.append(entry)
        # Only tell a client when ITS view changed — a family that can't see
        # the newcomer hears nothing, not even a repeat of the same list.
        if _seen.get(pid) != online:
            _seen[pid] = online
            await _send(ws, {"type": "roster", "online": online})


@router.websocket("/api/v1/voice/ws")
async def voice_ws(ws: WebSocket, token: str = ""):
    player = engine.player_for_token(token)
    if player is None:
        await ws.close(code=4401)
        return
    if player.get("music_only"):  # music students: lessons only
        await ws.close(code=4403)
        return
    if not unlocked(player):
        await ws.close(code=4403)
        return
    pid = player["id"]
    fid = families.family_of(player)

    await ws.accept()
    async with _lock:
        stale = _clients.pop(pid, None)  # a second tab replaces the first
        _clients[pid] = ws
        _names[pid] = player["name"]
        _fams[pid] = fid
        _seen.pop(pid, None)  # a (re)connecting client always gets a roster
    if stale is not None:
        try:
            await stale.close()
        except Exception:
            pass
    await _broadcast_roster()

    try:
        while True:
            msg = await ws.receive_json()
            if not isinstance(msg, dict) or msg.get("type") not in _RELAYED:
                continue
            to = str(msg.get("to", ""))
            # Checked live on every message, so a parent disconnecting two
            # families takes effect at once. Anyone out of reach is simply
            # "offline" from here.
            peer = _clients.get(to) if _reachable(fid, _fams.get(to)) else None
            if peer is None:
                await _send(ws, {"type": "peer-offline", "to": to})
                continue
            await _send(peer, {**msg, "from": pid,
                               "from_name": _names.get(pid, "?")})
    except WebSocketDisconnect:
        pass
    except Exception:
        pass  # malformed frame or dropped socket — clean up below either way
    finally:
        async with _lock:
            if _clients.get(pid) is ws:
                _clients.pop(pid, None)
                _names.pop(pid, None)
                _fams.pop(pid, None)
                _seen.pop(pid, None)
        await _broadcast_roster()
