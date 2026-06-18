import json
import random

def printMenu():
    print("1: add vocab")
    print("2: start quiz")
    print("3: show results")
    print("4: show mistakes")
    print("5: quit")


def choose_word(words, stats):
    items = list(words.items())

    weighted_listed = []
    
    for word, rep in items:
        repetition = words[word]["repetition"]
        mistakes = stats["mistakes"].get(word, 0)

        weight = (1 +  mistakes) * (1 + repetition)

        weighted_listed.extend([word] * weight)

    return random.choice(weighted_listed)


def addVocab(words):
    print("write menu to get back to the main menu")
    while True:
        vocab = str(input("enter the vocab: "))
        if vocab.lower() == "menu":
            return
        rep = input(" enter the repetition: ")

        if rep == "menu":
            return
        
        if rep == "":
            rep = 5
        else:
            rep = int(rep)

        print(f"added : {vocab} -> {rep}")
        words[vocab] = {
            "repetition" : rep,
            "ease" : 2.5,
            "next_show" : 0
            }
        with open("vocab.json", "w") as file:
            json.dump(words, file, indent=4)
        print("saved!")

        
def mask_word(word):
    if len(word) <= 6:
        reveal = 3
    elif len(word) <= 10:
        reveal = 4
    else:
        reveal = 5
    return word[:reveal] + "_" *(len(word) - reveal)


def startQuiz(words, stats):
    if not words:
        print("no vocab found")
        return
    stats["total_runs"] += 1
    item = list(words.items())
    num_questions = input("how many questions? ")

    if num_questions.lower() == "menu":
        return

    num_questions = int(num_questions)

    for i in range(num_questions):
        word = choose_word(words, stats)
        stats["total_questions"] += 1
        print(f"\n Question{i+1}")
        print("complete the word:")
        masked = mask_word(word)
        print(masked)

        attempts = 3
        success = False

        while attempts > 0:
            answer = input("your answer: ").strip().lower()
            if len(answer) != len(word):
                print(f"Please enter exactly {len(word)} letters.")
                continue
            if answer == word.lower():
                print("correct ✅ ")
                stats["correct_answers"] += 1

                words[word]["repetition"] -= 1
                if words[word]["repetition"] <= 0:
                    if word not in stats["mastered_words"]:
                        stats["mastered_words"].append(word)
                        del words[word]
                success = True
                break
            else:
                attempts -= 1
                print(f"wrong ❌ atempts lefs: {attempts}")
                stats["mistakes"][word] = stats["mistakes"].get(word, 0) + 1
        if not success:
            print(f"correct answer was {word}")
            stats["wrong_answers"] += 1

            

    with open("vocab.json", "w") as file:
        json.dump(words, file, indent=4)
    with open("stats.json", "w") as file:
        json.dump(stats, file, indent=4)

def showmistake(stats):
    mistakes = stats["mistakes"]

    if not mistakes:
        print("no mistake yet")
        return
    
    sorted_words = sorted(mistakes.items(), key=lambda x: x[1], reverse = True)

    print("\nmost difficult words:")

    for word,count in sorted_words[:5]:
        print(f"{word} -> {count} mistakes")



def showResult(stats, words):
    print("\n===== RESULTS =====")

    print(f"words remaining: {len(words)}")

    print(f"Program used: {stats['total_runs']} times")

    print(f"Total Questions: {stats['total_questions']}")

    print(f"Correct Answers: {stats['correct_answers']}")

    print(f"Wrong Answers: {stats['wrong_answers']}")

    if stats['total_questions'] > 0:
        accuracy = (
            stats['correct_answers']
            / stats['total_questions']
        ) * 100

        print(f"Accuracy: {accuracy:.2f}%")

    print("\nMastered Words:")

    if stats["mastered_words"]:
        for word in stats["mastered_words"]:
            print("-", word)
    else:
        print("No mastered words yet")

def doSelected(choice, words, stats):
    match choice:
        case 1: addVocab(words)
        case 2: startQuiz(words, stats)
        case 3: showResult(stats, words)
        case 4: showmistake(stats)
        case 5: return False


while True:
    printMenu()
    try:
        with open("stats.json", "r") as file:
            stats = json.load(file)
    except:
        stats = {
            "total_runs": 0,
            "total_questions": 0,
            "correct_answers": 0,
            "wrong_answers": 0,
            "mastered_words": []
                }

    with open("vocab.json", "r") as file:
        words = json.load(file)

    selected = int(input("select function: "))
    running = doSelected(selected, words, stats)

    if running == False:
        break

    print(words)


