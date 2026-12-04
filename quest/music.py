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

from . import bank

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
                 "explanation": "To transpose is to move the whole piece up or down in pitch — often into a new key. Every note moves, and the tune keeps its shape."},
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
                 "explanation": "The tune was transposed. Transposition means moving every note of a piece to a new set of pitches, so the tune keeps its shape. Here each note moved up one octave — a C is still a C, just a higher one — so it's the same tune, only higher."},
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
    {
        "key": "arrangement",
        "title": "Arrangement & structure",
        "sets": [
            # ── Lesson 4: the sections of a song, and who plays what ─────────
            [
                {"id": "music-016", "term": "Intro",
                 "question": "What is the job of a song's intro?",
                 "options": ["To open the song and set the mood before the main parts begin",
                             "To repeat the main idea of the song as many times as possible",
                             "To bring the song to a close after the final chorus has ended",
                             "To give the singer a rest in the middle of a very long song"],
                 "explanation": "The intro is the opening of a piece. It sets the mood fast, so the listener knows what kind of song is coming."},
                {"id": "music-017", "term": "Chorus",
                 "question": "Which section of a song comes back several times, usually with the same words and tune, and carries the song's main idea?",
                 "options": ["The chorus", "The verse", "The bridge", "The outro"],
                 "explanation": "The chorus is the part that returns again and again, with the same words and tune. It's usually the bit everyone remembers and sings along to."},
                {"id": "music-018", "term": "Verse",
                 "question": "A song has three verses. From one verse to the next, what usually happens?",
                 "options": ["The words change, while the tune stays much the same",
                             "The tune changes, while the words stay exactly the same",
                             "Both the words and the tune are repeated without change",
                             "The song moves higher by one octave each time around"],
                 "explanation": "Verses tell the story: each one has new words, sung to roughly the same tune. The chorus is the part where the words repeat."},
                {"id": "music-019", "term": "Bridge",
                 "question": "What is the bridge of a song?",
                 "options": ["A different-sounding section, usually heard once, that leads back to the chorus",
                             "The very first section, which sets the mood before the singing starts",
                             "The section that repeats most often and carries the song's main idea",
                             "The very last section, which brings the whole song to its ending"],
                 "explanation": "The bridge is a contrasting section, usually heard only once. It gives the listener something fresh before the song returns to the chorus."},
                {"id": "music-020", "term": "Arrangement", "boss": True,
                 "question": "A composer has a melody and some chords. Now she decides that the drums come in at the chorus, the strings play the harmony, and the song goes verse, chorus, verse, chorus, bridge, chorus. What is she working out?",
                 "options": ["The arrangement — which instruments play what and when, and the order of the sections",
                             "The key — the home note and the scale that the whole song is going to be built around",
                             "The dynamics — how loudly or softly each one of the notes is going to be played",
                             "The transposition — moving every note of the song to a new set of pitches"],
                 "explanation": "That's the arrangement: choosing which instruments play what, and when, to turn an idea into a full piece. The order of the sections — the song's structure — is part of it."},
            ],
        ],
    },
    {
        "key": "midi",
        "title": "MIDI & electronic music",
        "sets": [
            # ── Lesson 5: how computers and synths are told what to play ─────
            [
                {"id": "music-021", "term": "MIDI",
                 "question": "What does MIDI stand for?",
                 "options": ["Musical Instrument Digital Interface",
                             "Multiple Instrument Data Integration",
                             "Music Input and Digital Instruments",
                             "Musical Interval and Dynamics Index"],
                 "explanation": "MIDI stands for Musical Instrument Digital Interface. It's the standard way for keyboards, computers and other music gear to talk to each other."},
                {"id": "music-022", "term": "MIDI data",
                 "question": "You play a keyboard that is plugged into a computer, and it sends MIDI. What is actually being sent?",
                 "options": ["Instructions: which notes to play, how hard, and for how long — not sound",
                             "A recording of the exact sound that the keyboard made as you played it",
                             "A picture of the sheet music, with every note drawn on the page",
                             "The electricity that powers the speakers plugged into the computer"],
                 "explanation": "MIDI is data, not audio. It tells a device WHAT to play — which note, how hard, how long — and the device makes the sound."},
                {"id": "music-023", "term": "Velocity",
                 "question": "In MIDI, what does the velocity of a note measure?",
                 "options": ["How hard the note was played",
                             "How fast the song's beat is",
                             "How long the note was held",
                             "How high the note's pitch is"],
                 "explanation": "Velocity is how hard a note is played. In MIDI it's a number from 0 to 127, and it usually controls how loud or intense the note sounds."},
                {"id": "music-024", "term": "Modulation",
                 "question": "On a synthesizer, what does modulation mean?",
                 "options": ["Changing part of a sound over time, like making it wobble or sweep",
                             "Recording a sound so that it can be played back again later on",
                             "Turning a sound up until it is as loud as the speakers can go",
                             "Playing two different notes together at exactly the same time"],
                 "explanation": "Modulation means using one thing to change another over time — for example, pushing the mod wheel to make a note wobble. (In music theory the same word can also mean changing key.)"},
                {"id": "music-025", "term": "MIDI + velocity", "boss": True,
                 "question": "You record a piano part as MIDI in your music software. Later you want it played by a violin sound instead, and a little softer. Why is that easy to do?",
                 "options": ["MIDI is instructions, not sound — so you can pick a new instrument and lower the velocities",
                             "MIDI is a recording of the sound — so the computer records it all again using a violin",
                             "Music software can only make violin sounds — so every part ends up played by a violin",
                             "Velocity sets the pitch of a note — so lowering it turns a piano sound into a violin"],
                 "explanation": "Because MIDI only says what to play, the same notes can be sent to any instrument sound. Lowering each note's velocity makes it play more softly."},
            ],
        ],
    },
    {
        "key": "analog-digital",
        "title": "Analog & digital",
        "sets": [
            # ── Lesson 6: how sound gets into (and lives in) a computer ──────
            [
                {"id": "music-026", "term": "Analog",
                 "question": "A microphone turns sound into a smoothly changing electrical signal. What kind of signal is that?",
                 "options": ["Analog", "Digital", "MIDI", "Transposed"],
                 "explanation": "Analog sound is a continuous electrical signal that rises and falls smoothly, like the sound wave itself. Microphones, tape and vintage synths are analog."},
                {"id": "music-027", "term": "Digital",
                 "question": "How does a computer store sound?",
                 "options": ["As a long list of numbers — this is digital audio",
                             "As a wavy groove cut into a spinning plastic disc",
                             "As a magnetic pattern on a moving reel of tape",
                             "As a smoothly changing electrical signal in a wire"],
                 "explanation": "Digital sound is sound stored as numbers on a computer. The other three are analog ways of holding sound: a record's groove, tape, and an electrical signal."},
                {"id": "music-028", "term": "Interface",
                 "question": "What does an audio interface do?",
                 "options": ["Connects microphones and instruments to a computer, turning their signals into digital audio",
                             "Makes a quiet instrument loud enough to be heard by everyone in a large concert hall",
                             "Stores finished songs so that they can be shared with other people over the internet",
                             "Plays MIDI notes by using its own built-in collection of different instrument sounds"],
                 "explanation": "An audio interface is the hardware between your instruments or microphones and the computer. It turns their analog signals into digital audio the computer can use."},
                {"id": "music-029", "term": "DAW",
                 "question": "What is a DAW?",
                 "options": ["A Digital Audio Workstation — software for recording, editing and arranging music",
                             "A special kind of microphone that is made for recording drums up close",
                             "A large speaker that is designed to play only the very lowest bass notes",
                             "A piano-style keyboard whose keys are weighted to feel like a real piano"],
                 "explanation": "DAW stands for Digital Audio Workstation. It's the music-making software on a computer where you record, edit and arrange audio and MIDI."},
                {"id": "music-030", "term": "Analog to digital", "boss": True,
                 "question": "A singer records into a microphone, which is plugged into an audio interface, which is plugged into a computer running a DAW. Where does the sound change from analog to digital?",
                 "options": ["At the audio interface — it turns the microphone's analog signal into numbers",
                             "At the microphone — it turns the singer's voice straight into numbers",
                             "Inside the DAW — the software turns the analog signal into numbers",
                             "Nowhere — the sound stays analog all the way through the computer"],
                 "explanation": "The microphone makes an analog signal. The audio interface converts that signal into numbers — digital audio — and the DAW records those numbers."},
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
    # Same dealing as every other quiz: spread over the letters, no runs.
    return entry, bank.rotate_answers(out)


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
