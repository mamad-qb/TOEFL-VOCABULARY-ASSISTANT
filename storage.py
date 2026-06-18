import json
import os

DATA_DIR = "data"


def new_user_stats():
    return {
        "total_runs": 0,
        "total_questions": 0,
        "correct_answers": 0,
        "wrong_answers": 0,
        "mastered_words": [],
        "history": {},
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
