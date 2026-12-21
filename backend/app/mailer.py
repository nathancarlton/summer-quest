"""Outgoing email — ready, but OFF until it's configured.

The app sends nothing unless RESEND_API_KEY and EMAIL_FROM are both set on
the server. With them set, a parent who has saved a contact email on their
family gets an email when another family invites them to connect (and when
an invitation they sent is accepted).

Provider: Resend (https://resend.com) — a plain HTTPS API, no mail server to
run. Its free tier is ample for a few families; check the current numbers
when signing up. It requires a domain you own, verified with DNS records,
before it will send to anyone but yourself: that DNS step is the part to do
at a computer. Setup steps are in the developer Guide tab.

Env vars:
  RESEND_API_KEY   the API key from Resend
  EMAIL_FROM       e.g. "Summer Quest <hello@yourdomain.com>" — on the
                   verified domain
  PUBLIC_APP_URL   where the web app lives, for links in emails
                   (else the first CORS origin)

Sending never blocks or breaks a request: it runs on a background thread and
failures are only logged.
"""
import html
import logging
import os
import re
import threading

import requests

from . import connections

log = logging.getLogger("summer-quest.mail")

RESEND_URL = "https://api.resend.com/emails"
_EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")


def configured():
    return bool(os.getenv("RESEND_API_KEY") and os.getenv("EMAIL_FROM"))


def valid_email(addr):
    return bool(_EMAIL_RE.match(addr or ""))


def app_url():
    url = os.getenv("PUBLIC_APP_URL", "").strip()
    if not url:
        url = next((o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",")
                    if o.strip().startswith("https://")), "")
    return url.rstrip("/")


def faq_url():
    base = app_url()
    return f"{base}/faq.html" if base else "/faq.html"


def _post(to, subject, html_body, text_body):
    resp = requests.post(
        RESEND_URL,
        headers={"Authorization": f"Bearer {os.getenv('RESEND_API_KEY')}"},
        json={"from": os.getenv("EMAIL_FROM"), "to": [to], "subject": subject,
              "html": html_body, "text": text_body},
        timeout=15,
    )
    resp.raise_for_status()


def send(to, subject, html_body, text_body):
    """Queue one email. Returns True if it was handed off, False when email
    is off or the address is unusable. Never raises."""
    if not configured() or not valid_email(to):
        return False

    def run():
        try:
            _post(to, subject, html_body, text_body)
        except Exception as e:  # never let mail trouble reach a request
            log.warning("email to a parent failed: %s", e)

    threading.Thread(target=run, daemon=True).start()
    return True


# ─── Templates ───────────────────────────────────────────────────────────────

def _wrap(title, paragraphs, bullets_title="", bullets=(), closing=()):
    e = html.escape
    parts = [f"<h2 style='margin:0 0 12px'>{e(title)}</h2>"]
    parts += [f"<p>{e(p)}</p>" for p in paragraphs]
    if bullets:
        parts.append(f"<p><strong>{e(bullets_title)}</strong></p><ul>"
                     + "".join(f"<li>{e(b)}</li>" for b in bullets) + "</ul>")
    parts += [f"<p>{p}</p>" for p in closing]  # closing lines are trusted HTML
    body = "".join(parts)
    return ("<div style=\"font:16px/1.5 -apple-system,'Segoe UI',Helvetica,Arial,"
            "sans-serif;color:#1f1b2e;max-width:560px\">" + body + "</div>")


def invite_email(from_family, to_family):
    """(subject, html, text) for 'another family invited you to connect'."""
    info = connections.INFO
    faq, app = faq_url(), app_url()
    subject = f"{from_family} would like to connect on Summer Quest"
    intro = [
        f"Hello {to_family} —",
        f"{from_family} has invited your family to connect on Summer Quest.",
        info["connecting"],
        "Nothing happens until you say yes. To accept or decline, open "
        "Summer Quest, tap Parent zone, sign in, and choose the Connect tab.",
        info["what"],
    ]
    link = lambda url, label: (f"<a href=\"{html.escape(url, quote=True)}\">"
                               f"{html.escape(label)}</a>")
    closing = []
    if app:
        closing.append(link(app, "Open Summer Quest"))
    closing.append("Questions? " + link(faq, "Read the parents' FAQ") + ".")
    html_body = (
        _wrap(subject, intro, "What's in the game", info["features"])
        + _wrap("", [], "Safety and privacy", info["safety"], closing)
    )
    text = "\n\n".join(
        intro
        + ["What's in the game:\n" + "\n".join(f"- {f}" for f in info["features"])]
        + ["Safety and privacy:\n" + "\n".join(f"- {s}" for s in info["safety"])]
        + ([f"Open Summer Quest: {app}"] if app else [])
        + [f"Parents' FAQ: {faq}"]
    )
    return subject, html_body, text


def ask_email(family_name, kid_name, note):
    """(subject, html, text) for 'your kid asked to connect with a friend'.
    Goes only to the kid's own family. The kid's note is quoted as text."""
    faq, app = faq_url(), app_url()
    subject = f"{kid_name} would like to connect with a friend on Summer Quest"
    lines = [
        f"Hello {family_name} —",
        f"{kid_name} tapped “Ask your adult” in Summer Quest and wrote: “{note}”",
        "Kids can't connect families themselves — only a parent can, and "
        "only with the other family's parent agreeing too. If you know the "
        "family, open Summer Quest, tap Parent zone, sign in, and use the "
        "Connect tab to invite them. If not, there's nothing you need to do; "
        "the request simply waits there until you dismiss it.",
        "A kid can ask once a day.",
    ]
    link = lambda url, label: (f"<a href=\"{html.escape(url, quote=True)}\">"
                               f"{html.escape(label)}</a>")
    closing = []
    if app:
        closing.append(link(app, "Open Summer Quest"))
    closing.append("Questions? " + link(faq, "Read the parents' FAQ") + ".")
    text = "\n\n".join(lines + ([f"Open Summer Quest: {app}"] if app else [])
                        + [f"Parents' FAQ: {faq}"])
    return subject, _wrap(subject, lines, closing=closing), text


def accepted_email(by_family, to_family):
    subject = f"{by_family} accepted your Summer Quest invitation"
    lines = [
        f"Hello {to_family} —",
        f"{by_family} accepted your invitation. Your kids can now message "
        "and call each other inside Summer Quest.",
        "You can read your own kids' conversations, or disconnect at any "
        "time, from the Connect tab in your Parent Zone.",
    ]
    faq = faq_url()
    closing = [f"<a href=\"{html.escape(faq, quote=True)}\">Parents' FAQ</a>"]
    return subject, _wrap(subject, lines, closing=closing), \
        "\n\n".join(lines + [f"Parents' FAQ: {faq}"])
