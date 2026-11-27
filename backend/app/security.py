"""Rate limiting + player secrets (password hashing, auth tokens) + the
"Sign in with Google" ID-token check.

Stdlib for everything but Google — PBKDF2 for the kids' secret passwords,
an in-memory sliding-window rate limiter (fine on a single free-tier
instance), and opaque bearer tokens stored hashed in the kv store. Google
ID tokens are verified with google-auth (signature against Google's
published certs, audience = our client ID, expiry, issuer).
"""
import hashlib
import hmac
import secrets
import threading
import time
from collections import deque

from fastapi import HTTPException, Request

from quest import config


# ─── Rate limiting ───────────────────────────────────────────────────────────

class RateLimiter:
    """Sliding-window counter per key. In-memory: resets on restart, which is
    acceptable — its job is stopping bursts (password guessing, MiniMax cost
    abuse), not perfect accounting."""

    def __init__(self):
        self._hits = {}
        self._lock = threading.Lock()

    def check(self, key, limit, window_seconds):
        now = time.time()
        with self._lock:
            dq = self._hits.setdefault(key, deque())
            while dq and dq[0] <= now - window_seconds:
                dq.popleft()
            if len(dq) >= limit:
                raise HTTPException(
                    429, "Too many requests — take a breath and try again in a minute."
                )
            dq.append(now)
            if len(self._hits) > 5000:  # opportunistic cleanup of stale keys
                for k in [k for k, d in self._hits.items() if not d][:2500]:
                    self._hits.pop(k, None)


limiter = RateLimiter()


def client_ip(request: Request):
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:  # Render terminates TLS in front of us; first hop is the client
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(name, limit, window_seconds):
    """FastAPI dependency: per-IP limit for one endpoint family."""

    def dep(request: Request):
        limiter.check(f"{name}:{client_ip(request)}", limit, window_seconds)

    return dep


# ─── Secret passwords ────────────────────────────────────────────────────────

_ITERATIONS = 120_000


def hash_secret(secret, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", secret.encode("utf-8"), bytes.fromhex(salt), _ITERATIONS
    ).hex()
    return f"{salt}${digest}"


def verify_secret(secret, stored):
    try:
        salt, digest = (stored or "").split("$", 1)
        calc = hashlib.pbkdf2_hmac(
            "sha256", secret.encode("utf-8"), bytes.fromhex(salt), _ITERATIONS
        ).hex()
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(calc, digest)


# ─── Auth tokens ─────────────────────────────────────────────────────────────

def new_token():
    return secrets.token_urlsafe(32)


def token_key(token):
    """Tokens are stored hashed, so a database leak doesn't leak logins."""
    return "token:" + hashlib.sha256(token.encode("utf-8")).hexdigest()


# ─── Sign in with Google ─────────────────────────────────────────────────────

_google_request = None


def verify_google_credential(credential):
    """Verify a Google Identity Services ID token (the `credential` the GIS
    button hands the browser) and return the identity we keep:
    {sub, email, name}. `sub` is Google's stable per-account id — the email
    can change, so links are keyed on sub.

    503 when the server has no GOOGLE_CLIENT_ID (the button is hidden in
    that case, so this only fires for hand-rolled requests); 401 for any
    token that fails verification."""
    global _google_request
    if not config.GOOGLE_CLIENT_ID:
        raise HTTPException(503, "Google sign-in isn't set up on this server")
    try:
        # Imported lazily: the CLI never needs google-auth, and boot stays fast.
        from google.auth.transport import requests as google_requests
        from google.oauth2 import id_token
    except ImportError:
        raise HTTPException(503, "Google sign-in needs the google-auth package")
    if _google_request is None:
        # One session for cert fetches — keeps the TLS connection to Google warm.
        _google_request = google_requests.Request()
    try:
        claims = id_token.verify_oauth2_token(
            credential, _google_request, config.GOOGLE_CLIENT_ID
        )
    except ValueError:
        # Bad signature, wrong audience, expired, or wrong issuer.
        raise HTTPException(401, "That Google sign-in didn't check out — try again")
    except Exception:
        raise HTTPException(502, "Couldn't reach Google to check the sign-in")
    if not claims.get("sub"):
        raise HTTPException(401, "That Google sign-in didn't check out — try again")
    if claims.get("email") and not claims.get("email_verified", False):
        raise HTTPException(401, "That Google account's email isn't verified")
    return {
        "sub": str(claims["sub"]),
        "email": str(claims.get("email", ""))[:120],
        # given_name is the friendlier default for a kid's player name.
        "name": str(claims.get("given_name") or claims.get("name") or "")[:40],
    }
