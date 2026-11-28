"""Learning Music: a FIXED curriculum, served five questions at a time.

Unlike quests and expeditions nothing here is generated: the questions are
written by hand, in a set order, and every player meets them in that order.
A unit is a run of sets; a set is five multiple-choice questions and its
fifth is always the boss (a harder question that puts the set's terms to
work, worth double).

Each question lists its options with the CORRECT ONE FIRST. They are
shuffled when a set is served, so position never gives the answer away —
and so the answer key here is impossible to get out of step with the
options.

To add to the curriculum: append whole sets of five to a unit (or add a
unit). Don't reorder or renumber existing questions — players' progress is
stored as "sets completed", and each question's id is how the game knows
its XP has already been paid.
"""
import copy
import random

SET_SIZE = 5
PASS_MARK = 4  # right answers (of 5) needed to move on to the next set

UNITS = [
    {
        "key": "terms",
        "title": "Musical terms & definitions",
        "sets": [
            # ── Set 1: the building blocks of a tune ─────────────────────────
            [
                {"id": "music-001", "term": "Pitch",
                 "question": "In music, what is pitch?",
                 "options": ["How high or low a note sounds",
                             "How loud or soft a note sounds",
                             "How long a note lasts",
                             "How fast the music moves"],
                 "explanation": "Pitch is how high or low a note sounds. A whistle has a high pitch; a tuba has a low one."},
                {"id": "music-002", "term": "Melody",
                 "question": "Which of these best describes a melody?",
                 "options": ["A sequence of notes heard as a tune — the part you hum",
                             "Several different notes played at exactly the same moment",
                             "The steady beat that you tap your foot along to",
                             "The words that a singer sings — the lyrics of a song"],
                 "explanation": "A melody is a string of notes, one after another, that you hear as a tune. It's the part that gets stuck in your head."},
                {"id": "music-003", "term": "Harmony",
                 "question": "What is harmony?",
                 "options": ["Notes sounding together that support the melody",
                             "One note played over and over",
                             "The silence between two notes",
                             "A tune played by one instrument alone"],
                 "explanation": "Harmony is notes sounding at the same time — like chords — that sit underneath the melody and support it."},
                {"id": "music-004", "term": "Octave",
                 "question": "You sing a C, then the next C above it. What is the distance between those two notes called?",
                 "options": ["An octave", "A melody", "A chord", "A beat"],
                 "explanation": "An octave is the distance from one note to the next note with the same name, eight steps higher or lower. The two notes sound alike — one is just higher."},
                {"id": "music-005", "term": "Melody + harmony", "boss": True,
                 "question": "A singer sings the tune of a song while a guitarist strums chords underneath. Who has the melody, and who has the harmony?",
                 "options": ["The singer has the melody; the guitar has the harmony",
                             "The guitar has the melody; the singer has the harmony",
                             "Both have the melody; nobody has the harmony",
                             "Both have the harmony; nobody has the melody"],
                 "explanation": "The tune you could hum is the melody — that's the singer. The chords sounding underneath are the harmony — that's the guitar."},
            ],
            # ── Set 2: where notes sit, and how they're played ───────────────
            [
                {"id": "music-006", "term": "Key",
                 "question": "A piece of music is \"in the key of C major.\" What does its key tell you?",
                 "options": ["The home note and scale the piece is built around",
                             "How many musicians are playing the piece",
                             "How fast the piece should be played",
                             "Which instrument plays the tune"],
                 "explanation": "The key names the home note and the scale a piece is built from. In C major, the music keeps coming home to C."},
                {"id": "music-007", "term": "Transpose",
                 "question": "What does it mean to transpose a piece of music?",
                 "options": ["Move all of it higher or lower, keeping the tune the same shape",
                             "Play all of it faster, keeping the notes the same",
                             "Play it backward, from the last note to the first",
                             "Give the tune to a different instrument"],
                 "explanation": "To transpose is to move the whole piece up or down in pitch — often into a new key. Every note shifts by the same amount, so the tune keeps its shape."},
                {"id": "music-008", "term": "Duration",
                 "question": "In music, what does duration mean?",
                 "options": ["How long a note lasts",
                             "How high a note sounds",
                             "How many notes are in a chord",
                             "How loud a note is played"],
                 "explanation": "Duration is how long a note (or a silence) lasts. A whole note has a long duration; an eighth note has a short one."},
                {"id": "music-009", "term": "Dynamics",
                 "question": "The music is marked to start very softly and grow louder. What is the word for how loud or soft music is played?",
                 "options": ["Dynamics", "Duration", "Pitch", "Key"],
                 "explanation": "Dynamics are how loud or soft the music is played. Getting gradually louder is called a crescendo."},
                {"id": "music-010", "term": "Transposition + octave", "boss": True,
                 "question": "A flute plays a tune. Then it plays the same tune again with every note exactly one octave higher. What is the musical word for what happened to the tune?",
                 "options": ["It was transposed — moved to a new set of pitches, keeping its shape",
                             "It was harmonized — given chords to play underneath it",
                             "It was lengthened — every note given a longer duration",
                             "It was repeated — played again with nothing changed"],
                 "explanation": "The tune was transposed. Transposition means moving every note of a piece to a new set of pitches, all by the same distance, so the tune keeps its shape. Here each note moved up one octave — a C is still a C, just a higher one — so it's the same tune, only higher."},
            ],
            # ── Set 3: how a whole piece works on a listener ─────────────────
            [
                {"id": "music-011", "term": "Arrangement",
                 "question": "A song goes: intro, verse, chorus, verse, chorus, outro. What is this plan of sections called?",
                 "options": ["Its arrangement", "Its harmony", "Its dynamics", "Its pitch"],
                 "explanation": "The arrangement is how a song is laid out: which sections come in what order, and which instruments play when. You'll also hear the order of sections called the song's structure."},
                {"id": "music-012", "term": "Contrast",
                 "question": "Which of these is an example of contrast in music?",
                 "options": ["A quiet, gentle section followed by a loud, busy one",
                             "The same four notes repeated at the same volume",
                             "Two singers singing the very same tune together",
                             "A note that is held for a very long time"],
                 "explanation": "Contrast is a clear change — loud to soft, high to low, busy to simple. It keeps music interesting and helps you hear when a new section starts."},
                {"id": "music-013", "term": "Tension",
                 "question": "The music keeps rising and building, and it feels like something has to happen. What is that feeling called?",
                 "options": ["Tension", "Duration", "Structure", "Transposing"],
                 "explanation": "Tension is a feeling of unrest that wants to settle. When the music finally lands somewhere that feels like home, that's the release."},
                {"id": "music-014", "term": "Mood",
                 "question": "What is the mood of a piece of music?",
                 "options": ["The feeling it gives the listener, like joyful or spooky",
                             "The number of instruments that are playing it at once",
                             "The name of the person who wrote the piece of music",
                             "The order that its sections are played in, start to end"],
                 "explanation": "Mood is the emotion music creates — happy, scary, calm, epic. Composers choose the notes, speed and instruments to set it."},
                {"id": "music-015", "term": "Contrast + structure", "boss": True,
                 "question": "A song's verse is soft and slow. When the chorus arrives, the whole band comes in loud and fast. What is the composer doing?",
                 "options": ["Using contrast to mark a new section of the song's structure",
                             "Using harmony to move the whole song into a new key",
                             "Using duration to make every note last a longer time",
                             "Using an octave to repeat the melody of the verse"],
                 "explanation": "The sudden change from soft and slow to loud and fast is contrast. It tells the listener a new section — the chorus — has begun, which is part of the song's structure."},
            ],
        ],
    },
]


def all_sets():
    """Every set in curriculum order, each tagged with where it sits."""
    out = []
    for unit in UNITS:
        for i, questions in enumerate(unit["sets"]):
            out.append({"unit": unit["title"], "unit_key": unit["key"],
                        "set_in_unit": i + 1, "sets_in_unit": len(unit["sets"]),
                        "questions": questions})
    return out


def total_sets():
    return sum(len(u["sets"]) for u in UNITS)


def serve(set_index):
    """The questions of one set as servable MC questions: options shuffled,
    lettered, with the answer letter worked out from the shuffle."""
    entry = all_sets()[set_index]
    letters = "ABCD"
    out = []
    for src in entry["questions"]:
        q = copy.deepcopy(src)
        correct = q["options"][0]
        options = q["options"][:]
        random.shuffle(options)
        out.append({
            "id": q["id"], "category": "music", "type": "mc",
            "term": q["term"], "boss": bool(q.get("boss")),
            "question": q["question"], "passage": None,
            "options": [f"{letters[i]}. {o}" for i, o in enumerate(options)],
            "answer": letters[options.index(correct)],
            "explanation": q["explanation"],
        })
    return entry, out


def check():
    """Curriculum sanity: five per set, boss last and only last, four
    distinct options, unique ids. Raises AssertionError with the culprit."""
    seen = set()
    for entry in all_sets():
        qs = entry["questions"]
        assert len(qs) == SET_SIZE, f"{entry['unit']} set {entry['set_in_unit']} needs {SET_SIZE} questions"
        for i, q in enumerate(qs):
            assert q["id"] not in seen, f"duplicate id {q['id']}"
            seen.add(q["id"])
            assert len(q["options"]) == 4 and len(set(q["options"])) == 4, f"{q['id']}: four distinct options"
            assert bool(q.get("boss")) == (i == SET_SIZE - 1), f"{q['id']}: only the 5th question is the boss"
            assert q["question"] and q["explanation"], f"{q['id']}: question + explanation"
    return len(seen)
