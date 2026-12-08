"""
main.py  -  Pariksha console menu  (Unit 1: loops, if-elif, break/continue,
            input validation with type casting, f-string output)

Run:  python main.py
"""

import time

import storage
from exceptions import ParikshaError, InvalidAnswerError, InvalidInputError
from models import Student, QuizSession, MCQQuestion, TrueFalseQuestion
from utils import question_stream, rank_results, format_seconds, LETTERS

LINE = "-" * 60


# ------------------------------------------------------------------ input helpers
def ask_int(prompt, low, high):
    """Keep asking until the user types a whole number between low and high."""
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)                                  # type casting
        except ValueError:
            print(f"  ! '{raw}' is not a number. Try again.")
            continue
        if low <= value <= high:
            return value
        print(f"  ! Please enter a number from {low} to {high}.")


def ask_text(prompt, allow_empty=False):
    while True:
        value = input(prompt).strip()
        if value or allow_empty:
            return value
        print("  ! This cannot be empty.")


def choose_from(title, items):
    print(f"\n{title}")
    for number, item in enumerate(items, start=1):
        print(f"  {number}. {item}")
    return items[ask_int(f"Choose 1-{len(items)}: ", 1, len(items)) - 1]


def ask_student():
    while True:
        try:
            return Student(ask_text("Your name    : "), ask_text("Roll number  : "))
        except InvalidInputError as error:
            print(f"  ! {error}")


# ------------------------------------------------------------------ menu actions
def take_quiz(bank):
    print(f"\n{LINE}\n  NEW QUIZ\n{LINE}")
    student = ask_student()
    topic = choose_from("Topic:", bank.topics() + ["Mixed"])
    available = len(bank.by_topic(topic))
    count = ask_int(f"How many questions? (1-{available}): ", 1, available)

    session = QuizSession(student, bank.pick(topic, count), topic)
    print("\nType the option letter. S = skip, Q = finish early.\n")
    start = time.time()

    for number, question in question_stream(session.questions):     # generator
        print(LINE)
        print(question.display(number))
        while True:
            reply = input("Your answer: ").strip()
            if reply.upper() == "S":
                break
            if reply.upper() == "Q":
                break
            try:
                session.record_answer(question.qid, reply)
                break
            except InvalidAnswerError as error:
                print(f"  ! {error}")
                continue
        if reply.upper() == "Q":
            print("Finishing early...")
            break

    result = session.finish(time.time() - start)
    storage.save_result(result)

    print(f"\n{LINE}\n  {result.summary()}")
    print(f"  Correct {result.correct} | Wrong {result.wrong} | Skipped {result.skipped} "
          f"| Time {format_seconds(result.time_taken_sec)}\n{LINE}")
    lookup = {q.qid: q for q in session.questions}
    mistakes = [row for row in result.answer_rows if row["is_correct"] == 0]
    if mistakes:
        print("Review:")
    for row in mistakes:
        q = lookup[row["question_id"]]
        print(f"  Q{q.qid}: {q.text}")
        print(f"     Correct answer: {LETTERS[q.correct_index()]}) {q.correct_text()}  - {q.explanation}")


def browse_bank(bank):
    counts = bank.topic_counts()
    print(f"\nQuestion bank: {len(bank)} questions  |  types: {bank.type_counts()}")
    for topic, n in counts.items():
        print(f"  {topic:<20} {n:>3} questions")
    topic = choose_from("Show which topic?", bank.topics())
    for q in sorted(bank.by_topic(topic), key=lambda q: q.qid):
        print(LINE)
        print(f"[{q.qid}] " + q.display())
        print(f"   Answer: {q.correct_text()}")


def search_bank(bank):
    keyword = ask_text("\nSearch for (word or question id): ")
    if keyword.isdigit():
        try:
            matches = [bank.get(int(keyword))]               # recursive binary search
        except InvalidInputError as error:
            print(f"  ! {error}")
            return
    else:
        matches = bank.search(keyword)
    print(f"Found {len(matches)} question(s).")
    for q in matches:
        print(f"  [{q.qid}] {q.topic:<18} {q.text}")


def add_question(bank):
    print(f"\n{LINE}\n  ADD A QUESTION\n{LINE}")
    topic = choose_from("Topic:", bank.topics())
    kind = choose_from("Type:", ["Multiple choice", "True / False"])
    text = ask_text("Question text: ")
    difficulty = choose_from("Difficulty:", ["easy", "medium", "hard"])
    explanation = ask_text("Short explanation (optional): ", allow_empty=True)
    qid = bank.next_id(topic)
    try:
        if kind == "Multiple choice":
            n = ask_int("Number of options (2-4): ", 2, 4)
            options = [ask_text(f"  Option {LETTERS[i]}: ") for i in range(n)]
            answer = ask_int(f"Correct option number (1-{n}): ", 1, n) - 1
            question = MCQQuestion(qid, text, topic, difficulty, options, answer, explanation)
        else:
            answer = choose_from("Correct answer:", ["True", "False"]) == "True"
            question = TrueFalseQuestion(qid, text, topic, difficulty, answer, explanation)
        bank.add(question)
        storage.save_bank(bank)
        print(f"Saved as question {qid}.")
    except ParikshaError as error:
        print(f"  ! Not saved: {error}")


def show_leaderboard():
    rows = [r for r in storage.read_results() if r["score_pct"]]
    if not rows:
        print("No results yet.")
        return
    print(f"\n{'#':<4}{'Name':<22}{'Topic':<20}{'Score':>8}{'Time':>10}")
    for rank, row in enumerate(rank_results(rows)[:10], start=1):     # lambda sort key
        print(f"{rank:<4}{row['name'] or '-':<22}{row['topic']:<20}"
              f"{float(row['score_pct']):>7.1f}%{format_seconds(row['time_taken_sec']):>10}")


def run_analysis(bank):
    import analysis                                   # heavy import, only when needed
    print("\nAnalysing... (Pandas, NumPy, Matplotlib, Seaborn)")
    output = analysis.run_full_analysis(bank)
    print(output["insights"])
    print(f"\nCharts saved in: {analysis.CHART_DIR}")
    print(f"Insights saved in: {analysis.INSIGHTS_FILE}")


def launch_web():
    import webbrowser
    from app import app
    url = "http://127.0.0.1:5000"
    print(f"\nOpening Pariksha at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    app.run(port=5000, debug=False)


# ------------------------------------------------------------------ main loop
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
  8. Regenerate sample data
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
        except KeyboardInterrupt:
            print("\n  (cancelled)")
            continue


if __name__ == "__main__":
    main()
