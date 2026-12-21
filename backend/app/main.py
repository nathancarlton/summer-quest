"""Summer Quest API — FastAPI app for Render (or any Heroku-style host).

Run locally:   uvicorn backend.app.main:app --reload
In production: the root Procfile boots this on the platform's $PORT.

Env vars (all optional):
  MINIMAX_API_KEY  server-side question generation + short-answer grading
  DATABASE_URL     Postgres for durable storage (else SQLite in data/)
  CORS_ORIGINS     comma-separated allowed origins (else "*")
  SYNC_TOKEN       the DEVELOPER key: CLI sync, creating families, and a
                   Parent Zone view across every family
  GOOGLE_CLIENT_ID OAuth client ID enabling "Sign in with Google"

Auth model: players set a secret password (+ a hint only they understand)
and/or link a Google account. Either way, logging in issues an opaque bearer
token sent as X-Player-Token; every player-scoped endpoint requires it once
the player has ANY login method (engine.is_protected). Players WITHOUT one
yet (brand-new via CLI import, or pre-auth profiles) are accessible without
a token — the web app forces secret creation (or a Google link) at login,
which closes that door. Rate limits protect password guessing and the
endpoints that spend MiniMax credits.

Families (families.py): players belong to a family, and everything one
player can see of another — roster, leaderboard, mail, phone — stops at
that boundary. A device learns its family from the family code; a parent
opens their own family's Parent Zone with the family code + parent password.
"""
import base64
import binascii
import hmac
import os
import threading
import time
from typing import Optional

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from quest import config

from . import (connections, engine, families, guide, mail, mailer, security,
               elements, storage, typing_tutor, voice)

app = FastAPI(title="Summer Quest API", version="1.1.0")
app.include_router(voice.router)

# Lock this down once the Vercel URL exists, e.g.
# CORS_ORIGINS=https://summer-quest.vercel.app,http://localhost:5173
_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def global_rate_limit(request: Request, call_next):
    if request.method != "OPTIONS":  # never throttle CORS preflights
        try:
            security.limiter.check(
                # Per network address. Sized for a school: a whole class
                # (or two) shares ONE address, and each student sends a
                # request per answer.
                f"global:{security.client_ip(request)}", 1200, 60
            )
        except HTTPException as e:
            return JSONResponse(status_code=e.status_code,
                                content={"detail": e.detail})
    start = time.perf_counter()
    response = await call_next(request)
    # Server-side handling time, visible in browser devtools — separates
    # "the backend is slow" from "the network/wake-up is slow" at a glance.
    response.headers["X-Process-Time"] = f"{(time.perf_counter() - start) * 1000:.0f}ms"
    return response


# ─── Auth helpers ────────────────────────────────────────────────────────────

def _player_or_404(pid):
    p = engine.get_player(pid)
    if p is None:
        raise HTTPException(404, "player not found")
    return p


MUSIC_ONLY_MESSAGE = "This account is for music lessons — use the music page"


def _authed_player(pid, token, music_ok=False):
    """Load the player, enforcing the token once they have a secret set.
    MUSIC STUDENTS ARE REFUSED BY DEFAULT: an account made on the music page
    (`music_only`) may only reach endpoints that pass music_ok=True — its
    own profile, music lessons, and answering them. Everything else (quests
    and anything that spends AI credits, the leaderboard, messages, the
    phone) is closed to it, which is also what keeps classmates from seeing
    each other. A new endpoint is closed to them unless it opts in.
    Secret-less players (CLI imports, pre-auth profiles) pass through — the
    web app forces them to create a secret at login. One player read + one
    token read; the generation check runs against the already-loaded player
    (answer latency lives and dies by store round trips)."""
    p = _player_or_404(pid)
    if engine.is_protected(p):
        rec = engine.token_record(token)
        if not rec or rec.get("pid") != pid \
                or rec.get("gen") != p.get("auth_gen", 0):
            raise HTTPException(401, "login required")
    if p.get("music_only") and not music_ok:
        raise HTTPException(403, MUSIC_ONLY_MESSAGE)
    return p


def _authed_quest(qid, token):
    """Returns (quest, player) so handlers can pass the already-loaded
    player into the engine instead of re-reading it."""
    quest = engine.get_quest(qid)
    if quest is None:
        raise HTTPException(404, "quest not found (already completed?)")
    # A music student can only ever own music sessions, so answering,
    # reporting and finishing "a session" is open to them.
    player = _authed_player(quest["player_id"], token, music_ok=True)
    return quest, player


def _token_player(token, music_ok=False):
    p = engine.player_for_token(token)
    if p is None:
        raise HTTPException(401, "login required")
    if p.get("music_only") and not music_ok:
        raise HTTPException(403, MUSIC_ONLY_MESSAGE)
    return p


def _family_member_or_404(pid, player):
    """Another player addressed by `player` — must be in their family, or in
    a family their parents have connected. A stranger's id answers exactly
    like one that doesn't exist."""
    other = engine.get_player(pid)
    if other is None or not engine.can_talk(player, other):
        raise HTTPException(404, "player not found")
    return other


def _family_by_code(code, request):
    """Resolve a family code. Guesses are rate-limited per IP: the code
    reveals a roster of kids' names and lets a new player join."""
    fam = families.by_code(code)
    if fam is None:
        security.limiter.check(f"badcode:{security.client_ip(request)}", 10, 3600)
        raise HTTPException(404, "No family has that code — check it and try again")
    return fam


# ─── Health + AI status ──────────────────────────────────────────────────────

@app.get("/")
def health():
    return {
        "status": "healthy",
        "app": "summer-quest",
        "language": "Python",
        # Render injects RENDER_GIT_COMMIT; compare with `git log` to spot a
        # stale deploy at a glance.
        "commit": os.getenv("RENDER_GIT_COMMIT", "dev")[:7],
    }


@app.get("/api/v1/ai/status")
def ai_status(probe: bool = False, request: Request = None,
              x_player_token: str = Header(default="")):
    """Is MiniMax reachable with the configured key? Feeds the web app's
    status dot. ?probe=true fires a real chat call, so it needs a login and
    is rate-limited — otherwise strangers could spend MiniMax credits."""
    if probe:
        _token_player(x_player_token)
        security.limiter.check(
            f"probe:{security.client_ip(request)}", 6, 3600
        )
    return engine.ai_status(probe)


# ─── Players + login ─────────────────────────────────────────────────────────

def _roster(family_id):
    return [
        {"id": p["id"], "name": p["name"],
         "has_secret": bool(p.get("secret_hash")),
         "has_google": bool(p.get("google_sub"))}
        for p in engine.list_players(family_id)
    ]


@app.get("/api/v1/families/lookup",
         dependencies=[Depends(security.rate_limit("lookup", 120, 3600))])
def family_lookup(code: str, request: Request):
    """Roster for the login screen: ONE family's names + which login methods
    exist, unlocked by the family code. No stats — this endpoint is pre-auth
    by necessity, which is exactly why it needs the code."""
    fam = _family_by_code(code, request)
    return {"family": families.public(fam), "players": _roster(fam["id"])}


class PlayerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    prefs: dict = Field(default_factory=dict)
    # Exactly one login method: a secret password + hint, OR a Google ID
    # token (the kid signed in with Google and no player was linked yet).
    secret: Optional[str] = Field(default=None, min_length=4, max_length=64)
    hint: Optional[str] = Field(default=None, min_length=3, max_length=100)
    google_credential: Optional[str] = Field(default=None, min_length=20,
                                             max_length=4096)
    # Which family the new player joins — there is no family-less player.
    family_code: str = Field(min_length=1, max_length=40)


@app.post("/api/v1/players", status_code=201,
          dependencies=[Depends(security.rate_limit("create", 5, 3600))])
def create_player(body: PlayerCreate, request: Request):
    """Brand-new players choose their secret password + hint up front, or
    arrive already signed in with Google (verified BEFORE the profile is
    created, so a bad token never leaves an orphan behind)."""
    fam = _family_by_code(body.family_code, request)
    name = " ".join(body.name.split())
    if engine.name_taken(name, fam["id"]):
        raise HTTPException(409, f"{name} is already taken — pick a different name")
    ident = None
    if body.google_credential:
        ident = security.verify_google_credential(body.google_credential)
        if engine.player_for_google(ident["sub"]):
            raise HTTPException(
                409, "That Google account already has a player — sign in instead")
    elif not (body.secret and body.hint):
        raise HTTPException(422, "choose a secret password + hint, or sign in with Google")
    p = engine.create_player(name, engine.clean_prefs(body.prefs), fam["id"])
    if ident:
        engine.link_google(p, ident)
    else:
        engine.set_secret(p, body.secret, body.hint)
    return {"token": engine.issue_token(p), "player": engine.public_player(p)}


class LoginBody(BaseModel):
    secret: str = Field(min_length=1, max_length=64)


@app.post("/api/v1/players/{pid}/login")
def login(pid: str, body: LoginBody, request: Request):
    # Tight per-player+IP limit: 5 guesses a minute stops brute force cold.
    security.limiter.check(
        f"login:{security.client_ip(request)}:{pid}", 5, 60
    )
    p = _player_or_404(pid)
    if not p.get("secret_hash"):
        raise HTTPException(409, "no secret set yet — create one first")
    if not security.verify_secret(body.secret, p["secret_hash"]):
        engine.log_activity(p, "login_failed")
        raise HTTPException(401, "wrong secret password")
    engine.log_activity(p, "login")
    return {"token": engine.issue_token(p), "player": engine.public_player(p)}


# ─── Sign in with Google ─────────────────────────────────────────────────────

class GoogleBody(BaseModel):
    # The ID token (JWT) the Google Identity Services button hands the browser.
    credential: str = Field(min_length=20, max_length=4096)


@app.post("/api/v1/auth/google",
          dependencies=[Depends(security.rate_limit("google", 30, 3600))])
def google_signin(body: GoogleBody):
    """Sign in with Google. A linked account logs straight in. An unlinked
    one gets back who Google says they are (no token!) so the app can offer
    to connect an existing player (POST /players/{id}/google) or create a
    new one (POST /players with google_credential) — both re-send the same
    credential, which the server re-verifies."""
    ident = security.verify_google_credential(body.credential)
    p = engine.player_for_google(ident["sub"])
    if p is None:
        return {"linked": False, "email": ident["email"], "name": ident["name"]}
    engine.log_activity(p, "login", {"method": "google"})
    return {"linked": True, "token": engine.issue_token(p),
            "player": engine.public_player(p)}


class GoogleLinkBody(GoogleBody):
    secret: Optional[str] = Field(default=None, min_length=1, max_length=64)


@app.post("/api/v1/players/{pid}/google",
          dependencies=[Depends(security.rate_limit("google", 30, 3600))])
def link_google(pid: str, body: GoogleLinkBody, request: Request,
                x_player_token: str = Header(default="")):
    """Connect a Google account to an existing player. Proof of ownership:
    a valid player token (already signed in — e.g. from My Stats) or the
    secret password (the sign-in-with-Google path). A player with no login
    method yet is open, exactly as the create-secret path treats them."""
    p = _player_or_404(pid)
    already_in = False
    if engine.is_protected(p):
        tp = engine.player_for_token(x_player_token)
        already_in = bool(tp and tp["id"] == pid)
        if not already_in:
            if not p.get("secret_hash") or not body.secret:
                raise HTTPException(401, "login required")
            security.limiter.check(
                f"login:{security.client_ip(request)}:{pid}", 5, 60
            )
            if not security.verify_secret(body.secret, p["secret_hash"]):
                engine.log_activity(p, "login_failed")
                raise HTTPException(401, "wrong secret password")
    ident = security.verify_google_credential(body.credential)
    try:
        engine.link_google(p, ident)
    except ValueError as e:
        raise HTTPException(409, str(e))
    if not already_in:
        engine.log_activity(p, "login", {"method": "google"})
    return {"token": engine.issue_token(p), "player": engine.public_player(p)}


@app.post("/api/v1/players/{pid}/logout")
def logout(pid: str, x_player_token: str = Header(default="")):
    """Signing out ends the session in the parent view and kills this
    device's token; other devices stay signed in."""
    p = _authed_player(pid, x_player_token, music_ok=True)
    engine.revoke_token(x_player_token)
    engine.log_activity(p, "logout")
    return {"ok": True}


class NameBody(BaseModel):
    name: str = Field(min_length=1, max_length=40)


@app.post("/api/v1/players/{pid}/name",
          dependencies=[Depends(security.rate_limit("rename", 6, 3600))])
def rename_player(pid: str, body: NameBody,
                  x_player_token: str = Header(default="")):
    """Change your display name (home screen, leaderboard, parent view).
    Only the logged-in owner can do it; names stay unique in the family."""
    p = _authed_player(pid, x_player_token)
    try:
        return engine.public_player(engine.rename_player(p, body.name))
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.get("/api/v1/players/{pid}/hint")
def get_hint(pid: str,
             _=Depends(security.rate_limit("hint", 20, 3600))):
    """The hint is shown to help its owner remember — semi-public by design,
    which is why the create-secret flow insists on hints only the kid can
    interpret."""
    p = _player_or_404(pid)
    return {"hint": p.get("secret_hint", "")}


class SecretBody(BaseModel):
    secret: str = Field(min_length=4, max_length=64)
    hint: str = Field(min_length=3, max_length=100)


@app.post("/api/v1/players/{pid}/secret",
          dependencies=[Depends(security.rate_limit("setsecret", 10, 3600))])
def set_secret(pid: str, body: SecretBody,
               x_player_token: str = Header(default="")):
    """First-time creation for players without a secret (CLI imports,
    pre-auth profiles); changing an existing secret requires being logged in."""
    p = _player_or_404(pid)
    existing = bool(p.get("secret_hash"))
    if engine.is_protected(p):  # has a secret and/or a linked Google account
        tp = engine.player_for_token(x_player_token)
        if not tp or tp["id"] != pid:
            raise HTTPException(401, "login required to change your secret")
    if p.get("music_only"):
        raise HTTPException(403, MUSIC_ONLY_MESSAGE)  # Google is their only way in
    engine.set_secret(p, body.secret, body.hint)
    engine.log_activity(p, "secret_changed" if existing else "secret_created")
    return {"token": engine.issue_token(p), "player": engine.public_player(p)}


@app.post("/api/v1/players/{pid}/merge")
def merge_profiles(pid: str, x_player_token: str = Header(default="")):
    """Accept a pending combine-profiles offer (set on the player record by
    a parent). Only the logged-in owner of the profile can accept."""
    tp = engine.player_for_token(x_player_token)
    if not tp or tp["id"] != pid:
        raise HTTPException(401, "login required")
    try:
        return engine.accept_merge(tp)
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.post("/api/v1/players/{pid}/lockout",
          dependencies=[Depends(security.rate_limit("lockout", 3, 3600))])
def lockout(pid: str):
    """'I forgot my secret password' — notifies the game developers via the
    reports queue so a grown-up can reset it."""
    p = _player_or_404(pid)
    engine.file_simple_report(
        p, "locked_out",
        "This learner can't log in and asked for a password reset.",
    )
    return {"ok": True,
            "message": "The game developers have been notified — ask your grown-up!"}


@app.post("/api/v1/players/{pid}/secret/reset")
def reset_secret(pid: str, authorization: str = Header(default=""), token: str = ""):
    """Parent-side reset: clears the secret (and all tokens) so the kid
    creates a new one at next login. A parent can only reset their own
    family's players."""
    scope = _require_reports_auth(authorization, token)
    p = _player_or_404(pid)
    if scope is not None and families.family_of(p) != scope:
        raise HTTPException(404, "player not found")
    engine.clear_secret(p)
    return {"ok": True}


class PrefsBody(BaseModel):
    prefs: dict


@app.post("/api/v1/players/{pid}/prefs")
def update_prefs(pid: str, body: PrefsBody,
                 x_player_token: str = Header(default="")):
    """Merge new favorites into the profile (badge-bonus questions). Keys are
    whitelisted server-side so only the impersonal catalog is stored."""
    p = _authed_player(pid, x_player_token)
    return engine.public_player(engine.update_prefs(p, body.prefs))


@app.get("/api/v1/players/{pid}")
def get_player(pid: str, x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token, music_ok=True)
    # Opening the app is the earliest signal a quest is coming — start brewing
    # AI questions now so even the FIRST quest of the day can be fresh.
    engine.refill_pool_in_background(p)
    engine.touch_seen(p)  # throttled internally; no write on most calls
    return engine.public_player(p)


@app.get("/api/v1/leaderboard")
def leaderboard(x_player_token: str = Header(default="")):
    """The caller's family and the families their parents connected, ranked
    by XP, each row carrying accuracy too."""
    p = _token_player(x_player_token)
    return engine.leaderboard(families.family_of(p))


# Cross-device read per the README's original contract.
@app.get("/api/v1/profile/{pid}")
def get_profile(pid: str, x_player_token: str = Header(default="")):
    return engine.public_player(_authed_player(pid, x_player_token))


@app.get("/api/v1/players/{pid}/active")
def get_active(pid: str, x_player_token: str = Header(default="")):
    """Is there an unfinished session? Powers the home screen's forced
    'Finish your quest!' button — there's no fresh-start path around it."""
    p = _authed_player(pid, x_player_token)
    quest = engine.active_quest(p)
    if not quest:
        return {"active": False}
    return {
        "active": True,
        "kind": quest.get("kind", "quest"),
        "answered": len(quest["results"]),
        "total": len(quest["questions"]),
    }


@app.get("/api/v1/players/{pid}/history")
def get_history(pid: str, x_player_token: str = Header(default="")):
    _authed_player(pid, x_player_token)
    return engine.get_history(pid)


# ─── The quest lifecycle ─────────────────────────────────────────────────────

class QuestStart(BaseModel):
    # The kid's local calendar date, so streaks follow their clock, not UTC.
    local_date: Optional[str] = None


@app.post("/api/v1/players/{pid}/quest",
          dependencies=[Depends(security.rate_limit("start", 30, 3600))])
def start_quest(pid: str, body: QuestStart = Body(default=QuestStart()),
                x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token)
    return engine.start_quest(p, body.local_date)


@app.get("/api/v1/expeditions")
def expedition_topics():
    from quest import expeditions
    return [
        {"key": k, "name": name, "emoji": emoji, "desc": desc}
        for k, (name, emoji, desc) in expeditions.TOPICS.items()
    ]


class MusicStart(BaseModel):
    lesson: Optional[int] = Field(default=None, ge=1, le=500)  # 1-based; None = next
    classroom: bool = False


class ExpeditionStart(BaseModel):
    topic: Optional[str] = None  # None = surprise me


@app.post("/api/v1/players/{pid}/expedition",
          dependencies=[Depends(security.rate_limit("start", 30, 3600))])
def start_expedition(pid: str,
                     body: ExpeditionStart = Body(default=ExpeditionStart()),
                     x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token)
    try:
        return engine.start_expedition(p, body.topic)
    except KeyError:
        raise HTTPException(422, "unknown expedition topic")


# Music lessons are hand-written (no AI cost) and a class starts them from
# one school address, so this gets its own roomy limit — not the 30/hour
# that guards the AI-backed session starts.
@app.post("/api/v1/players/{pid}/music",
          dependencies=[Depends(security.rate_limit("music", 3000, 3600))])
def start_music(pid: str, body: MusicStart = Body(default=MusicStart()),
                x_player_token: str = Header(default="")):
    """Learning Music: five questions of the fixed curriculum (multiple
    choice; the fifth is the boss). No body = the next lesson (the home
    screen). The music page names a `lesson` — any lesson that's open can
    be taken again — and sets `classroom`, where finishing a lesson opens
    the next whatever the score."""
    p = _authed_player(pid, x_player_token, music_ok=True)
    try:
        return engine.start_music(p, body.lesson, body.classroom)
    except IndexError:
        raise HTTPException(404, "no such lesson")
    except PermissionError as e:
        raise HTTPException(403, str(e))


# Learning Chemistry: the same fixed-curriculum machinery, for everyone
# who isn't a music student (no music_ok — a music-only account stays on
# music). Hand-written questions, so no AI cost and a roomy limit.
@app.post("/api/v1/players/{pid}/chemistry",
          dependencies=[Depends(security.rate_limit("chemistry", 3000, 3600))])
def start_chemistry(pid: str, x_player_token: str = Header(default="")):
    """Learning Chemistry: five questions of the fixed curriculum — the
    next lesson, or a random one to review once all are done."""
    p = _authed_player(pid, x_player_token)
    return engine.start_course(p, "chemistry")


@app.get("/api/v1/players/{pid}/music/lessons")
def music_lessons(pid: str, x_player_token: str = Header(default="")):
    """Every lesson in order: what it covers, whether it's open yet, best
    score and tries — plus any lesson left unfinished."""
    return engine.music_lessons(_authed_player(pid, x_player_token, music_ok=True))


def _music_domain_ok(email):
    """MUSIC_ALLOWED_DOMAINS (comma-separated, e.g. "myschool.org") limits
    who the music page will create an account for. Blank = any Google
    account."""
    allowed = [d.strip().lower().lstrip("@")
               for d in os.getenv("MUSIC_ALLOWED_DOMAINS", "").split(",") if d.strip()]
    return not allowed or email.lower().rsplit("@", 1)[-1] in allowed


@app.post("/api/v1/music/signin",
          dependencies=[Depends(security.rate_limit("musicsignin", 600, 3600))])
def music_signin(body: GoogleBody, request: Request):
    """The music page's only way in: Sign in with Google. A Google account
    already connected to a player signs in as that player. A new one gets a
    music-student account on the spot — no family code, no password — which
    can do music lessons and nothing else."""
    ident = security.verify_google_credential(body.credential)
    p = engine.player_for_google(ident["sub"])
    created = False
    if p is None:
        if not _music_domain_ok(ident.get("email", "")):
            raise HTTPException(
                403, "Music lessons are for students of this class — "
                     "sign in with your school Google account")
        security.limiter.check(f"musicnew:{security.client_ip(request)}", 300, 3600)
        p = engine.create_music_student(ident)
        created = True
    engine.log_activity(p, "login", {"method": "google", "where": "music page"})
    return {"token": engine.issue_token(p), "player": engine.public_player(p),
            "created": created}


# ─── Reading Room ────────────────────────────────────────────────────────────

@app.get("/api/v1/players/{pid}/books")
def list_books(pid: str, x_player_token: str = Header(default="")):
    """The bookshelf: catalog + this player's per-book progress. Chapter
    counts appear once a book has been fetched (first open) — showing null
    beforehand avoids downloading all eight books just to draw the shelf."""
    from . import books
    p = _authed_player(pid, x_player_token)
    out = []
    for key, info in books.BOOKS.items():
        meta = books.get_meta(key)
        prog = engine.reading_progress(p, key)
        out.append({
            "key": key, "title": info["title"], "author": info["author"],
            "emoji": info["emoji"],
            "chapters": meta["chapters"] if meta else None,
            "finished_through": prog["finished"],
            "quizzed_count": len(prog["quizzed"]),
        })
    return out


@app.get("/api/v1/players/{pid}/book/{book}/chapter/{chapter}",
         dependencies=[Depends(security.rate_limit("chapter", 120, 3600))])
def read_chapter(pid: str, book: str, chapter: int,
                 x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token)
    try:
        return engine.open_chapter(p, book, chapter)
    except KeyError:
        raise HTTPException(404, "unknown book")
    except IndexError:
        raise HTTPException(404, "no such chapter")
    except Exception as e:
        raise HTTPException(502, f"couldn't fetch the book right now: {e}")


@app.post("/api/v1/players/{pid}/book/{book}/chapter/{chapter}/finish")
def finish_chapter(pid: str, book: str, chapter: int,
                   x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token)
    if book not in engine.books.BOOKS:
        raise HTTPException(404, "unknown book")
    return engine.finish_chapter(p, book, chapter)


@app.post("/api/v1/players/{pid}/book/{book}/chapter/{chapter}/quiz",
          dependencies=[Depends(security.rate_limit("start", 30, 3600))])
def start_reading_quiz(pid: str, book: str, chapter: int,
                       x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token)
    try:
        return engine.start_reading_quiz(p, book, chapter)
    except KeyError:
        raise HTTPException(404, "unknown book")
    except engine.QuizNotReady:
        raise HTTPException(
            425, "The quiz for this chapter is still being written — "
                 "keep reading and try again in a minute!"
        )
    except ValueError as e:  # front matter: no quiz by design
        raise HTTPException(409, str(e))


class AnswerBody(BaseModel):
    answer: str = Field(default="", max_length=2000)
    timed_out: bool = False


@app.post("/api/v1/quests/{qid}/answer")
def answer_question(qid: str, body: AnswerBody,
                    x_player_token: str = Header(default="")):
    quest, player = _authed_quest(qid, x_player_token)
    try:
        return engine.answer_question(quest, body.answer, body.timed_out, player)
    except IndexError:
        raise HTTPException(409, "all questions already answered")


_complete_lock = threading.Lock()


@app.post("/api/v1/quests/{qid}/complete")
def complete_quest(qid: str, x_player_token: str = Header(default="")):
    """Finish a session. Safe to ask twice: if the first reply never reached
    the app (weak signal, a restart mid-request), the repeat gets the same
    summary back instead of "quest not found". One at a time, so a double
    tap can't pay the completion rewards twice."""
    with _complete_lock:
        quest = engine.get_quest(qid)
        if quest is None:
            p = engine.player_for_token(x_player_token)
            again = engine.replay_summary(p, qid) if p else None
            if again:
                return again
            raise HTTPException(404, "quest not found (already completed?)")
        player = _authed_player(quest["player_id"], x_player_token, music_ok=True)
        try:
            summary = engine.complete_quest(quest, player)
        except ValueError as e:
            raise HTTPException(409, str(e))
        engine.remember_summary(player, qid, summary)
        return summary


class ChallengeBody(BaseModel):
    index: int = Field(ge=0, le=50)


@app.post("/api/v1/quests/{qid}/challenge",
          dependencies=[Depends(security.rate_limit("challenge", 20, 3600))])
def challenge_answer(qid: str, body: ChallengeBody,
                     x_player_token: str = Header(default="")):
    """The learner disputes a ruling — an independent AI appeals judge
    re-evaluates. One challenge per question."""
    quest, player = _authed_quest(qid, x_player_token)
    try:
        return engine.challenge_answer(quest, body.index, player)
    except IndexError:
        raise HTTPException(409, "that question hasn't been answered yet")
    except ValueError as e:
        raise HTTPException(409, str(e))


class ReportBody(BaseModel):
    index: int = Field(ge=0, le=50)
    note: str = Field(default="", max_length=300)


@app.post("/api/v1/quests/{qid}/report",
          dependencies=[Depends(security.rate_limit("report", 20, 3600))])
def report_issue(qid: str, body: ReportBody,
                 x_player_token: str = Header(default="")):
    quest, player = _authed_quest(qid, x_player_token)
    engine.file_report(player, quest, body.index, "manual", body.note)
    engine.log_activity(player, "reported_question")
    # A reported question is pulled from EVERYONE's rotation until a parent
    # reviews it in the Parent Zone.
    q = quest["questions"][body.index] if body.index < len(quest["questions"]) else None
    if q and q.get("id"):
        engine.block_question(q["id"], "reported", q.get("question", ""))
    return {"ok": True}


# ─── Ask your adult ──────────────────────────────────────────────────────────

class AskBody(BaseModel):
    note: str = Field(min_length=1, max_length=connections.ASK_NOTE_MAX)


@app.post("/api/v1/players/{pid}/ask-connect",
          dependencies=[Depends(security.rate_limit("ask", 10, 3600))])
def ask_connect(pid: str, body: AskBody, x_player_token: str = Header(default="")):
    """A kid asks their OWN parents to connect with a friend's family. Once
    a day; it lands in the Parent Zone's Connect tab. Kids never see the
    list of other families and can't connect anyone themselves."""
    p = _authed_player(pid, x_player_token)
    try:
        connections.ask(p, body.note)
    except ValueError as e:
        raise HTTPException(409, str(e))
    # Tell the parents, if the family has an email on file (never blocks).
    fam = families.get(families.family_of(p))
    emailed = bool(fam and fam.get("parent_email") and mailer.send(
        fam["parent_email"], *mailer.ask_email(fam["name"], p["name"], body.note)))
    return {"ok": True, "emailed": emailed,
            "ask_wait_seconds": connections.ask_wait_seconds(p)}


# ─── Typing Practice ─────────────────────────────────────────────────────────

@app.get("/api/v1/players/{pid}/typing")
def typing_overview(pid: str, x_player_token: str = Header(default="")):
    """Lessons (which are done / unlocked) and how many questions still
    carry the extra-time bonus."""
    return typing_tutor.overview(_authed_player(pid, x_player_token))


@app.post("/api/v1/players/{pid}/typing/{lesson}/start",
          dependencies=[Depends(security.rate_limit("typing", 120, 3600))])
def typing_start(pid: str, lesson: int, x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token)
    try:
        return typing_tutor.start(p, lesson)
    except IndexError:
        raise HTTPException(404, "no such lesson")
    except PermissionError as e:
        raise HTTPException(403, str(e))


class TypingResult(BaseModel):
    mistakes: int = Field(ge=0, le=100000)


@app.post("/api/v1/players/{pid}/typing/{lesson}/finish",
          dependencies=[Depends(security.rate_limit("typing", 120, 3600))])
def typing_finish(pid: str, lesson: int, body: TypingResult,
                  x_player_token: str = Header(default="")):
    """Passing a drill earns extra seconds on the next ten questions."""
    p = _authed_player(pid, x_player_token)
    try:
        return typing_tutor.finish(p, lesson, body.mistakes)
    except ValueError as e:
        raise HTTPException(409, str(e))


# ─── Element Drills (Chemistry) ──────────────────────────────────────────────
# Flash-card games on the periodic table, scored by speed; hand-written data,
# no AI cost. The browser plays the round, the server re-grades the report.

@app.get("/api/v1/players/{pid}/elements")
def elements_overview(pid: str, x_player_token: str = Header(default="")):
    """The sets (unlocked / done, best score per game) and the XP rules."""
    return elements.overview(_authed_player(pid, x_player_token))


class ElementStart(BaseModel):
    game: str = Field(pattern="^(match|names|symbols)$")
    input: str = Field(default="mc", pattern="^(mc|type)$")


@app.post("/api/v1/players/{pid}/elements/{set_key}/start",
          dependencies=[Depends(security.rate_limit("elements", 300, 3600))])
def elements_start(pid: str, set_key: str, body: ElementStart,
                   x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token)
    try:
        return elements.start(p, set_key, body.game, body.input)
    except KeyError:
        raise HTTPException(404, "no such drill")
    except PermissionError as e:
        raise HTTPException(403, str(e))


class ElementAnswer(BaseModel):
    number: int = Field(ge=1, le=118)
    answer: Optional[str] = Field(default=None, max_length=40)
    ms: int = Field(default=0, ge=0, le=10_000_000)
    tries: int = Field(default=1, ge=1, le=100)


class ElementResult(BaseModel):
    answers: list[ElementAnswer] = Field(max_length=50)


@app.post("/api/v1/players/{pid}/elements/{set_key}/finish",
          dependencies=[Depends(security.rate_limit("elements", 300, 3600))])
def elements_finish(pid: str, set_key: str, body: ElementResult,
                    x_player_token: str = Header(default="")):
    """Score a finished round; pays XP only for a first completion of the
    set and for a new personal best."""
    p = _authed_player(pid, x_player_token)
    try:
        return elements.finish(p, set_key, [a.model_dump() for a in body.answers])
    except ValueError as e:
        raise HTTPException(409, str(e))


# ─── Family Mail ─────────────────────────────────────────────────────────────

@app.get("/api/v1/players/{pid}/mail")
def mail_inbox(pid: str, x_player_token: str = Header(default="")):
    """The mailbox: everyone in the family with unread counts and the latest
    snippet. Reading is open to every player; sending unlocks by level."""
    return mail.inbox(_authed_player(pid, x_player_token))


@app.get("/api/v1/players/{pid}/mail/{other}")
def mail_thread(pid: str, other: str, x_player_token: str = Header(default="")):
    """One conversation, oldest first. Opening it marks it read."""
    p = _authed_player(pid, x_player_token)
    return mail.conversation(p, _family_member_or_404(other, p))


class MailBody(BaseModel):
    text: str = Field(min_length=1, max_length=mail.TEXT_MAX)


@app.post("/api/v1/players/{pid}/mail/{other}",
          dependencies=[Depends(security.rate_limit("mail", 60, 3600))])
def mail_send(pid: str, other: str, body: MailBody,
              x_player_token: str = Header(default="")):
    p = _authed_player(pid, x_player_token)
    if not mail.unlocked(p):
        raise HTTPException(
            403, f"Sending mail unlocks at Level {config.MAIL_MIN_LEVEL} — keep questing!")
    try:
        return {"message": mail.send(p, _family_member_or_404(other, p), body.text)}
    except ValueError as e:
        raise HTTPException(409, str(e))


# ─── Parent Zone ─────────────────────────────────────────────────────────────

def _bearer(authorization, token=""):
    if authorization.startswith("Bearer "):
        return authorization[7:]
    return token or ""


def _is_developer(key):
    """The SYNC_TOKEN holder. Unset = open, as it always was: fine for local
    dev and a brand-new deploy, and the README says to set it before sharing."""
    if not config.SYNC_TOKEN:
        return not key
    return bool(key) and hmac.compare_digest(key.encode(), config.SYNC_TOKEN.encode())


def _require_reports_auth(authorization: str, token: str = "", family: str = ""):
    """THE gate for everything parent-only: reports (question text + kids'
    answers), activity, mail, password resets. Returns the caller's SCOPE:

      a family id  — a parent, signed in with their family's parent password.
                     They see that family and nothing else, whatever `family`
                     they ask for.
      None         — the developer (SYNC_TOKEN): every family, or the one
                     named by `family`.

    Every handler behind this gate must pass the scope down to the data it
    reads — returning unscoped data to a parent leaks other families' kids."""
    key = _bearer(authorization, token)
    if _is_developer(key):
        if family:
            if families.get(family) is None:
                raise HTTPException(404, "family not found")
            return family
        return None
    fam = families.family_for_parent_token(key)
    if fam is None:
        raise HTTPException(401, "parent login required")
    return fam["id"]


def _require_developer(authorization: str, token: str = ""):
    if not _is_developer(_bearer(authorization, token)):
        raise HTTPException(401, "developer key required")


class ParentLogin(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=128)


@app.post("/api/v1/families/login")
def parent_login(body: ParentLogin, request: Request):
    """A parent opens their family's Parent Zone: family code + parent
    password -> a parent token (sent back as Authorization: Bearer)."""
    ip = security.client_ip(request)
    security.limiter.check(f"plogin:{ip}", 10, 300)
    fam = _family_by_code(body.code, request)
    security.limiter.check(f"plogin:{ip}:{fam['id']}", 5, 60)
    if not families.check_parent_password(fam, body.password):
        raise HTTPException(401, "wrong parent password")
    return {"token": families.issue_parent_token(fam),
            "family": families.public(fam)}


class ParentGoogle(BaseModel):
    credential: str = Field(min_length=20, max_length=4096)


@app.post("/api/v1/families/google-login",
          dependencies=[Depends(security.rate_limit("google", 30, 3600))])
def parent_google_login(body: ParentGoogle):
    """A parent opens their Parent Zone with Google — no family code, no
    parent password — once their account has been connected from inside the
    Parent Zone. An account connected only to a PLAYER gets nothing here."""
    ident = security.verify_google_credential(body.credential)
    fam = families.family_for_parent_google(ident["sub"])
    if fam is None:
        raise HTTPException(
            404, "That Google account isn't connected to a Parent Zone yet")
    return {"token": families.issue_parent_token(fam),
            "family": families.public(fam)}


def _family_payload(fam):
    return {
        **families.public(fam),
        "has_parent_password": bool(fam.get("parent_hash")),
        # Google accounts that open this Parent Zone (email shown; `sub` is
        # only the handle for removing one).
        "parent_google": fam.get("parent_google", []),
        "parent_email": fam.get("parent_email", ""),
        "players": _roster(fam["id"]),
        # Kids' "ask your adult" requests waiting in the Connect tab.
        "asks_pending": len(connections.asks_for(fam["id"])),
    }


@app.get("/api/v1/family")
def family_info(authorization: str = Header(default=""), family: str = ""):
    """Who the caller is in the Parent Zone, and the family in view.
    `developer` + `families` only appear for the developer key."""
    scope = _require_reports_auth(authorization, "", family)
    developer = _is_developer(_bearer(authorization))
    out = {"developer": developer,
           "family": _family_payload(families.get(scope)) if scope else None}
    if developer:
        families.home_id()  # make sure the home family exists before listing
        counts, waiting = {}, []
        for p in engine.list_players():
            if families.is_unassigned(p):
                waiting.append(p)
                continue
            fid = families.family_of(p)
            counts[fid] = counts.get(fid, 0) + 1
        # Removed from a family and not yet placed in one.
        out["unassigned"] = [
            {"id": p["id"], "name": p["name"],
             "has_secret": bool(p.get("secret_hash")),
             "has_google": bool(p.get("google_sub"))}
            for p in waiting
        ]
        out["families"] = [
            {**families.public(f), "players": counts.get(f["id"], 0),
             "home": f["id"] == families.home_id(),
             "has_parent_password": bool(f.get("parent_hash"))}
            for f in families.all_families()
        ]
    return out


def _scoped_family(authorization, family):
    """The one family a settings change applies to (a parent's own; the
    developer must name one)."""
    scope = _require_reports_auth(authorization, "", family)
    if scope is None:
        raise HTTPException(422, "choose a family first")
    return families.get(scope)


class FamilyName(BaseModel):
    name: str = Field(min_length=1, max_length=40)


@app.post("/api/v1/family/name")
def family_rename(body: FamilyName, authorization: str = Header(default=""),
                  family: str = ""):
    fam = _scoped_family(authorization, family)
    try:
        return _family_payload(families.rename(fam, body.name))
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.post("/api/v1/family/code")
def family_rotate_code(authorization: str = Header(default=""), family: str = ""):
    """New family code. The old one dies at once: signed-out devices need
    the new code; signed-in kids carry on and pick it up automatically."""
    fam = _scoped_family(authorization, family)
    return _family_payload(families.rotate_code(fam))


class ParentPassword(BaseModel):
    password: str = Field(min_length=8, max_length=128)


@app.post("/api/v1/family/password")
def family_set_password(body: ParentPassword,
                        authorization: str = Header(default=""), family: str = ""):
    """Change the parent password. Signs out every parent device, so a
    fresh token comes back for this one."""
    fam = _scoped_family(authorization, family)
    families.set_parent_password(fam, body.password)
    return {"token": families.issue_parent_token(fam)}


# ─── Family connections, photo, contact email ────────────────────────────────

def _connections_payload(fam):
    return {
        "family": {**families.public(fam, with_code=False),
                   "parent_email": fam.get("parent_email", "")},
        "families": connections.overview(fam["id"]),
        "asks": connections.asks_for(fam["id"]),
        "info": connections.INFO,
        "faq_url": mailer.faq_url(),
        "email_ready": mailer.configured(),
    }


@app.get("/api/v1/connections")
def connections_overview(authorization: str = Header(default=""), family: str = ""):
    """The Connect tab: every other family BY NAME ONLY with where things
    stand (invited / invitation received / connected), this family's kids'
    "ask your adult" requests, and what parents are told about connecting."""
    return _connections_payload(_scoped_family(authorization, family))


class FamilyIds(BaseModel):
    family_ids: list[str] = Field(min_length=1, max_length=200)


@app.post("/api/v1/connections/invite")
def connections_invite(body: FamilyIds, authorization: str = Header(default=""),
                       family: str = ""):
    """Invite one, several, or all other families. Nothing opens until the
    other family's parent accepts."""
    fam = _scoped_family(authorization, family)
    result = connections.invite(fam["id"], body.family_ids)
    for other in result["invited"]:
        to = families.get(other)
        if to and to.get("parent_email"):
            mailer.send(to["parent_email"], *mailer.invite_email(fam["name"], to["name"]))
    for other in result["connected"]:
        _notify_accepted(fam, other)
    return _connections_payload(fam)


def _notify_accepted(by_fam, other_fid):
    to = families.get(other_fid)
    if to and to.get("parent_email"):
        mailer.send(to["parent_email"], *mailer.accepted_email(by_fam["name"], to["name"]))


@app.post("/api/v1/connections/accept")
def connections_accept(body: FamilyIds, authorization: str = Header(default=""),
                       family: str = ""):
    """Accept one, several, or all invitations. From here the two families'
    kids can message and call each other — both, always together."""
    fam = _scoped_family(authorization, family)
    for other in connections.accept(fam["id"], body.family_ids):
        _notify_accepted(fam, other)
    return _connections_payload(fam)


@app.post("/api/v1/connections/remove")
def connections_remove(body: FamilyIds, authorization: str = Header(default=""),
                       family: str = ""):
    """Decline an invitation, cancel one, or disconnect. Either family can;
    it takes effect immediately."""
    fam = _scoped_family(authorization, family)
    connections.remove(fam["id"], body.family_ids)
    return _connections_payload(fam)


class AskDismiss(BaseModel):
    id: str = Field(min_length=1, max_length=40)


@app.post("/api/v1/connections/asks/dismiss")
def connections_dismiss_ask(body: AskDismiss, authorization: str = Header(default=""),
                            family: str = ""):
    fam = _scoped_family(authorization, family)
    connections.dismiss_ask(fam["id"], body.id)
    return _connections_payload(fam)


@app.post("/api/v1/family/google",
          dependencies=[Depends(security.rate_limit("google", 30, 3600))])
def family_link_google(body: ParentGoogle, authorization: str = Header(default=""),
                       family: str = ""):
    """Connect a Google account as a parent sign-in. Only from inside the
    Parent Zone — so it takes the parent password (or the developer) once."""
    fam = _scoped_family(authorization, family)
    ident = security.verify_google_credential(body.credential)
    try:
        families.link_parent_google(fam, ident)
    except ValueError as e:
        raise HTTPException(409, str(e))
    return _family_payload(fam)


class ParentGoogleRemove(BaseModel):
    sub: str = Field(min_length=1, max_length=64)


@app.post("/api/v1/family/google/remove")
def family_unlink_google(body: ParentGoogleRemove,
                         authorization: str = Header(default=""), family: str = ""):
    """Disconnect a parent's Google account. Every parent device is signed
    out, so this one gets a fresh token back (for a parent)."""
    fam = _scoped_family(authorization, family)
    families.unlink_parent_google(fam, body.sub)
    return {"token": families.issue_parent_token(fam), "family": _family_payload(fam)}


class ParentEmail(BaseModel):
    email: str = Field(default="", max_length=254)


@app.post("/api/v1/family/email")
def family_set_email(body: ParentEmail, authorization: str = Header(default=""),
                     family: str = ""):
    """Optional parent contact email (blank clears it) — where invitations
    are sent once outgoing email is switched on."""
    fam = _scoped_family(authorization, family)
    email = body.email.strip()
    if email and not mailer.valid_email(email):
        raise HTTPException(422, "that doesn't look like an email address")
    families.set_parent_email(fam, email)
    return _family_payload(fam)


class PhotoBody(BaseModel):
    # A data: URL. The browser has already shrunk the picture, so the person
    # choosing it never meets a size limit.
    data_url: str = Field(min_length=30, max_length=connections.PHOTO_MAX_BYTES * 2)


@app.put("/api/v1/family/photo")
def family_set_photo(body: PhotoBody, authorization: str = Header(default=""),
                     family: str = ""):
    fam = _scoped_family(authorization, family)
    try:
        head, b64 = body.data_url.split(",", 1)
        if not head.startswith("data:") or not head.endswith(";base64"):
            raise ValueError
        mime = head[5:-7].lower()
        data = base64.b64decode(b64, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, "that photo couldn't be read — try another one")
    try:
        connections.set_photo(fam, mime, data)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return _family_payload(fam)


@app.delete("/api/v1/family/photo")
def family_clear_photo(authorization: str = Header(default=""), family: str = ""):
    fam = _scoped_family(authorization, family)
    connections.clear_photo(fam)
    return _family_payload(fam)


@app.get("/api/v1/families/{fid}/photo")
def family_photo(fid: str, request: Request, code: str = "",
                 authorization: str = Header(default=""),
                 x_player_token: str = Header(default="")):
    """A family's photo, for the family itself and for families it has an
    invitation or connection with — never for everyone. Three ways in: the
    family code (the login screen, own family only), a player token, or a
    Parent Zone login."""
    viewer = None
    if code:
        viewer = _family_by_code(code, request)["id"]
    elif x_player_token:
        viewer = families.family_of(_token_player(x_player_token))
    else:
        scope = _require_reports_auth(authorization)
        viewer = scope if scope is not None else fid  # the developer sees all
    if not connections.may_see_photo(viewer, fid):
        raise HTTPException(404, "no photo")
    photo = connections.get_photo(fid)
    if photo is None:
        raise HTTPException(404, "no photo")
    return Response(content=photo[1], media_type=photo[0],
                    headers={"Cache-Control": "private, max-age=3600"})


@app.post("/api/v1/families", status_code=201)
def family_create(body: FamilyName, authorization: str = Header(default="")):
    """Developer only: invite a family. Returns its code and a one-time
    parent password to hand over (the parent changes it after logging in)."""
    _require_developer(authorization)
    try:
        fam, password = families.create(body.name)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return {"family": _family_payload(fam), "parent_password": password}


@app.post("/api/v1/families/{fid}/password/reset")
def family_reset_password(fid: str, authorization: str = Header(default="")):
    """Developer only: a parent forgot their password (or the home family
    never had one) — mint a new one-time password."""
    _require_developer(authorization)
    fam = families.get(fid)
    if fam is None:
        raise HTTPException(404, "family not found")
    return {"parent_password": families.reset_parent_password(fam)}


class MoveBody(BaseModel):
    # None / "" = take the player out of their family without placing them.
    family_id: Optional[str] = Field(default=None, max_length=40)


@app.post("/api/v1/players/{pid}/family")
def move_player(pid: str, body: MoveBody, authorization: str = Header(default="")):
    """Developer only: re-home a player into another family, or — with no
    family_id — remove them from their family to wait, on their own and
    invisible to everyone, until they're placed."""
    _require_developer(authorization)
    p = _player_or_404(pid)
    if not body.family_id:
        engine.move_player(p, None)
        return {"ok": True}
    if families.get(body.family_id) is None:
        raise HTTPException(404, "family not found")
    if engine.name_taken(p.get("name", ""), body.family_id, except_pid=pid):
        raise HTTPException(409, "that family already has a player with this name")
    engine.move_player(p, body.family_id)
    return {"ok": True}


@app.get("/api/v1/dev/guide")
def dev_guide(authorization: str = Header(default="")):
    """Developer only: the how-tos / FAQ / testing notes for the Guide tab,
    plus a live read of the settings those notes keep telling you to check
    (booleans only — never a secret's value)."""
    _require_developer(authorization)
    return {
        "status": {
            "commit": os.getenv("RENDER_GIT_COMMIT", "dev")[:7],
            "sync_token_set": bool(config.SYNC_TOKEN),
            "google_signin": bool(config.GOOGLE_CLIENT_ID),
            "ai_key_set": bool(os.getenv("MINIMAX_API_KEY")),
            "database": "Postgres" if storage.DATABASE_URL else "local SQLite",
            "cors_locked": bool(_origins),
            "email_ready": mailer.configured(),
            "app_url": mailer.app_url(),
            "families": len(families.all_families()),
            "players": len(engine.list_players()),
        },
        "sections": guide.GUIDE,
        # RELEASE_NOTES.md (public), rendered and escaped server-side.
        "release_notes_html": guide.release_notes_html(),
    }


@app.get("/api/v1/reports")
def list_reports(authorization: str = Header(default=""), token: str = "",
                 family: str = ""):
    """Parent view: flagged questions and lockouts from their family."""
    scope = _require_reports_auth(authorization, token, family)
    return engine.get_reports(scope)


@app.get("/api/v1/mail")
def all_mail(authorization: str = Header(default=""), token: str = "",
             family: str = ""):
    """Parent view: every Family Mail conversation in their family. Same
    gate as reports and activity — it's the kids' private messages."""
    scope = _require_reports_auth(authorization, token, family)
    return mail.all_threads(scope)


@app.get("/api/v1/activity")
def activity(authorization: str = Header(default=""), token: str = "",
             days: int = 14, family: str = ""):
    """Parent view: who signed in when, what they did, when they left.
    Same gate as reports — it's a window on the kids' sessions."""
    scope = _require_reports_auth(authorization, token, family)
    return engine.activity_overview(max(1, min(days, 90)), scope)


@app.delete("/api/v1/reports")
def clear_reports(authorization: str = Header(default=""), token: str = "",
                  family: str = ""):
    scope = _require_reports_auth(authorization, token, family)
    engine.clear_reports(scope)
    return {"ok": True}


class UnblockBody(BaseModel):
    id: str = Field(min_length=1, max_length=64)


@app.post("/api/v1/questions/unblock")
def unblock_question(body: UnblockBody, authorization: str = Header(default=""),
                     token: str = "", family: str = ""):
    """Parent review outcome: the question was actually fine — put it back
    into everyone's rotation. The blocklist is global, so a parent can only
    restore a question their own family pulled."""
    scope = _require_reports_auth(authorization, token, family)
    if scope is not None and not engine.family_reported(scope, body.id):
        raise HTTPException(404, "no report from your family for that question")
    return {"ok": True, "unblocked": engine.unblock_question(body.id)}


# ─── CLI sync (the contract documented in quest/sync.py) ─────────────────────

@app.post("/api/v1/progress")
def cli_progress(payload: dict = Body(...), authorization: str = Header(default="")):
    if config.SYNC_TOKEN and not _is_developer(_bearer(authorization)):
        raise HTTPException(401, "bad or missing sync token")
    profile = payload.get("profile") or {}
    try:
        engine.ingest_cli_progress(profile, payload.get("session"))
    except ValueError as e:
        raise HTTPException(422, str(e))
    return {"ok": True}
