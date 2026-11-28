"""Typing Practice: short two-handed typing drills that earn extra time.

Some kids run out the question clock because typing is slow, not thinking.
Passing a drill grants +BONUS_SECONDS on each of the player's next
BONUS_QUESTIONS questions (any kind of session). The grant refills to
BONUS_QUESTIONS rather than stacking, so the way to keep the extra time is
to keep practicing — which is the point.

Deliberately basic: home row first (index fingers on F and J), one hand,
then the other, then both, then a few reaches. Lessons unlock in order.

The browser runs the drill (the cursor only advances on the right key and
counts misses); the server owns what a lesson is, when it was started, and
whether the result earns anything. It can't see keystrokes, so it checks
what it can: the lesson was started, it took a humanly possible time, and
accuracy is high enough. Low stakes by design — the reward is a little
more time, not XP.

Player fields:
  time_bonus_left  questions that still get the extra seconds
  typing           {"done": [lesson numbers passed], "run": {lesson, at}}
"""
from datetime import datetime, timezone

BONUS_SECONDS = 30
BONUS_QUESTIONS = 10
PASS_ACCURACY = 0.80      # beginners miss keys; this is practice, not a test
MAX_CHARS_PER_SECOND = 12  # ~145 wpm: faster than this wasn't typed by hand
MAX_RUN_SECONDS = 30 * 60

LESSONS = [
    {"title": "Home base: F and J",
     "tip": "Rest your two pointer fingers on F and J — feel the little bumps. "
            "Thumbs float over the space bar.",
     "keys": "fj",
     "lines": ["fff jjj fff jjj", "fj fj jf jf", "ffj jjf fjf jfj"]},
    {"title": "Left hand home row: A S D F",
     "tip": "Left hand only: pinky on A, ring finger on S, middle on D, pointer on F.",
     "keys": "asdf",
     "lines": ["asdf asdf fdsa", "add dad sad fad", "a sad dad adds"]},
    {"title": "Right hand home row: J K L ;",
     "tip": "Right hand only: pointer on J, middle on K, ring finger on L, pinky on ;",
     "keys": "jkl;",
     "lines": ["jkl; jkl; ;lkj", "jk kl l; jl", "kl; jl; jk; lj"]},
    {"title": "Both hands on the home row",
     "tip": "All eight fingers stay home. Let the hand that isn't typing rest in place.",
     "keys": "asdfjkl;",
     "lines": ["ask a lad", "a sad fall", "dad asks all", "a flask falls; a lass asks"]},
    {"title": "Reach up: E and I",
     "tip": "Middle fingers reach up — left for E, right for I — then come straight back home.",
     "keys": "ei",
     "lines": ["ded kik ded kik", "like side feed kid", "kids like salads", "a field is a safe idea"]},
    {"title": "Reach up: R and U",
     "tip": "Pointer fingers reach up — left for R, right for U — and return to F and J.",
     "keys": "ru",
     "lines": ["frf juj frf juj", "rule fur sure ride", "a fair ruler leads us", "use a red fused jar"]},
    {"title": "Stretch sideways: G and H",
     "tip": "Pointer fingers slide one key toward the middle — left for G, right for H.",
     "keys": "gh",
     "lines": ["fgf jhj fgf jhj", "glad hall half high", "he had a huge hug", "she laughs; he sighs"]},
    {"title": "Reach for T, O and N",
     "tip": "Left pointer up to T, right ring finger up to O, right pointer down to N.",
     "keys": "ton",
     "lines": ["ftf lol jnj", "not too late; note it", "no one told us to run", "the dog ran into the fort"]},
    {"title": "Both hands together",
     "tip": "Eyes on the screen, not your hands. Slow and right beats fast and wrong.",
     "keys": "",
     "lines": ["the kids ran to the lake", "tell her to finish the song",
               "it is fun to learn a skill", "lift the lid and look inside"]},
]


def _state(p):
    t = p.setdefault("typing", {})
    t.setdefault("done", [])
    return t


def _unlocked(p, n):
    return n == 0 or (n - 1) in _state(p)["done"]


def overview(p):
    done = _state(p)["done"]
    return {
        "bonus_left": int(p.get("time_bonus_left", 0)),
        "bonus_seconds": BONUS_SECONDS,
        "bonus_questions": BONUS_QUESTIONS,
        "lessons": [
            {"n": n, "title": l["title"], "done": n in done,
             "unlocked": _unlocked(p, n)}
            for n, l in enumerate(LESSONS)
        ],
    }


def start(p, n):
    """Hand out a lesson and note when it began (IndexError: no such lesson;
    PermissionError: not unlocked yet). One player write, at a boundary."""
    from . import engine
    lesson = LESSONS[n] if 0 <= n < len(LESSONS) else None
    if lesson is None:
        raise IndexError("no such lesson")
    if not _unlocked(p, n):
        raise PermissionError("finish the lesson before this one first")
    _state(p)["run"] = {"lesson": n,
                        "at": datetime.now(timezone.utc).isoformat()}
    engine.save_player(p)
    return {"n": n, **lesson, "pass_accuracy": PASS_ACCURACY}


def finish(p, n, mistakes):
    """Score a finished drill. A pass marks the lesson done and refills the
    extra-time allowance. ValueError when the run doesn't check out."""
    from . import engine
    t = _state(p)
    run = t.get("run") or {}
    if run.get("lesson") != n or not (0 <= n < len(LESSONS)):
        raise ValueError("start the lesson first")
    chars = sum(len(line) for line in LESSONS[n]["lines"])
    elapsed = (datetime.now(timezone.utc)
               - datetime.fromisoformat(run["at"])).total_seconds()
    if elapsed < chars / MAX_CHARS_PER_SECOND or elapsed > MAX_RUN_SECONDS:
        t.pop("run", None)
        engine.save_player(p)
        raise ValueError("that run didn't count — start the lesson again")
    mistakes = max(0, int(mistakes))
    accuracy = chars / (chars + mistakes)
    wpm = round((chars / 5) / (elapsed / 60))
    passed = accuracy >= PASS_ACCURACY
    t.pop("run", None)
    if passed:
        if n not in t["done"]:
            t["done"].append(n)
        p["time_bonus_left"] = BONUS_QUESTIONS
    engine.save_player(p)
    engine.log_activity(p, "typing_done", {
        "lesson": n + 1, "title": LESSONS[n]["title"], "passed": passed,
        "accuracy": round(accuracy * 100), "wpm": wpm,
    })
    return {
        "passed": passed,
        "accuracy": round(accuracy * 100),
        "wpm": wpm,
        "pass_accuracy": round(PASS_ACCURACY * 100),
        "bonus_left": int(p.get("time_bonus_left", 0)),
        "bonus_seconds": BONUS_SECONDS,
        "next": n + 1 if passed and n + 1 < len(LESSONS) else None,
        "player": engine.public_player(p),
    }
