import json
import os
import sys


def _data_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    elif sys.platform == "darwin":
        base = os.path.join(os.path.expanduser("~"), "Library", "Application Support")
    else:
        base = os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "Lexio")


DATA_DIR = _data_dir()


def new_user_stats():
    return {
        "total_runs": 0,
        "total_questions": 0,
        "correct_answers": 0,
        "wrong_answers": 0,
        "mastered_words": [],
        "history": {},
        # New fields — existing data gets defaults via .get()
        "xp": 0,
        "level": 0,
        "badges": [],
        "reading_scores": [],
        "best_wpm": 0,
        "missions_date": "",
        "missions": {
            "learn_words": 0,
            "reading_sprint": 0,
            "type_words": 0,
        },
    }


def _path(name):
    return os.path.join(DATA_DIR, f"{name}.json")


def list_users():
    if not os.path.isdir(DATA_DIR):
        return []
    names = []
    for file in os.listdir(DATA_DIR):
        if file.endswith(".json"):
            names.append(file[:-len(".json")])
    return sorted(names)


def load_user(name):
    try:
        with open(_path(name), "r") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"words": {}, "stats": new_user_stats()}


def save_user(name, data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(_path(name), "w") as file:
        json.dump(data, file, indent=4)
