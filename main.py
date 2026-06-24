import random
from datetime import date, timedelta

import storage
import importer
import dictionary


def _today(stats):
    """Return (and create) today's {questions, correct} history bucket."""
    return stats.setdefault("history", {}).setdefault(
        date.today().isoformat(), {"questions": 0, "correct": 0})


def printMenu():
    print("\n1: add vocab")
    print("2: start quiz")
    print("3: show results")
    print("4: show weakest words")
    print("5: import from CSV/Excel")
    print("6: fetch meanings (optional)")
    print("7: switch profile")
    print("8: quit")


def pick_profile():
    users = storage.list_users()
    if users:
        print("\nexisting profiles:", ", ".join(users))
    else:
        print("\nno profiles yet - the name you enter creates one")
    name = ""
    while not name:
        name = input("enter profile name: ").strip().lower()
    return name


def choose_word(words):
    today = date.today().isoformat()
    population = list(words.keys())
    weights = []
    for word in population:
        rec = words[word]
        attempts = rec.get("attempts", 0)
        wrong = rec.get("wrong", 0)
        remaining = rec.get("remaining", 0)
        weight = (1 + wrong) / (1 + attempts) * 100 + (1 + wrong) * remaining
        if rec.get("next_review", today) <= today:
            weight *= 3
        weights.append(weight)
    return random.choices(population, weights=weights, k=1)[0]


def addVocab(words):
    print("type 'menu' to go back to the main menu")
    while True:
        vocab = input("enter the vocab: ").strip().lower()
        if vocab == "menu":
            return
        if not vocab:
            continue

        rep = input("enter the repetition (blank = 5): ").strip()
        if rep == "menu":
            return
        try:
            repetition = int(rep) if rep else 5
        except ValueError:
            repetition = 5

        meaning = dictionary.lookup(vocab)
        words[vocab] = importer.new_word(repetition, meaning)
        print(f"added: {vocab} -> {repetition}")
        if meaning:
            print(f"meaning: {meaning}")
        else:
            print("meaning: not found / offline (you can fetch it later via option 6)")


def mask_word(word):
    """Reveal the beginning of the word and blank a continuous run of letters at
    the end. The number of revealed letters adapts to the word length:
    3-6 letters -> 2 shown, 7-9 -> 3 shown, 10+ -> a random 3-5 shown."""
    n = len(word)
    if n <= 2:
        return word[:1] + "_" * (n - 1)
    if n <= 6:
        reveal = 2
    elif n <= 9:
        reveal = 3
    else:
        reveal = random.randint(3, 5)
    return word[:reveal] + "_" * (n - reveal)


def startQuiz(words, stats):
    if not words:
        print("no vocab found - add some or import a CSV/Excel file first")
        return
    stats["total_runs"] += 1

    raw = input("how many questions? (blank = 10) ").strip()
    if raw.lower() == "menu":
        return
    try:
        num_questions = int(raw) if raw else 10
    except ValueError:
        print("not a number")
        return

    for i in range(num_questions):
        if not words:
            print("\nall words mastered - nothing left to ask!")
            break

        word = choose_word(words)
        rec = words[word]
        stats["total_questions"] += 1
        _today(stats)["questions"] += 1

        print(f"\nQuestion {i + 1}")
        print("complete the word:")
        print(mask_word(word))

        attempts_left = 3
        success = False
        hint_shown = False

        while attempts_left > 0:
            answer = input("your answer: ").strip().lower()
            if len(answer) != len(word):
                print(f"please enter exactly {len(word)} letters")
                continue

            rec["attempts"] += 1
            if answer == word:
                print("correct ✅")
                stats["correct_answers"] += 1
                _today(stats)["correct"] += 1
                rec["remaining"] -= 1
                interval = rec.get("interval", 1)
                rec["interval"] = max(1, round(interval * 2.5))
                rec["next_review"] = (date.today() + timedelta(days=rec["interval"])).isoformat()
                if rec["remaining"] <= 0:
                    if word not in stats["mastered_words"]:
                        stats["mastered_words"].append(word)
                    del words[word]
                    print(f"mastered: {word} \U0001f389")
                success = True
                break
            else:
                rec["wrong"] += 1
                rec["interval"] = 1
                rec["next_review"] = (date.today() + timedelta(days=1)).isoformat()
                attempts_left -= 1
                print(f"wrong ❌ attempts left: {attempts_left}")
                if not hint_shown and rec.get("meaning"):
                    print(f"hint (meaning): {rec['meaning']}")
                    hint_shown = True

        if not success:
            print(f"correct answer was: {word}")
            stats["wrong_answers"] += 1


def _error_rate(rec):
    attempts = rec.get("attempts", 0)
    if attempts == 0:
        return 0.0
    return rec.get("wrong", 0) / attempts


def showWeakest(words):
    attempted = [(w, r) for w, r in words.items() if r.get("attempts", 0) > 0]
    if not attempted:
        print("\nno attempts yet - take a quiz first")
        return
    attempted.sort(key=lambda wr: _error_rate(wr[1]), reverse=True)

    print("\nweakest words (highest error rate):")
    for word, rec in attempted[:10]:
        rate = _error_rate(rec) * 100
        print(f"  {word:<20} {rate:5.1f}% wrong  ({rec['wrong']}/{rec['attempts']})")


def showResult(stats, words):
    print("\n===== RESULTS =====")

    in_progress = len(words)
    never_tried = sum(1 for r in words.values() if r.get("attempts", 0) == 0)
    mastered = len(stats["mastered_words"])

    print(f"Words in progress: {in_progress}  (never attempted: {never_tried})")
    print(f"Words mastered:    {mastered}")
    print(f"Program used:      {stats['total_runs']} times")
    print(f"Total questions:   {stats['total_questions']}")
    print(f"Correct answers:   {stats['correct_answers']}")
    print(f"Wrong answers:     {stats['wrong_answers']}")

    if stats["total_questions"] > 0:
        accuracy = stats["correct_answers"] / stats["total_questions"] * 100
        print(f"Accuracy:          {accuracy:.2f}%")

    # what to study next: the words choose_word would prioritize
    if words:
        ranked = sorted(
            words.items(),
            key=lambda wr: (1 + wr[1].get("wrong", 0)) / (1 + wr[1].get("attempts", 0)) * 100
            + (1 + wr[1].get("wrong", 0)) * wr[1].get("remaining", 0),
            reverse=True,
        )
        print("\nUp next (study these):")
        for word, _ in ranked[:5]:
            print(f"  - {word}")

    showWeakest(words)

    print("\nMastered words:")
    if stats["mastered_words"]:
        for word in stats["mastered_words"]:
            print(f"  - {word}")
    else:
        print("  none yet")


def importVocab(words):
    path = input("path to .csv or .xlsx file: ").strip()
    if not path or path.lower() == "menu":
        return
    try:
        incoming = importer.import_words(path)
    except (FileNotFoundError, ValueError, RuntimeError) as err:
        print(f"import failed: {err}")
        return

    added = 0
    for word, rec in incoming.items():
        if word in words:
            continue  # keep existing progress; skip duplicates
        words[word] = rec
        added += 1
    print(f"imported {added} new words ({len(incoming) - added} already existed)")

    if added:
        answer = input("fetch meanings for new words now? (y/N): ").strip().lower()
        if answer == "y":
            fetchMeanings(words)


def fetchMeanings(words):
    pending = [w for w, r in words.items() if not r.get("meaning")]
    if not pending:
        print("all words already have meanings")
        return
    print(f"looking up {len(pending)} meanings (needs internet)...")
    filled = 0
    for word in pending:
        meaning = dictionary.lookup(word)
        if meaning:
            words[word]["meaning"] = meaning
            filled += 1
    print(f"filled {filled} meanings ({len(pending) - filled} not found / offline)")


def doSelected(choice, words, stats):
    """Returns 'quit', 'switch', or None."""
    if choice == "1":
        addVocab(words)
    elif choice == "2":
        startQuiz(words, stats)
    elif choice == "3":
        showResult(stats, words)
    elif choice == "4":
        showWeakest(words)
    elif choice == "5":
        importVocab(words)
    elif choice == "6":
        fetchMeanings(words)
    elif choice == "7":
        return "switch"
    elif choice == "8":
        return "quit"
    else:
        print("unknown option")
    return None


def main():
    name = pick_profile()
    while True:
        data = storage.load_user(name)
        words = data["words"]
        stats = data["stats"]

        printMenu()
        choice = input("select function: ").strip()
        action = doSelected(choice, words, stats)

        storage.save_user(name, data)

        if action == "quit":
            break
        if action == "switch":
            name = pick_profile()


if __name__ == "__main__":
    main()
