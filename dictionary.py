import json
import os
import sys
import sqlite3
import urllib.parse
import urllib.request

API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/"

def _base():
    # When frozen by PyInstaller, data files live in sys._MEIPASS
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(_base(), "dict", "dictionary.db")

_con = None
_db_checked = False


def _db():
    """Open the local dictionary read-only, once. Returns None if absent."""
    global _con, _db_checked
    if not _db_checked:
        _db_checked = True
        if os.path.exists(DB_PATH):
            try:
                _con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True,
                                       check_same_thread=False)
            except sqlite3.Error:
                _con = None
    return _con


def lookup_local(word):
    con = _db()
    if con is None:
        return None
    try:
        row = con.execute("SELECT defi FROM entries WHERE word = ?",
                          (word.strip().lower(),)).fetchone()
        return row[0] if row else None
    except sqlite3.Error:
        return None


def lookup_online(word):
    try:
        with urllib.request.urlopen(API_URL + urllib.parse.quote(word), timeout=4) as resp:
            data = json.load(resp)
        return data[0]["meanings"][0]["definitions"][0]["definition"]
    except Exception:
        return None


def lookup(word):
    """Meaning for `word`: offline local dictionary first, then the online API.
    Returns None if neither has it."""
    return lookup_local(word) or lookup_online(word)
