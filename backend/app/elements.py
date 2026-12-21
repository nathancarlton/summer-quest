"""Element Drills: flash-card games on the periodic table, scored by speed.

Three games on the same sets of elements:
  match     draw a line from each element name to its symbol box
  names     the symbol is shown — give the name (multiple choice or typed)
  symbols   the name is shown — give the symbol (multiple choice or typed)

They are meant to be played over and over, so the prize is the SCORE, not
XP: each item pays up to 1000 points, shrinking with how long it took
(the Kahoot formula: 1000 × (1 − (seconds / limit) / 2), so an instant
answer is 1000 and one at the limit is 500; wrong is 0; a match that took
more than one try pays half). XP is paid only for a first completion of a
set (+FIRST_XP) and for beating one's own best score (+BEST_XP).

Sets unlock in order: finishing one (any score) opens the next.

The browser runs the game — it holds the pairs so it can light a line green
the instant it lands — and the server owns the record: it re-grades every
answer against its own key, re-scores from the reported times, and checks
the run was started, took a humanly possible time and wasn't rushed faster
than the times claim. The key the browser gets is the periodic table, which
is not a secret; a kid who reads the network tab to win a flash-card game
has learned the elements.

Personal bests are kept per set, per game AND per input mode (typing a
name is harder than picking it), under the keys "set:match",
"set:names:mc", "set:names:type", "set:symbols:mc", "set:symbols:type".

Player field:
  elements  {"done": [set keys finished], "best": {record key: {best, last, tries}},
             "run": {set, game, input, at, items}}
"""
import random
import re
from datetime import datetime, timezone

FIRST_XP = 20   # first completion of a set (any game)
BEST_XP = 10    # each new personal best after that
ITEM_LIMIT = 10.0   # seconds; answers slower than this still score 500
MAX_POINTS = 1000
MIN_MS_PER_ITEM = 250  # faster than this across a run wasn't a human
MAX_RUN_SECONDS = 20 * 60

GAMES = ("match", "names", "symbols")
INPUTS = ("mc", "type")
# Every kind of round a set can be played as — each with its own best.
VARIANTS = ("match", "names:mc", "names:type", "symbols:mc", "symbols:type")


def record_key(set_key, game, inp):
    return f"{set_key}:{game}" if game == "match" else f"{set_key}:{game}:{inp}"

# number, symbol, name, atomic mass, a MADE-UP decoy name that carries the
# symbol's letters (for the multiple-choice name game, so "Na" tempts with
# Natillium as well as Sodium). Decoys must never be a real element name or
# an element's Latin name.
ELEMENTS = [
    (1, "H", "Hydrogen", 1.008, "Hadrolite"),
    (2, "He", "Helium", 4.003, "Heliodine"),
    (3, "Li", "Lithium", 6.94, "Lirodium"),
    (4, "Be", "Beryllium", 9.012, "Beratine"),
    (5, "B", "Boron", 10.81, "Bastium"),
    (6, "C", "Carbon", 12.011, "Cralium"),
    (7, "N", "Nitrogen", 14.007, "Nortium"),
    (8, "O", "Oxygen", 15.999, "Obsidium"),
    (9, "F", "Fluorine", 18.998, "Flarium"),
    (10, "Ne", "Neon", 20.180, "Nebulite"),
    (11, "Na", "Sodium", 22.990, "Natillium"),
    (12, "Mg", "Magnesium", 24.305, "Magrolite"),
    (13, "Al", "Aluminum", 26.982, "Alvenite"),
    (14, "Si", "Silicon", 28.085, "Sirium"),
    (15, "P", "Phosphorus", 30.974, "Prestium"),
    (16, "S", "Sulfur", 32.06, "Sarvonite"),
    (17, "Cl", "Chlorine", 35.45, "Clarium"),
    (18, "Ar", "Argon", 39.948, "Arvenite"),
    (19, "K", "Potassium", 39.098, "Kelorite"),
    (20, "Ca", "Calcium", 40.078, "Cavenium"),
    (26, "Fe", "Iron", 55.845, "Ferrolite"),
    (28, "Ni", "Nickel", 58.693, "Nirvium"),
    (29, "Cu", "Copper", 63.546, "Cubrium"),
    (30, "Zn", "Zinc", 65.38, "Zandrite"),
    (35, "Br", "Bromine", 79.904, "Brastium"),
    (36, "Kr", "Krypton", 83.798, "Kravium"),
    (37, "Rb", "Rubidium", 85.468, "Rabolite"),
    (38, "Sr", "Strontium", 87.62, "Serrodine"),
    (47, "Ag", "Silver", 107.87, "Agranite"),
    (50, "Sn", "Tin", 118.71, "Sanorite"),
    (53, "I", "Iodine", 126.90, "Illurium"),
    (54, "Xe", "Xenon", 131.29, "Xerolite"),
    (55, "Cs", "Cesium", 132.91, "Cestrium"),
    (56, "Ba", "Barium", 137.33, "Balvonite"),
    (78, "Pt", "Platinum", 195.08, "Patrolite"),
    (79, "Au", "Gold", 196.97, "Aurelite"),
    (80, "Hg", "Mercury", 200.59, "Hagrium"),
    (82, "Pb", "Lead", 207.2, "Pablonite"),
    (85, "At", "Astatine", 210, "Atrevium"),
    (86, "Rn", "Radon", 222, "Ranolite"),
    (87, "Fr", "Francium", 223, "Frestium"),
    (88, "Ra", "Radium", 226, "Ravonite"),
]
BY_NUMBER = {e[0]: e for e in ELEMENTS}

# Spellings a typed answer may use besides the one on the card.
ALSO_CALLED = {
    "Aluminum": ["aluminium"],
    "Sulfur": ["sulphur"],
    "Cesium": ["caesium"],
}

SETS = [
    {"key": "first10", "title": "Elements 1–10", "emoji": "🔟",
     "blurb": "Hydrogen to neon — the lightest atoms, in order.",
     "numbers": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]},
    {"key": "next10", "title": "Elements 11–20", "emoji": "🔢",
     "blurb": "Sodium to calcium — the next row of the table.",
     "numbers": [11, 12, 13, 14, 15, 16, 17, 18, 19, 20]},
    {"key": "noble", "title": "Noble gases", "emoji": "🎈",
     "blurb": "The column on the far right. They hardly react with anything.",
     "numbers": [2, 10, 18, 36, 54, 86]},
    {"key": "halogens", "title": "Halogens", "emoji": "🧂",
     "blurb": "One column in from the right — salt-makers.",
     "numbers": [9, 17, 35, 53, 85]},
    {"key": "alkali", "title": "Alkali metals", "emoji": "💥",
     "blurb": "The first column — soft metals that fizz in water.",
     "numbers": [3, 11, 19, 37, 55, 87]},
    {"key": "alkaline", "title": "Alkaline earth metals", "emoji": "🦴",
     "blurb": "The second column — calcium in your bones, magnesium in fireworks.",
     "numbers": [4, 12, 20, 38, 56, 88]},
    {"key": "metals", "title": "Everyday metals", "emoji": "🔩",
     "blurb": "Coins, wires and jewelry — with the tricky Latin symbols.",
     "numbers": [26, 28, 29, 30, 47, 50, 78, 79, 80, 82]},
]
SET_BY_KEY = {s["key"]: s for s in SETS}

# The mixed bag: ten elements drawn fresh each round from every set the
# player has unlocked. Opens once a second set is open (so it's never just
# set 1 again), sits last in the list, unlocks nothing itself.
MIXED = {"key": "mixed", "title": "Mixed bag", "emoji": "🎲",
         "blurb": "Ten elements drawn from every set you've opened — different every time.",
         "numbers": []}
MIXED_COUNT = 10
SET_BY_KEY[MIXED["key"]] = MIXED


def _card(num):
    n, sym, name, mass, _ = BY_NUMBER[num]
    return {"number": n, "symbol": sym, "name": name, "mass": mass}


def _state(p):
    e = p.setdefault("elements", {})
    e.setdefault("done", [])
    e.setdefault("best", {})
    return e


def _unlocked(p, i):
    return i == 0 or SETS[i - 1]["key"] in _state(p)["done"]


def _unlocked_sets(p):
    return [s for i, s in enumerate(SETS) if _unlocked(p, i)]


def _mixed_unlocked(p):
    return len(_unlocked_sets(p)) >= 2


def _mixed_pool(p):
    return sorted({n for s in _unlocked_sets(p) for n in s["numbers"]})


def check():
    """Data sanity: unique numbers/symbols/names, decoys aren't real names
    (or Latin ones), every set's numbers exist. AssertionError names it."""
    nums = [e[0] for e in ELEMENTS]
    assert len(set(nums)) == len(nums), "duplicate atomic number"
    syms = [e[1] for e in ELEMENTS]
    assert len(set(syms)) == len(syms), "duplicate symbol"
    names = {e[2].lower() for e in ELEMENTS}
    latin = {"natrium", "kalium", "ferrum", "cuprum", "argentum", "stannum",
             "aurum", "hydrargyrum", "plumbum", "stibium", "wolfram"}
    for n, sym, name, mass, decoy in ELEMENTS:
        assert decoy.lower() not in names | latin, f"{decoy} is a real name"
        assert decoy[0].upper() == sym[0], f"{decoy} should start like {sym}"
        assert re.search(".*".join(re.escape(ch) for ch in sym.lower()), decoy.lower()), \
            f"{decoy} should carry the letters of {sym}"
    for s in SETS:
        assert all(n in BY_NUMBER for n in s["numbers"]), f"{s['key']}: unknown number"
    assert len(set(s["key"] for s in SETS)) == len(SETS)
    return len(ELEMENTS)


def overview(p):
    st = _state(p)
    def row(s, count, unlocked):
        return {"key": s["key"], "title": s["title"], "emoji": s["emoji"],
                "blurb": s["blurb"], "count": count,
                "done": s["key"] in st["done"], "unlocked": unlocked,
                "best": {v: st["best"].get(f"{s['key']}:{v}", {}).get("best")
                         for v in VARIANTS}}
    rows = [row(s, len(s["numbers"]), _unlocked(p, i)) for i, s in enumerate(SETS)]
    rows.append(row(MIXED, min(MIXED_COUNT, len(_mixed_pool(p))), _mixed_unlocked(p)))
    return {"first_xp": FIRST_XP, "best_xp": BEST_XP, "max_points": MAX_POINTS,
            "sets": rows}


def _choices(num, game):
    """Four options for a multiple-choice item: the right one, a made-up
    name carrying the symbol's letters (name game), and real elements —
    preferring ones that start with the same letter, which is where the
    confusion really lives."""
    n, sym, name, _, decoy = BY_NUMBER[num]
    field = 2 if game == "names" else 1
    right = BY_NUMBER[num][field]
    others = [e for e in ELEMENTS if e[0] != num]
    # "Na" tempts with Neon and Nickel, "Fe" with F and Fr.
    same = [e for e in others if e[field][0] == sym[0]]
    rest = [e for e in others if e[field][0] != sym[0]]
    random.shuffle(same); random.shuffle(rest)
    pool = [e[field] for e in same + rest]
    opts = [right]
    if game == "names":
        opts.append(decoy)
    for o in pool:
        if len(opts) >= 4:
            break
        if o not in opts:
            opts.append(o)
    random.shuffle(opts)
    if game == "symbols":
        return [{"symbol": o, "number": next(e[0] for e in ELEMENTS if e[1] == o)} for o in opts]
    return opts


def start(p, set_key, game, inp):
    """Deal a round and note when it began. One player write, at a
    boundary. KeyError: no such set/game; PermissionError: locked."""
    from . import engine
    if set_key not in SET_BY_KEY or game not in GAMES:
        raise KeyError("no such drill")
    inp = inp if game != "match" else "match"
    if game != "match" and inp not in INPUTS:
        raise KeyError("no such drill")
    s = SET_BY_KEY[set_key]
    if set_key == MIXED["key"]:
        if not _mixed_unlocked(p):
            raise PermissionError("open a second set first")
        pool = _mixed_pool(p)
        nums = random.sample(pool, min(MIXED_COUNT, len(pool)))
    else:
        i = SETS.index(s)
        if not _unlocked(p, i):
            raise PermissionError("finish the set before this one first")
        nums = s["numbers"][:]
        random.shuffle(nums)
    items = [_card(n) for n in nums]
    out = {"set": {"key": s["key"], "title": s["title"], "emoji": s["emoji"]},
           "game": game, "input": inp, "item_limit": ITEM_LIMIT,
           "max_points": MAX_POINTS}
    if game == "match":
        right = nums[:]
        random.shuffle(right)
        out["names"] = [{"number": n, "name": BY_NUMBER[n][2]} for n in nums]
        out["symbols"] = [_card(n) for n in right]
    else:
        for it in items:
            if inp == "mc":
                it["choices"] = _choices(it["number"], game)
        out["items"] = items
    _state(p)["run"] = {"set": s["key"], "game": game, "input": inp,
                        "at": datetime.now(timezone.utc).isoformat(),
                        "items": nums}
    engine.save_player(p)
    return out


def _points(ms, tries=1):
    secs = max(0.0, min(ITEM_LIMIT, (ms or 0) / 1000.0))
    pts = round(MAX_POINTS * (1 - (secs / ITEM_LIMIT) / 2))
    return pts // 2 if tries > 1 else pts


def _norm(s):
    return re.sub(r"[^a-z]", "", str(s or "").lower())


def _name_ok(num, given):
    name = BY_NUMBER[num][2]
    return _norm(given) in {_norm(name)} | {_norm(a) for a in ALSO_CALLED.get(name, [])}


def finish(p, set_key, answers):
    """Grade and score a finished run from the browser's report: one entry
    per item — {number, answer, ms, tries} — in any order. ValueError when
    the run doesn't check out (not started, too fast, too slow, wrong set)."""
    from . import engine
    st = _state(p)
    run = st.get("run") or {}
    if run.get("set") != set_key or set_key not in SET_BY_KEY:
        raise ValueError("start the drill first")
    game, inp, nums = run["game"], run["input"], run["items"]
    elapsed = (datetime.now(timezone.utc)
               - datetime.fromisoformat(run["at"])).total_seconds()
    st.pop("run", None)
    claimed = sum(max(0, int(a.get("ms") or 0)) for a in answers) / 1000.0
    if (elapsed > MAX_RUN_SECONDS or claimed > elapsed + 2
            or claimed * 1000 < MIN_MS_PER_ITEM * len(nums)):
        engine.save_player(p)
        raise ValueError("that run didn't count — start the drill again")
    by_num = {int(a.get("number", 0)): a for a in answers}
    score, right, rows = 0, 0, []
    for n in nums:
        a = by_num.get(n, {})
        given = a.get("answer")
        if game == "match" or game == "symbols":
            ok = given is not None and (
                int(given) == n if game == "match" else _norm(given) == _norm(BY_NUMBER[n][1]))
        else:
            ok = _name_ok(n, given)
        tries = max(1, int(a.get("tries") or 1))
        pts = _points(a.get("ms"), tries) if ok else 0
        score += pts
        right += int(ok)
        rows.append({"number": n, "symbol": BY_NUMBER[n][1], "name": BY_NUMBER[n][2],
                     "correct": ok, "points": pts})
    rec = st["best"].setdefault(record_key(set_key, game, inp), {"tries": 0})
    rec["tries"] += 1
    rec["last"] = score
    prev_best = rec.get("best")
    new_best = prev_best is None or score > prev_best
    if new_best:
        rec["best"] = score
    first = set_key not in st["done"]
    if first:
        st["done"].append(set_key)
    xp = (FIRST_XP if first else 0) + (BEST_XP if new_best and prev_best is not None else 0)
    p["xp"] += xp
    engine.save_player(p)
    s = SET_BY_KEY[set_key]
    engine.log_activity(p, "elements_done", {
        "set": s["title"], "game": game, "input": inp, "score": score,
        "right": right, "total": len(nums), "best": new_best, "xp": xp,
    })
    i = SETS.index(s) if s in SETS else len(SETS)
    return {
        "score": score, "right": right, "total": len(nums),
        "max_points": MAX_POINTS * len(nums),
        "best": rec["best"], "new_best": new_best, "first": first,
        "xp_gained": xp, "rows": rows,
        "next": SETS[i + 1]["key"] if i + 1 < len(SETS) else None,
        "player": engine.public_player(p),
    }
