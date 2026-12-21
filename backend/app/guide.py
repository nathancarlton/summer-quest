"""The developer's guide: how-tos, FAQ, and testing notes for running the
game, shown on the Parent Zone's 📘 Guide tab.

Served only behind the developer key (GET /api/v1/dev/guide), so it never
ships in the public web bundle. Keep it current when behaviour changes —
this is the page the developer reads instead of the chat scrollback.

Shape: a list of sections; each has a title and `items`. An item is
{"q", "a"} (a collapsible question) or {"step"} (a numbered step) or
{"text"} (a paragraph). "a" may be a string or a list of lines.
"""

GUIDE = [
    {
        "title": "🚀 Families rollout — do once after deploying",
        "items": [
            {"step": "Confirm SYNC_TOKEN is set on Render (the status box above "
                     "says so). While it's blank, this all-families view is "
                     "open to anyone who finds the backend URL."},
            {"step": "Families tab → note the Home family 🏠 code. Every player "
                     "from before families existed is in Home. Devices that "
                     "are still signed in pick the code up by themselves; a "
                     "signed-OUT device asks for it once."},
            {"step": "Invite each other household: Families tab → Invite a "
                     "family. Copy the family code and the one-time parent "
                     "password straight away — the password is shown once."},
            {"step": "Open Home family and use the “Move to…” menu beside each "
                     "kid who belongs to another household."},
            {"step": "Open Home family → rename it to your own family name and "
                     "set a parent password (optional — your developer key "
                     "already opens it)."},
            {"step": "Send each household its family code + parent password "
                     "(template below), then delete the rollout item from "
                     "CLAUDE.md."},
        ],
    },
    {
        "title": "✉️ What to send another family",
        "items": [
            {"text": "Copy, fill in the two blanks, and send privately (not in a "
                     "group chat — the code shows the kids' names):"},
            {"text": "“Summer Quest now keeps each family separate. Your family "
                     "code is ______ — the kids type it once on each device to "
                     "find their names. For you: tap 🔧 Parent zone, enter the "
                     "family code and this parent password: ______ . There you "
                     "can see what the kids have been doing, read their in-game "
                     "mail, reset a forgotten password, and change the parent "
                     "password to something of your own (please do).”"},
        ],
    },
    {
        "title": "🧭 How families work",
        "items": [
            {"q": "What is a family code?",
             "a": "Three parts, like OTTER-MAPLE-482. Typed once per device and "
                  "remembered. It unlocks that family's list of player names "
                  "and lets a new player join. It is NOT a password to anyone's "
                  "account — each kid still has their own secret password or "
                  "Google sign-in. Typing is forgiving: lower case and spaces "
                  "instead of dashes both work."},
            {"q": "What is the parent password?",
             "a": "One per family. Family code + parent password opens that "
                  "family's Parent Zone and nothing else. Changing it signs out "
                  "every other parent device."},
            {"q": "What is the developer key?",
             "a": "The SYNC_TOKEN on Render. It opens this view: every family, "
                  "or one at a time with the “Viewing” menu. Only it can invite "
                  "families, mint one-time parent passwords, and move players. "
                  "It also still authenticates CLI sync."},
            {"q": "What is the Home family 🏠?",
             "a": "Created automatically. It holds every player from before "
                  "families existed, plus anything the CLI syncs. It has no "
                  "parent password until you set one."},
            {"q": "What stops at the family boundary?",
             "a": ["The login roster (names shown on the “Who's playing?” screen)",
                   "Leaderboard and the after-quest standings",
                   "Family Mail — inbox, reading, sending",
                   "Family Phone — who's online and who you can call",
                   "Name uniqueness (two families can each have a Sam)",
                   "Parent Zone: activity, reports, mail, password resets"]},
            {"q": "What is shared by everyone, on purpose?",
             "a": ["The shared question bank",
                   "The blocklist: a question one family reports is pulled for "
                   "ALL families. New questions are generated continuously, so "
                   "the pool refills. The reporter's name stays in their own "
                   "family's reports.",
                   "Cached books and chapter quizzes"]},
            {"q": "Why can't families sign themselves up?",
             "a": "Every family's kids spend your MiniMax credits, so creating "
                  "one is developer-only. Open sign-up is in the backlog; it "
                  "needs a per-family spend cap first."},
        ],
    },
    {
        "title": "🛠️ How do I…",
        "items": [
            {"q": "…add a new family?",
             "a": "Viewing: All families → Families tab → Invite a family. Pass "
                  "on the code and one-time parent password."},
            {"q": "…move a kid to a different family?",
             "a": "Open the family they're in now → “Move to…” menu beside their "
                  "name. They stay signed in and keep all XP, badges, history "
                  "and reading progress. Refused if the target family already "
                  "has a player with that name — rename one first."},
            {"q": "…take a kid out of a family before their own family exists?",
             "a": "Open the family → “Remove from family” beside their name. They "
                  "go to “Not in a family yet” on the Families tab (Viewing: All "
                  "families). While there they are completely on their own: "
                  "progress kept, still able to play if signed in, but they see "
                  "nobody and nobody sees them — not each other either. Once "
                  "signed out, only Google sign-in gets them back in, so don't "
                  "leave them there long. Place them later with “Move to…”."},
            {"q": "…sign in to the Parent Zone without typing passwords?",
             "a": ["Sign in once the usual way (family code + parent password, "
                   "or the developer key with a family selected). On the "
                   "Family tab, under “Sign in with Google”, tap the Google "
                   "button and pick your account.",
                   "From then on, the Parent Zone sign-in screen's Google "
                   "button opens your family in one tap — no family code, no "
                   "parent password, on any device.",
                   "Each grown-up connects their own account (up to six per "
                   "family). One Google account opens one family's Parent "
                   "Zone.",
                   "The parent password is kept as the way back in if Google "
                   "access is ever lost; you just never need to type it.",
                   "This is separate from a PLAYER's Google link. Connecting "
                   "a kid's Google account to their player does not open the "
                   "Parent Zone. The same grown-up account can be both a "
                   "parent sign-in and that grown-up's own player login.",
                   "The developer view still needs the developer key — on "
                   "purpose; it opens every family."]},
            {"q": "…know when the Parent Zone signs someone out?",
             "a": ["After 15 minutes with no tap, key press or scroll, the "
                   "Parent Zone signs out and says why. Using it keeps it "
                   "open.",
                   "Closing the tab doesn't keep you in either: come back more "
                   "than 15 minutes after your last activity and you're asked "
                   "to sign in.",
                   "“Exit Parent Zone” still signs out immediately.",
                   "Behind that, the server refuses any parent sign-in older "
                   "than 12 hours, whatever a device kept.",
                   "The same 15-minute rule applies to your developer key on "
                   "a device. (The key itself never expires — only the copy "
                   "the browser remembers is dropped.)",
                   "Parents who connected Google get back in with one tap, so "
                   "the timeout costs them little.",
                   "To change the times: IDLE_MS in "
                   "frontend/src/screens/Admin.jsx and PARENT_TOKEN_HOURS in "
                   "backend/app/families.py."]},
            {"q": "…help a parent who forgot the parent password?",
             "a": "Open their family → Parent password → “Generate a one-time "
                  "password instead”. Send it to them; they change it after "
                  "signing in."},
            {"q": "…help a kid who forgot their secret password?",
             "a": "Their own parent can do it: Parent Zone → Family tab → Reset "
                  "password beside the kid (or from the 🔑 Locked out report). "
                  "The kid then creates a new password at next login. You can "
                  "do the same from here for any family."},
            {"q": "…replace a family code that got shared too widely?",
             "a": "Open the family → Make a new code. The old one stops working "
                  "immediately. Signed-in kids keep playing and their device "
                  "learns the new code; signed-out devices need it typed in."},
            {"q": "…remove a family?",
             "a": "There's no delete button. Move its players elsewhere (or "
                  "leave it empty) and make a new code so the old one is dead. "
                  "Deleting a player's data entirely is a database job — ask "
                  "in a dev session."},
            {"q": "…see just one family's activity or mail?",
             "a": "Pick it in the “Viewing” menu at the top. “All families” "
                  "mixes everyone together."},
            {"q": "…put back a question that was reported by mistake?",
             "a": "Reports tab → “This question was fine — restore it”. A parent "
                  "can only restore questions their own family reported; you "
                  "can restore any."},
        ],
    },
    {
        "title": "🤝 Connecting families (messages + phone across families)",
        "items": [
            {"q": "How do two families connect?",
             "a": ["Parent Zone → 🤝 Connect. Every OTHER family is listed by "
                   "name only. Tick one, several, or “Select all”, then Invite.",
                   "A parent in each invited family opens their own Connect "
                   "tab and ticks the invitations to Accept (or Decline) — "
                   "again one, several, or all.",
                   "Once accepted, the two families' kids appear in each "
                   "other's Messages, Family Phone and Leaderboard, tagged 🤝 "
                   "with the family name. All three always open together.",
                   "If two families invite each other, they connect at once."]},
            {"q": "What stays separate even when connected?",
             "a": "Everything except messages, calls and the leaderboard: login "
                  "rosters, activity, reports, password resets and each "
                  "family's Parent Zone. A parent reads their OWN kids' "
                  "conversations (including with friends); they never see two "
                  "other kids' chat."},
            {"q": "How does a parent undo it?",
             "a": "Connect tab → tick the family under Connected families → "
                  "Disconnect. Either side can, without asking. It applies to "
                  "the very next message or call. Old conversations stay "
                  "readable to each kid's own parent."},
            {"q": "What is “Ask your adult”?",
             "a": ["A button at the bottom of a kid's Messages screen. The kid "
                   "types who they'd like to connect with; it goes ONLY to their "
                   "own parents. Once per 24 hours per kid. Kids never see the "
                   "list of families and can't connect anyone.",
                   "How parents find out: (1) if the family has a parent email "
                   "on file (Family tab) and outgoing email is configured, the "
                   "parent is emailed at once, with the kid's note; (2) the "
                   "kid's home screen shows “🙋 1 request for a grown-up” next "
                   "to the Parent zone link; (3) in the Parent Zone a yellow "
                   "notice sits above the tabs and the Connect tab shows a "
                   "count, until the request is dismissed or acted on."]},
            {"q": "Can I manage a family's connections as developer?",
             "a": "Yes — pick the family in “Viewing”, then the Connect tab acts "
                  "as that family. With “All families” selected there is "
                  "nothing to connect."},
            {"q": "Every parent can see every family's name. Is that OK?",
             "a": "That's what you asked for, and the privacy page and public "
                  "FAQ say so. Only the NAME is listed. If a family name is too "
                  "identifying, rename it on the Family tab. There is no "
                  "opt-out from the list yet."},
        ],
    },
    {
        "title": "🏆 Leaderboard: XP and accuracy",
        "items": [
            {"q": "Who is on a kid's leaderboard?",
             "a": "Their own family, plus every player in families their "
                  "parents have connected with (tagged 🤝 with the family "
                  "name). An “Everyone / My family” switch appears once there "
                  "are friends. The after-quest standings count friends too. "
                  "Families that aren't connected never appear."},
            {"q": "What do connected kids see about each other?",
             "a": "One leaderboard line: name, level, XP, streak, badges, and "
                  "answers right / answered. Nothing about when they play."},
            {"q": "What are the two rankings?",
             "a": ["⭐ XP — total earned. Rewards playing every day. This is "
                   "the one shown first.",
                   "🎯 Accuracy — correct answers ÷ answers. 9 of 10 and 900 "
                   "of 1000 are both 90% and share the same rank, so a kid "
                   "who started last week can tie one who has played all "
                   "summer."]},
            {"q": "Why does accuracy need 10 answers?",
             "a": "So one lucky first answer doesn't sit at 100% above "
                  "everyone. Under 10, a player is listed at the bottom with "
                  "“3/10 answers” and no rank. The number is "
                  "ACCURACY_MIN_ANSWERS in backend/app/engine.py."},
            {"q": "Which answers count toward accuracy?",
             "a": "Daily quests and chapter quizzes. Expeditions don't — they "
                  "pay Sparks and were never part of the answer totals. A "
                  "question that timed out counts as answered and wrong. A "
                  "ruling overturned on challenge counts as right."},
            {"q": "Could accuracy make kids play less, to protect a score?",
             "a": "It could. XP is shown first for that reason, and both are "
                  "always visible. If you'd rather lead with accuracy, it's a "
                  "one-line change (the starting mode in Leaderboard.jsx)."},
        ],
    },
    {
        "title": "📸 Family photos",
        "items": [
            {"q": "How does a parent add one?",
             "a": "Parent Zone → Family tab → “Choose a photo” (the phone's own "
                  "picker: camera roll, files) or “Take a photo” (straight to "
                  "the camera). Any size works — the browser shrinks it to at "
                  "most 1600 pixels a side before sending, so nobody is told "
                  "their file is too big."},
            {"q": "Who can see a family's photo?",
             "a": "The family itself (it shows on their “Who's playing?” "
                  "screen), families with an invitation either way or a "
                  "connection, and you. A family merely browsing the list sees "
                  "names with a placeholder."},
            {"q": "Where are photos stored, and how much room is there?",
             "a": "In the same Supabase database as everything else, one "
                  "photo per family (a new one replaces the old). Each is "
                  "typically 200–500 KB, so even dozens of families are a tiny "
                  "share of the 500 MB free tier."},
            {"q": "Only parents can upload — not kids.",
             "a": "Deliberate: a parent's login is the check on what gets "
                  "shown to other families."},
        ],
    },
    {
        "title": "📧 Email — ready but switched OFF",
        "items": [
            {"text": "The app sends no email until you set it up. The status "
                     "box at the top of this page says whether it's on."},
            {"q": "What will it send once on?",
             "a": ["To a family's saved parent email (Family tab → Parent "
                   "email): “<Family> would like to connect” when invited, with "
                   "the feature list, the safety points and a link to the "
                   "public FAQ; and “<Family> accepted your invitation”.",
                   "Nothing else, and never to kids."]},
            {"q": "Which service?",
             "a": "Resend (resend.com). It's a plain web API — no mail server — "
                  "and its free plan covers far more than a few families need "
                  "(check the current limits when you sign up). The catch: it "
                  "will only send to other people from a domain you own."},
            {"step": "At a computer: sign up at resend.com and add your domain "
                     "(Domains → Add). It shows a few DNS records."},
            {"step": "In your domain registrar's DNS settings, add those "
                     "records exactly. Back in Resend, press Verify (can take "
                     "a few minutes to an hour)."},
            {"step": "Resend → API Keys → create a key with “Sending access”."},
            {"step": "Render dashboard → the backend service → Environment → "
                     "add RESEND_API_KEY (the key), EMAIL_FROM (for example "
                     "Summer Quest <hello@yourdomain.com>) and PUBLIC_APP_URL "
                     "(the web address of the game). Save; Render restarts."},
            {"step": "Check the status box here says email is on, save your "
                     "own address on your family, and have another family "
                     "invite yours to test."},
            {"q": "Can I use the SMTP mailbox that comes with a DreamHost domain?",
             "a": ["Not from the free Render plan. Render blocks outgoing "
                   "SMTP (ports 25, 465 and 587) on free web services, and "
                   "DreamHost's mail server is SMTP only (smtp.dreamhost.com, "
                   "port 587). The connection would simply time out.",
                   "It would work if the backend moved to any paid Render "
                   "plan — but the app has no SMTP code today (it speaks "
                   "Resend's web API), so that would need building too.",
                   "DreamHost also caps how many recipients a mailbox can "
                   "send to per hour (around 100 by third-party lists — check "
                   "their SMTP quota page). Fine for invitations, not for "
                   "bulk mail.",
                   "Easiest path: buy the domain at DreamHost anyway, and use "
                   "it with Resend. Resend talks over ordinary HTTPS, which "
                   "the free Render plan allows. The DreamHost mailbox is "
                   "still useful as a real inbox for replies "
                   "(hello@yourdomain).",
                   "Checked November 2026: Render changelog “Free web "
                   "services will no longer allow outbound traffic to SMTP "
                   "ports”; DreamHost help “Email client configuration”."]},
            {"q": "No domain?",
             "a": "Then email can't go to other parents — every reputable free "
                  "service requires a verified domain now, because Gmail and "
                  "others reject mail that isn't authenticated. A domain is "
                  "about $10–15 a year. Until then the Connect tab works fine "
                  "without email: parents just see invitations when they open "
                  "it, and you can text them."},
            {"q": "Is the email path tested?",
             "a": "With a stand-in for Resend, yes (content, recipients, off by "
                  "default). It has never sent a real email — the first real "
                  "one is yours to test."},
        ],
    },
    {
        "title": "🏷️ Using your own domain — not set up yet",
        "items": [
            {"text": "Notes for when you buy a domain for the game. Nothing "
                     "here has been done; the game runs on its Vercel address "
                     "until you do it."},
            {"q": "Do I have to pay Render to use a custom domain?",
             "a": "No. The domain goes on VERCEL, which hosts the web app that "
                  "families actually visit, and Vercel's free plan includes "
                  "custom domains. Render runs the backend behind the scenes "
                  "and can stay on its onrender.com address indefinitely."},
            {"q": "What does it cost?",
             "a": ["The domain: roughly $10–15 a year at a registrar "
                   "(DreamHost is fine).",
                   "Vercel: nothing extra to attach it.",
                   "Render: nothing — no change needed. An api.yourdomain "
                   "address for the backend is optional tidiness; check "
                   "Render's pricing page if you ever want it.",
                   "Resend (email): nothing extra — this same domain is the "
                   "one you verify there, so buying it unblocks invitation "
                   "emails."]},
            {"q": "One thing to check first",
             "a": "Vercel's free plan is for non-commercial use. A "
                  "family-and-friends game fits. If this becomes a paid "
                  "product, it needs their paid plan."},
            {"step": "Buy the domain."},
            {"step": "Vercel → the project → Settings → Domains → add the "
                     "domain. Vercel shows the DNS records it needs."},
            {"step": "In the registrar's DNS panel (DreamHost: Manage "
                     "Domains → DNS), add those records. Wait for Vercel to "
                     "show the domain as valid — minutes to a few hours."},
            {"step": "Render → backend service → Environment → CORS_ORIGINS: "
                     "ADD https://yourdomain (keep the old Vercel address in "
                     "the list, comma-separated). Without this the backend "
                     "refuses the app at the new address."},
            {"step": "Google Cloud Console → the OAuth client → Authorized "
                     "JavaScript origins: add https://yourdomain. Without "
                     "this, Sign in with Google fails at the new address."},
            {"step": "Render → Environment → PUBLIC_APP_URL = "
                     "https://yourdomain, so links in emails point there."},
            {"step": "When you set up email: EMAIL_FROM = Summer Quest "
                     "<hello@yourdomain> (see the Email section)."},
            {"step": "Open the new address in a private window and run the "
                     "five-minute check from Testing notes."},
            {"q": "What changes for families?",
             "a": ["The old Vercel address keeps working alongside the new "
                   "one — nobody is locked out.",
                   "At the NEW address every device starts fresh: kids type "
                   "the family code once and sign in again, and parents sign "
                   "in to the Parent Zone again. Browsers treat it as a "
                   "different site, so nothing saved carries over. Progress "
                   "is on the server and is not affected.",
                   "The privacy page and FAQ move with the app "
                   "(yourdomain/privacy.html, yourdomain/faq.html). If "
                   "Google's consent screen lists the old privacy link, "
                   "update it there."]},
            {"q": "Why isn't the domain name written here?",
             "a": "This guide's text lives in the public GitHub repo. A name "
                  "you haven't bought yet shouldn't be published where "
                  "someone could register it first. Once it's yours, it can "
                  "be written in."},
        ],
    },
    {
        "title": "🌐 Public pages",
        "items": [
            {"q": "Where is “About this game”?",
             "a": "/about.html — a short public write-up that links on to the "
                  "FAQ. Linked at the bottom of the home screen and of both "
                  "sign-in screens. The file is frontend/public/about.html."},
            {"q": "Where is the parents' FAQ?",
             "a": "/faq.html on the web app — public, no sign-in. It's linked "
                  "from the family-code and “Who's playing?” screens, the "
                  "Connect tab, the privacy page and invitation emails. The "
                  "file is frontend/public/faq.html."},
            {"q": "Keep three things in step",
             "a": "The safety and feature points live in three places: "
                  "connections.INFO (the in-app card and emails), "
                  "frontend/public/faq.html, and frontend/public/privacy.html. "
                  "Change one, check the others."},
        ],
    },
    {
        "title": "🎵 Learning Music — the fixed curriculum",
        "items": [
            {"q": "What is it?",
             "a": "A second subject beside the daily quest, opened with the "
                  "“Begin Learning Music” button on the home screen. Unlike "
                  "quests, nothing is generated: every question is written by "
                  "hand and every kid meets them in the same order."},
            {"q": "How does a lesson work?",
             "a": ["Five multiple-choice questions. The fifth is always the "
                   "boss — a harder question that uses the lesson's terms "
                   "together — with the same boss build-up as a quest.",
                   "After the five, the kid chooses: keep going, or back to "
                   "camp.",
                   "4 of 5 right moves them on to the next lesson. Fewer and "
                   "the same lesson comes round again.",
                   "The answer choices are shuffled every time, so position "
                   "can't be memorized."]},
            {"q": "What's in it so far?",
             "a": ["30 questions in six lessons; the boss is every fifth "
                   "question (5, 10, 15, 20, 25, 30).",
                   "Musical terms & definitions — Lesson 1: pitch, melody, "
                   "harmony, octave. Lesson 2: key, transpose, duration, "
                   "dynamics. Lesson 3: arrangement, contrast, tension, mood.",
                   "Arrangement & structure — Lesson 4: intro, chorus, verse, "
                   "bridge; boss on arrangement.",
                   "MIDI & electronic music — Lesson 5: what MIDI stands for, "
                   "MIDI as instructions not sound, velocity, modulation.",
                   "Analog & digital — Lesson 6: analog, digital, audio "
                   "interface, DAW; boss on where analog becomes digital.",
                   "Still to write, from the class notes: music for TV "
                   "(sting, edit points, purpose, endings without "
                   "resolution), genre and style, and musical recipes."]},
            {"q": "What does it pay?",
             "a": "XP, like a quest: 10 per right answer, 15 for the mini-boss "
                  "(the 3rd question) and 20 for the boss — but each question "
                  "pays only the FIRST time it's answered right, so repeating "
                  "a lesson can't be farmed. A whole lesson is worth 65 XP. "
                  "It does not touch quest stats, "
                  "accuracy on the leaderboard, streaks or difficulty."},
            {"q": "What happens when a kid finishes all three lessons?",
             "a": "The button shows “all done! Review”. Tapping it serves a "
                  "random lesson as review, which pays nothing new. New "
                  "lessons appear automatically when they're added."},
            {"q": "How do I change or add questions?",
             "a": "They live in quest/music.py, in order, each with its "
                  "correct answer listed FIRST (the game shuffles them). Ask "
                  "in a dev session. Add whole lessons of five to the end; "
                  "don't reorder existing ones, because progress is stored as "
                  "“lessons completed”."},
            {"q": "Can kids challenge or report a music question?",
             "a": "Yes, the same buttons work. A report lands in the Parent "
                  "Zone as usual. Music questions aren't pulled from "
                  "rotation by a report (the curriculum is fixed) — the "
                  "report is your cue to fix the wording."},
        ],
    },
    {
        "title": "🧪 Learning Chemistry — the fixed curriculum",
        "items": [
            {"q": "What is it?",
             "a": "A fixed science curriculum for every regular player, opened "
                  "with the “Begin Learning Chemistry” button on the home "
                  "screen — it sits right under “Start today's quest”, above "
                  "the music button, so a kid who isn't in the music class "
                  "finds it first. It runs on exactly the same machinery as "
                  "Learning Music: hand-written multiple-choice questions, "
                  "five per lesson, the fifth the boss, 4 of 5 to move on, "
                  "choices shuffled every time, XP paid once per question "
                  "(65 XP a lesson, mini-boss included), no effect on quest "
                  "stats, streaks or "
                  "difficulty. Finishing all the lessons turns the button into "
                  "“all done! Review”."},
            {"q": "What's in it so far?",
             "a": ["30 questions in six lessons, pitched at an incoming 6th "
                   "grader with everyday examples.",
                   "Matter — Lesson 1: matter, atom, element, molecule; boss on "
                   "H₂O. Lesson 2: solid, liquid, gas, melting/freezing; boss "
                   "on evaporation and condensation. Lesson 3: physical vs "
                   "chemical change, mixture, dissolve; boss picks the chemical "
                   "change (rust).",
                   "Inside the atom & the periodic table — Lesson 4: nucleus, "
                   "proton, neutron, electron; boss counts helium's particles. "
                   "Lesson 5: the periodic table, symbols, atomic number, "
                   "hydrogen; boss reads CO₂. Lesson 6: chemical reaction, "
                   "signs of a reaction, acid, base; boss on vinegar + baking "
                   "soda.",
                   "Ideas for later lessons: density and why things float, "
                   "the water cycle as chemistry, conservation of mass, "
                   "metals vs non-metals, everyday polymers."]},
            {"q": "How do I change or add questions?",
             "a": "They live in quest/chemistry.py, same shape as the music "
                  "file: correct answer listed FIRST, add whole lessons of "
                  "five to the end, never reorder existing ones (progress is "
                  "“lessons completed”). Ask in a dev session."},
            {"q": "Can music students do chemistry?",
             "a": "No. An account made on the music page is music-only; the "
                  "server refuses it the chemistry lesson like everything "
                  "else outside music. Your own kids, signed in as regular "
                  "players, get both buttons."},
            {"q": "Where does it show up for parents?",
             "a": "The Activity tab lists “Started chemistry lesson N” and "
                  "“Finished chemistry lesson N — score, XP”, and each lesson "
                  "is a row in the kid's history, like a music lesson. "
                  "Element drills log one Activity line per round: the set, "
                  "the game, the score and whether it was a new best."},
            {"q": "What are the Element Drills?",
             "a": ["The chemistry button opens a hub: Lessons (above) plus "
                   "three flash-card games on the periodic table.",
                   "Match the elements: element names down the left, symbol "
                   "tiles (atomic number in the corner) down the right, both "
                   "in random order; drag a line from a name to its tile, or "
                   "tap one then the other. A phone held upright is asked to "
                   "turn sideways first (a web page can't rotate it).",
                   "Name that symbol: a big tile is shown; give the name — "
                   "multiple choice or typed. The choices include real "
                   "elements that start with the same letter AND a made-up "
                   "name that carries the symbol's letters (Na: Sodium, but "
                   "also Natillium).",
                   "Symbol for the name: the name is shown; pick the symbol "
                   "from four big tiles, or type it.",
                   "Seven sets, unlocked in order by finishing the one before "
                   "(any game, any score): elements 1–10, 11–20, noble gases, "
                   "halogens, alkali metals, alkaline earth metals, everyday "
                   "metals (the Latin-symbol ones: Fe, Cu, Ag, Au, Pb…). "
                   "Typed names accept British spellings (aluminium, "
                   "sulphur, caesium).",
                   "Mixed bag 🎲: last in the list, open once a second set "
                   "is open. Each round draws ten elements at random from "
                   "every set the kid has unlocked, so it grows as they do "
                   "and is different every time. It keeps its own bests "
                   "and unlocks nothing."]},
            {"q": "How is a drill scored?",
             "a": "The Kahoot formula: each element is worth 1000 points for "
                  "an instant answer, shrinking to 500 at the 10-second "
                  "mark, 0 for a wrong answer; a match that took more than "
                  "one try pays half. A set of 10 maxes out at 10,000. A "
                  "best score is kept for every set × game × input mode "
                  "(noble gases typed is its own record, separate from "
                  "noble gases by multiple choice), so the drills are "
                  "meant to be replayed. The browser runs the game (so a "
                  "line turns green instantly) and the server re-grades and "
                  "re-scores the report; a round that claims impossible "
                  "speed, or more time than really passed, doesn't count."},
            {"q": "What do drills pay?",
             "a": "Score is the prize. XP only for +20 on the first "
                  "completion of a set and +10 for each new personal best — "
                  "so grinding the same set pays nothing once the best "
                  "stops moving. Drills never touch quest stats or streaks."},
            {"q": "Can I change the elements or sets?",
             "a": "backend/app/elements.py: ELEMENTS (number, symbol, name, "
                  "mass, and the made-up decoy name) and SETS. The decoy "
                  "must start like the symbol and must not be a real element "
                  "name or a Latin one — a check() enforces it. Ask in a dev "
                  "session."},
        ],
    },
    {
        "title": "👺 Mini-bosses",
        "items": [
            {"q": "What is it?",
             "a": "An elevated challenge halfway to the boss: the 3rd "
                  "question of a 5-question lesson, the 6th of a 10-question "
                  "quest (the question at floor(n/2), counting from 1). It "
                  "gets a one-beat intro card (“A MINI-BOSS BLOCKS THE "
                  "PATH!”), an orange banner, the boss music, and pays 1.5× "
                  "XP: 15 instead of 10. The boss at the end is unchanged at "
                  "double."},
            {"q": "Where does it appear?",
             "a": "Daily quests and course lessons (music and chemistry) — "
                  "the sessions that have a boss. Not expeditions or reading "
                  "quizzes. The question itself is whatever would have been "
                  "there anyway; the challenge is the moment, the clock "
                  "pausing on the intro card, and the bigger payout."},
            {"q": "Does it change progression?",
             "a": "A lesson is now worth 65 XP instead of 60; a 10-question "
                  "quest with everything right pays 5 XP more. Challenges "
                  "that overturn a mini-boss ruling pay the same 15."},
        ],
    },
    {
        "title": "🎓 The music students' page (/music)",
        "items": [
            {"q": "What is it and where is it?",
             "a": "A separate front door for a music class: the web app's "
                  "address followed by /music (for example "
                  "yourapp.vercel.app/music). It shows a welcome and one "
                  "button — Sign in with Google. No family code, no password, "
                  "no way to create one."},
            {"q": "What happens when a student signs in?",
             "a": ["A Google account the game hasn't seen gets a music-student "
                   "account on the spot, named with the student's first name, "
                   "and goes straight into lesson 1.",
                   "A returning student lands on the lesson list — or back in "
                   "a lesson they left unfinished.",
                   "A Google account already connected to a game player (your "
                   "own kids) signs in as that player and can use the page "
                   "too."]},
            {"q": "What are the rules on this page?",
             "a": ["Pausing or finishing a lesson shows the list of all "
                   "lessons, with the best score for each.",
                   "Lessons open in order: finishing a lesson — with ANY "
                   "score — opens the next.",
                   "Any open lesson can be taken again, even after 5 of 5. "
                   "The best score is kept.",
                   "One lesson at a time: an unfinished lesson has to be "
                   "finished before picking another.",
                   "The home screen's “Begin Learning Music” button still "
                   "uses its own rule (4 of 5 to move on). Say if you want "
                   "the two to match."]},
            {"q": "What can a music student NOT do?",
             "a": "Anything else. The server refuses a music-student account "
                  "quests, expeditions, the Reading Room, typing, the "
                  "leaderboard, messages, the phone and challenges — so it "
                  "can't spend AI credits, and classmates never see each "
                  "other. If one signs in to the main game, it's sent back "
                  "to /music. Reporting a question still works."},
            {"q": "How do I see the class?",
             "a": "Parent Zone → I'm the developer → Viewing: “Music "
                  "students”. Activity shows each lesson started and "
                  "finished with its score; the Family tab lists the "
                  "students. Only you can see it — that family has no usable "
                  "family code and isn't offered to other families to "
                  "connect with."},
            {"q": "Can I limit it to my school's accounts?",
             "a": "Yes. On Render set MUSIC_ALLOWED_DOMAINS to the school's "
                  "email domain (for example myschool.org; several separated "
                  "by commas). Then only those Google accounts can create a "
                  "music-student account. Left blank, ANY Google account "
                  "that finds the page can — it costs you no AI credits, but "
                  "it does create an account."},
            {"q": "Will a whole class on school wifi work?",
             "a": ["A class shares one internet address, and the game limits "
                   "requests per address. The music page's limits are sized "
                   "for that: 600 sign-ins and 3,000 lesson starts an hour, "
                   "and 1,200 requests a minute overall (raised from 240 for "
                   "everyone). A test of 35 students doing two lessons each "
                   "from one address passed.",
                   "The first student of the day waits 10–30 seconds while "
                   "the free backend wakes up. Open the page yourself a "
                   "minute before class."]},
        ],
    },
    {
        "title": "🏫 What to ask a school's IT team to allow",
        "items": [
            {"text": "For the music page as it is built today. “Allow” means "
                     "not blocked by the school's web filter, on port 443 "
                     "(ordinary secure web traffic)."},
            {"q": "Must allow — 3 addresses",
             "a": ["1. The web app's address — your Vercel address today, or "
                   "your own domain once you have one. Students type this.",
                   "2. summer-quest-api-ebns.onrender.com — the game's "
                   "server. Students never see it, but every answer goes "
                   "there.",
                   "3. accounts.google.com — Sign in with Google. A school "
                   "that uses Google accounts already allows it."]},
            {"q": "Nice to have — 2 addresses",
             "a": "fonts.googleapis.com and fonts.gstatic.com, for the "
                  "lettering. If they're blocked the page still works, with "
                  "plainer letters."},
            {"q": "Not needed from the school at all",
             "a": "The database (Supabase), the AI service (MiniMax) and "
                  "email (Resend). Only the game's server talks to those, "
                  "from outside the school."},
            {"q": "The part that isn't a web address",
             "a": ["If students sign in with SCHOOL Google accounts, the "
                   "school's Google administrator usually has to approve "
                   "this app first. Google Workspace for Education blocks "
                   "student accounts (under 18) from signing in to outside "
                   "apps the admin hasn't allowed. Ask IT to allow the app "
                   "by its Google client ID — the same value as "
                   "GOOGLE_CLIENT_ID on Render — for “Sign in with Google” "
                   "only. A blocked student sees a message with a "
                   "“request access” option, and the admin gets the request.",
                   "The admin has an easier switch too: allow under-18 users "
                   "into any app that asks ONLY for basic sign-in details. "
                   "This app is one of those. Source: Google Admin Help, "
                   "“Manage access to unconfigured third-party apps for users "
                   "designated as under 18” (checked December 2026).",
                   "The app asks Google only for the basics (name and email "
                   "to recognise the student). No Drive, Gmail or contacts.",
                   "Personal Gmail accounts need no approval."]},
            {"q": "Where do teachers, parents and students find this list?",
             "a": "On the music page's sign-in screen, before signing in: "
                  "“Can't get in at school? What to ask your IT team”. It "
                  "fills in this site's own address, the server's address "
                  "and the Google client ID, and has a button that copies "
                  "the whole request as a message to send to IT. If the "
                  "school blocks the site itself, they can't read it there "
                  "— send them the message yourself."},
            {"q": "Is it safe to show the Google client ID publicly?",
             "a": ["Yes. A client ID is public by design: it is already in "
                   "the code of every page that shows a Google button, and "
                   "in the address of Google's sign-in window. It identifies "
                   "the app; it doesn't unlock anything.",
                   "What stops someone else using it is Google's list of "
                   "allowed web addresses for the client (“Authorized "
                   "JavaScript origins”): the button only works on your "
                   "site. Keep that list to your own addresses.",
                   "The thing that must stay secret is a client SECRET. "
                   "This app doesn't use one for sign-in, and none is in the "
                   "code or on the page. Never paste one into a chat or the "
                   "repo."]},
            {"q": "Could it be fewer addresses?",
             "a": "Yes — two of ours could become one. The web app can pass "
                  "requests through to the server itself, so the school "
                  "would allow only your web address plus Google. It's a "
                  "small change that hasn't been made; ask for it if IT "
                  "prefers a shorter list."},
            {"q": "If you move to your own domain",
             "a": "Address 1 changes to the new domain, and it must be "
                  "added to the Google client's allowed origins and to "
                  "CORS_ORIGINS on Render (see “Using your own domain”)."},
            {"q": "Checked how?",
             "a": "A browser run of the music page recorded every address it "
                  "contacted: the web app, the server, accounts.google.com "
                  "and the two font addresses — nothing else. Google's own "
                  "sign-in window may load further Google addresses "
                  "(gstatic.com, googleusercontent.com); that part couldn't "
                  "be observed here because the test used a stand-in for "
                  "Google."},
        ],
    },
    {
        "title": "⌨️ Typing Practice and the question clock",
        "items": [
            {"q": "What is it?",
             "a": "Nine short typing drills on the home screen, home row first, "
                  "with an on-screen keyboard coloured by hand and a hint naming "
                  "the finger for each key. Lessons unlock in order. Built for "
                  "kids who run out the clock because typing is slow, not "
                  "thinking."},
            {"q": "What does a kid earn?",
             "a": "Passing any lesson (80% accuracy — speed doesn't matter) gives "
                  "+30 seconds on each of their next 10 questions, in quests, "
                  "expeditions and reading quizzes alike. The timer shows ⌨️+30 "
                  "while it's active."},
            {"q": "Can they stack it up?",
             "a": "No. Passing again tops the allowance back up to 10 questions; "
                  "it never goes above 10. To keep the extra time, keep "
                  "practicing. Repeating an earlier lesson counts."},
            {"q": "Does a timed-out or wrong question still use one up?",
             "a": "Yes — one is used per question faced, whatever the result."},
            {"q": "Could a kid cheat it?",
             "a": "The cursor only moves on the right key and paste is ignored. "
                  "The server checks the lesson was started, wasn't finished "
                  "impossibly fast, and met the accuracy bar — but it can't see "
                  "keystrokes, so a determined kid with developer tools could "
                  "fake a result. The prize is 30 seconds, not XP, so that's an "
                  "accepted limit."},
            {"q": "Where do I see it?",
             "a": "Each finished drill shows in the Activity tab with accuracy "
                  "and words per minute. The base time limit is still "
                  "QUESTION_SECONDS on Render (default 120)."},
        ],
    },
    {
        "title": "💬 Messages, 🔊 sounds, fonts",
        "items": [
            {"q": "What is Messages?",
             "a": ["Short private notes between players in the SAME family, "
                   "waiting in a mailbox until read. Home screen → 💬 Messages; "
                   "a purple “N new” badge shows unread mail.",
                   "Anyone can read what they're sent. SENDING unlocks at Level 3 "
                   "(MAIL_MIN_LEVEL on Render) — a progress reward like the "
                   "phone at Level 5. Locked kids see “sending unlocks at Level 3”.",
                   "500 characters per message, 300 kept per pair, 60 sends an "
                   "hour. Every send shows in Activity; the whole conversation "
                   "is readable here on the 💬 Messages tab (parents see their "
                   "own family; the developer picks a family).",
                   "An open conversation re-checks every 15 s and shows a small "
                   "“Checking for new messages…” line while it does. It only "
                   "redraws when something changed."]},
            {"q": "Kids want to message friends in OTHER families",
             "a": "Not built. Recommended design, pending the developer's call: "
                  "parent-approved friend codes on top of families — no search "
                  "or discovery, one parent issues a code for their kid, the "
                  "other parent redeems it for theirs, both Parent Zones can "
                  "read those threads, either parent can revoke. Leaderboard and "
                  "phone stay family-only."},
            {"q": "How do I add sounds and music?",
             "a": ["Drop MP3s into frontend/public/audio/sfx/ and /music/ using "
                   "the exact names in frontend/public/audio/README.md (that "
                   "file also has the format and loudness specs), commit, push. "
                   "Nothing else to configure.",
                   "Every file is optional. A build step writes a manifest of "
                   "what exists, so the game never requests a missing file.",
                   "Music starts on the kid's first tap (browsers block sound "
                   "before any interaction), fades between screens, pauses when "
                   "the tab is hidden, and is silent in Messages, calls and here.",
                   "The 🔊 button (picker, home, quest header) cycles sound on → "
                   "effects only → muted, remembered per device."]},
            {"q": "Fonts",
             "a": "Four: Playful (Fredoka), Friendly (Nunito), Clean (Inter) and "
                  "Book (Iowan Old Style / Palatino / Georgia serif). The "
                  "Paperback theme forces the Book serif while it's active."},
        ],
    },
    {
        "title": "📖 Reading Room rules",
        "items": [
            {"q": "When does the quiz button appear?",
             "a": "Only after the kid has scrolled to the end of the chapter "
                  "text (short chapters unlock at once; a chapter finished "
                  "earlier stays unlocked). Front matter — a dedication, a poem "
                  "to the reader, an author's introduction — is readable but "
                  "has no quiz at all: asked about a poem, the AI answers from "
                  "its memory of the story, which the kid hasn't read."},
            {"q": "A kid got interrupted mid-quiz",
             "a": "Every quest, expedition and chapter quiz has ⏸ Pause in the "
                  "top-left. It goes back to camp; the home button then says "
                  "“Finish your quest / expedition / chapter quiz” and resumes "
                  "at the same question with earlier answers locked in. The "
                  "clock for the current question restarts on resume. The "
                  "browser's own Back button leaves the app — the in-app "
                  "buttons are the way back."},
        ],
    },
    {
        "title": "❓ FAQ",
        "items": [
            {"q": "A kid saw “quest not found (already completed?)” on the Finish button.",
             "a": ["Fixed 2026-11-28. Cause: finishing a session deleted it on "
                   "the server, so if the reply never reached the device — a "
                   "weak signal, or the server restarting because a change "
                   "was just deployed — the second tap found nothing and the "
                   "kid was stuck. Their points had been saved; only the "
                   "summary screen was lost.",
                   "Now the server keeps each player's last summary and hands "
                   "it back if asked again, the app retries by itself once, "
                   "and if all else fails it returns home instead of "
                   "trapping the kid.",
                   "Worth knowing: every deploy restarts the backend for a "
                   "few seconds. A kid mid-question may see one failed tap; "
                   "trying again works."]},
            {"q": "“I tapped Home and nothing happened.”",
             "a": ["Fixed 2026-11-29. The free backend goes to sleep after "
                   "about 15 quiet minutes and takes 10–30 seconds to wake. "
                   "Home (and every Back link that leads home) used to wait "
                   "for the server before moving, so after a break it looked "
                   "dead. Kids were NOT signed out — a player's sign-in "
                   "doesn't expire with time.",
                   "Now it goes home immediately. The main quest button shows "
                   "“…” until the server answers; everything else on the "
                   "screen is usable.",
                   "If the server says the sign-in really has ended (signed "
                   "out, password reset), Home goes to the sign-in screen "
                   "instead of a stale home.",
                   "The first tap that needs the server after a long break "
                   "will still be slow — that's the free plan waking up."]},
            {"q": "“The right answer is always A or B.”",
             "a": ["Fixed 2026-12-04. Nothing was shuffling the choices when "
                   "a question was served (only music lessons did). The "
                   "hand-written question pack had the right answer at B 44% "
                   "of the time and at D only 11%; AI-written questions have "
                   "habits of their own. The earlier work on this (July) "
                   "fixed a different giveaway — the right answer being the "
                   "longest — not its position.",
                   "Now every multiple-choice question has its choices dealt "
                   "into a fresh order EVERY time it is served, in every "
                   "kind of quiz: daily quests, expeditions, chapter quizzes, "
                   "music lessons, and the command-line game. The same "
                   "question shows up in a different order next time.",
                   "Within one quiz the right answers are spread out: never "
                   "the same letter three times running, and no letter far "
                   "more often than the rest. Over many quizzes each letter "
                   "is right about a quarter of the time.",
                   "Explanations that name a choice (“Option B is a "
                   "metaphor”) are rewritten to match the new order.",
                   "A choice like “All of the above” stays last. One "
                   "hand-written question (“Both B and C”) keeps its written "
                   "order because its choices refer to each other.",
                   "A quiz that's paused and resumed keeps the order it had "
                   "— it only changes between serves, never mid-quiz."]},
            {"q": "A kid's device suddenly asks for a family code. Why?",
             "a": "The device was signed out when families went live, or the "
                  "family code was replaced, or it's a new device/browser. Type "
                  "the family's current code once. Kids who use Google sign-in "
                  "can skip the code with the Google button on that screen."},
            {"q": "“No family has that code.”",
             "a": "Typo, or the code was replaced. Check the current code in the "
                  "Family tab. After 10 wrong guesses in an hour from one "
                  "network, guesses are blocked for a while (“Too many "
                  "requests”) — wait, don't keep trying."},
            {"q": "Can one family see another family's kids at all?",
             "a": "No names, scores, mail, calls or activity cross over. The "
                  "only shared effect is anonymous: a reported question "
                  "disappears for everyone."},
            {"q": "What can a parent see?",
             "a": "Only their own family: sign-in/out times and what each kid "
                  "did, reported questions with the kid's answer, every Family "
                  "Mail conversation, and lockout requests. Never passwords."},
            {"q": "What can I see as developer?",
             "a": "Everything every parent can see, for every family — including "
                  "kids' mail. The privacy page says so. Treat it accordingly."},
            {"q": "What happens to mail when a kid moves family?",
             "a": "Their old conversations are kept but stop appearing in either "
                  "side's inbox, because the two are no longer in one family. "
                  "Moving them back brings the threads back."},
            {"q": "A kid signs in with Google on a brand-new device.",
             "a": "If the Google account is already connected to a player, the "
                  "Google button signs them straight in — no family code "
                  "needed. If it isn't connected yet, they're asked for the "
                  "family code and then pick which player they are."},
            {"q": "Can someone with the family code get into a kid's account?",
             "a": "No. The code shows names and allows creating a NEW player. "
                  "Each existing player still needs their own password or "
                  "Google account. A stranger with the code could add a player "
                  "and then mail the family's kids once they reach the mail "
                  "level — that's why the code is family-only, why a new "
                  "“Created their profile” entry shows in Activity, and why "
                  "the code can be replaced."},
            {"q": "Does the CLI still work?",
             "a": "Yes, unchanged. Anything it syncs lands in the Home family; "
                  "a player you've moved to another family stays there."},
            {"q": "Only 5 new players can be created per hour from one network.",
             "a": "That's the existing sign-up rate limit. A big household "
                  "setting up on one wifi may hit it — wait an hour for the "
                  "rest."},
            {"q": "I entered the developer key and it says it doesn't match.",
             "a": "It must equal SYNC_TOKEN on Render exactly. If SYNC_TOKEN is "
                  "blank on the server, leave the field blank."},
        ],
    },
    {
        "title": "🧪 Testing notes",
        "items": [
            {"text": "What was verified when Element Drills and mini-bosses were added (2026-12-20):"},
            {"q": "Automated API test — passed",
             "a": ["Element data check: unique numbers/symbols/names, decoys "
                   "carry the symbol's letters and aren't real or Latin names",
                   "Sets unlock in order (locked set → 403); finishing a set "
                   "pays +20 once; a worse round pays nothing; a better one "
                   "+10; finishing twice → 409",
                   "Server re-scoring: 10 right at 1s each = 9500; a wrong "
                   "answer scores 0 and a two-try match half; typed names "
                   "accept aluminium/sulphur/caesium; symbols are "
                   "case-insensitive; the name game's choices hold the real "
                   "name and the decoy",
                   "Rounds faster than 250ms an item, or claiming more time "
                   "than really passed, are refused",
                   "A chemistry lesson pays 10/10/15/10/20 with is_miniboss "
                   "on the 3rd answer — 65 XP a lesson"]},
            {"q": "Headless-browser pass — passed",
             "a": "Hub from the home button; match board with mouse-drawn "
                  "lines including a deliberate miss (red dashed line, name "
                  "stays selected, tap-tap completes it) through to the "
                  "result with +20 XP; the next set unlocked; name game by "
                  "multiple choice; symbol game typed (mixed case) and by "
                  "tiles; the lesson's mini-boss intro, banner and the boss "
                  "after it; a 420px-wide portrait phone gets the rotate "
                  "nudge and can play anyway. Not tested: real touch drags "
                  "on an iPad (pointer events + touch-action:none are the "
                  "standard recipe, but check one on a real tablet)."},
            {"text": "What was verified when Learning Chemistry was added (2026-12-20):"},
            {"q": "Automated API test — passed",
             "a": ["Both curricula pass the shared sanity check (30 questions "
                   "each, boss fifth, four distinct options, unique ids)",
                   "A regular player: lesson 1 pays 60 XP (65 since mini-bosses) and opens lesson 2; "
                   "3 of 5 on lesson 2 fails it and pays only the new right "
                   "answers; retaking it pays only the questions not yet paid; "
                   "quest stats, totals and streak untouched; all six done → "
                   "review mode; the unfinished lesson is returned to a repeat "
                   "start and shows in /active; complete is safe to ask twice",
                   "Music still starts, with its lesson info under both the "
                   "new `course` key and the old `music` key",
                   "A music-only account is refused the chemistry endpoint "
                   "(403) and still gets music"]},
            {"q": "Headless-browser pass — see below",
             "a": "Home screen shows both course buttons; a chemistry lesson "
                  "runs through to its summary and back."},
            {"text": "What was verified when families were built (2026-11-28):"},
            {"q": "Automated API isolation test — passed",
             "a": ["Legacy players with no family land in Home; roster needs the code",
                   "Leaderboard, standings, mail inbox, name uniqueness are per family",
                   "Cross-family mail read/send returns 404; cross-family calls "
                   "report the peer as offline and presence isn't shared",
                   "A parent token can't read, reset, restore or clear anything "
                   "in another family, even when asking for it by id",
                   "Parents can't use developer-only endpoints (invite, move, "
                   "one-time passwords, CLI sync)",
                   "Changing the parent password kills old parent tokens; "
                   "replacing the code kills the old code and signed-in players "
                   "receive the new one",
                   "CLI sync: new profiles go to Home, moved players stay moved",
                   "Wrong family codes are throttled after 10 per hour"]},
            {"q": "Headless-browser pass of the real UI — passed",
             "a": "Against a local server: family-code screen, wrong code, "
                  "developer sign-in, invite a family, join as a new kid, "
                  "scoped picker, parent sign-in (wrong then right password), "
                  "Family tab, change parent password, replace code, device "
                  "bounced to the code screen, Home roster by its code."},
            {"q": "NOT tested — check these by hand after deploying",
             "a": ["Google sign-in on the new family-code screen (needs the real "
                   "Google client; local runs have none)",
                   "Anything against production Postgres — tests ran on local "
                   "SQLite. First load after deploy reads every player in one "
                   "query; watch that the picker and leaderboard feel as fast "
                   "as before.",
                   "A real two-device Family Phone call inside one family",
                   "An old cached copy of the web app talking to the new "
                   "backend — it will fail to list players until refreshed"]},
            {"q": "Five-minute manual check after deploy",
             "a": ["Backend is fresh: the commit in the status box matches the "
                   "latest commit on main",
                   "Private/incognito window → you should see “Find your "
                   "family”, not a list of names",
                   "Type the Home code → only your own kids are listed (after "
                   "you've moved the others out)",
                   "Sign in as a kid → leaderboard and mail show only family",
                   "Sign in to the Parent Zone as another family's parent (use "
                   "their code + password) → only their kids appear anywhere",
                   "Open each kid's device once to confirm it got past the code "
                   "screen"]},
            {"q": "Typing Practice (2026-11-28) — what was checked",
             "a": ["API test, passed: lessons unlock in order; an unstarted, "
                   "instant or sloppy run earns nothing; a pass grants exactly "
                   "10 bonus questions; the 11th question is back to the base "
                   "time; the server honours the longer limit only while bonus "
                   "is left; resuming a session and CLI sync keep the bonus",
                   "Browser pass, passed: full lesson typed on a real keyboard "
                   "event stream, wrong-key hint, result card, home badge, "
                   "quest timer showing 150 with ⌨️+30",
                   "NOT tested: a tablet's on-screen keyboard, and whether the "
                   "drills feel right for an actual 11-year-old — watch one kid "
                   "do lesson 1"]},
            {"q": "Messages + audio engine (2026-11-28) — what was checked",
             "a": ["API test, passed: inbox ordering, Level-3 send gate, "
                   "self-send/empty/unknown/oversize rejected, cross-player "
                   "token rejected, unread counts in the player payload and "
                   "cleared on open, one thread for both directions, activity "
                   "line, parent view + gate, 300-message cap, profile merge "
                   "carries conversations",
                   "Browser pass, passed: write/reply with Enter, bubbles, "
                   "snippets with “You:”, home badge appears and clears, "
                   "Parent Zone 💬 Messages tab; a poll tick was measured to "
                   "remove zero DOM nodes (the reported “blink” did not "
                   "reproduce in Chromium — suspect a phone repaint)",
                   "Audio: no files exist yet, so only the plumbing ran — build "
                   "manifest, toggle, no console errors with an empty manifest. "
                   "NOT tested: actual playback, autoplay unlock on iOS, music "
                   "crossfades. Check on a phone once the first files land."]},
            {"q": "Reading Room quiz gate + Pause (2026-11-28) — what was checked",
             "a": ["API test, passed: a front-matter chapter (dedication, poem, "
                   "author's note) reports quizzable:false, the quiz start "
                   "returns 409 and no quiz is brewed for it; a real chapter "
                   "still quizzes",
                   "Browser pass, passed: a long chapter shows “read to the "
                   "end” with no quiz button until scrolled to the bottom, then "
                   "the button; the front-matter part shows “no quiz for this "
                   "part”; ⏸ Pause in a quest returns home, the home button "
                   "says Finish your quest, and resuming lands on the same "
                   "question with answers kept",
                   "Parser bumped to v7 so every book re-parses on its next "
                   "open (chapter numbering is unchanged; chapter 0 of "
                   "Treasure Island / Oz is the same text, now unquizzable)"]},
            {"q": "Question self-containment (2026-11-28) — what was checked",
             "a": ["Two live questions were corrected in the database by hand "
                   "(“tree trunk”; an option that named “the treehouse city” "
                   "when its passage only said “the city”), and a queued "
                   "session's mixed “Treehouse City” / “treehouse city” was "
                   "made consistently lowercase",
                   "Unit test, passed: the Talia question is dropped by the new "
                   "setting-leak filter; a passage that names the setting is "
                   "kept; non-passage questions are never affected",
                   "NOT tested: whether MiniMax follows the new stand-alone "
                   "rule in practice — skim a few fresh quests for options "
                   "that name a place the passage didn't"]},
            {"q": "Remove from family (2026-11-28) — what was checked",
             "a": ["API test, passed: a removed player disappears from the old "
                   "family's roster, leaderboard, mail and parent view; two "
                   "removed players can't see or mail each other; their old "
                   "family can't mail them; they keep playing with their "
                   "token; moving them into a family restores everything; "
                   "parents can't use the button",
                   "Browser pass, passed: remove from Home, appears under “Not "
                   "in a family yet”, move into a new family"]},
            {"q": "Connections, photos, ask-your-adult, email (2026-11-28) — what was checked",
             "a": ["API test, passed: nothing crosses before BOTH parents "
                   "agree; multi-family invite and accept; the inviter can't "
                   "accept their own invite; kids' tokens can't invite or "
                   "accept; messages and phone open together; with A–B and B–C "
                   "connected, A and C still can't see or call each other; "
                   "disconnect applies to the next call; leaderboards, rosters, "
                   "activity and resets stay separate; parents see only "
                   "threads involving their own kids",
                   "Ask your adult: once per 24 h, reaches only the kid's own "
                   "parents, another family can't dismiss it",
                   "Photos: only parents upload; non-images refused; visible "
                   "to own family, invited and connected families only",
                   "Email (with a stand-in for Resend): nothing sent while "
                   "unconfigured; invitation and acceptance reach the right "
                   "saved address with FAQ link, features and safety text; a "
                   "hostile family name can't inject HTML",
                   "Browser pass, passed: photo upload (a 2400×1800 image "
                   "stored as 1600×1200), invite two, accept, friend tagged in "
                   "the kid's Messages, ask flow and next-day block, parent "
                   "sees the request, disconnect, photo on the picker, public "
                   "FAQ page",
                   "NOT tested: a real email through Resend; the camera and "
                   "photo picker on a real phone (iPhone HEIC photos "
                   "especially); a real call between two connected families; "
                   "how the FAQ and emails read to an actual parent"]},
            {"q": "Parent sign-in with Google (2026-11-28) — what was checked",
             "a": ["API test with a stand-in for Google, passed: an "
                   "unconnected account gets nothing; connecting needs a "
                   "parent session (not a kid's); one tap then opens that "
                   "family only and is never the developer; a kid's Google "
                   "link never opens the Parent Zone; one account can't open "
                   "two families; removing an account ends its open session; "
                   "the password still works; parents' emails never appear "
                   "on the login roster",
                   "NOT tested: the real Google button on the Parent Zone "
                   "screens — it only renders with your live Google client "
                   "ID. Try it yourself: connect on the Family tab, exit, "
                   "then sign in with Google"]},
            {"q": "Shared leaderboard + accuracy ranking (2026-11-28) — what was checked",
             "a": ["API test, passed: an invitation alone shares nothing; "
                   "once accepted, both families' kids appear on each other's "
                   "board with the family tag; a third, unconnected family is "
                   "on nobody's board; 9/10 and 900/1000 report the same 90%; "
                   "under 10 answers is unranked; only leaderboard fields are "
                   "sent; rosters and activity stay separate; disconnecting "
                   "removes them at once",
                   "Browser pass, passed: both rankings, the tie showing two "
                   "🥈, the unranked row, the Everyone / My family switch",
                   "NOT checked: how kids react to an accuracy ranking"]},
            {"q": "Parent Zone auto sign-out (2026-11-28) — what was checked",
             "a": ["Browser test with simulated time, passed: 20 minutes of "
                   "use with a tap in the middle stays signed in; 16 quiet "
                   "minutes signs out with an explanation and clears the "
                   "saved sign-in; reopening within 15 minutes is still "
                   "signed in; reopening after 20 is not",
                   "API test, passed: a parent sign-in works at 11.9 hours "
                   "and is refused at 12.1; sign-ins from before this change "
                   "are refused once (parents sign in again)",
                   "NOT checked: a phone that sleeps with the Parent Zone "
                   "open — it should sign out when the screen comes back, "
                   "but that's worth trying once"]},
            {"q": "Learning Music (2026-11-28) — what was checked",
             "a": ["API test, passed: lessons come in fixed order; no answers "
                   "are sent to the browser; the 5th question is the boss and "
                   "pays double; 4 of 5 advances, fewer repeats the lesson; "
                   "each question pays XP once ever; shuffled options keep "
                   "the right key; a half-finished lesson resumes and blocks "
                   "other sessions; finishing all three switches to unpaid "
                   "review; quest stats, accuracy and streak are untouched",
                   "Browser pass, passed: the button is exactly as wide as "
                   "“Start today's quest”; a lesson played through including "
                   "the boss intro; the keep-going / back-to-camp choice; "
                   "pausing and resuming",
                   "NOT checked: the questions themselves with a real kid or "
                   "a music teacher — read them over"]},
            {"q": "Retry-safe Finish (2026-11-28) — what was checked",
             "a": ["API test, passed, for quests, expeditions and music: "
                   "asking to finish twice returns the same summary and pays "
                   "nothing twice; another player's token, no token, or a "
                   "made-up id still gets “not found”; only the most recent "
                   "session replays; an unfinished session still can't be "
                   "finished early",
                   "Browser test on an emulated iPhone, passed: the server "
                   "finished the lesson but the reply was dropped; tapping "
                   "Finish again reached the summary and “keep going” "
                   "started the next round",
                   "NOT checked: on a real iPhone, and chapter quizzes "
                   "specifically (they share the same code path)"]},
            {"q": "Boss intro animation (2026-11-29) — what was checked",
             "a": ["Browser test, timed, passed: “GET READY!” shows with the "
                   "boss visible from the first frame (20% size) and growing "
                   "to 100% over 2 s; at 2 s the words "
                   "flip to “THE BOSS APPROACHES…” and the boss stomps as "
                   "before; nothing on the card shifts position; the fight "
                   "button works throughout, as before; the question clock "
                   "only starts after it's tapped",
                   "Applies to every boss: daily quests and music lessons",
                   "NOT checked: how it feels on a real phone. The timing is "
                   "BOSS_READY_MS in Quest.jsx (and the 2s in boss-grow, "
                   "styles.css)"]},
            {"q": "Home link after a break (2026-11-29) — what was checked",
             "a": ["Emulated-iPhone test, passed: with the server taking 20 "
                   "seconds to answer, Home showed the home screen in 0.1 "
                   "seconds and the quest button filled in when the server "
                   "replied; with the sign-in ended, Home went to the sign-in "
                   "screen and cleared the saved sign-in; with no connection, "
                   "Home still showed the home screen",
                   "NOT checked: against the real sleeping Render backend"]},
            {"q": "Music students' page (2026-12-04) — what was checked",
             "a": ["API test with a stand-in for Google, passed: a new Google "
                   "account becomes a music student; lessons are locked in "
                   "order; finishing with 0 of 5 still opens the next; any "
                   "open lesson can be retaken and the best score is kept; "
                   "an unfinished lesson resumes; music students are refused "
                   "13 other endpoints, the phone and challenges; classmates "
                   "can't see each other; the class isn't reachable by "
                   "family code or offered for connecting; the school-domain "
                   "lock works; the home-screen rule (4 of 5) is unchanged",
                   "35 students doing two lessons each from one address, "
                   "with the real limits on: no one refused",
                   "Emulated-iPhone run, passed: only a Google button on the "
                   "sign-in screen; straight into lesson 1; pause shows the "
                   "list; finishing unlocks lesson 2; retake; reload resumes; "
                   "the main game doesn't share the sign-in; a music account "
                   "signing in to the main game is sent to /music; sign out",
                   "NOT tested: the real Google button and a real school "
                   "Google account (needs your live client ID and the "
                   "school's approval); the page on Vercel at /music; a real "
                   "class at once on the real server"]},
            {"q": "Answer positions shuffled every serve (2026-12-04) — what was checked",
             "a": ["All 201 hand-written multiple-choice questions dealt 40 "
                   "times: the right answer landed on A, B, C and D 25% each "
                   "(±0.3); the key always pointed at the same right choice; "
                   "no choice was lost or duplicated; the stored questions "
                   "were never altered",
                   "400 random 10-question quizzes: never three of the same "
                   "letter in a row, never more than four of one letter",
                   "Through the real app: 120 quest questions, 150 "
                   "expedition questions and 200 music questions served — "
                   "all four letters used, none above 31%; answering with "
                   "the dealt key was always marked correct; the browser "
                   "received the dealt order; one music lesson served six "
                   "times came out in six different orders; a resumed quiz "
                   "kept its order",
                   "Explanations naming a choice followed it in 30 of 30 "
                   "deals; “All of the above” stayed last",
                   "NOT checked with live AI-written questions (no AI calls "
                   "from tests) — they go through the same code. Chapter "
                   "quizzes use the same call but weren't served end to end "
                   "here"]},
            {"q": "How to test changes locally",
             "a": ["Engine/API tests with AI and network mocked — never call "
                   "MiniMax from dev",
                   "npm run build in frontend/",
                   "Headless-Chromium pass against a local uvicorn; local SQLite "
                   "is automatic when DATABASE_URL is unset (data/ holds it)",
                   "For families specifically: always test with TWO families "
                   "and try to reach across from each side"]},
        ],
    },
    {
        "title": "⚙️ Deploying and operations",
        "items": [
            {"q": "How does a change go live?",
             "a": "Push to main. Vercel builds the web app; a GitHub Action "
                  "calls Render's deploy hook for the backend. Compare the "
                  "commit in the status box with main to confirm the backend "
                  "caught up."},
            {"q": "The backend deploy failed or looks stale.",
             "a": "GitHub → Actions → the deploy workflow → Run workflow "
                  "re-kicks it without a dummy commit."},
            {"q": "Changing settings (SYNC_TOKEN, MINIMAX_MODEL, "
                  "QUESTION_SECONDS, GOOGLE_CLIENT_ID)",
             "a": "Render dashboard → Environment, or export the variables and "
                  "run scripts/deploy_render.sh. Google sign-in also needs "
                  "VITE_GOOGLE_CLIENT_ID on Vercel. Changing SYNC_TOKEN signs "
                  "you out of this view and must be matched on CLI machines."},
            {"q": "Do NOT make the GitHub repo private (yet).",
             "a": "Render clones it anonymously; going private breaks every "
                  "backend deploy while Vercel keeps working, so the two drift "
                  "apart silently. Connect Render's GitHub App and verify a "
                  "deploy first."},
            {"q": "The first request of the day is slow.",
             "a": "Free Render instances sleep after ~15 idle minutes and take "
                  "10–30 seconds to wake. Free Supabase projects pause after "
                  "about a week unused."},
            {"q": "Still on the to-do list",
             "a": ["Reading Room: glance at all eight books' chapter lists once",
                   "Rotate the MiniMax API key (it was pasted through chat)",
                   "Look at the open Dependabot alert"]},
        ],
    },
]


# ─── Public release notes ────────────────────────────────────────────────────
# RELEASE_NOTES.md at the repo root is the public "what's new". The Guide tab
# shows it, rendered, after everything else. The renderer below covers only
# the Markdown that file uses (headings, bullets, paragraphs, **bold**,
# *italic*, `code`, [links](https://…)) and escapes everything first, so the
# output is safe to drop into the page.

import html
import re

from quest import config

RELEASE_NOTES_PATH = config.ROOT / "RELEASE_NOTES.md"


def _inline(text):
    text = html.escape(text, quote=True)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![*\w])\*([^*\s][^*]*)\*(?!\w)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
                  r'<a href="\2" target="_blank" rel="noopener">\1</a>', text)
    return text


def render_markdown(md):
    out, para, item = [], [], None
    in_list = False

    def flush():
        nonlocal para, item, in_list
        if item is not None:
            out.append(f"<li>{_inline(' '.join(item))}</li>")
            item = None
        if para:
            out.append(f"<p>{_inline(' '.join(para))}</p>")
            para = []

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for raw in md.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        heading = re.match(r"^(#{1,4})\s+(.*)$", line)
        if not stripped:
            flush()
            close_list()
        elif heading:
            flush()
            close_list()
            level = min(len(heading.group(1)) + 1, 5)  # page already has an h1
            out.append(f"<h{level}>{_inline(heading.group(2))}</h{level}>")
        elif re.match(r"^[-*]\s+", stripped):
            flush()
            if not in_list:
                out.append("<ul>")
                in_list = True
            item = [re.sub(r"^[-*]\s+", "", stripped)]
        elif item is not None:
            item.append(stripped)  # wrapped continuation of a bullet
        else:
            close_list()
            para.append(stripped)
    flush()
    close_list()
    return "\n".join(out)


def release_notes_html():
    try:
        return render_markdown(RELEASE_NOTES_PATH.read_text(encoding="utf-8"))
    except OSError:
        return ""
