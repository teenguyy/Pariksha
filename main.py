"""
main.py
-------
Pariksha console menu.   (Unit 1)

    while loop + if-elif menu
    break and continue
    input validation with type casting
    f-string output

Run:   python main.py
"""

import time

import storage
from exceptions import ParikshaError, InvalidAnswerError, InvalidInputError
from models import Student, QuizSession, MCQQuestion, TrueFalseQuestion
from utils import question_stream, rank_results, format_seconds, LETTERS


LINE = "-" * 60



# ============================================================
#  Input helpers
# ============================================================

def ask_int(prompt, low, high):
    """Keep asking until the user types a whole number from low to high."""

    while True:

        raw = input(prompt).strip()

        try:
            value = int(raw)                # type casting
        except ValueError:
            print(f"  ! '{raw}' is not a number. Try again.")
            continue

        if low <= value <= high:
            return value

        print(f"  ! Please enter a number from {low} to {high}.")



def ask_text(prompt, allow_empty=False):
    """Keep asking until the user types something."""

    while True:

        value = input(prompt).strip()

        if value != "" or allow_empty:
            return value

        print("  ! This cannot be empty.")



def choose_from(title, items):
    """Show a numbered list and return the item the user picks."""

    print()
    print(title)

    for number, item in enumerate(items, start=1):
        print(f"  {number}. {item}")

    choice = ask_int(f"Choose 1-{len(items)}: ", 1, len(items))

    return items[choice - 1]



def ask_student():
    """Ask for name and roll number until both are valid."""

    while True:

        name = ask_text("Your name    : ")
        roll_no = ask_text("Roll number  : ")

        try:
            return Student(name, roll_no)
        except InvalidInputError as error:
            print(f"  ! {error}")



# ============================================================
#  Menu option 1:  Take a quiz
# ============================================================

def take_quiz(bank):

    print()
    print(LINE)
    print("  NEW QUIZ")
    print(LINE)

    student = ask_student()

    topic = choose_from("Topic:", bank.topics() + ["Mixed"])

    available = len(bank.by_topic(topic))
    count = ask_int(f"How many questions? (1-{available}): ", 1, available)

    session = QuizSession(student, bank.pick(topic, count), topic)

    print()
    print("Type the option letter.   S = skip   Q = finish early")
    print()

    start_time = time.time()
    quit_early = False


    for number, question in question_stream(session.questions):        # generator

        print(LINE)
        print(question.display(number))

        while True:

            reply = input("Your answer: ").strip().upper()

            if reply == "S":
                break

            if reply == "Q":
                quit_early = True
                break

            try:
                session.record_answer(question.qid, reply)
                break
            except InvalidAnswerError as error:
                print(f"  ! {error}")
                continue

        if quit_early:
            print("Finishing early...")
            break


    result = session.finish(time.time() - start_time)
    storage.save_result(result)

    show_result(result, session)



def show_result(result, session):

    print()
    print(LINE)
    print("  " + result.summary())
    print(f"  Correct {result.correct}  |  Wrong {result.wrong}  |  "
          f"Skipped {result.skipped}  |  Time {format_seconds(result.time_taken_sec)}")
    print(LINE)

    # show the right answer for every question that was not correct
    for row in result.answer_rows:

        if row["is_correct"] == 1:
            continue

        question = None
        for q in session.questions:
            if q.qid == row["question_id"]:
                question = q

        print(f"  Q{question.qid}: {question.text}")
        print(f"     Correct answer: {LETTERS[question.correct_index()]}) {question.correct_text()}")
        print(f"     {question.explanation}")
        print()



# ============================================================
#  Menu option 2:  Browse question bank
# ============================================================

def browse_bank(bank):

    print()
    print(f"Question bank: {len(bank)} questions")

    for topic, count in bank.topic_counts().items():
        print(f"  {topic:<20} {count:>3} questions")

    topic = choose_from("Show which topic?", bank.topics())

    questions = sorted(bank.by_topic(topic), key=lambda q: q.qid)

    for q in questions:
        print(LINE)
        print(f"[{q.qid}] " + q.display())
        print(f"   Answer: {q.correct_text()}")



# ============================================================
#  Menu option 3:  Search
# ============================================================

def search_bank(bank):

    print()
    keyword = ask_text("Search for (a word or a question id): ")

    if keyword.isdigit():

        try:
            matches = [bank.get(int(keyword))]          # recursive binary search
        except InvalidInputError as error:
            print(f"  ! {error}")
            return

    else:
        matches = bank.search(keyword)

    print(f"Found {len(matches)} question(s).")

    for q in matches:
        print(f"  [{q.qid}] {q.topic:<18} {q.text}")



# ============================================================
#  Menu option 4:  Add a question
# ============================================================

def add_question(bank):

    print()
    print(LINE)
    print("  ADD A QUESTION")
    print(LINE)

    topic = choose_from("Topic:", bank.topics())
    kind = choose_from("Type:", ["Multiple choice", "True / False"])
    text = ask_text("Question text: ")
    difficulty = choose_from("Difficulty:", ["easy", "medium", "hard"])
    explanation = ask_text("Short explanation (optional): ", allow_empty=True)

    qid = bank.next_id(topic)

    try:

        if kind == "Multiple choice":

            how_many = ask_int("Number of options (2-4): ", 2, 4)

            options = []
            for i in range(how_many):
                options.append(ask_text(f"  Option {LETTERS[i]}: "))

            answer = ask_int(f"Correct option number (1-{how_many}): ", 1, how_many) - 1

            question = MCQQuestion(qid, text, topic, difficulty, options, answer, explanation)

        else:

            answer = choose_from("Correct answer:", ["True", "False"]) == "True"

            question = TrueFalseQuestion(qid, text, topic, difficulty, answer, explanation)

        bank.add(question)
        storage.save_bank(bank)

        print(f"Saved as question {qid}.")

    except ParikshaError as error:
        print(f"  ! Not saved: {error}")



# ============================================================
#  Menu option 5:  Leaderboard
# ============================================================

def show_leaderboard():

    rows = []
    for row in storage.read_results():
        if row["score_pct"] != "":
            rows.append(row)

    if not rows:
        print("No results yet.")
        return

    print()
    print(f"{'#':<4}{'Name':<22}{'Topic':<20}{'Score':>8}{'Time':>10}")

    top_ten = rank_results(rows)[:10]                   # lambda sort key

    for rank, row in enumerate(top_ten, start=1):

        name = row["name"] or "-"
        score = float(row["score_pct"])
        time_text = format_seconds(row["time_taken_sec"])

        print(f"{rank:<4}{name:<22}{row['topic']:<20}{score:>7.1f}%{time_text:>10}")



# ============================================================
#  Menu option 6:  Data analysis
# ============================================================

def run_analysis(bank):

    import analysis

    print()
    print("Analysing... (Pandas, NumPy, Matplotlib, Seaborn)")

    output = analysis.run_full_analysis(bank)

    print(output["insights"])
    print()
    print(f"Charts saved in:   {analysis.CHART_DIR}")
    print(f"Insights saved in: {analysis.INSIGHTS_FILE}")



# ============================================================
#  Menu option 7:  Web app
# ============================================================

def launch_web():

    import webbrowser
    from app import app

    url = "http://127.0.0.1:5000"

    print()
    print(f"Opening Pariksha at {url}   (press Ctrl+C to stop)")

    webbrowser.open(url)
    app.run(port=5000)



# ============================================================
#  Main menu loop
# ============================================================

MENU = """
============================================================
            P A R I K S H A   -   Quiz Engine
============================================================
  1. Take a quiz
  2. Browse question bank
  3. Search questions
  4. Add a question
  5. Leaderboard
  6. Run data analysis (charts + insights)
  7. Open the web app
  8. Make new sample data
  0. Exit"""



def main():

    bank = storage.load_bank()

    while True:

        print(MENU)
        choice = ask_int("Enter choice: ", 0, 8)

        try:

            if choice == 1:
                take_quiz(bank)

            elif choice == 2:
                browse_bank(bank)

            elif choice == 3:
                search_bank(bank)

            elif choice == 4:
                add_question(bank)

            elif choice == 5:
                show_leaderboard()

            elif choice == 6:
                run_analysis(bank)

            elif choice == 7:
                launch_web()

            elif choice == 8:
                import generate_data
                generate_data.main()

            elif choice == 0:
                print("Shubh kaamnayein! Goodbye.")
                break

        except ParikshaError as error:
            print(f"  ! {error}")



if __name__ == "__main__":
    main()
