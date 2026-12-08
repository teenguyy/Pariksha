"""
generate_data.py  -  Creates realistic sample data for the analysis  (Deliverable 2)

Run:  python generate_data.py
Creates about 130 attempts (data/results.csv) and ~1300 answer rows (data/answers.csv).

On purpose it also adds a few DUPLICATE rows and some MISSING values,
so that the Pandas cleaning step in analysis.py has real work to do.
"""

import csv
import os
import random
from datetime import datetime, timedelta

import storage
from models import Student, QuizSession

random.seed(101)          # same data every time -> same charts in the report

FIRST = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Kabir", "Arjun", "Reyansh", "Sai",
         "Ananya", "Diya", "Saanvi", "Aadhya", "Kavya", "Myra", "Riya", "Meera",
         "Rohan", "Karan", "Nikhil", "Pranav", "Harsh", "Yash", "Tanvi", "Sneha",
         "Pooja", "Nandini", "Simran", "Gurpreet", "Manpreet", "Harleen", "Aman",
         "Rahul", "Neha", "Priya", "Ishita", "Dev", "Kunal", "Jaspreet", "Tanya", "Zoya"]
LAST = ["Sharma", "Verma", "Singh", "Gupta", "Kaur", "Patel", "Reddy", "Nair",
        "Iyer", "Mehta", "Joshi", "Malhotra", "Bansal", "Chopra", "Das", "Khan"]

# how easy each topic feels to this (imaginary) class: + easier, - harder
TOPIC_EFFECT = {"Python Basics": 0.10, "Control Flow": 0.06, "Data Structures": 0.0,
                "Functions": -0.05, "Pandas & NumPy": -0.09, "OOP & Exceptions": -0.14}
LEVEL_EFFECT = {"easy": 0.15, "medium": 0.0, "hard": -0.22}


def make_students(n=40):
    students = []
    for i, first in enumerate(FIRST[:n]):
        s = Student(f"{first} {random.choice(LAST)}", f"124{i + 1:05d}")
        skill = min(0.92, max(0.30, random.gauss(0.62, 0.14)))
        students.append((s, skill))
    return students


def simulate(bank, students, attempts=130):
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start_day = today - timedelta(days=45)
    topics = bank.topics() + ["Mixed"]
    results = []
    for k in range(attempts):
        student, skill = random.choice(students)
        topic = random.choice(topics)
        count = random.choice([5, 10, 10, 15])
        session = QuizSession(student, bank.pick(topic, count), topic)
        for q in session.questions:
            if random.random() < 0.04:                       # skipped
                continue
            p = skill + TOPIC_EFFECT[q.topic] + LEVEL_EFFECT[q.difficulty]
            p += 0.004 * (k / attempts) * 25                # class slowly improves
            if random.random() < min(0.97, max(0.05, p)):
                choice = q.correct_index()
            else:
                wrong = [i for i in range(len(q.options)) if i != q.correct_index()]
                choice = random.choice(wrong)
            session.record_answer(q.qid, choice)
        seconds = sum(random.uniform(12, 55) for _ in session.questions)
        result = session.finish(time_taken_sec=seconds)
        when = start_day + timedelta(days=int(45 * k / attempts), hours=random.randint(9, 20),
                                     minutes=random.randint(0, 59), seconds=random.randint(0, 59))
        result.timestamp = when.strftime("%Y-%m-%d %H:%M:%S")
        results.append(result)
    return results


def write_with_dirt(results):
    result_rows = [r.to_row() for r in results]
    answer_rows = [a for r in results for a in r.answer_rows]

    # --- make the data a little messy on purpose ---
    for row in random.sample(result_rows, 6):
        row["time_taken_sec"] = ""                       # missing time
    for row in random.sample(result_rows, 3):
        row["name"] = ""                                 # missing name
    result_rows += random.sample(result_rows, 4)         # exact duplicate rows
    answer_rows += random.sample(answer_rows, 10)

    for path, fields, rows in ((storage.RESULTS_FILE, storage.RESULT_FIELDS, result_rows),
                               (storage.ANSWERS_FILE, storage.ANSWER_FIELDS, answer_rows)):
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    return len(result_rows), len(answer_rows)


def main():
    os.makedirs(storage.DATA_DIR, exist_ok=True)
    bank = storage.load_bank()
    results = simulate(bank, make_students())
    n_results, n_answers = write_with_dirt(results)
    print(f"Wrote {n_results} attempts to {storage.RESULTS_FILE}")
    print(f"Wrote {n_answers} answer rows to {storage.ANSWERS_FILE}")


if __name__ == "__main__":
    main()
