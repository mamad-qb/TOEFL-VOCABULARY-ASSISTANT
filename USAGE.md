# How to Use Lexio

A plain-language guide for anyone who downloaded the app.

---

## Getting started

1. Download **Lexio.exe** from the [Releases page](../../releases/latest).
2. Double-click it — no installation, no Python, nothing to set up.
3. The first time it opens it may take 3–5 seconds (Windows is unpacking the app). After that it starts instantly.

> **Windows SmartScreen warning?**  
> Click **"More info"** → **"Run anyway"**. This appears because the exe is not code-signed. It is safe.

---

## Where is my data saved?

All your words and progress are saved automatically to:

```
C:\Users\YourName\AppData\Roaming\Lexio\
```

- You never need to manually save anything — the app saves after every answer.
- Your data **stays on your computer** even after you close the app.
- Downloading a new version of Lexio.exe **never deletes your data**.

To back up your words, go to **Import → Export Words** inside the app. It saves a `.csv` file you can keep anywhere.

---

## Adding words

**One at a time — Add Word page:**
1. Type the word → press **Tab**.
2. The definition fills in automatically (works offline).
3. Set how many times you want to practice it before it's "mastered" (default: 5).
4. Press **Add**.

**Many at once — Import page:**  
Prepare a CSV file with this format:

```
word,meaning,repetition
eloquent,expressing ideas clearly and persuasively,5
mitigate,make less severe or serious,5
ambiguous,open to more than one interpretation,3
```

Only the `word` column is required. Save the file as `.csv` and open it from **Import → Choose File**.

---

## Practicing

Go to **Practice** in the sidebar and choose a mode:

| Mode | What you do | XP |
|---|---|---|
| **MCQ Quiz** | See a word → pick the correct definition | +8 per correct |
| **Spelling** | Read a definition → type the word | +12 per correct |
| **Word Games** | 3 TOEFL-style challenges | varies |

Every correct answer reduces the word's repetition count. When it hits zero the word moves to **Mastered** and you earn a +25 XP bonus.

---

## Two exe files?

If you see both **Lexio.exe** (the app) and **build.bat** (a script for developers):

- **Lexio.exe** — this is what you want. Download and run it.
- **build.bat** — ignore this. It is only for rebuilding the app from source code.

You only ever need `Lexio.exe`.

---

## Frequently asked questions

**Does it need internet?**  
No. Everything — the dictionary, the word bank, all games — works offline. Internet is only used as a fallback if a very rare word isn't in the local dictionary.

**I accidentally deleted a word. Can I get it back?**  
If you had previously exported a CSV backup, re-import it. Otherwise the word is gone — there is no undo.

**Can I use it on Mac or Linux?**  
The `.exe` is Windows-only. To run on Mac/Linux, install Python 3 and run `python gui.py` from the project folder.

**The app is slow to open the first time.**  
Normal. Windows unpacks the bundled files into a temporary folder on the first run. It is fast after that.

---

*Lexio — built by Mohammad Ghorbanzadeh Bahadori*
