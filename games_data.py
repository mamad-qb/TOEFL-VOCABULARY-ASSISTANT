"""Shared data for the Games module.

- Word bank (games/wordbank.json) is built from the TOEFL sources by
  build_wordbank.py and is the same for every user.
- COLLOCATIONS and BRIDGES are original authored sets for the two games that
  need curated language data.
"""

import json
import os
import random

WORDBANK = os.path.join(os.path.dirname(__file__), "games", "wordbank.json")

_cache = None


def load_wordbank():
    """Return {'easy':[...], 'medium':[...], 'hard':[...]} of entries that have
    a usable single-word headword and a definition. Cached."""
    global _cache
    if _cache is not None:
        return _cache
    out = {"easy": [], "medium": [], "hard": []}
    try:
        data = json.load(open(WORDBANK, encoding="utf-8"))["words"]
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        data = []
    for e in data:
        w = e.get("word", "")
        if (e.get("definition") and " " not in w and "-" not in w
                and len(w) >= 4 and e.get("difficulty") in out):
            out[e["difficulty"]].append(e)
    _cache = out
    return out


def pick_words(difficulty, n):
    """n word entries at the chosen difficulty ('random' mixes all)."""
    wb = load_wordbank()
    pool = wb[difficulty] if difficulty in wb else (wb["easy"] + wb["medium"] + wb["hard"])
    if len(pool) < n:
        pool = wb["easy"] + wb["medium"] + wb["hard"]
    return random.sample(pool, min(n, len(pool)))


def by_difficulty(items, difficulty):
    pool = [it for it in items if it["difficulty"] == difficulty] if difficulty in ("easy", "medium", "hard") else list(items)
    return pool or list(items)


# ----- Collocation Constellation: correct partners + plausible distractors -----
COLLOCATIONS = [
    {"word": "decision", "good": ["make", "reach", "tough", "final"], "bad": ["do", "build", "drive"], "difficulty": "easy"},
    {"word": "research", "good": ["conduct", "carry out", "findings", "fund"], "bad": ["make", "cook", "drive"], "difficulty": "medium"},
    {"word": "attention", "good": ["pay", "draw", "undivided", "grab"], "bad": ["make", "do", "open"], "difficulty": "easy"},
    {"word": "progress", "good": ["make", "rapid", "steady", "monitor"], "bad": ["do", "cook", "throw"], "difficulty": "easy"},
    {"word": "conclusion", "good": ["draw", "reach", "foregone", "logical"], "bad": ["make", "build", "open"], "difficulty": "medium"},
    {"word": "impact", "good": ["have", "significant", "lasting", "minimize"], "bad": ["do", "say", "drive"], "difficulty": "medium"},
    {"word": "argument", "good": ["make", "compelling", "counter", "support"], "bad": ["do", "cook", "drive"], "difficulty": "medium"},
    {"word": "evidence", "good": ["provide", "compelling", "anecdotal", "gather"], "bad": ["make", "do", "open"], "difficulty": "hard"},
    {"word": "risk", "good": ["pose", "take", "potential", "mitigate"], "bad": ["make", "do", "cook"], "difficulty": "medium"},
    {"word": "role", "good": ["play", "crucial", "pivotal", "assume"], "bad": ["do", "make", "drive"], "difficulty": "medium"},
    {"word": "demand", "good": ["meet", "growing", "high", "satisfy"], "bad": ["do", "cook", "open"], "difficulty": "easy"},
    {"word": "criteria", "good": ["meet", "strict", "set", "satisfy"], "bad": ["make", "drive", "cook"], "difficulty": "hard"},
    {"word": "consensus", "good": ["reach", "broad", "build", "emerging"], "bad": ["make", "do", "throw"], "difficulty": "hard"},
    {"word": "hypothesis", "good": ["test", "formulate", "support", "reject"], "bad": ["make", "cook", "drive"], "difficulty": "hard"},
    {"word": "solution", "good": ["find", "viable", "propose", "lasting"], "bad": ["do", "cook", "open"], "difficulty": "easy"},
    {"word": "factor", "good": ["key", "contributing", "decisive", "consider"], "bad": ["do", "cook", "drive"], "difficulty": "medium"},
    {"word": "mistake", "good": ["make", "careless", "common", "avoid"], "bad": ["cook", "drive", "build"], "difficulty": "easy"},
    {"word": "question", "good": ["ask", "raise", "answer", "tricky"], "bad": ["cook", "drive", "build"], "difficulty": "easy"},
    {"word": "money", "good": ["save", "spend", "earn", "waste"], "bad": ["cook", "drive", "paint"], "difficulty": "easy"},
    {"word": "noise", "good": ["make", "loud", "background", "reduce"], "bad": ["cook", "drive", "paint"], "difficulty": "easy"},
    {"word": "time", "good": ["spend", "waste", "save", "run out of"], "bad": ["cook", "paint", "build"], "difficulty": "easy"},
    {"word": "rule", "good": ["follow", "break", "strict", "set"], "bad": ["cook", "drive", "paint"], "difficulty": "easy"},
    {"word": "goal", "good": ["achieve", "set", "reach", "ambitious"], "bad": ["cook", "drive", "paint"], "difficulty": "easy"},
    {"word": "responsibility", "good": ["take", "accept", "shoulder", "share"], "bad": ["cook", "drive", "paint"], "difficulty": "medium"},
    {"word": "problem", "good": ["solve", "pose", "tackle", "serious"], "bad": ["cook", "drive", "paint"], "difficulty": "medium"},
    {"word": "opportunity", "good": ["seize", "miss", "golden", "provide"], "bad": ["cook", "drive", "build"], "difficulty": "medium"},
    {"word": "influence", "good": ["exert", "strong", "considerable", "undue"], "bad": ["cook", "drive", "paint"], "difficulty": "medium"},
    {"word": "interest", "good": ["express", "keen", "vested", "spark"], "bad": ["cook", "drive", "paint"], "difficulty": "medium"},
    {"word": "standard", "good": ["meet", "high", "set", "raise"], "bad": ["cook", "drive", "paint"], "difficulty": "medium"},
    {"word": "debate", "good": ["spark", "heated", "ongoing", "fuel"], "bad": ["cook", "drive", "paint"], "difficulty": "medium"},
    {"word": "support", "good": ["lend", "widespread", "offer", "gain"], "bad": ["cook", "drive", "paint"], "difficulty": "medium"},
    {"word": "view", "good": ["express", "hold", "widely held", "share"], "bad": ["cook", "drive", "build"], "difficulty": "medium"},
    {"word": "effort", "good": ["make", "considerable", "concerted", "worthwhile"], "bad": ["cook", "drive", "paint"], "difficulty": "medium"},
    {"word": "scrutiny", "good": ["close", "intense", "come under", "public"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "implications", "good": ["far-reaching", "consider", "profound", "explore"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "precedent", "good": ["set", "establish", "legal", "follow"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "correlation", "good": ["strong", "establish", "positive", "weak"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "assumption", "good": ["make", "underlying", "challenge", "false"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "constraint", "good": ["impose", "budget", "severe", "time"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "threshold", "good": ["reach", "exceed", "pain", "lower"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "paradigm", "good": ["shift", "dominant", "new", "established"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "discourse", "good": ["public", "academic", "political", "dominant"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
    {"word": "variable", "good": ["dependent", "independent", "key", "control"], "bad": ["cook", "drive", "paint"], "difficulty": "hard"},
]


# ----- Bridge the Idea: pick the connector that links A and B -----
BRIDGES = [
    {"a": "The experiment was repeated many times.", "b": "___ the results were consistent.",
     "answer": "As a result", "options": ["As a result", "However", "For example", "In contrast"], "difficulty": "easy"},
    {"a": "Solar power is clean and renewable.", "b": "___ it is becoming cheaper every year.",
     "answer": "Moreover", "options": ["Moreover", "However", "Nevertheless", "In contrast"], "difficulty": "easy"},
    {"a": "The plan looked promising on paper.", "b": "___ it failed in practice.",
     "answer": "However", "options": ["However", "Therefore", "Similarly", "Moreover"], "difficulty": "easy"},
    {"a": "Cities offer many job opportunities.", "b": "___ they also suffer from pollution and crowding.",
     "answer": "On the other hand", "options": ["On the other hand", "As a result", "For instance", "Likewise"], "difficulty": "medium"},
    {"a": "Many languages are disappearing.", "b": "___ linguists are working hard to record them.",
     "answer": "Consequently", "options": ["Consequently", "For example", "In contrast", "Similarly"], "difficulty": "medium"},
    {"a": "Regular exercise strengthens the heart.", "b": "___ it improves mental well-being.",
     "answer": "In addition", "options": ["In addition", "However", "Nonetheless", "In contrast"], "difficulty": "easy"},
    {"a": "The data were incomplete.", "b": "___ the researchers could not draw firm conclusions.",
     "answer": "Therefore", "options": ["Therefore", "Nevertheless", "For example", "Similarly"], "difficulty": "medium"},
    {"a": "Whales are mammals, not fish.", "b": "___ dolphins breathe air through lungs.",
     "answer": "Likewise", "options": ["Likewise", "However", "As a result", "In contrast"], "difficulty": "medium"},
    {"a": "The theory is widely accepted.", "b": "___ some scientists remain unconvinced.",
     "answer": "Nevertheless", "options": ["Nevertheless", "Therefore", "Moreover", "For instance"], "difficulty": "hard"},
    {"a": "Automation increases efficiency.", "b": "___ it may displace many workers.",
     "answer": "Conversely", "options": ["Conversely", "Hence", "Similarly", "Furthermore"], "difficulty": "hard"},
    {"a": "He wanted to study abroad.", "b": "___ he applied to several universities overseas.",
     "answer": "Accordingly", "options": ["Accordingly", "However", "In contrast", "For example"], "difficulty": "hard"},
    {"a": "The museum has ancient pottery.", "b": "___ it displays tools made of bone and stone.",
     "answer": "For instance", "options": ["For instance", "However", "Therefore", "Nevertheless"], "difficulty": "medium"},
    {"a": "It rained heavily all night.", "b": "___ the match was cancelled.",
     "answer": "As a result", "options": ["As a result", "However", "For example", "Similarly"], "difficulty": "easy"},
    {"a": "She studied very hard.", "b": "___ she passed the exam easily.",
     "answer": "Therefore", "options": ["Therefore", "However", "For instance", "In contrast"], "difficulty": "easy"},
    {"a": "The restaurant has great food.", "b": "___ the service is very slow.",
     "answer": "However", "options": ["However", "Therefore", "Moreover", "Likewise"], "difficulty": "easy"},
    {"a": "Reading widens your vocabulary.", "b": "___ it improves your writing.",
     "answer": "In addition", "options": ["In addition", "However", "In contrast", "Nevertheless"], "difficulty": "easy"},
    {"a": "He missed the bus.", "b": "___ he was late for work.",
     "answer": "Consequently", "options": ["Consequently", "However", "For example", "Similarly"], "difficulty": "easy"},
    {"a": "The phone is cheap.", "b": "___ the battery lasts all day.",
     "answer": "Moreover", "options": ["Moreover", "However", "Nevertheless", "In contrast"], "difficulty": "easy"},
    {"a": "Electric cars produce no exhaust.", "b": "___ the electricity may come from coal.",
     "answer": "However", "options": ["However", "Therefore", "Likewise", "Moreover"], "difficulty": "medium"},
    {"a": "The company cut its prices.", "b": "___ sales increased sharply.",
     "answer": "As a result", "options": ["As a result", "However", "For instance", "Nevertheless"], "difficulty": "medium"},
    {"a": "Rainforests store huge amounts of carbon.", "b": "___ they shelter countless species.",
     "answer": "Furthermore", "options": ["Furthermore", "However", "In contrast", "Otherwise"], "difficulty": "medium"},
    {"a": "Some students learn by listening.", "b": "___ others learn best by doing.",
     "answer": "In contrast", "options": ["In contrast", "Therefore", "Moreover", "As a result"], "difficulty": "medium"},
    {"a": "Vaccines prevent many diseases.", "b": "___ they are not completely risk-free.",
     "answer": "Nevertheless", "options": ["Nevertheless", "Therefore", "Likewise", "Furthermore"], "difficulty": "medium"},
    {"a": "He had little formal training.", "b": "___ he became a respected expert.",
     "answer": "Nonetheless", "options": ["Nonetheless", "Therefore", "Similarly", "Moreover"], "difficulty": "hard"},
    {"a": "The hypothesis was elegant.", "b": "___ the data failed to support it.",
     "answer": "Yet", "options": ["Yet", "Hence", "Likewise", "Furthermore"], "difficulty": "hard"},
    {"a": "Funding for the arts was cut.", "b": "___ several theatres were forced to close.",
     "answer": "Accordingly", "options": ["Accordingly", "However", "Conversely", "For instance"], "difficulty": "hard"},
    {"a": "Urban populations are growing.", "b": "___ rural areas are steadily emptying.",
     "answer": "Conversely", "options": ["Conversely", "Therefore", "Likewise", "Furthermore"], "difficulty": "hard"},
    {"a": "The author cites extensive evidence.", "b": "___ critics still question her methods.",
     "answer": "Even so", "options": ["Even so", "Therefore", "Hence", "Likewise"], "difficulty": "hard"},
    {"a": "Automation boosts productivity.", "b": "___ it raises concerns about employment.",
     "answer": "At the same time", "options": ["At the same time", "Therefore", "Hence", "For example"], "difficulty": "hard"},
]
