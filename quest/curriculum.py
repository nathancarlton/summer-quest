"""Shared machinery for the FIXED-curriculum subjects (Learning Music,
Learning Chemistry): hand-written multiple-choice questions served five at
a time, in a set order, the fifth of every set the boss.

Each subject module (quest/music.py, quest/chemistry.py) defines its KEY,
LABEL, EMOJI and UNITS and gets all_sets/total_sets/serve/check from here.
A question lists its options with the CORRECT ONE FIRST; they're shuffled
at serve time, so position never gives the answer away — and so the answer
key can't get out of step with the options.

To add to a curriculum: append whole sets of five to a unit (or add a
unit). Never reorder or renumber existing questions — players' progress is
stored as "sets completed", and each question's id is how the game knows
its XP has already been paid.
"""
import copy
import random

from . import bank

SET_SIZE = 5
PASS_MARK = 4  # right answers (of 5) needed to move on to the next set


def all_sets(units):
    """Every set in curriculum order, each tagged with where it sits."""
    out = []
    for unit in units:
        for i, questions in enumerate(unit["sets"]):
            out.append({"unit": unit["title"], "unit_key": unit["key"],
                        "set_in_unit": i + 1, "sets_in_unit": len(unit["sets"]),
                        "questions": questions})
    return out


def total_sets(units):
    return sum(len(u["sets"]) for u in units)


def serve(units, set_index, category):
    """The questions of one set as servable MC questions: options shuffled,
    lettered, with the answer letter worked out from the shuffle."""
    entry = all_sets(units)[set_index]
    letters = "ABCD"
    out = []
    for src in entry["questions"]:
        q = copy.deepcopy(src)
        correct = q["options"][0]
        options = q["options"][:]
        random.shuffle(options)
        out.append({
            "id": q["id"], "category": category, "type": "mc",
            "term": q["term"], "boss": bool(q.get("boss")),
            "question": q["question"], "passage": None,
            "options": [f"{letters[i]}. {o}" for i, o in enumerate(options)],
            "answer": letters[options.index(correct)],
            "explanation": q["explanation"],
        })
    # Same dealing as every other quiz: spread over the letters, no runs.
    return entry, bank.rotate_answers(out)


def check(units, prefix=None):
    """Curriculum sanity: five per set, boss last and only last, four
    distinct options, unique ids (with the subject's prefix, if given).
    Raises AssertionError with the culprit."""
    seen = set()
    for entry in all_sets(units):
        qs = entry["questions"]
        assert len(qs) == SET_SIZE, f"{entry['unit']} set {entry['set_in_unit']} needs {SET_SIZE} questions"
        for i, q in enumerate(qs):
            assert q["id"] not in seen, f"duplicate id {q['id']}"
            assert not prefix or q["id"].startswith(prefix), f"{q['id']}: id should start with {prefix!r}"
            seen.add(q["id"])
            assert len(q["options"]) == 4 and len(set(q["options"])) == 4, f"{q['id']}: four distinct options"
            assert bool(q.get("boss")) == (i == SET_SIZE - 1), f"{q['id']}: only the 5th question is the boss"
            assert q["question"] and q["explanation"], f"{q['id']}: question + explanation"
    return len(seen)
