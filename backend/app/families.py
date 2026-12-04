"""Families: the boundary between households sharing one deployment.

Everything a kid can SEE about other players — the login roster, the
leaderboard, Family Mail, the Family Phone — and everything a parent can see
in the Parent Zone is scoped to one family. The question bank, the blocklist
and cached books stay global on purpose: they get better the more families
use them.

Two secrets per family, both changeable from the Parent Zone:
  family code      e.g. OTTER-MAPLE-482. Typed once per device; it reveals
                   the family's roster of names (which is pre-auth by
                   necessity) and lets a new player join. Rotating it cuts
                   off every signed-out device.
  parent password  opens that family's Parent Zone. Logging in issues an
                   opaque parent token (Authorization: Bearer ...).

Families are created by the developer (the SYNC_TOKEN holder), not by open
sign-up — every family's kids spend the deployment's AI credits.

The HOME family holds every player that predates families, plus anything
the CLI syncs. A player record without a family_id IS a home-family player
(see family_of), so there is no migration window where someone is
unscoped.

Keys in the kv store:
  family:{fid}        -> {id, name, code, parent_hash, parent_gen, created_at}
  familycode:{CODE}   -> fid (the lookup index for the code)
  meta:home_family    -> fid of the home family
  ptoken:{sha256}     -> {fid, gen} parent token, stored hashed
"""
import hashlib
import secrets
import threading
import uuid
from datetime import datetime, timezone

from . import security, storage

HOME_KEY = "meta:home_family"

_WORDS = (
    "OTTER MAPLE RIVER COMET TIGER PANDA CEDAR EMBER FALCON GLACIER HARBOR "
    "ISLAND JUNIPER KOALA LANTERN MEADOW NEBULA ORCHID PEBBLE QUARTZ RAVEN "
    "SUMMIT TUNDRA VIOLET WILLOW YONDER ZEPHYR ACORN BADGER CANYON DOLPHIN "
    "FERN GECKO HERON IVY JAGUAR KESTREL LAGOON MARBLE NIMBUS OPAL PRAIRIE "
    "ROCKET SPRUCE THUNDER UMBER VALLEY WALRUS BEACON CORAL DRIFT FLINT "
    "GROVE HAZEL LUNAR MOSS NORTH PINE REEF STORM TRAIL"
).split()

_lock = threading.Lock()
_cache = {}      # fid -> family record (single uvicorn process; write-through)
_home_id = None


def _key(fid):
    return f"family:{fid}"


def _code_key(code):
    return f"familycode:{code}"


def _ptoken_key(token):
    return "ptoken:" + hashlib.sha256(token.encode("utf-8")).hexdigest()


def normalize_code(code):
    """Kids type these: forgive case, spaces, and missing dashes."""
    return "-".join(
        part for part in
        "".join(ch if ch.isalnum() else " " for ch in str(code or "").upper()).split()
    )[:40]


def _new_code():
    while True:
        code = "-".join([secrets.choice(_WORDS), secrets.choice(_WORDS),
                         f"{secrets.randbelow(1000):03d}"])
        if storage.get_json(_code_key(code)) is None:
            return code


def _save(fam):
    storage.set_json(_key(fam["id"]), fam)
    _cache[fam["id"]] = fam


def get(fid):
    if not fid:
        return None
    fam = _cache.get(fid)
    if fam is None:
        fam = storage.get_json(_key(fid))
        if fam:
            _cache[fid] = fam
    return fam


def by_code(code):
    """The family for a code, or None. The index is checked against the
    record so a rotated-away code never resolves."""
    code = normalize_code(code)
    if not code:
        return None
    fam = get(storage.get_json(_code_key(code)))
    if fam is None or fam.get("code") != code or fam.get("music"):
        return None
    return fam


def create(name):
    """New family with a fresh code and a one-time parent password. Returns
    (family, password) — the password is shown once and never stored."""
    fam = {
        "id": uuid.uuid4().hex[:12],
        "name": clean_name(name),
        "code": _new_code(),
        "parent_gen": 0,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    password = _temp_password()
    fam["parent_hash"] = security.hash_secret(password)
    _save(fam)
    storage.set_json(_code_key(fam["code"]), fam["id"])
    return fam, password


def clean_name(name):
    name = " ".join(str(name or "").split())[:40]
    if not name:
        raise ValueError("a family needs a name")
    return name


def _temp_password():
    return "-".join([secrets.choice(_WORDS).lower(), secrets.choice(_WORDS).lower(),
                     f"{secrets.randbelow(10000):04d}"])


def home_id():
    """The home family's id, creating the family on first use. Its parent
    password starts unset — only the developer key opens it until one is
    set from the Parent Zone."""
    global _home_id
    if _home_id:
        return _home_id
    with _lock:
        if _home_id:
            return _home_id
        fid = storage.get_json(HOME_KEY)
        if not fid or storage.get_json(_key(fid)) is None:
            fam = {
                "id": uuid.uuid4().hex[:12],
                "name": "Home family",
                "code": _new_code(),
                "parent_gen": 0,
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            _save(fam)
            storage.set_json(_code_key(fam["code"]), fam["id"])
            storage.set_json(HOME_KEY, fam["id"])
            fid = fam["id"]
        _home_id = fid
        return fid


UNASSIGNED = "unassigned"


def is_unassigned(player):
    return player.get("family_id") == UNASSIGNED


# ─── The music class ─────────────────────────────────────────────────────────
# Students who arrive through the music page (/music, Google sign-in only)
# live in one automatic family, so their teacher — the developer — can see
# the class in the Parent Zone. It is NOT a family in the social sense: its
# players are `music_only` and the API refuses them everything but music
# lessons, so classmates never see each other. It has no usable family code
# and never appears in other families' Connect lists.

MUSIC_KEY = "meta:music_family"
_music_id = None


def music_id():
    global _music_id
    if _music_id:
        return _music_id
    with _lock:
        if _music_id:
            return _music_id
        fid = storage.get_json(MUSIC_KEY)
        if not fid or storage.get_json(_key(fid)) is None:
            fam = {
                "id": uuid.uuid4().hex[:12],
                "name": "Music students",
                "music": True,
                "code": _new_code(),  # kept for shape; by_code never resolves it
                "parent_gen": 0,
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            _save(fam)
            storage.set_json(MUSIC_KEY, fam["id"])
            fid = fam["id"]
        _music_id = fid
        return fid


def is_music(fid):
    fam = get(fid)
    return bool(fam and fam.get("music"))


def family_of(player):
    """A player's family id. Records that predate families (and CLI imports)
    carry none and belong to the home family.

    A player the developer has REMOVED from a family (waiting to be placed
    in the right one) is a family of one: the id is unique to them and
    matches no family record, so every family-scoped surface — roster,
    leaderboard, mail, phone, a parent's view — shows them nobody and shows
    nobody them. Unassigned players never share a holding pen."""
    fid = player.get("family_id")
    if fid == UNASSIGNED:
        return f"solo:{player['id']}"
    return fid or home_id()


def all_families():
    out = [f for f in (storage.get_json(k) for k in storage.store.keys("family:")) if f]
    out.sort(key=lambda f: f.get("created_at", ""))
    return out


def rename(fam, name):
    fam["name"] = clean_name(name)
    _save(fam)
    return fam


def rotate_code(fam):
    """New family code; the old one stops working immediately. Signed-in
    devices pick the new code up from their next player fetch."""
    old = fam.get("code")
    fam["code"] = _new_code()
    _save(fam)
    storage.set_json(_code_key(fam["code"]), fam["id"])
    if old:
        storage.store.delete(_code_key(old))
    return fam


# ─── Parent login ────────────────────────────────────────────────────────────

def set_parent_email(fam, email):
    """Optional contact address for a parent — where invitations from other
    families are emailed once outgoing email is configured. Blank clears it."""
    email = str(email or "").strip()[:254]
    if email:
        fam["parent_email"] = email
    else:
        fam.pop("parent_email", None)
    _save(fam)


def set_parent_password(fam, password):
    """Set/change the parent password, signing out every parent device."""
    fam["parent_hash"] = security.hash_secret(password)
    fam["parent_gen"] = fam.get("parent_gen", 0) + 1
    _save(fam)


def reset_parent_password(fam):
    """Developer-side reset: a fresh one-time password to hand to the parent."""
    password = _temp_password()
    set_parent_password(fam, password)
    return password


# ─── Parent sign-in with Google ──────────────────────────────────────────────
# A parent who has signed in once with the family code + parent password can
# connect their Google account; after that, one tap opens their Parent Zone —
# no code, no password. Several parents can each connect their own account.
# The parent password stays as the way back in if Google access is lost.
# (Separate from a PLAYER's Google link: connecting a kid's account to their
# player never opens the Parent Zone.)

PARENT_GOOGLE_MAX = 6


def _pgoogle_key(sub):
    return f"pgoogle:{sub}"


def family_for_parent_google(sub):
    """The family this Google account opens the Parent Zone of, or None. The
    index is checked against the family record, so a removed account never
    gets in."""
    fam = get(storage.get_json(_pgoogle_key(sub)))
    if fam is None or not any(g["sub"] == sub for g in fam.get("parent_google", [])):
        return None
    return fam


def link_parent_google(fam, ident):
    sub = ident["sub"]
    other = family_for_parent_google(sub)
    if other and other["id"] != fam["id"]:
        raise ValueError("that Google account already opens another family's Parent Zone")
    linked = fam.setdefault("parent_google", [])
    if not any(g["sub"] == sub for g in linked):
        if len(linked) >= PARENT_GOOGLE_MAX:
            raise ValueError("that's the most Google accounts one family can connect")
        linked.append({"sub": sub, "email": ident.get("email", "")})
    _save(fam)
    storage.set_json(_pgoogle_key(sub), fam["id"])
    return fam


def unlink_parent_google(fam, sub):
    """Remove a parent's Google account. Signs every parent device out, so a
    removed account's open session ends too."""
    before = fam.get("parent_google", [])
    fam["parent_google"] = [g for g in before if g["sub"] != sub]
    if len(fam["parent_google"]) != len(before):
        fam["parent_gen"] = fam.get("parent_gen", 0) + 1
        storage.store.delete(_pgoogle_key(sub))
    _save(fam)
    return fam


def check_parent_password(fam, password):
    return bool(fam.get("parent_hash")) and \
        security.verify_secret(password, fam["parent_hash"])


# A Parent Zone sign-in is short-lived. The app signs a parent out after 15
# idle minutes (frontend, Admin.jsx); this is the hard stop behind that — a
# token is refused once it is this old, however it was kept.
PARENT_TOKEN_HOURS = 12


def issue_parent_token(fam):
    token = security.new_token()
    storage.set_json(_ptoken_key(token), {
        "fid": fam["id"], "gen": fam.get("parent_gen", 0),
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    return token


def family_for_parent_token(token):
    if not token:
        return None
    rec = storage.get_json(_ptoken_key(token))
    if not rec:
        return None
    try:
        age = datetime.now(timezone.utc) - datetime.fromisoformat(rec["at"])
    except (KeyError, ValueError):
        age = None  # issued before tokens were dated: treat as expired
    if age is None or age.total_seconds() > PARENT_TOKEN_HOURS * 3600:
        storage.store.delete(_ptoken_key(token))
        return None
    fam = get(rec.get("fid"))
    if fam is None or rec.get("gen") != fam.get("parent_gen", 0):
        return None
    return fam


def public(fam, with_code=True):
    out = {"id": fam["id"], "name": fam["name"],
           # photo_ts doubles as a cache-buster for the photo URL.
           "photo_ts": fam.get("photo_ts")}
    if with_code:
        out["code"] = fam["code"]
    return out
