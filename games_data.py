"""Shared data for the Games module.

- Word bank (games/wordbank.json) is built from the TOEFL sources by
  build_wordbank.py and is the same for every user.
- COLLOCATIONS and BRIDGES are generated from curated building blocks
  (collocation families and connector/sentence relations) so every answer is
  correct while the pools stay large (400+ each).
"""

import json
import os
import sys
import random

def _base():
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))

WORDBANK = os.path.join(_base(), "games", "wordbank.json")

_cache = None
_diffmap = None


def load_wordbank():
    """Return {'easy':[...], 'medium':[...], 'hard':[...]} of entries that have
    a usable single-word headword and a definition. Cached."""
    global _cache
    if _cache is not None:
        return _cache
    out = {"easy": [], "medium": [], "hard": []}
    for e in _raw_words():
        w = e.get("word", "")
        if (e.get("definition") and " " not in w and "-" not in w
                and len(w) >= 4 and e.get("difficulty") in out):
            out[e["difficulty"]].append(e)
    _cache = out
    return out


def _raw_words():
    try:
        return json.load(open(WORDBANK, encoding="utf-8"))["words"]
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        return []


def _difficulty_of(word):
    """Difficulty for a word: from the word bank if present, else by length."""
    global _diffmap
    if _diffmap is None:
        _diffmap = {e["word"]: e["difficulty"] for e in _raw_words()}
    if word in _diffmap:
        return _diffmap[word]
    n = len(word)
    return "easy" if n <= 5 else ("medium" if n <= 8 else "hard")


def pick_words(difficulty, n):
    wb = load_wordbank()
    pool = wb[difficulty] if difficulty in wb else (wb["easy"] + wb["medium"] + wb["hard"])
    if len(pool) < n:
        pool = wb["easy"] + wb["medium"] + wb["hard"]
    return random.sample(pool, min(n, len(pool)))


def by_difficulty(items, difficulty):
    pool = [it for it in items if it["difficulty"] == difficulty] if difficulty in ("easy", "medium", "hard") else list(items)
    return pool or list(items)


# =========================================================================
# Collocation Constellation - curated families (head word -> collocates)
# =========================================================================
VERB_COLL = {
    "make": ["decision", "mistake", "progress", "effort", "contribution", "choice", "suggestion", "promise", "profit", "discovery", "impression", "difference", "attempt", "assumption", "statement", "plan", "complaint", "recovery"],
    "take": ["responsibility", "action", "advantage", "control", "risk", "measures", "account", "part", "charge", "notice", "steps", "initiative", "precautions", "turns", "offence"],
    "conduct": ["research", "survey", "study", "experiment", "investigation", "interview", "analysis", "inquiry", "review", "assessment", "examination"],
    "draw": ["conclusion", "attention", "comparison", "distinction", "analogy", "parallel", "criticism", "support"],
    "reach": ["conclusion", "agreement", "decision", "consensus", "compromise", "settlement", "target", "peak", "audience"],
    "pose": ["risk", "threat", "question", "problem", "challenge", "danger"],
    "meet": ["demand", "criteria", "deadline", "target", "need", "expectation", "standard", "requirement", "challenge", "goal"],
    "raise": ["question", "awareness", "concern", "issue", "money", "funds", "standard", "doubt", "objection", "expectation"],
    "provide": ["evidence", "support", "information", "service", "opportunity", "insight", "framework", "assistance", "access", "funding"],
    "gain": ["access", "experience", "insight", "knowledge", "popularity", "momentum", "advantage", "support", "control", "confidence", "recognition"],
    "achieve": ["goal", "success", "result", "objective", "balance", "growth", "consensus", "recognition"],
    "express": ["opinion", "concern", "interest", "view", "gratitude", "doubt", "satisfaction", "support"],
    "set": ["goal", "target", "standard", "example", "precedent", "agenda", "limit", "deadline", "record", "boundary"],
    "solve": ["problem", "puzzle", "mystery", "equation", "crisis", "dispute"],
    "exert": ["influence", "pressure", "control", "effort", "power", "authority"],
    "hold": ["opinion", "view", "belief", "meeting", "position", "responsibility", "conversation", "election"],
    "impose": ["constraint", "restriction", "ban", "limit", "penalty", "tax", "sanction", "condition"],
    "play": ["role", "part", "game"],
    "lend": ["support", "credibility", "weight", "assistance"],
    "spark": ["debate", "interest", "controversy", "outrage", "discussion"],
    "fuel": ["debate", "growth", "speculation", "fear", "demand"],
    "seize": ["opportunity", "power", "control", "initiative"],
    "establish": ["link", "precedent", "relationship", "framework", "rule", "trust"],
    "address": ["issue", "problem", "concern", "challenge", "question"],
    "undergo": ["change", "treatment", "transformation", "surgery", "training"],
    "boost": ["confidence", "economy", "morale", "productivity", "sales"],
    "tackle": ["problem", "issue", "challenge", "crime", "poverty"],
    "weigh": ["evidence", "options", "consequences", "risks", "benefits"],
    "mitigate": ["risk", "impact", "effect", "damage", "consequences"],
    "undermine": ["confidence", "authority", "credibility", "effort", "stability"],
    "facilitate": ["learning", "communication", "trade", "growth", "discussion"],
    "yield": ["results", "profit", "insight", "evidence", "benefit"],
    "alleviate": ["poverty", "pain", "pressure", "suffering", "burden"],
    "advocate": ["change", "reform", "approach", "policy"],
    "implement": ["policy", "plan", "reform", "strategy", "change", "system"],
    "highlight": ["importance", "need", "issue", "problem", "difference", "risk"],
}

ADJ_COLL = {
    "significant": ["impact", "increase", "difference", "change", "role", "improvement", "reduction", "contribution", "factor", "correlation", "effect", "progress", "amount"],
    "key": ["factor", "role", "issue", "element", "feature", "point", "component", "player", "question", "finding", "difference", "concept"],
    "major": ["problem", "role", "issue", "change", "impact", "factor", "concern", "contribution", "breakthrough", "source", "cause"],
    "strong": ["argument", "evidence", "correlation", "support", "influence", "demand", "opposition", "relationship", "emphasis", "link", "economy"],
    "growing": ["concern", "demand", "interest", "awareness", "evidence", "trend", "problem", "population", "economy", "gap"],
    "widespread": ["support", "criticism", "belief", "use", "concern", "acceptance", "adoption", "poverty", "damage"],
    "profound": ["impact", "effect", "influence", "change", "knowledge", "understanding", "significance"],
    "serious": ["problem", "concern", "consequence", "threat", "injury", "doubt", "damage", "illness", "crime"],
    "considerable": ["amount", "attention", "influence", "progress", "effort", "success", "debate", "uncertainty", "importance"],
    "crucial": ["role", "factor", "importance", "element", "stage", "decision", "evidence", "difference"],
    "valuable": ["insight", "contribution", "resource", "experience", "lesson", "information", "asset", "opportunity"],
    "compelling": ["evidence", "argument", "case", "reason", "story", "need"],
    "underlying": ["cause", "assumption", "principle", "problem", "mechanism", "structure", "factor", "theme"],
    "rapid": ["growth", "change", "increase", "decline", "expansion", "progress", "development"],
    "vast": ["majority", "amount", "array", "difference", "knowledge", "resources", "experience"],
    "vital": ["role", "importance", "component", "part", "evidence", "resource"],
    "extensive": ["research", "experience", "knowledge", "damage", "use", "network", "coverage"],
    "fundamental": ["change", "principle", "difference", "question", "right", "problem", "shift"],
    "potential": ["risk", "benefit", "impact", "danger", "problem", "customer", "threat"],
    "ongoing": ["debate", "research", "process", "concern", "support", "investigation"],
    "controversial": ["issue", "decision", "topic", "figure", "policy"],
    "abrupt": ["change", "end", "halt", "departure", "shift"],
    "marked": ["increase", "improvement", "difference", "decline", "contrast"],
    "deep-rooted": ["belief", "problem", "tradition", "prejudice", "fear"],
    "inherent": ["risk", "danger", "flaw", "contradiction", "limitation", "bias"],
    "negligible": ["effect", "impact", "amount", "difference", "risk"],
    "salient": ["feature", "point", "characteristic", "issue"],
    "tentative": ["conclusion", "agreement", "plan", "step", "explanation"],
    "robust": ["evidence", "growth", "economy", "system", "debate", "framework"],
    "stark": ["contrast", "difference", "reminder", "warning", "reality"],
    "adverse": ["effect", "impact", "reaction", "consequence", "condition"],
    "pervasive": ["influence", "problem", "belief", "use", "presence"],
}

# nouns / words that are safe distractors (rarely the collocate asked for)
_DISTRACTOR_NOUNS = ["weather", "breakfast", "shoe", "garden", "river", "song", "ticket",
                     "blanket", "window", "pizza", "bicycle", "holiday", "carpet", "candle"]


def _chunks(seq, size):
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


def _build_collocations():
    items = []
    all_nouns = sorted({n for ns in VERB_COLL.values() for n in ns}
                       | {n for ns in ADJ_COLL.values() for n in ns})
    # head-target items: "which words go with VERB/ADJECTIVE?"
    for families in (VERB_COLL, ADJ_COLL):
        for head, nouns in families.items():
            pool = nouns[:]
            random.shuffle(pool)
            others = list(set(all_nouns) - set(nouns)) + _DISTRACTOR_NOUNS
            for group in _chunks(pool, 3):
                if len(group) < 2:
                    continue
                bad = random.sample(others, 3)
                items.append({"word": head, "good": list(group), "bad": bad,
                              "difficulty": _difficulty_of(head)})
    # noun-target items (inverted): "which words go with NOUN?"
    inverted = {}
    for families in (VERB_COLL, ADJ_COLL):
        for head, nouns in families.items():
            for n in nouns:
                inverted.setdefault(n, []).append(head)
    all_heads = list(VERB_COLL) + list(ADJ_COLL)
    for noun, heads in inverted.items():
        random.shuffle(heads)
        good = heads[:4]
        bad = random.sample([h for h in all_heads if h not in heads], 3)
        items.append({"word": noun, "good": good, "bad": bad,
                      "difficulty": _difficulty_of(noun)})
    return items


# =========================================================================
# Bridge the Idea - connectors grouped by relation + paired sentences
# =========================================================================
# connector -> difficulty tier
CONNECTORS = {
    "cause": {"As a result": "easy", "So": "easy", "Therefore": "medium", "Consequently": "medium",
              "Thus": "hard", "Hence": "hard", "Accordingly": "hard"},
    "contrast": {"However": "easy", "But": "easy", "Nevertheless": "medium", "Still": "medium",
                 "Nonetheless": "hard", "Even so": "hard", "Yet": "hard"},
    "addition": {"In addition": "easy", "Also": "easy", "Moreover": "medium", "Furthermore": "medium",
                 "What is more": "hard", "Besides": "hard"},
    "example": {"For example": "easy", "For instance": "easy", "To illustrate": "hard", "As an example": "medium"},
    "compare": {"On the other hand": "easy", "In contrast": "medium", "Conversely": "hard", "By contrast": "hard"},
    "similar": {"Similarly": "medium", "Likewise": "medium", "In the same way": "hard"},
}

# (premise, consequence) - b is rendered as "___ <consequence>"
BRIDGE_PAIRS = {
    "cause": [
        ("The drought lasted for months.", "many crops failed."),
        ("Demand for the product soared.", "the company expanded its factories."),
        ("The bridge was poorly maintained.", "it eventually collapsed."),
        ("She practised every single day.", "her playing improved dramatically."),
        ("Fuel prices rose sharply.", "fewer people drove to work."),
        ("The data were incomplete.", "the team could not draw firm conclusions."),
        ("He missed several deadlines.", "he was removed from the project."),
        ("The vaccine was widely distributed.", "infection rates fell quickly."),
        ("Tourism collapsed during the crisis.", "many hotels were forced to close."),
        ("The software had a serious bug.", "the launch was delayed."),
        ("Temperatures kept rising.", "the glaciers began to melt."),
        ("The policy reduced pollution.", "air quality in the city improved."),
        ("Funding was suddenly withdrawn.", "the research had to stop."),
        ("Sales exceeded every forecast.", "the firm reported record profits."),
    ],
    "contrast": [
        ("The medicine is highly effective.", "it has unpleasant side effects."),
        ("The plan looked perfect on paper.", "it failed in practice."),
        ("The team trained hard all season.", "they lost in the final."),
        ("The restaurant serves great food.", "the service is painfully slow."),
        ("He had almost no formal education.", "he became a brilliant engineer."),
        ("The theory is widely accepted.", "some scientists remain unconvinced."),
        ("The city invested heavily in transport.", "traffic only got worse."),
        ("The novel was a commercial success.", "critics largely dismissed it."),
        ("Solar panels are expensive to install.", "they save money over time."),
        ("The evidence seemed convincing.", "the jury was not persuaded."),
        ("She was offered a higher salary.", "she chose to stay at her old job."),
        ("The product is technically impressive.", "very few people actually buy it."),
        ("The route is much shorter.", "it is far more dangerous."),
        ("The app collects useful data.", "it raises privacy concerns."),
    ],
    "addition": [
        ("The course is very affordable.", "it is taught by leading experts."),
        ("Reading widens your vocabulary.", "it strengthens your writing."),
        ("The phone is light and cheap.", "the battery lasts all day."),
        ("Exercise strengthens the heart.", "it improves mental well-being."),
        ("The city has excellent museums.", "it offers beautiful parks."),
        ("The report is thorough.", "it is clearly written."),
        ("Recycling reduces waste.", "it conserves natural resources."),
        ("The job pays well.", "it offers generous holidays."),
        ("The method is fast.", "it is remarkably accurate."),
        ("Bicycles are cheap to run.", "they produce no emissions."),
        ("The lecture was informative.", "it was genuinely entertaining."),
        ("The region attracts tourists.", "it supports a thriving film industry."),
        ("The design saves space.", "it lowers manufacturing costs."),
        ("Online classes are flexible.", "they reach students in remote areas."),
    ],
    "example": [
        ("Many animals hibernate in winter.", "bears sleep for months."),
        ("Some materials conduct electricity well.", "copper is used in most wiring."),
        ("Renewable sources are growing fast.", "wind farms now power whole towns."),
        ("Certain foods boost concentration.", "fish is rich in helpful nutrients."),
        ("Ancient peoples tracked the stars.", "the Maya built precise observatories."),
        ("Technology changes how we work.", "video calls have replaced many trips."),
        ("Some species adapt to cities.", "foxes now thrive in urban areas."),
        ("Languages borrow words from others.", "English took 'piano' from Italian."),
        ("Natural disasters reshape coastlines.", "tsunamis can move enormous rocks."),
        ("Small habits affect health.", "a short daily walk lowers stress."),
        ("Plants defend themselves chemically.", "chillies produce a burning compound."),
        ("History repeats familiar patterns.", "empires often overextend and fall."),
    ],
    "compare": [
        ("City life is fast and crowded.", "country life is slow and quiet."),
        ("The older model was heavy.", "the new one weighs almost nothing."),
        ("Northern winters are long and dark.", "the south stays mild all year."),
        ("Coal is cheap but dirty.", "solar power is clean but costly."),
        ("Some learners prefer reading.", "others remember best by listening."),
        ("The first plan focused on speed.", "the second prioritised safety."),
        ("Wild populations are shrinking fast.", "captive numbers keep rising."),
        ("Traditional shops are closing.", "online sellers are booming."),
        ("Urban areas keep growing.", "rural villages are emptying out."),
        ("The east coast is rocky.", "the west coast is sandy and flat."),
        ("Imports became more expensive.", "local goods grew cheaper."),
        ("Older buildings waste energy.", "modern ones are highly efficient."),
    ],
    "similar": [
        ("Plants need sunlight to grow.", "humans need sunlight for vitamin D."),
        ("A good coach builds a strong team.", "a good teacher shapes a strong class."),
        ("Muscles weaken without exercise.", "skills fade without practice."),
        ("Bees are vital to flowering plants.", "bats are essential to many fruit trees."),
        ("Rivers carry sediment to the sea.", "winds carry dust across continents."),
        ("Reading trains the mind.", "running trains the body."),
        ("A dam controls a river's flow.", "a valve controls a pipe's pressure."),
        ("Bright colours warn off predators.", "loud sounds scare away intruders."),
        ("Saving money builds security.", "saving energy builds sustainability."),
        ("The brain prunes unused links.", "a gardener trims unwanted branches."),
    ],
}


def _build_bridges():
    items = []
    all_connectors = [(c, rel) for rel, d in CONNECTORS.items() for c in d]
    for rel, pairs in BRIDGE_PAIRS.items():
        conns = CONNECTORS[rel]
        for a, cons in pairs:
            for conn, tier in conns.items():
                distractors = random.sample([c for c, r in all_connectors if r != rel], 3)
                items.append({"a": a, "b": "___ " + cons, "answer": conn,
                              "options": [conn] + distractors, "difficulty": tier})
    return items


COLLOCATIONS = _build_collocations()
BRIDGES = _build_bridges()
