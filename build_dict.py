"""One-time builder: convert a Babylon .BGL glossary into a compact SQLite
dictionary (dict/dictionary.db) used for offline meaning lookup.

Only single real words are kept (idioms / proper-noun phrases are skipped),
and each definition is stripped of HTML and trimmed to a concise snippet.

Usage:  python build_dict.py "/path/to/glossary.bgl"
"""

import logging
import os
import re
import sqlite3
import sys

logging.disable(logging.CRITICAL)
from pyglossary.glossary_v2 import Glossary

DB_PATH = os.path.join(os.path.dirname(__file__), "dict", "dictionary.db")
WORD_RE = re.compile(r"^[a-zA-Z][a-zA-Z'-]*[a-zA-Z]$")
MAX_LEN = 300
POS = (r"noun|verb|adjective|adverb|pronoun|preposition|conjunction|"
       r"determiner|exclamation|modal verb|number|abbreviation|symbol")


def clean(html):
    txt = re.sub(r"<[^>]+>", " ", html)
    txt = txt.replace("↑", " ").replace("•", " - ").replace("·", "")
    txt = re.split(r"Main entry\s*:", txt)[0]
    txt = re.sub(r"\[[^\]]*\]", " ", txt)              # IPA + inflection blocks
    txt = re.sub(r"\b(?:BrE|NAmE|AW)\b", " ", txt)     # dialect/level markers
    txt = re.sub(r"\s+", " ", txt).strip()
    m = re.search(r"\b(?:" + POS + r")\b", txt)        # start at the part of speech
    if m:
        txt = txt[m.start():]
    return txt[:MAX_LEN]


def build(bgl_path):
    Glossary.init()
    glos = Glossary()
    if not glos.directRead(bgl_path):
        raise SystemExit(f"could not read {bgl_path}")

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    con.execute("CREATE TABLE entries (word TEXT PRIMARY KEY, defi TEXT)")

    seen = 0
    kept = 0
    batch = []
    for entry in glos:
        if entry.isData():
            continue
        seen += 1
        defi = clean(entry.defi)
        if not defi:
            continue
        for w in (getattr(entry, "l_term", None) or entry.l_word):
            w = w.strip().lower().lstrip("﻿")
            if WORD_RE.match(w):
                batch.append((w, defi))
        if len(batch) >= 5000:
            con.executemany("INSERT OR IGNORE INTO entries VALUES (?, ?)", batch)
            kept += len(batch)
            batch = []
        if seen % 50000 == 0:
            print(f"  read {seen} entries...")
    if batch:
        con.executemany("INSERT OR IGNORE INTO entries VALUES (?, ?)", batch)
    con.commit()
    total = con.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    con.close()
    print(f"done: scanned {seen} entries, stored {total} words -> {DB_PATH}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python build_dict.py /path/to/glossary.bgl")
    build(sys.argv[1])
