# 🗺️ Summer Quest

A daily 15–30 minute learning game for incoming 6th graders, aligned to Minnesota MCA skills. Weighted toward **language arts** (70%) with hard **math challenges** (30%). Questions are generated fresh every day by **MiniMax**, with an offline question pack as fallback.

Comes in two forms that share the same game engine:

- **CLI** (`quest/`) — the original terminal game, one profile per machine
- **Web** — a React frontend (`frontend/`, deploy to **Vercel**) talking to a FastAPI backend (`backend/`, deploy to **Render**, with **Supabase** Postgres for storage), with multiple player profiles per device and the MiniMax key kept server-side

## Features

- **AI-generated daily quests** — vocabulary, grammar, reading comprehension (with passages), figurative language, writing mechanics, and multi-step math word problems
- **Adaptive** — tracks per-category accuracy and tells the AI to emphasize weak areas; a challenge level (1–5) rises when a kid scores 90%+ and eases when they score 50% or below, keeping sessions in the productive ~7–8/10 zone
- **Subtopic balancing** — categories in `config.SUBTOPICS` rotate evenly through their concepts *per learner*: figurative language cycles all seven devices (simile, metaphor, personification, hyperbole, idiom, onomatopoeia, alliteration) instead of collapsing onto simile/metaphor, and math cycles ratios, rates, percentages, mean, median, mode, range, percentile, pre-algebra, and multi-step logic. The profile tracks per-subtopic exposure; generation prompts and bank sampling both lead with what that learner has practiced least
- **Personalized, privately** — favorites (color, dream destination, instrument, sport, song, weather, animal, food) get woven into questions; each badge earned unlocks a bonus prompt to add or refresh one. The catalog is deliberately impersonal — things, places, weather; never names of people — so profiles don't collect identifying details
- **AI-graded written answers** — short-answer questions get generous, encouraging feedback
- **Challenges & reports** — a learner who disputes a ruling can hit "⚖️ Challenge it" for an independent AI re-evaluation, or report any question to the game developers (see [Question quality](#question-quality-verification-before-a-learner-ever-sees-it) below)
- **Gamification** — XP, 10 named levels, daily streaks with bonus XP, unlockable badges, a 1.5× **mini-boss** halfway through, and a double-XP **boss battle** at the end of each session (with a hype-building intro that recaps the run before the final showdown)
- **Pausable, not quittable (web)** — ⏸ Pause in any quest, expedition or chapter quiz goes back to camp with every answer saved; the home button resumes at the same question. **Timed & rage-quit-proof** — 120 seconds per question (`QUESTION_SECONDS`; 10 × 120s ≈ a 20-minute session ceiling) with a countdown and auto-timeout; sessions live server-side, so closing the browser mid-game changes nothing — the home screen offers exactly one button, "Finish your quest!", resuming at the first unanswered question with all previous answers locked in. No restart path exists, and expeditions can't be used as an escape hatch either
- **Expeditions** 🧭 — trivia side-quests across six worlds (Science Lab, Wild World, Body & Food, Money Matters, We the People, Map Masters) earning **Sparks ⚡** and collectible **stickers** — a separate economy from XP. AI-generated after the daily-quest pool fills, with a curated offline trivia bank so they always start instantly; safety topics are framed as safety knowledge, never instructions
- **Reading Room** 📖 — eight public-domain classics (Treasure Island, The Call of the Wild, The Wonderful Wizard of Oz, Alice in Wonderland, Tarzan of the Apes, The Adventures of Sherlock Holmes, and both Verne voyages) served chapter by chapter with per-kid progress. Opening a chapter starts brewing a 3-question AI comprehension quiz about *that exact chapter* — finish reading, take the quiz, earn regular XP (which also feeds the reading-category stats). Texts fetch once from Project Gutenberg and cache in the database; one quiz per chapter is shared family-wide. Reading pays nothing by itself — the quiz is the XP gate, so clicking "next" through a book earns zero
- **Question quality pipeline** — generated questions pass a confused-explanation filter and an **adversarial answer-key audit** (an independent AI pass re-solves every multiple-choice question) before earning a `verified` flag; the serve gate refuses to hand a learner anything unverified. If a bad one still slips through, the challenge button catches it and auto-reports it
- **Learning Chemistry** 🧪 — a second fixed curriculum (`quest/chemistry.py`, six lessons on matter, atoms and reactions) plus **Element Drills**: three flash-card games on the periodic table (draw lines from names to symbol tiles, name the symbol, pick or type the symbol), scored by speed Kahoot-style and meant to be replayed for a personal best (`backend/app/elements.py`)
- **Learning Music** 🎵 — a fixed, hand-written curriculum served five multiple-choice questions at a time; the fifth is always a boss. After each five the learner chooses to keep going or head home. 4 of 5 moves on; each question pays XP once. Starts with "Musical terms & definitions" (15 questions, `quest/music.py`)
- **Music students' page** 🎓 — `/music`: a separate entry for a music class. Google sign-in only; a new account becomes a *music-only* student who goes straight to lesson 1, then a list of all lessons. Lessons open in order on completion (any score) and can be retaken. Music-only accounts are refused everything but music lessons. Optional `MUSIC_ALLOWED_DOMAINS` limits sign-up to a school's domain
- **Typing Practice** ⌨️ — nine very basic two-handed typing drills (home row first, an on-screen keyboard coloured by hand, a finger hint for every key). Passing one earns **+30 seconds on the next 10 questions** — for kids who run out the clock typing, not thinking. Tops up to 10, never stacks
- **Connected families** 🤝 — two families' kids can message and call each other once one parent invites and the other accepts (multi-select both ways; either can disconnect). Nothing else is shared. Kids get an "Ask your adult" button, usable once a day. Parents can add a **family photo** (camera roll or camera; shrunk in the browser) and an optional contact email
- **Two leaderboard rankings** — by XP (how much you've played) or by accuracy (how often you're right: 9/10 ties with 900/1000; needs 10 answers). Connected families' kids appear on each other's board
- **Family leaderboard** — everyone ranked by XP with levels, streaks, badges, and Sparks
- **Post-quest standings** — every results screen ends with a compare-and-contrast moment: your rank, the real XP gap to the player just ahead (and behind), and who leads the board
- **Combine-profiles offer** — a parent can queue a `merge_offer` on a player record (`{source_pid, bonus_xp}`); after their next quest — right below the standings — the kid sees an honest pitch to fold an old profile into this one (its real XP, a reunion bonus, the level they'd land on). Accepting merges XP, stats, badges, mastery, stickers, and history, then retires the old profile
- **Family Phone** 📞 — a progress reward at Level 5: free-form voice calls between family players, about anything at all. WebRTC peer-to-peer audio (never touches the server); the backend only runs a WebSocket switchboard relaying ring/accept/decline between logged-in, unlocked players
- **Messages** 💬 — short private notes between players that wait in a mailbox until read: the asynchronous sibling of the phone. Anyone can read what they're sent; *sending* is a progress reward unlocked at Level 3 (`MAIL_MIN_LEVEL`). Threads are capped at 300 messages, 500 characters each; every send lands in the parent activity trail, and the Parent Zone's **Mail** tab shows every conversation — it's a kids' app, and the privacy page says so
- **Sounds & music** 🔊 — a small audio engine (`frontend/src/audio.js`) with named cues for answers, the clock, the boss, badges, level-ups, messages and calls, plus looping background music per screen. Every file is optional: drop MP3s with the documented names into `frontend/public/audio/` (see the README there for the full list and format specs) and they play on the next deploy; a build-time manifest means nothing is ever requested that isn't there. A 🔊 button on the home screen cycles sound on → effects only → muted, remembered per device. Browsers only allow audio after the first tap, so music begins on the first interaction
- **Looks** — four color themes (Sunset, Ocean, Forest, Midnight) and four fonts (Fredoka, Nunito, Inter, and a Book serif), each remembered per device
- **Progress tracking** — full profile + append-only session history, synced between the CLI and the web backend
- **Offline-safe** — no API key or no internet? Falls back to a built-in bank of 165 curated questions (plus 36 expedition trivia); sync events queue and flush later

## Setup (Mac & Windows)

Requires Python 3.9+.

```bash
git clone https://github.com/nathancarlton/summer-quest
cd summer-quest
python3 -m venv .venv

# Mac/Linux:
source .venv/bin/activate
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
copy .env.example .env    # Windows
cp .env.example .env      # Mac/Linux
```

Edit `.env` and paste your MiniMax API key. Then run:

```bash
python3 -m quest
```

First run asks for the learner's name and creates their profile (one profile per machine — one per twin).

## Configuration (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `MINIMAX_API_KEY` | — | Your MiniMax key. Blank = offline mode. |
| `MINIMAX_BASE_URL` | `https://api.minimax.io/v1` | OpenAI-compatible endpoint |
| `MINIMAX_MODEL` | `MiniMax-M3` | Any MiniMax chat model |
| `SYNC_URL` | blank | Backend base URL for CLI sync. Blank = sync disabled. |
| `SYNC_TOKEN` | blank | The **developer key**: CLI sync, creating families, and a Parent Zone view across every family (see [Families](#families)) |
| `MUSIC_ALLOWED_DOMAINS` | blank | Backend only: comma-separated email domains allowed to create a music-student account on `/music` (blank = any Google account) |
| `RESEND_API_KEY` / `EMAIL_FROM` | blank | Backend only: switch on invitation emails via [Resend](https://resend.com) (needs a verified domain). Blank = the app sends no email |
| `PUBLIC_APP_URL` | blank | Backend only: the web app's address, for links in emails (falls back to the first `CORS_ORIGINS` entry) |
| `GOOGLE_CLIENT_ID` | blank | Backend only: OAuth client ID that turns on "Sign in with Google" (see [Google sign-in](#google-sign-in-optional)) |
| `QUESTIONS_PER_SESSION` | `10` | Session length |
| `LA_RATIO` | `0.7` | Language arts share of each session |
| `QUESTION_SECONDS` | `120` | Per-question time limit in the web app |
| `VOICE_CHAT_MIN_LEVEL` | `5` | Level that unlocks the Family Phone |
| `MAIL_MIN_LEVEL` | `3` | Level that unlocks *sending* Messages (reading is always open) |
| `DATABASE_URL` | blank | Backend only: Postgres for durable storage (else local SQLite) |
| `CORS_ORIGINS` | blank | Backend only: comma-separated allowed browser origins (blank = all) |

## Project layout

```
quest/            # shared game engine + the CLI
  __main__.py     # CLI entry point / menu
  config.py       # env, paths, XP/level constants, themes, food→unit map
  ai.py           # MiniMax client: generation, grading, appeals judge, key audit
  bank.py         # offline question pack (165) + personalized templates
  expeditions.py  # trivia topic catalog + curated offline expedition bank
  pool.py         # CLI's pre-generated question pool + background refill
  profile.py      # XP, streaks, badges, difficulty, prefs, offline mastery
  session.py      # the CLI's daily quest loop
  sync.py         # CLI→backend sync (POST /api/v1/progress) + offline queue
  ui.py           # rich-based terminal UI
backend/app/      # FastAPI backend (imports quest/ directly — no duplication)
  main.py         # routes + CORS + Google sign-in
  engine.py       # quests, expeditions, resume, challenges, pools + serve gate,
                  # standings, profile merges
  voice.py        # Family Phone signaling (WebSocket switchboard for WebRTC)
  mail.py         # Messages: private notes between players + parent view
  families.py     # families: codes, parent passwords, the home family
  connections.py  # family-to-family connections, kids' requests, family photos
  mailer.py       # outgoing email (Resend) — off until configured
  typing_tutor.py # Typing Practice drills + the extra-time bonus
  storage.py      # SQLite locally, Postgres via DATABASE_URL in production
frontend/         # React (Vite) app for Vercel
  src/screens/    # PickPlayer, LinkGoogle, Onboarding, Home, Quest, Summary, Stats,
                  # Leaderboard, Topics (expeditions), VoiceChat (Family Phone),
                  # Mail (Messages), Library/Reader (Reading Room), Admin
scripts/          # one-shot deploy helpers + CLI-progress importer
.github/workflows/ # push-to-deploy: calls the Render deploy hook
render.yaml       # Render service definition (build + start commands, env vars)
Procfile          # same boot command for Heroku-style hosts (Koyeb/Zeabur)
data/             # gitignored: CLI profile + history, local SQLite db
```

## How questions load (instant, then fresh)

The reasoning model takes ~1 min to write a full themed quest, so it never sits
in the critical path:

1. **Serve now:** each quest starts instantly — from a pre-generated themed
   session in `data/pool.jsonl`, or (first run) from the personalized offline
   bank in `bank.py`.
2. **Brew next:** a background thread generates the *next* session's themed,
   personalized questions into the pool while the kid plays. By the second
   session, questions are AI-fresh **and** instant.
3. **Judgement only:** MiniMax is used live only to grade written short answers
   (shown with an "Evaluating your answer…" spinner).

Questions answered correctly from the offline bank are retired; missed ones
return in a **later** session until mastered (spaced repetition). A per-session
**theme** (a lighthouse, a Mars station…) and the kid's **favorites** (favorite
animal, favorite food → counting pepperoni/chocolate chips) thread through both
AI and offline questions.

## Data & progress

- `data/profile.json` — the learner's full state (XP, streak, badges, per-category accuracy, prefs, offline mastery)
- `data/history.jsonl` — one line per completed session
- `data/pool.jsonl` — queued pre-generated sessions (safe to delete; it refills)
- Parent check-in: option **2 (My stats)** in the app shows the report card, or just read the JSON

## The web version

### Run it locally

```bash
# Terminal 1 — backend (uses your root .env for the MiniMax key)
pip install -r requirements.txt
uvicorn backend.app.main:app --reload          # http://localhost:8000

# Terminal 2 — frontend
cd frontend
npm install
npm run dev                                     # http://localhost:5173
```

The frontend reads `VITE_API_URL` (defaults to `http://localhost:8000`).

### API

| Endpoint | Purpose |
|---|---|
| `GET /` | health check (`commit` field shows the deployed git SHA) |
| `GET /api/v1/players` | roster for the "who's playing?" picker (names + has_secret only) |
| `POST /api/v1/players` | create a profile (`{name, prefs, secret, hint}` or `{name, prefs, google_credential}`) → auth token |
| `GET /api/v1/families/lookup?code=…` | the login roster for ONE family, unlocked by its family code (names + login methods only; wrong guesses are throttled) |
| `POST /api/v1/players` | create a player in the family named by `family_code` (`{name, prefs, family_code}` + `{secret, hint}` or `{google_credential}`) |
| `POST /api/v1/players/{id}/login` | `{secret}` → auth token (5 tries/min) |
| `POST /api/v1/auth/google` | `{credential}` (Google ID token) → auth token if that Google account is linked to a player; otherwise `{linked: false, email, name}` |
| `POST /api/v1/players/{id}/google` | `{credential, secret?}` link a Google account to an existing player (proof: player token or secret password) → auth token |
| `GET /api/v1/players/{id}/hint` | the player's password hint |
| `POST /api/v1/players/{id}/secret` | first-time secret creation (CLI imports); changing requires login |
| `POST /api/v1/players/{id}/lockout` | "I forgot my password" → notifies the game developers |
| `POST /api/v1/players/{id}/logout` | sign out: revokes this device's token, closes the session in the parent view |
| `POST /api/v1/players/{id}/name` | change your display name (owner-only; names stay unique in the family) |
| `POST /api/v1/players/{id}/secret/reset` | parent reset (parent token — own family only — or the developer key) |
| `GET /api/v1/players/{id}` | profile + computed level/badges/active-session state |
| `GET /api/v1/players/{id}/active` | is there an unfinished session? |
| `GET /api/v1/players/{id}/history` | completed-session summaries |
| `POST /api/v1/players/{id}/prefs` | add/refresh one favorite (server whitelists the catalog) |
| `POST /api/v1/players/{id}/quest` | start today's quest (`{local_date}`) — returns questions **without answers**; returns the in-flight session instead if one is unfinished |
| `POST /api/v1/players/{id}/music` | start five questions of the music curriculum (resumes an unfinished session instead). Optional `{lesson, classroom}`: a specific open lesson; `classroom` opens the next lesson on completion whatever the score |
| `GET /api/v1/players/{id}/music/lessons` | every lesson in order: open/completed, best score, tries, any unfinished lesson |
| `POST /api/v1/music/signin` | the music page's sign-in: `{credential}` (Google ID token) → token; creates a music-only student for a new Google account |
| `POST /api/v1/players/{id}/expedition` | start a trivia expedition (`{topic}`, omit for random) |
| `GET /api/v1/expeditions` | the six expedition topics |
| `POST /api/v1/quests/{id}/answer` | grade the next answer server-side (MiniMax grades written ones; server also enforces the per-question time limit) |
| `POST /api/v1/quests/{id}/challenge` | dispute a wrong ruling — an independent AI appeals pass re-evaluates |
| `POST /api/v1/quests/{id}/report` | flag a question for the game developers |
| `POST /api/v1/quests/{id}/complete` | streak bonus, badges, difficulty adjustment, history — plus family standings and any pending combine-profiles offer |
| `POST /api/v1/players/{id}/merge` | accept a pending combine-profiles offer (owner-only) |
| `GET /api/v1/players/{id}/typing` | Typing Practice lessons (done/unlocked) + bonus questions left |
| `POST /api/v1/players/{id}/typing/{n}/start` · `/finish` | begin a drill; report `{mistakes}` — a pass grants +30s on the next 10 questions |
| `GET /api/v1/players/{id}/mail` | Messages inbox: everyone in the family with unread counts + last snippet |
| `GET /api/v1/players/{id}/mail/{other}` | one conversation, oldest first (opening it marks it read) |
| `POST /api/v1/players/{id}/mail/{other}` | `{text}` send a note (≤500 chars; sender must be at `MAIL_MIN_LEVEL`+; 60/hour) |
| `GET /api/v1/mail` | parent view: every conversation in their family |
| `WS /api/v1/voice/ws?token=…` | Family Phone signaling: roster presence + call/accept/decline/SDP relay (players at `VOICE_CHAT_MIN_LEVEL`+) |
| `GET /api/v1/leaderboard` | the caller's family + connected families, ranked by XP; each row carries `answered`/`correct`/`accuracy` |
| `GET /api/v1/ai/status` | is MiniMax working? `?probe=true` fires a live test call |
| `GET /api/v1/reports` / `DELETE /api/v1/reports` | parent view: their family's flagged questions, challenge wins, lockouts |
| `GET /api/v1/activity?days=14` | parent view: sign-ins, what happened, sign-outs |
| `POST /api/v1/families/login` | `{code, password}` → parent token for that family's Parent Zone |
| `POST /api/v1/families/google-login` | `{credential}` → parent token, for a Google account connected to a family's Parent Zone |
| `POST /api/v1/family/google` · `/google/remove` | connect / disconnect a parent's Google account (from inside the Parent Zone) |
| `GET /api/v1/family` | the family in view (code, players); for the developer also the list of all families |
| `POST /api/v1/family/code` · `/password` · `/name` | rotate the family code, change the parent password, rename the family |
| `GET /api/v1/connections` | parent view: every other family by name + status, kids' requests, the invite info |
| `POST /api/v1/connections/invite` · `/accept` · `/remove` | `{family_ids: [...]}` — invite, accept, or decline/cancel/disconnect several families at once |
| `POST /api/v1/players/{id}/ask-connect` | a kid asks their own parents to connect a friend's family (`{note}`, once per 24h) |
| `PUT` / `DELETE /api/v1/family/photo` · `GET /api/v1/families/{id}/photo` | family photo (visible to the family and to invited/connected families) |
| `POST /api/v1/family/email` | optional parent contact email for invitation emails |
| `POST /api/v1/families` | **developer only**: invite a family → its code + a one-time parent password |
| `POST /api/v1/families/{id}/password/reset` | **developer only**: mint a new one-time parent password |
| `POST /api/v1/players/{id}/family` | **developer only**: move a player to another family |
| `GET /api/v1/dev/guide` | **developer only**: how-tos, FAQ, testing notes + a settings health check (the Parent Zone's 📘 Guide tab) |
| `POST /api/v1/progress` | the CLI's sync contract (Bearer `SYNC_TOKEN`) |

Answers never reach the browser: grading happens on the server, so a curious kid can't peek in DevTools. Question generation works exactly like the CLI — instant serve from a per-player pre-generated pool (or the offline bank on first play), while a background thread brews the next themed session and audits anything not yet verified.

### Set up the database — Supabase

Free web hosts have ephemeral disks (wiped on every deploy), so the kids' XP
must live in Postgres. Without `DATABASE_URL` the backend falls back to SQLite —
fine for local dev only.

1. Create a project at [supabase.com](https://supabase.com) (free tier).
2. Project → **Connect** → copy the **Session pooler** URI (not "Direct
   connection" — direct is IPv6-only on the free plan and Render can't reach it):
   `postgresql://postgres.xxxx:[password]@aws-0-us-east-1.pooler.supabase.com:5432/postgres`
3. Replace `[password]` with your database password. This is your `DATABASE_URL`.

Note: free Supabase projects pause after ~1 week of inactivity. Daily play keeps
it awake; after a long vacation, un-pause it in the Supabase dashboard (Restore).

### Deploy the backend — Render

1. [render.com](https://render.com) → New → **Web Service** → connect this repo,
   branch `main`. The root `render.yaml` supplies the build and start commands
   (or enter them manually: build `pip install -r requirements.txt`, start
   `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`). Pick the free
   instance type.
2. Set environment variables on the service:
   - `MINIMAX_API_KEY` — so generation/grading runs server-side
   - `DATABASE_URL` — the Supabase pooler URI from above
   - `CORS_ORIGINS` — set to your Vercel URL once you have it, e.g. `https://summer-quest.vercel.app` (unset = allow all — fine while testing, but lock this down for a public deploy; see Security below)
   - `SYNC_TOKEN` — recommended: protects `GET /api/v1/reports` (question text + kids' answers) and the CLI sync endpoint
   - `GOOGLE_CLIENT_ID` — optional: enables "Sign in with Google" (setup below)
3. Note the public URL, e.g. `https://summer-quest-api.onrender.com` — check `GET /` returns `{"status": "healthy", "commit": "..."}`.

(Don't use Render's own free Postgres for this — it expires and is deleted after
30 days. The `Procfile` also still works on Heroku-style hosts like Zeabur if
you ever switch.)

**Keeping push-to-deploy working:** services created via Render's dashboard get
GitHub push webhooks automatically, but one created via the API/CLI (as
`scripts/deploy_render.sh` does) does not — its "Auto-Deploy: On Commit" setting
has nothing to fire it. `.github/workflows/deploy-backend.yml` covers this by
calling the service's Deploy Hook on every push that touches backend code.
One-time setup: Render dashboard → the service → Settings → Deploy → copy the
**Deploy Hook** URL → GitHub repo → Settings → Secrets and variables → Actions →
add a secret named `RENDER_DEPLOY_HOOK` with that URL. Without this secret,
backend deploys must be triggered manually (`bash scripts/deploy_render.sh` or
Render's "Manual Deploy" button) — worth checking the `commit` field at `GET /`
against `git log` if something you pushed doesn't seem to be live.

### Deploy the frontend — Vercel

1. Vercel → Add New Project → import this repo.
2. Set **Root Directory** to `frontend` (Vite is auto-detected; build command `npm run build`, output `dist`).
3. Add env var `VITE_API_URL` = your backend URL from above (no trailing slash). This value is **public** — it ends up in the built JS bundle, same as any frontend config. (Add `VITE_GOOGLE_CLIENT_ID` too if you set up Google sign-in — see below.)
4. Deploy, then go back to Render and set `CORS_ORIGINS` to the Vercel URL.

Every `git push` to `main` now redeploys both halves automatically (frontend via
Vercel's native GitHub integration, backend via the Actions workflow above).

### Google sign-in (optional)

Players can sign in with a Google account instead of (or alongside) their
secret password — handy for kids with school Google accounts, and for a
parent who'd rather not referee forgotten passwords. The browser shows the
official "Sign in with Google" button; Google hands back a signed ID token;
the backend verifies it (signature, audience, expiry) and maps the account's
stable Google id to a player. One Google account ↔ one player. Nothing but
that id and the email are stored; no Google password ever touches the app.

1. [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
   → create a project (or reuse one) → **Credentials** → **Create credentials**
   → **OAuth client ID** → type **Web application**. If prompted, set up the
   OAuth consent screen first (External, app name "Summer Quest", your email;
   no extra scopes needed — sign-in only uses the basic profile/email).
2. **Authorized JavaScript origins:** your Vercel URL (e.g.
   `https://summer-quest.vercel.app`) plus, for local dev, both
   `http://localhost:5173` and `http://localhost` (Google wants both forms).
   No redirect URIs are needed — the button uses the popup flow.
3. Copy the **Client ID** (ends in `.apps.googleusercontent.com`). Set it in
   two places: `GOOGLE_CLIENT_ID` on the Render service (backend verifies
   tokens against it) and `VITE_GOOGLE_CLIENT_ID` on the Vercel project
   (frontend renders the button). Both deploy scripts pass them through
   when exported. Redeploy the frontend — Vite bakes env vars in at build time.

Without the client ID nothing changes: the button is hidden and the Google
endpoints answer 503. The client ID is public by design (it's in every page
that uses it); the client *secret* the console also generates is **not**
needed anywhere — leave it out of the repo and the env.

How it plays out for a kid: tap the Google button on the "Who's playing?"
screen. A Google account already connected to a player is signed straight
in. A new one is asked *which adventurer are you?* — claim an existing
player (typing that player's secret password proves it's theirs) or make a
new one, with no password at all. Signed-in players can also connect Google
later from **My stats → Sign in faster**. The Parent Zone activity view
marks sessions started "via Google" and logs when an account was connected.

### Deploy scripts (optional shortcut)

`scripts/deploy_render.sh` and `scripts/deploy_vercel.sh` drive the same setup
from the command line via each platform's API — handy for scripting the whole
stack in one go instead of clicking through both dashboards. They take API
tokens as env vars (`RENDER_KEY`, `VERCEL_TOKEN`) and are idempotent — re-running
updates the existing service instead of duplicating it. Treat those tokens as
full account credentials: create them, run the script, then delete the token
from the platform's dashboard.

### Import existing CLI progress

If a kid has been playing the CLI version, move their profile online once
(from the repo root on their machine, venv active):

```bash
python3 scripts/import_cli_progress.py https://your-backend-url
```

XP, streak, badges, favorites, mastered questions, and session history all
carry over; their name then appears in the web app's player picker. The script
refuses to run twice for the same player unless you pass `--force`.

### The AI status dot

A small dot on the home screen (and during quests) shows whether MiniMax is
working behind the scenes: green = last AI call succeeded, red = last call
failed (the game silently falls back to the offline pack), gray = no key set,
amber = no AI call yet since the server booted. Clicking it fires a real test
call. The same info is at `GET /api/v1/ai/status?probe=true` on the backend.

### Question quality: verification before a learner ever sees it

Generated questions go through several layers before they're servable:

1. **Confused-explanation filter** — an explanation containing self-doubt
   tells ("wait, that's not an option", "let me check again") means the model
   caught its own mistake; that question is dropped rather than shown.
2. **Adversarial answer-key audit** — a second, independent AI pass re-solves
   every multiple-choice question from scratch and checks the official
   answer; questions that fail are dropped.
3. **Serve gate** — every pooled session carries a `verified` flag, earned by
   passing steps 1–2. The serve path refuses anything unverified; a
   background sweep audits and flags older pool entries the next time the
   pool is touched, falling back to the hand-curated offline bank meanwhile.

**Grading open-ended writing tasks.** When a task asks the learner to supply
their own content ("write three kinds of space objects, separating each with a
comma"), the stored answer is only one of countless correct responses.
Grading it as the target produced real nonsense — a learner who wrote "a star,
a planet, and a moon" was instructed to swap in the stored answer's nouns — so
those tasks are detected and graded differently: the answer is introduced as
one possible response, the rubric grades the mechanics being taught and
whether the content fits the request (never which items were chosen), and the
number of items the learner listed is **counted in Python** and handed to the
grader as fact, because counting is the part language models reliably flub.
Feedback may never reference the answer on file — the learner can't see it,
and "to match the model's format" means nothing to an 11-year-old.

If something still slips through, a learner can hit "⚖️ Challenge it" on a
wrong ruling — and which reviewer hears the appeal depends on what could
actually have gone wrong:

- **Written answers** go to a sympathetic appeals judge, told explicitly that
  the question or the original grader may be wrong. AI grading of prose is
  genuinely fallible, so the benefit of the doubt belongs with the learner.
- **Multiple choice** goes to the strict answer-key audit instead. MC answers
  are checked by letter match in code, so no grader can have erred — the only
  live question is whether the key is wrong. Sending these to the lenient
  judge produced the opposite failure from the grading bugs above: it
  overturned "Neither of the answers ___ correct" in favour of "were", paying
  XP for precisely the error the question was built to catch and pulling a
  sound question out of every player's rotation. The audit re-derives the
  answer at temperature 0 and is told that a mistake the question is *designed*
  to catch is not a defensible alternative, and that being common in speech
  doesn't make an option correct on a question about the rule. When it upholds
  the key, the learner gets the rule explained — the lesson is the point.

An overturn pays XP retroactively, corrects every stat the original ruling
touched, and pulls the question pending parent review. Any question can also
be reported directly via "📮 Report this question." Both land at
`GET /api/v1/reports`.

Two cross-player mechanisms tie it together (question ids are content-hashed,
so they work across everyone):

- **Global blocklist** — a reported or challenge-overturned question is
  instantly pulled from *every* player's rotation, not just the reporter's.
  The Parent Zone report card has a "♻️ restore" button if review shows the
  question was actually fine.
- **Shared bank** — every AI question that passes the audit joins a communal
  pool (capped per category) that tops up all players' sessions and
  expeditions, so one player's brewing benefits the whole family.

Reading questions are also screened for **setting leaks** — an option that mentions the session's theme ("the treehouse city") when the passage never does is dropped, because each question must be answerable on its own; the generation prompt says the same, and asks for one consistent capitalization of any invented place name. Generated multiple-choice sets are also screened for **length tells** — a
question whose correct option is dramatically longer than the others (the
"thorough-sounding answer is right" giveaway) is dropped, and the prompts
instruct the model to make wrong options the detailed-sounding ones as often
as right ones.

### The Parent Zone (admin)

The "🔧 Parent zone" link on the family-code and player-picker screens opens
the admin view. A parent signs in with their **family code + parent
password** and sees their own family only; the developer signs in with the
backend's `SYNC_TOKEN` ("I'm the developer") and can view any family or all
of them. Either is remembered on that device. Tabs:

**👪 Family** — the family code (with a "make a new code" button), the
family's players with a reset-password button each, the parent password, and
the family name. For the developer: the list of families, "invite a family",
one-time parent passwords, and moving a player between families.

**📘 Guide** (developer only) — rollout steps, how-tos, FAQ, testing notes,
a live health check of the server's settings, and the public
[release notes](RELEASE_NOTES.md) rendered at the end. The text lives in
`backend/app/guide.py` and is served only behind the developer key.

**🕒 Activity** — who signed in when, what they did while they were on, and
when they left, grouped into visits under day headings and shown in your
local time. A roll-up across the window (7/14/30 days) gives last-seen,
visit count and minutes per player, plus a ⚠️ count of wrong-password
attempts. A visit with no sign-out reads "still open" — kids close the tab
far more often than they press "switch player", so its end time is the last
thing they actually did rather than a real goodbye. Events are recorded at
session boundaries (sign in/out, quest and expedition start/finish, chapter
opened, quiz taken, challenge, report, rename, password change) — never per
answer, which keeps the latency-critical answer path free of extra writes.

**📮 Reports** — flagged questions with the kid's answer and the feedback
they saw, overturned AI rulings, and locked-out password requests with a
one-click reset button (the kid creates a new secret at next login).

Until a `SYNC_TOKEN` is set, the developer view is open to anyone — fine
briefly on a new deploy, but set one before sharing the app around.

### Families

Several households can share one deployment without seeing each other.

- Every player belongs to a **family**. The login roster, leaderboard, Family
  Mail, Family Phone, and the Parent Zone all stop at the family boundary.
- A device learns its family from the **family code** (e.g.
  `OTTER-MAPLE-482`), typed once and remembered. The code shows that
  family's player names and lets a new player join — so it's for the family
  only. A parent can replace it from the Parent Zone; signed-out devices
  then need the new one, signed-in kids keep playing.
- Each family has its own **parent password** for the Parent Zone.
- **Inviting a family** is developer-only (every family's kids spend your
  MiniMax credits): Parent Zone → "I'm the developer" → 👪 Families →
  *Invite a family*. You get a family code and a one-time parent password to
  pass along.
- The **home family** 🏠 holds every player from before families existed and
  anything the CLI syncs. It starts with no parent password — set one from
  its Family tab if you want a non-developer parent login for it.
- **Deliberately global**: the shared question bank, cached books and chapter
  quizzes, and the blocklist. A question one family reports is pulled for
  everyone (replacements are generated continuously); a parent can restore
  only questions their own family pulled.

### Point the CLI at the backend (optional)

Set in each machine's `.env`: `SYNC_URL=https://your-backend-url` and a matching `SYNC_TOKEN` — completed CLI sessions then appear in the backend's history via the contract in `quest/sync.py`.

### Free-tier notes

- Free backends **sleep** when idle (Render spins down after ~15 min); the first request of the day takes ~10–30s to wake. The frontend shows its "summoning" spinner during this — FastAPI itself boots in milliseconds, so the platform wake-up dominates.
- The background question-brewing thread only runs while the instance is awake (i.e., while someone is playing). If a freshly woken instance has an empty pool, the quest starts instantly from the offline bank and the AI session is ready next time — same graceful degradation as the CLI.
- Free Supabase projects pause after ~1 week of inactivity — see the database setup section above.

## Security

This repo is public. A few things worth knowing if you're deploying your own copy:

- **No secrets belong in this repo.** `.env`, `.env.local`, and `.vercel/` are gitignored; `.env.example` holds placeholder values only. Never commit a real API key, database password, or deploy token — if one leaks into git history, rotate it immediately (removing the file in a later commit does not remove it from history).
- **`SYNC_TOKEN`** is the developer key: it gates the CLI sync endpoint (`POST /api/v1/progress`), creating families, and a Parent Zone view across every family (reports with question text and kids' answers, activity, mail). **Set it before inviting a second family** — while it's blank, that all-families view is open to anyone who finds the backend URL.
- **Families** are isolated server-side: every player-to-player surface checks family membership, and each Parent Zone endpoint resolves the caller to a scope (their family, or everything for the developer) and filters by it. Parent passwords are PBKDF2-hashed; parent tokens are stored hashed and die when the password changes. Family-code guesses are limited to 10 wrong tries/hour per IP.
- **`CORS_ORIGINS`** defaults to allowing any origin, which is convenient while standing things up but means any website could call your API from a visitor's browser. Set it to your actual Vercel URL for a real deploy.
- **Player auth**: every player sets a secret password (+ a hint only they understand) and/or connects a Google account; logging in either way issues a bearer token (`X-Player-Token`) required on all player-scoped endpoints once the player has any login method. Passwords are stored PBKDF2-hashed; tokens are stored hashed and die when the secret changes. Google ID tokens are verified server-side against `GOOGLE_CLIENT_ID` (signature, audience, expiry) and only the account's stable id + email are kept; a Google account can be connected to exactly one player, and claiming an existing password-protected player via Google requires that player's secret. Players imported from the CLI have no login method yet and remain open until their first web login forces them to create one. A locked-out kid can notify the game developers from the login screen; a parent resets it from the Parent Zone (their own family's players only).
- **Rate limiting** (in-memory, per IP): 240 req/min globally, 5 login attempts/min per player, 5 new profiles/hour, and hourly caps on the endpoints that spend MiniMax credits (session starts, challenges, AI probes).
- **The MiniMax key stays server-side** (never sent to the browser) and generation prompts explicitly forbid instructions for anything dangerous even when covering safety-adjacent Expedition topics (chemicals, venom) — see `quest/ai.py` and `quest/expeditions.py`.
- **Deploy scripts and tokens:** `scripts/deploy_*.sh` take platform API tokens as environment variables, never as committed files. Treat a Render/Vercel/Supabase token as a password to that whole account — after using one to set up infrastructure, delete it from the platform's dashboard.

## Notes

- Never commit `.env` (already gitignored). Each twin's machine gets its own `.env` and its own `data/` profile for CLI play; the web app instead keeps one profile per player in the backend's database, shared across whichever devices they log into.
- The offline pack in `bank.py` (165 questions) and `quest/expeditions.py` (36 trivia questions) is sized to comfortably outlast the AI catching up — add more if you expect long stretches without internet or MiniMax access.
