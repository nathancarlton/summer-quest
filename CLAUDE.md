# Summer Quest — session notes

Daily 15-minute learning game for incoming 6th graders. CLI (`quest/`) and web
(React `frontend/` on Vercel + FastAPI `backend/` on Render + Supabase
Postgres) share one game engine. Full docs in README.md.

## ⚠️ Pending checks — do these / remind the dev before new feature work

- [ ] **Reading Room: quick visual check of the eight books.** Parser v5 was
  tested against the REAL text of all eight books (fetched via GITenberg
  GitHub mirrors — older editions than the live gutenberg.org files, plus a
  synthetic current-edition fixture) and every one split into its exact
  chapter count with proper titles. Remaining risk is small edition drift,
  so: open each book once in the deployed app and glance at chapter list +
  first page. If one looks weird, tune `_split_chapters()` in
  `backend/app/books.py` and bump `PARSER_VERSION` (auto re-parses on next
  open). Check off / delete this item when all eight look right.

- [ ] **Families rollout (built 2026-11-28).** On first deploy every existing
  player lands in the "Home family" 🏠 automatically, and a device that is
  signed OUT will ask for a family code. Do once: Parent Zone → "I'm the
  developer" → 👪 Families → note the Home family's code (kids' devices that
  are still signed in pick it up on their own), move any friends' kids out of
  Home into their own invited family, and confirm `SYNC_TOKEN` is set on
  Render (blank = the all-families view is open). Delete this item after.

## Backlog — ideas raised but not built

Not commitments; a place so good ideas stop living in chat scrollback.

- **Real book illustrations.** Gutenberg publishes an illustrated HTML
  edition per book (Denslow's Oz plates, Tenniel's Alice); the plain text we
  parse only has `[Illustration]` markers, now stripped. Would need: fetch
  the images edition, map pictures to chapters, and either hotlink
  gutenberg.org (discouraged, fragile) or cache the bytes and serve them
  from our own domain (right answer, costs Supabase storage). Untestable
  from the cloud sandbox — gutenberg.org is blocked there, so build it from
  a machine that can reach it.
- **Read the books aloud with an AI voice.** A "🔊 Read to me" control in the
  Reader. Two very different implementations: (a) the browser's built-in
  speech synthesis — free, no backend, no storage, works offline, but the
  voice quality is whatever that device ships and varies wildly between a
  Mac and an old Android; (b) a real TTS API (MiniMax sells speech on the
  same account as the question generation — check current model names and
  per-character pricing), which sounds far better but has to be paid for and
  cached, since a chapter is 15–30k characters and re-synthesizing it on
  every open would be absurd. Cache per chapter, keyed like the quizzes
  (`bookaudio:{book}:{ch}`), so the whole family pays for each chapter once —
  and note this hits the same storage question as the illustrations item
  (audio is much bigger than images; Supabase free tier is 500MB, so plan on
  expiring least-recently-used chapters). Worth doing (a) first regardless:
  it's an afternoon, it costs nothing, and it answers whether the kids
  actually use it before spending money on voices. Follow-along word
  highlighting is a nice-to-have that (a) supports via speech boundary
  events and (b) mostly doesn't. Chapter quizzes work unchanged either way.
- **Open family sign-up.** Families are invite-only (developer creates them)
  because each one spends MiniMax credits. Self-serve sign-up would need a
  per-family spend cap or an invite-link scheme first.
- **Dependabot alert** on the default branch (one moderate, likely a Python
  dep) — nobody has looked yet.
- **Rotate the MiniMax API key.** The working key was pasted through chat
  during setup.

## Gotchas learned the hard way

- **Do NOT make the repo private without first connecting Render's GitHub
  App.** The Render service clones the repo anonymously (it was created via
  API against the public URL). Flipping the repo private breaks ALL backend
  deploys — Manual Deploy shows "unable to access your GitHub repository"
  and the deploy-hook workflow fails with HTTP 400 — while Vercel keeps
  working (it's app-connected), causing silent frontend/backend skew. This
  bit us on 2026-08-07. If privacy is wanted later: Render → Account
  Settings → connect GitHub → grant repo access, verify a deploy works,
  THEN flip visibility.
- The deploy workflow has a manual "Run workflow" button (GitHub → Actions)
  for re-kicking a failed deploy without pushing a dummy commit.

## Working agreements

- **Change only what was asked.** When the dev asks for a specific change,
  leave everything around it as it was — no extra behaviour "while you're
  there" (e.g. don't lock a button to protect a new animation). If
  something adjacent seems worth changing, say so and let the dev decide.
- **Branch:** work directly on `main`. Push = deploy (Vercel via git
  integration; Render via `.github/workflows/deploy-backend.yml` calling the
  deploy hook). Verify backend freshness anytime: the `commit` field at
  `GET https://summer-quest-api-ebns.onrender.com/`.
- **Parallel sessions collide:** cloud session + local session both push to
  `main`. Pull before starting, push when stopping.
- **Env/config changes** (SYNC_TOKEN, MINIMAX_MODEL, QUESTION_SECONDS,
  GOOGLE_CLIENT_ID — plus VITE_GOOGLE_CLIENT_ID on Vercel for Google sign-in):
  `bash scripts/deploy_render.sh` with the vars exported, or the Render
  dashboard Environment tab. Code changes need neither.
- **Testing habits used throughout:** engine-level tests with mocked AI/fetch
  (no MiniMax calls from dev), then `npm run build`, then a headless-Chromium
  pass of the real UI against a local uvicorn. Local SQLite is automatic when
  `DATABASE_URL` is unset; `rm -rf data/` resets it.
- **Families are the privacy boundary** (`backend/app/families.py`). Anything
  one player can see of another — roster, leaderboard, mail, phone — must be
  scoped by `families.family_of(player)`; a player record with no
  `family_id` IS a home-family player, and `family_id == "unassigned"`
  (developer removed them, not placed yet) is a family of ONE — never a
  shared holding pen. `engine.list_players()` with no
  argument means EVERY family: only for the developer view and internal
  bookkeeping, never for something a kid or parent sees. There is no
  pre-auth global roster — the login roster needs the family code. The
  question bank, blocklist, and cached books/quizzes stay global on purpose.
- **A connection is the only door through the family boundary**
  (`backend/app/connections.py`): one family's parent invites, the other's
  accepts, and then — and only then — their kids can use Messages and the
  phone with each other (always both; check with `engine.can_talk`) and
  appear on each other's leaderboard (`engine.leaderboard`, one line each:
  name, level, XP, streak, badges, accuracy). Login rosters, activity,
  reports and resets NEVER follow a connection. Kids can only ask their own parents (`ask`, once per 24h) and
  never see the family list. Family photos are for the family plus
  invited/connected families (`may_see_photo`). The wording parents see
  lives in `connections.INFO`, `frontend/public/faq.html` and
  `privacy.html` — keep all three in step.
- **Email is off unless `RESEND_API_KEY` + `EMAIL_FROM` are set**
  (`backend/app/mailer.py`). Only parents are ever emailed, only about
  invitations, and sending must never block or fail a request.
- **Parent Zone** (`/api/v1/reports`, `/api/v1/activity`, `/api/v1/mail`,
  `/api/v1/family`) holds kids' session history. `_require_reports_auth` is
  the one gate and RETURNS A SCOPE — a family id for a parent (family code +
  parent password → parent token), `None` for the developer (`SYNC_TOKEN`).
  Never widen that gate, keep new parent-only data behind it, and always
  pass the scope into whatever the handler reads. Creating families and
  moving players is developer-only (`_require_developer`). A parent can
  also get their token by Google (`/families/google-login`) once their
  account is connected from INSIDE the Parent Zone — that link is separate
  from a player's Google link, which must never open the Parent Zone. The
  developer key is never replaceable by Google. Parent sign-ins are
  short-lived: the Parent Zone signs out after 15 idle minutes (`IDLE_MS`,
  Admin.jsx — also drops a saved developer key) and the server refuses a
  parent token older than `PARENT_TOKEN_HOURS` (12).
- **The developer's Guide tab** (Parent Zone → 📘 Guide) is
  `backend/app/guide.py`: how-tos, FAQ, testing notes. When behaviour the
  dev or a parent would notice changes, update it in the same commit — and
  add what was and wasn't tested to its Testing notes section.
- **`RELEASE_NOTES.md` is the PUBLIC "what's new"** (plain language for
  kids and parents, newest first, no developer detail). Add an entry in the
  same commit as anything a player or parent would notice. The Guide tab
  shows it last, rendered by `guide.render_markdown` — which only handles
  headings, bullets, paragraphs, bold/italic/code and links, so keep to
  those.
- **Learning Music and Learning Chemistry are FIXED-curriculum courses**
  (`quest/music.py`, `quest/chemistry.py`; shared machinery in
  `quest/curriculum.py`; `engine.COURSES` keyed by the module's `KEY`, which
  is also the session kind and the player-record key holding progress):
  hand-written MC questions in a set order, five per lesson, the 5th always
  the boss. Correct option is listed first in the source and shuffled at
  serve time. Append whole lessons; never reorder or renumber (progress =
  lessons completed; ids gate the once-only XP). They pay XP but must not
  touch `totals`/categories/streak/difficulty — a course is not an MCA
  category — and their questions are never generated or blocklisted. A new
  course = a new module with `KEY/LABEL/EMOJI/UNITS`, an entry in `COURSES`,
  a start endpoint, a `CourseButton` on Home and two Activity labels in
  Admin.jsx; session payloads carry the lesson info under `course` (music
  also still sends it as `music` for the /music page).
- **Music students are default-deny** (`/music`, `frontend/src/MusicApp.jsx`,
  `POST /api/v1/music/signin`). An account created there is `music_only`
  and lives in the automatic music-class family (`families.music_id()`).
  `_authed_player` / `_token_player` REFUSE `music_only` players unless the
  endpoint passes `music_ok=True` — only their profile, music lessons and
  answering/finishing/reporting a session do. Never opt an endpoint in that
  spends AI credits or shows other players: sign-up is open to any Google
  account (or `MUSIC_ALLOWED_DOMAINS`), and classmates must not see each
  other. The page keeps its sign-in under its own storage key
  (`useTokenKey`). "Classroom" sessions unlock the next lesson on
  completion; the home-screen button keeps PASS_MARK. A class shares one
  IP — keep music endpoints off the tight per-IP limits.
- **Mini-boss = question `engine.miniboss_index(n)`** (n // 2, zero-based:
  the 3rd of 5, the 6th of 10; none under 4 questions), 1.5× XP
  (`config.XP_MINIBOSS_MULTIPLIER`), only in sessions that have a boss
  (daily quests + courses; not expeditions or reading). Quest.jsx computes
  the same index (`Math.floor(n / 2)`) and must stay in step. It is
  presentation + payout only — the question underneath is whatever would
  have been served.
- **Element Drills** (`backend/app/elements.py`, `screens/ElementDrill.jsx`)
  are the one deliberate exception to "never ship answers to the browser":
  a round's key is the periodic table, and the browser needs it to turn a
  line green instantly. What keeps the record honest is server-side: the
  report is re-graded against the server's key, re-scored from the
  reported times (Kahoot formula in `_points`), and refused if it claims
  faster than `MIN_MS_PER_ITEM` or more time than actually passed since
  `start`. XP is personal-best-only (first completion + new best) so
  replays can't farm. Don't extend this exception to anything AI-generated.
- **Finishing a session must be safe to ask twice.** `complete` deletes the
  quest record, so the endpoint keeps the summary on the player
  (`engine.remember_summary` / `replay_summary`) and returns it to a repeat
  request; the app retries once on a lost reply and goes home on a 404.
  Any new session kind gets this for free through the one endpoint — don't
  add a second completion route.
- **The question clock is per player, per question** — never read
  `config.QUESTION_SECONDS` directly for a limit; use
  `engine.question_seconds_for(p)` (session starts send it via `_clock(p)`,
  each answer returns `next_seconds`). Typing Practice
  (`backend/app/typing_tutor.py`) grants +30s on the next 10 questions; the
  countdown is decremented inside `answer_question` on the player save that
  already happens there, so it costs no extra write.
- **Activity logging writes on session boundaries only** (login/logout,
  start/finish, chapter open, a mail send) — never per answer. The answer path's latency
  is the thing users feel; don't add store writes to it.
- **Challenges route by question type** (`engine.challenge_answer`): multiple
  choice → `ai.audit_mc_challenge` (strict key audit, temp 0 — MC is graded by
  letter match in code, so only the KEY can be wrong); written answers →
  `ai.challenge_grading` (sympathetic appeals judge, because AI grading of
  prose really can err). Don't merge them back together: the lenient judge on
  MC overturned a correct subject-verb agreement question, paid XP for the
  error it was testing, and blocked a good question for everyone.
- **Open-ended written tasks** ("write three X, separated by commas") are
  detected in `quest/ai.py` (`_is_open_ended`) and graded against the TASK,
  not the stored answer — which is one of many valid responses. Anything
  countable is counted in Python (`_item_check`) and given to the grader as
  fact; grader feedback must never mention the answer on file. If MiniMax
  keeps fumbling these, the lever is the generation prompt: stop asking for
  learner-invented content and keep short answers determinate.
- **The stored order of choices is never the served order.** Every MC
  question goes through `bank.rotate_answers()` at the moment it is served
  (engine `_finalize`, expeditions, chapter quizzes, `music.serve`, the CLI)
  — a standing rule, not a one-time clean-up: authors, human and AI, put the
  right answer in habitual spots. It returns copies (never mutate the bank
  or a pool), spreads the right answer across letters within a session,
  remaps "Option B"-style mentions, and leaves alone questions whose text
  points at choices by bare letter. A NEW way of serving questions must call
  it too. Never reshuffle a session already in progress.
- **Never generate questions client-side or ship answers to the browser**;
  grading, auth, and rate limits live server-side. Favorites stay impersonal
  (things, never people). New AI question paths must go through the
  confusion/length-tell filters and the `verify_mc` audit before serving
  (see `quest/ai.py` + the serve gate in `backend/app/engine.py`).
