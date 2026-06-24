import csv
import os
from datetime import date


def new_word(repetition=5, meaning=None):
    return {
        "remaining": repetition,
        "attempts": 0,
        "wrong": 0,
        "meaning": meaning,
        "interval": 1,
        "next_review": date.today().isoformat(),
    }


def _row_to_word(row):
    """row is a dict with lower-cased keys. Returns (word, record) or None."""
    word = (row.get("word") or "").strip()
    if not word:
        return None

    rep_raw = (row.get("repetition") or "").strip()
    try:
        repetition = int(rep_raw) if rep_raw else 5
    except ValueError:
        repetition = 5

    meaning = (row.get("meaning") or "").strip() or None
    return word.lower(), new_word(repetition, meaning)


def _read_csv(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for raw in reader:
            rows.append({(k or "").strip().lower(): v for k, v in raw.items()})
    return rows


def _read_xlsx(path):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise RuntimeError(
            "Reading .xlsx files needs openpyxl. Install it with "
            "'pip install openpyxl', or export your file to CSV."
        )

    wb = load_workbook(path, read_only=True, data_only=True)
    sheet = wb.active
    rows_iter = sheet.iter_rows(values_only=True)

    try:
        header = next(rows_iter)
    except StopIteration:
        return []
    keys = [str(h).strip().lower() if h is not None else "" for h in header]

    rows = []
    for values in rows_iter:
        row = {}
        for key, value in zip(keys, values):
            row[key] = "" if value is None else str(value)
        rows.append(row)
    return rows


def import_words(path):
    """Read a CSV or .xlsx file into {word: record}. Caller merges/dedupes."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        rows = _read_csv(path)
    elif ext in (".xlsx", ".xlsm"):
        rows = _read_xlsx(path)
    else:
        raise ValueError(f"Unsupported file type: {ext or '(none)'}. Use .csv or .xlsx")

    words = {}
    for row in rows:
        parsed = _row_to_word(row)
        if parsed is None:
            continue
        word, record = parsed
        words[word] = record
    return words
