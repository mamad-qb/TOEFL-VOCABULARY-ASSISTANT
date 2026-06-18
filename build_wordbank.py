"""Build the shared games word bank (games/wordbank.json) from the three
TOEFL markdown sources. Persian is skipped; missing English definitions are
filled from the offline Babylon dictionary (dict/dictionary.db). Difficulty is
graded by word frequency (wordfreq).

Usage:  python build_wordbank.py
Edit SOURCES below if the file paths differ.
"""

import json
import os
import random
import re
import sqlite3

from wordfreq import zipf_frequency
import dictionary

random.seed(7)
DB = os.path.join(os.path.dirname(__file__), "dict", "dictionary.db")
TARGET_TOTAL = 2400   # top up with academic words to comfortably exceed 2000

SRC = "/home/matin/Downloads/babylon"
SOURCES = {
    "400": f"{SRC}/400_Must-have_Words_for_the_TOEFL [www.languagecentre.ir].md",
    "1212": f"{SRC}/1212 Words You Need to Pass the TOEFL.md",
    "classification": f"{SRC}/TOEFL_Professioinal_Classification_Vocabulary_Third_edition .md",
}
OUT = os.path.join(os.path.dirname(__file__), "games", "wordbank.json")

PERSIAN = re.compile(r"[؀-ۿ]")
IPA = re.compile(r"/[^/]{2,}/")
POS_DEF = re.compile(r"^(phrase|phr|n|v|adj|adv|prep|pron|conj)\b", re.I)
WORD_OK = re.compile(r"^[a-z][a-z'\- ]*[a-z]$")
POS_MAP = {"n": "noun", "v": "verb", "adj": "adjective", "adv": "adverb",
           "noun": "noun", "verb": "verb", "adjective": "adjective", "adverb": "adverb",
           "phrase": "phrase", "phr": "phrase", "prep": "preposition"}


def norm_pos(p):
    return POS_MAP.get((p or "").lower().strip(), (p or "").lower().strip())


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


def clean_babylon(d):
    d = re.split(r"\b(Word Origin|Main entry|Synonyms?|Extra examples|derived|Idiom)\b", d)[0]
    d = re.sub(r"^[\s,]*((noun|verb|adjective|adverb|pronoun|preposition|phrase|adj|adv)\b[\s,]*)+", "", d, flags=re.I)
    d = re.sub(r"^\([^)]*\)\s*", "", d)
    d = re.sub(r"^\d+\.\s*", "", d)
    d = re.sub(r"^(uncountable|countable|usually before noun|often|singular|plural)\b[\s,]*", "", d, flags=re.I)
    return clean(d)[:200]


def valid(word):
    return bool(WORD_OK.match(word)) and 2 <= len(word) <= 30


# ---- file 3: "400 Must-Have" ----
ENTRY_400 = re.compile(r"^-\s*(.+?)(adj|adv|prep|conj|pron|n|v)\.\s*(.*)$")


def parse_400(path):
    out = {}
    lines = open(path, encoding="utf-8").read().split("\n")
    for i, line in enumerate(lines):
        m = ENTRY_400.match(line.strip())
        if not m:
            continue
        word = m.group(1).strip().lower()
        if not valid(word):
            continue
        defi = clean(m.group(3))
        example = ""
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if nxt and not re.match(r"^(-|Parts of speech|Usage tips|TOEFL|##)", nxt):
            example = clean(re.sub(rf"\b{re.escape(word)}", word + " ", nxt, count=1))
        out[word] = {"word": word, "pos": norm_pos(m.group(2)),
                     "definition": defi[:200], "example": example[:200],
                     "category": "", "source": "400"}
    return out


# ---- file 1: "1212 Words" ----
SINGLE_WORD = re.compile(r"^[a-z]{3,}$")


def parse_1212(path):
    """Messy OCR: a single lowercase word followed (within a few lines) by a
    Persian translation is a headword. Definitions are filled from Babylon."""
    out = {}
    lines = [l.strip() for l in open(path, encoding="utf-8").read().split("\n")]
    for i, s in enumerate(lines):
        if not SINGLE_WORD.match(s):
            continue
        seen = 0
        for j in range(i + 1, min(i + 8, len(lines))):
            t = lines[j]
            if not t:
                continue
            if PERSIAN.search(t):
                out.setdefault(s, {"word": s, "pos": "", "definition": "",
                                   "example": "", "category": "", "source": "1212"})
                break
            seen += 1
            if seen >= 5:
                break
    return out


# ---- file 2: "Classification" ----
ENTRY_CLS = re.compile(r"^([A-Za-z][A-Za-z .'()\-]*?)\s*/[^/]+/\s*([a-zA-Z]+)?")


def parse_classification(path):
    out = {}
    cat = ""
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if s.startswith("##"):
            t = s.lstrip("# ").strip()
            if t.isupper() and t.replace(" ", "").isalpha() and len(t) > 2:
                cat = t.title()
            continue
        if PERSIAN.search(s):
            continue
        m = ENTRY_CLS.match(s)
        if m:
            word = m.group(1).strip().lower()
            if valid(word):
                out.setdefault(word, {"word": word, "pos": norm_pos(m.group(2)),
                                      "definition": "", "example": "",
                                      "category": cat, "source": "classification"})
    return out


def difficulty(word):
    z = zipf_frequency(word, "en")
    if " " in word or z == 0:
        z = min([zipf_frequency(w, "en") for w in word.split()] or [0])
    if z >= 4.0:
        return "easy"
    if z >= 3.2:
        return "medium"
    return "hard"


def merge(*banks):
    """Later banks fill gaps but richer (def+example) entries win."""
    combined = {}
    for bank in banks:
        for w, e in bank.items():
            cur = combined.get(w)
            if cur is None:
                combined[w] = e
            else:
                if not cur["definition"] and e["definition"]:
                    cur["definition"] = e["definition"]
                if not cur["example"] and e["example"]:
                    cur["example"] = e["example"]
                if not cur["category"] and e["category"]:
                    cur["category"] = e["category"]
    return combined


def topup(combined, target):
    """Add academic words (frequency-banded) from the offline Oxford dictionary
    until the bank reaches `target`, so users keep seeing fresh vocabulary."""
    if not os.path.exists(DB) or len(combined) >= target:
        return 0
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute("SELECT word, defi FROM entries").fetchall()
    con.close()
    cands = []
    for w, defi in rows:
        if w in combined or not w.isalpha() or not (5 <= len(w) <= 13):
            continue
        if 2.7 <= zipf_frequency(w, "en") <= 4.6:
            cands.append((w, defi))
    random.shuffle(cands)
    ENC = re.compile(r"\b(a|an|the)\s+(city|town|village|state|country|county|province|river|"
                     r"mountain|lake|island|sea|ocean|company|brand|kingdom|region|port)\b"
                     r"|capital of|born in|a make of|a US state|abbreviation", re.I)
    added = 0
    for w, defi in cands:
        if len(combined) >= target:
            break
        d = clean_babylon(defi)
        if len(d) < 8:
            continue
        if re.search(r"\b(1[5-9]|20)\d\d\b", d) or ENC.search(d):
            continue   # skip place names / biographical / encyclopedic entries
        combined[w] = {"word": w, "pos": "", "definition": d, "example": "",
                       "category": "", "source": "oxford", "difficulty": difficulty(w)}
        added += 1
    return added


def main():
    b400 = parse_400(SOURCES["400"])
    b1212 = parse_1212(SOURCES["1212"])
    bcls = parse_classification(SOURCES["classification"])
    print(f"parsed: 400={len(b400)}  1212={len(b1212)}  classification={len(bcls)}")

    combined = merge(b400, b1212, bcls)
    filled = 0
    for w, e in combined.items():
        if not e["definition"]:
            d = dictionary.lookup_local(w)
            if d:
                e["definition"] = clean_babylon(d)
                filled += 1
        e["difficulty"] = difficulty(w)
    print(f"merged unique words: {len(combined)} (filled {filled} defs from Babylon)")

    added = topup(combined, TARGET_TOTAL)
    print(f"topped up with {added} academic words from Oxford -> {len(combined)} total")

    words = sorted(combined.values(), key=lambda e: e["word"])
    dist = {"easy": 0, "medium": 0, "hard": 0}
    for e in words:
        dist[e["difficulty"]] += 1
    no_def = sum(1 for e in words if not e["definition"])
    print("difficulty:", dist, "| words without definition:", no_def)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"words": words}, open(OUT, "w"), indent=2, ensure_ascii=False)
    print("wrote", OUT)
    print("samples:")
    for e in words[:6]:
        print(f"  [{e['difficulty']:6}] {e['word']} ({e['pos']}): {e['definition'][:70]}")


if __name__ == "__main__":
    main()
