# Lexio — TOEFL Vocabulary Assistant

**A desktop application for mastering TOEFL academic vocabulary through spaced repetition, adaptive quizzes, and gamified learning.**

Built with Python and Tkinter. Runs entirely offline. Packages as a single Windows `.exe` with no installation required.

> Developed by **Mohammad Ghorbanzadeh Bahadori** as a personal productivity tool for TOEFL iBT preparation.

---

## Download (Windows)

**[⬇ Download Lexio.exe](../../releases/latest)** — no installation, no Python needed. Just run it.

New to the app? Read the **[User Guide](USAGE.md)** for step-by-step instructions.

---

## What it does

Lexio helps you build and retain a large academic vocabulary through scientifically-backed techniques:

- **Spaced Repetition (SRS)** — each word has an adaptive review schedule. Correct answers push the next review further out (interval × 2.5); wrong answers reset it to tomorrow. The same algorithm used by Anki.
- **MCQ Quiz** — see a word, choose the correct definition from 4 length-matched options.
- **Spelling Practice** — read a definition and type the word from memory. Harder than MCQ and earns more XP.
- **Word Games** — three TOEFL-style challenges: *Collocation Constellation*, *Paraphrase Duel*, and *Bridge the Idea*.
- **Typing Lab** — paste any academic passage and retype it. Mistyped words go to your Mistake Bank automatically. Live keyboard heatmap shows key frequency.
- **Mistake Bank** — tracks every wrong answer, sorted by error count. Your personal weak-spot list.
- **Progress & XP system** — 10 levels, daily missions, 7-week activity heatmap, personal records, and 9 unlockable badges.
- **Offline dictionary** — 11 MB Oxford-derived SQLite database. Definitions auto-fill when you add a word, no internet needed.
- **Import / Export** — bulk-add words from CSV or Excel (.xlsx). Export your full deck anytime as a backup.

---

## Screenshots

| Dashboard | Practice Hub | MCQ Quiz |
|---|---|---|
| *(ring + stats + missions)* | *(3 mode cards)* | *(adaptive 4-choice question)* |

| Typing Lab | Progress | Word Games |
|---|---|---|
| *(live heatmap)* | *(7-week calendar)* | *(TOEFL challenges)* |

---

## Tech stack

| Layer | Technology |
|---|---|
| UI framework | Python 3 · Tkinter |
| Data storage | JSON (per-user), SQLite (dictionary) |
| SRS algorithm | SM-2 variant (interval × 2.5) |
| Vocabulary source | 2,400-word TOEFL wordbank + 11 MB Oxford dictionary |
| Packaging | PyInstaller (`--onefile`) |
| CI/CD | GitHub Actions (Windows build on every push) |
| Offline-first | All features work without internet |

---

## Run from source

```bash
# Install dependencies (only needed for .xlsx import)
pip install openpyxl

# Run
python gui.py
```

Requires Python 3.8+ and Tkinter (`sudo apt install python3-tk` on Debian/Ubuntu).

---

## Import format

Only the `word` column is required:

| column | required | default | notes |
|---|---|---|---|
| `word` | yes | — | the vocabulary word |
| `meaning` | no | auto-filled | definition (fetched offline if empty) |
| `repetition` | no | 5 | correct answers needed to master the word |

Duplicate words are skipped — re-importing never resets progress.

---

## Build Windows exe locally

On a Windows machine with Python installed:

```bat
build.bat
```

Output: `dist\Lexio.exe` — a single portable file (~35 MB) containing the app, dictionary, and all data.

---

## Project structure

```
gui.py            — main UI (Tkinter, ~3000 lines)
main.py           — terminal version of the quiz
storage.py        — JSON persistence (saves to AppData on Windows)
dictionary.py     — offline SQLite + online API fallback
games_data.py     — word bank loader + game question generators
importer.py       — CSV / Excel import
build.bat         — Windows PyInstaller build script
.github/
  workflows/
    build.yml     — automated Windows build + GitHub Release
```

---

## License

MIT — free to use, modify, and share.

---

*Mohammad Ghorbanzadeh Bahadori · [GitHub](https://github.com/mamad-qb)*
