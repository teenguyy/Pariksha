"""
generate_data.py
----------------
Makes sample data so that the analysis has something to work on.

    About 130 quiz attempts  ->  data/results.csv
    About 1100 answers       ->  data/answers.csv

On purpose it also adds a few DUPLICATE rows and some MISSING values,
so that the cleaning step in analysis.py has real work to do.

Run:   python generate_data.py
"""

import csv
import random
from datetime import datetime, timedelta

import storage
from models import Student, QuizSession


# same random numbers every time -> same data and same charts
random.seed(101)


FIRST_NAMES = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Kabir", "Arjun", "Reyansh", "Sai",
               "Ananya", "Diya", "Saanvi", "Aadhya", "Kavya", "Myra", "Riya", "Meera",
               "Rohan", "Karan", "Nikhil", "Pranav", "Harsh", "Yash", "Tanvi", "Sneha",
               "Pooja", "Nandini", "Simran", "Gurpreet", "Manpreet", "Harleen", "Aman",
               "Rahul", "Neha", "Priya", "Ishita", "Dev", "Kunal", "Jaspreet", "Tanya", "Zoya"]

LAST_NAMES = ["Sharma", "Verma", "Singh", "Gupta", "Kaur", "Patel", "Reddy", "Nair",
              "Iyer", "Mehta", "Joshi", "Malhotra", "Bansal", "Chopra", "Das", "Khan"]


# how easy each topic is for this imaginary class  (+ easier,  - harder)
TOPIC_EFFECT = {
    "Python Basics": 0.10,
    "Control Flow": 0.06,
    "Data Structures": 0.0,
    "Functions": -0.05,
    "Pandas & NumPy": -0.09,
    "OOP & Exceptions": -0.14,
}

LEVEL_EFFECT = {
    "easy": 0.15,
    "medium": 0.0,
    "hard": -0.22,
}



def make_students():
    """40 students, each with a skill level between 0.30 and 0.92"""

    students = []

    for i in range(40):

        name = FIRST_NAMES[i] + " " + random.choice(LAST_NAMES)
        roll_no = f"124{i + 1:05d}"

        skill = random.gauss(0.62, 0.14)
        skill = min(0.92, max(0.30, skill))

        students.append((Student(name, roll_no), skill))

    return students



def answer_question(question, chance_correct):
    """Return the option the student picks, or None if they skip."""

    if random.random() < 0.04:                   # 4% of questions are skipped
        return None

    if random.random() < chance_correct:
        return question.correct_index()

    # pick a wrong option
    wrong_options = []
    for i in range(len(question.options)):
        if i != question.correct_index():
            wrong_options.append(i)

    return random.choice(wrong_options)



def simulate(bank, students, attempts=130):
    """Make fake quiz attempts using the real classes."""

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    first_day = today - timedelta(days=45)

    topics = bank.topics() + ["Mixed"]
    results = []

    for k in range(attempts):

        student, skill = random.choice(students)
        topic = random.choice(topics)
        count = random.choice([5, 10, 10, 15])

        session = QuizSession(student, bank.pick(topic, count), topic)

        for q in session.questions:

            chance = skill + TOPIC_EFFECT[q.topic] + LEVEL_EFFECT[q.difficulty]
            chance = chance + 0.1 * k / attempts              # class slowly improves
            chance = min(0.97, max(0.05, chance))

            session.record_answer(q.qid, answer_question(q, chance))

        seconds = 0
        for q in session.questions:
            seconds = seconds + random.uniform(12, 55)

        result = session.finish(seconds)

        # spread the attempts over the last 45 days
        day = first_day + timedelta(days=int(45 * k / attempts))
        moment = day + timedelta(hours=random.randint(9, 20), minutes=random.randint(0, 59))
        result.timestamp = moment.strftime("%Y-%m-%d %H:%M:%S")

        results.append(result)

    return results



def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)



def main():

    bank = storage.load_bank()
    results = simulate(bank, make_students())

    result_rows = []
    answer_rows = []

    for result in results:
        result_rows.append(result.to_row())
        answer_rows.extend(result.answer_rows)


    # ---- make the data a little messy on purpose ----

    for row in random.sample(result_rows, 6):
        row["time_taken_sec"] = ""                       # missing time

    for row in random.sample(result_rows, 3):
        row["name"] = ""                                 # missing name

    result_rows = result_rows + random.sample(result_rows, 4)     # duplicate rows
    answer_rows = answer_rows + random.sample(answer_rows, 10)


    write_csv(storage.RESULTS_FILE, storage.RESULT_FIELDS, result_rows)
    write_csv(storage.ANSWERS_FILE, storage.ANSWER_FIELDS, answer_rows)

    print(f"Wrote {len(result_rows)} attempts to {storage.RESULTS_FILE}")
    print(f"Wrote {len(answer_rows)} answer rows to {storage.ANSWERS_FILE}")



if __name__ == "__main__":
    main()
