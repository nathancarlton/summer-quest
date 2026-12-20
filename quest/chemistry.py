"""Learning Chemistry: a FIXED curriculum, served five questions at a time.

Same rules as Learning Music (see quest/curriculum.py): hand-written
multiple-choice questions in a set order, five per lesson, the fifth always
the boss. Pitched at an incoming 6th grader — the words a kid meets in
middle-school science, with everyday examples.

Each question lists its options with the CORRECT ONE FIRST; they're
shuffled at serve time.

To add to the curriculum: append whole sets of five to a unit (or add a
unit). Don't reorder or renumber existing questions — players' progress is
stored as "sets completed", and each question's id is how the game knows
its XP has already been paid.
"""
from . import curriculum

KEY = "chemistry"       # session kind, player-record key, question category
LABEL = "Chemistry"
EMOJI = "🧪"
BUTTON = "Begin Learning Chemistry"
ID_PREFIX = "chem-"
SET_SIZE = curriculum.SET_SIZE
PASS_MARK = curriculum.PASS_MARK

UNITS = [
    {
        "key": "matter",
        "title": "Matter: what everything is made of",
        "sets": [
            # ── Lesson 1: the smallest pieces ────────────────────────────────
            [
                {"id": "chem-001", "term": "Matter",
                 "question": "In science, what is matter?",
                 "options": ["Anything that takes up space and has mass",
                             "Only things you can see with your eyes",
                             "Only things that are alive",
                             "Any kind of energy, like light or heat"],
                 "explanation": "Matter is anything that takes up space and has mass — rocks, water, the air you breathe, and you. Light and heat are energy, not matter."},
                {"id": "chem-002", "term": "Atom",
                 "question": "What is an atom?",
                 "options": ["The tiniest piece of an element that is still that element",
                             "A kind of cell found inside living things",
                             "A tiny drop of liquid",
                             "A piece of matter you can see without a microscope"],
                 "explanation": "An atom is the smallest piece of an element that is still that element. Atoms are far too small to see — millions could sit across the width of a hair."},
                {"id": "chem-003", "term": "Element",
                 "question": "Gold, oxygen and carbon are all elements. What makes something an element?",
                 "options": ["It is made of only one kind of atom",
                             "It is always a shiny metal",
                             "It is made of two or more kinds of atoms joined together",
                             "It can only be found deep underground"],
                 "explanation": "An element is a pure substance made of just one kind of atom. Gold is only gold atoms; oxygen is only oxygen atoms."},
                {"id": "chem-004", "term": "Molecule",
                 "question": "What is a molecule?",
                 "options": ["Two or more atoms joined together",
                             "A single atom on its own",
                             "A very large piece of rock",
                             "The space between two atoms"],
                 "explanation": "A molecule is two or more atoms bonded together. The oxygen you breathe is a molecule of two oxygen atoms; water is a molecule of three atoms."},
                {"id": "chem-005", "term": "Matter → molecule", "boss": True,
                 "question": "A water molecule is written H₂O: two hydrogen atoms joined to one oxygen atom. Which statement is TRUE?",
                 "options": ["Water is made of molecules, and each molecule has three atoms",
                             "Water is an element, because it is a pure substance",
                             "Water is not matter, because it has no shape of its own",
                             "A single hydrogen atom is already water"],
                 "explanation": "H₂O means 2 hydrogen + 1 oxygen = 3 atoms in each molecule. Water isn't an element (it has two kinds of atom), and it IS matter — it has mass and takes up space."},
            ],
            # ── Lesson 2: solids, liquids and gases ──────────────────────────
            [
                {"id": "chem-006", "term": "Solid",
                 "question": "Which of these describes a solid?",
                 "options": ["Keeps its own shape and its own size",
                             "Takes the shape of its container but keeps its size",
                             "Spreads out to fill any container",
                             "Can only exist when it is very hot"],
                 "explanation": "A solid keeps both its shape and its volume. Its particles are packed tightly and only vibrate in place."},
                {"id": "chem-007", "term": "Liquid",
                 "question": "You pour juice from a carton into a glass. The juice changes shape but not amount. What state of matter is it?",
                 "options": ["Liquid", "Solid", "Gas", "Plasma"],
                 "explanation": "A liquid takes the shape of its container but keeps the same volume. Its particles slide past each other, which is why it pours."},
                {"id": "chem-008", "term": "Gas",
                 "question": "Which is true about a gas?",
                 "options": ["It spreads out to fill whatever space it is in",
                             "It always keeps the same shape",
                             "It is always invisible and has no mass",
                             "It cannot be squeezed into a smaller space"],
                 "explanation": "Gas particles fly around freely and spread out to fill their container. A gas has mass (a full balloon weighs more than an empty one) and it can be squeezed."},
                {"id": "chem-009", "term": "Melting & freezing",
                 "question": "An ice cube turns into a puddle of water. What is this change called?",
                 "options": ["Melting", "Freezing", "Evaporating", "Condensing"],
                 "explanation": "Melting is a solid turning into a liquid. Freezing is the reverse — liquid to solid. The water is the same stuff either way."},
                {"id": "chem-010", "term": "States of matter", "boss": True,
                 "question": "A pot of water boils on the stove and steam rises. Later, drops of water form on the cold kitchen window. Which pair names the two changes, in order?",
                 "options": ["Evaporation, then condensation",
                             "Condensation, then evaporation",
                             "Melting, then freezing",
                             "Freezing, then melting"],
                 "explanation": "Liquid water turning to steam (a gas) is evaporation. Steam cooling on the cold glass and turning back into liquid drops is condensation."},
            ],
            # ── Lesson 3: changes and mixtures ───────────────────────────────
            [
                {"id": "chem-011", "term": "Physical change",
                 "question": "You tear a sheet of paper in half. Why is this a physical change?",
                 "options": ["The paper looks different but is still paper",
                             "The paper has turned into a new substance",
                             "Heat was given off",
                             "The paper can never be changed again"],
                 "explanation": "A physical change alters size, shape or state but not what the stuff is. Torn paper is still paper. Melting ice is a physical change too."},
                {"id": "chem-012", "term": "Chemical change",
                 "question": "What happens in a chemical change?",
                 "options": ["New substances form that weren't there before",
                             "Only the shape of the substance changes",
                             "The substance moves to a new place",
                             "The substance gets colder, but nothing else"],
                 "explanation": "In a chemical change, atoms rearrange and new substances form. Burning wood makes ash and smoke — you can't un-burn it back into wood."},
                {"id": "chem-013", "term": "Mixture",
                 "question": "A bowl of trail mix has nuts, raisins and chocolate chips. In chemistry, what is it?",
                 "options": ["A mixture — the parts are together but not chemically joined",
                             "A compound — the parts have become one new substance",
                             "An element — it is made of one kind of atom",
                             "A solution — the parts have dissolved"],
                 "explanation": "A mixture is substances mixed together without joining chemically. You could pick the raisins back out — nothing new was made."},
                {"id": "chem-014", "term": "Dissolve",
                 "question": "You stir sugar into warm water and it disappears. What has happened to the sugar?",
                 "options": ["It dissolved — it spread out among the water in tiny pieces, still there",
                             "It evaporated into the air",
                             "It turned into water",
                             "It was destroyed and is gone for good"],
                 "explanation": "The sugar dissolved: its molecules spread out among the water molecules, too small to see. Taste it — the sugar is still there. Sugar water is a solution."},
                {"id": "chem-015", "term": "Physical vs chemical", "boss": True,
                 "question": "Which of these is a CHEMICAL change?",
                 "options": ["A shiny nail slowly turns to orange rust",
                             "A chocolate bar melts in the sun",
                             "Salt is stirred into soup and dissolves",
                             "A glass bottle shatters on the floor"],
                 "explanation": "Rust is a new substance: iron joined with oxygen from the air. Melting, dissolving and breaking all change how something looks, but it's still chocolate, salt and glass."},
            ],
        ],
    },
    {
        "key": "atoms",
        "title": "Inside the atom & the periodic table",
        "sets": [
            # ── Lesson 4: parts of an atom ───────────────────────────────────
            [
                {"id": "chem-016", "term": "Nucleus",
                 "question": "What is the nucleus of an atom?",
                 "options": ["The tiny, heavy center of the atom",
                             "The cloud around the outside of the atom",
                             "The space between two atoms",
                             "A kind of atom found only in living cells"],
                 "explanation": "The nucleus is the atom's dense center, where nearly all its mass is. It's tiny — if an atom were a stadium, the nucleus would be a marble in the middle."},
                {"id": "chem-017", "term": "Proton",
                 "question": "Protons live in the nucleus. What electric charge does a proton carry?",
                 "options": ["Positive", "Negative", "No charge at all", "It switches between positive and negative"],
                 "explanation": "Protons are positive. The number of protons is what makes an atom the element it is."},
                {"id": "chem-018", "term": "Neutron",
                 "question": "Neutrons also live in the nucleus. What is special about a neutron's charge?",
                 "options": ["It has no charge — it is neutral",
                             "It is positive, like a proton",
                             "It is negative, like an electron",
                             "It is twice as positive as a proton"],
                 "explanation": "A neutron is neutral — no charge — which is where its name comes from. It adds mass to the nucleus and helps hold it together."},
                {"id": "chem-019", "term": "Electron",
                 "question": "Where are an atom's electrons, and what is their charge?",
                 "options": ["Moving around outside the nucleus; negative",
                             "Packed inside the nucleus; positive",
                             "Packed inside the nucleus; no charge",
                             "Moving around outside the nucleus; positive"],
                 "explanation": "Electrons are tiny, negative, and zip around the outside of the atom in a cloud. Their negative charge balances the protons' positive charge."},
                {"id": "chem-020", "term": "Parts of an atom", "boss": True,
                 "question": "A helium atom has 2 protons, 2 neutrons and 2 electrons. Which statement is TRUE?",
                 "options": ["Its nucleus has 4 particles, and the whole atom has no overall charge",
                             "Its nucleus has 6 particles, all of them positive",
                             "Its nucleus has 2 particles, and the atom is positive overall",
                             "Its electrons are in the nucleus and its protons orbit outside"],
                 "explanation": "Protons and neutrons make the nucleus: 2 + 2 = 4. The 2 positive protons and 2 negative electrons cancel out, so the atom is neutral."},
            ],
            # ── Lesson 5: reading the periodic table ─────────────────────────
            [
                {"id": "chem-021", "term": "Periodic table",
                 "question": "What is the periodic table?",
                 "options": ["A chart of every known element, arranged by the number of protons",
                             "A list of every molecule ever discovered",
                             "A calendar of science experiments",
                             "A table of the planets in order from the Sun"],
                 "explanation": "The periodic table lists all the elements in order of their number of protons, with similar elements lined up in columns."},
                {"id": "chem-022", "term": "Chemical symbol",
                 "question": "Every element has a short symbol. Which symbol stands for oxygen?",
                 "options": ["O", "Ox", "Og", "Oy"],
                 "explanation": "Oxygen's symbol is simply O. Symbols are one or two letters; the first is always a capital. (Og is a different, very rare element, oganesson.)"},
                {"id": "chem-023", "term": "Atomic number",
                 "question": "Carbon's atomic number is 6. What does that tell you?",
                 "options": ["Every carbon atom has 6 protons",
                             "Carbon was the 6th element discovered",
                             "A carbon atom weighs 6 grams",
                             "Carbon is made of 6 different atoms"],
                 "explanation": "The atomic number is the number of protons in the nucleus. Every atom with 6 protons is carbon — no more, no less."},
                {"id": "chem-024", "term": "Hydrogen",
                 "question": "Which element is #1 on the periodic table — the lightest and simplest atom?",
                 "options": ["Hydrogen", "Helium", "Oxygen", "Iron"],
                 "explanation": "Hydrogen (H) has just one proton and one electron. It's the most common element in the universe and most of what the Sun is made of."},
                {"id": "chem-025", "term": "Symbols & formulas", "boss": True,
                 "question": "Carbon dioxide — the gas you breathe out — has the formula CO₂. What is one molecule of it made of?",
                 "options": ["1 carbon atom and 2 oxygen atoms",
                             "2 carbon atoms and 1 oxygen atom",
                             "1 cobalt atom and 2 oxygen atoms",
                             "1 carbon atom and 1 oxygen atom, doubled in size"],
                 "explanation": "C is carbon, O is oxygen, and the small 2 means two oxygen atoms. (Co with a small o would be cobalt — the capital letter matters!)"},
            ],
            # ── Lesson 6: reactions, acids and bases ─────────────────────────
            [
                {"id": "chem-026", "term": "Chemical reaction",
                 "question": "What is a chemical reaction?",
                 "options": ["A process where substances change into different substances",
                             "Any time a substance gets hotter or colder",
                             "Mixing two things in a bowl",
                             "A substance changing from a solid to a liquid"],
                 "explanation": "In a chemical reaction, atoms rearrange to make new substances. The starting substances are called reactants; what you end up with are the products."},
                {"id": "chem-027", "term": "Signs of a reaction",
                 "question": "Which is a clue that a chemical reaction may be happening?",
                 "options": ["Fizzing bubbles appear, or the color changes, or heat or light is given off",
                             "The substance gets wet",
                             "The substance is cut into smaller pieces",
                             "The substance is moved to a different container"],
                 "explanation": "Bubbles of a new gas, a color change, light, heat, or a new smell are all signs that new substances are forming."},
                {"id": "chem-028", "term": "Acid",
                 "question": "Lemon juice and vinegar are acids. What do acids taste like?",
                 "options": ["Sour", "Sweet", "Salty", "Like nothing at all"],
                 "explanation": "Acids taste sour — that's the pucker from a lemon. Strong acids are dangerous, so only taste the food kinds!"},
                {"id": "chem-029", "term": "Base",
                 "question": "Baking soda and soap are bases. Which describes a base?",
                 "options": ["The opposite of an acid; often feels slippery",
                             "A very strong acid",
                             "Any solid that dissolves in water",
                             "A metal that rusts quickly"],
                 "explanation": "Bases are the chemical opposite of acids. Many feel slippery, like soap. When an acid and a base meet, they neutralize each other."},
                {"id": "chem-030", "term": "Acid + base reaction", "boss": True,
                 "question": "You pour vinegar (an acid) onto baking soda (a base). It fizzes and foams up. What is the best explanation?",
                 "options": ["A chemical reaction made a new gas — carbon dioxide — which bubbles out",
                             "The baking soda is melting into a liquid",
                             "The vinegar is boiling because the baking soda is hot",
                             "Nothing new formed — the baking soda just dissolved"],
                 "explanation": "The acid and base react and make new substances, including carbon dioxide gas — the bubbles. New stuff formed, so it's a chemical change, not melting or dissolving."},
            ],
        ],
    },
]


def all_sets():
    return curriculum.all_sets(UNITS)


def total_sets():
    return curriculum.total_sets(UNITS)


def serve(set_index):
    return curriculum.serve(UNITS, set_index, KEY)


def check():
    return curriculum.check(UNITS, ID_PREFIX)
