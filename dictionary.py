import json
import urllib.parse
import urllib.request

API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/"


def lookup(word):
    """Return a short definition for `word`, or None on any failure (offline,
    not found, bad response). Meaning is an optional convenience only."""
    try:
        with urllib.request.urlopen(API_URL + urllib.parse.quote(word), timeout=4) as resp:
            data = json.load(resp)
        return data[0]["meanings"][0]["definitions"][0]["definition"]
    except Exception:
        return None
