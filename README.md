# TOEFL Vocabulary Assistant

A trainer for the **TOEFL iBT 2026 reading "fill-in-the-blank"** task: a word is
shown with some letters blanked out and you type the missing letters. It tracks,
**per profile**, which words you tend to misspell and shows those more often so
you spend your time where it counts.

Two ways to use it:

- **`gui.py`** – a desktop app (Lexio) with a day/night theme and letter-tile
  fill-in-the-blank.
- **`main.py`** – the original terminal version.

Both share the same data, logic, and CSV format.

## Features

- **Profiles** – pick a username; progress is stored per profile in
  `data/<name>.json` (no passwords).
- **Spelling drill** – words are masked (first/last letter shown, interior letters
  blanked) and you type the full word. Three attempts per word.
- **Smart, per-user repetition** – words you get wrong more often (relative to how
  often you've seen them) are prioritized; new words stay in rotation too.
- **Bulk import** – add words from a **CSV or Excel (.xlsx)** file.
- **Useful stats** – mastered / in-progress / never-tried counts, accuracy, a
  weakest-words table (by error rate), and an "up next" study list.
- **Meanings** – definitions come from a local **offline dictionary** if one is
  built (see below), falling back to a free online API. Skipped silently if neither
  is available.

## Run the desktop app (Lexio)

```bash
python gui.py
```

Tkinter ships with most Python installs. On Debian/Ubuntu it's a separate system
package:

```bash
sudo apt install python3-tk
```

For `.xlsx` import, also install openpyxl: `pip install -r requirements.txt`
(CSV import and meaning lookup use only the standard library).

## Run the terminal app

```bash
python main.py
```

## Offline dictionary (optional)

Meaning lookup works offline if you build a local dictionary from a Babylon
glossary (`.BGL`). It is converted once into `dict/dictionary.db` (single words
only, definitions trimmed):

```bash
pip install pyglossary
python build_dict.py "/path/to/your.bgl"
```

`dict/` is git-ignored — the dictionary content is not redistributed. Without it,
the app falls back to the free online dictionary API.

## Import file format

A header row with these columns (case-insensitive). Only `word` is required:

| column       | required | default | notes                            |
|--------------|----------|---------|----------------------------------|
| `word`       | yes      | –       | the vocabulary word              |
| `repetition` | no       | 5       | how many correct hits to master  |
| `meaning`    | no       | empty   | optional definition              |

See [`sample_vocab.csv`](sample_vocab.csv). Words already in your profile are
skipped, so re-importing never resets progress.

## How word selection works

Each word is weighted by:

```
weight = (1 + wrong) / (1 + attempts) * 100  +  (1 + wrong) * remaining
```

The first term is your error rate (missed-often words rank highest); the second
keeps new and high-repetition words in the mix. A word is **mastered** once you
answer it correctly `repetition` times, after which it leaves the active pool.
