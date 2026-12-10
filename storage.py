"""
storage.py
----------
Reading and writing files.   (Unit 3: CSV and JSON storage)

    data/questions.json   ->  the question bank
    data/results.csv      ->  one row for every quiz attempt
    data/answers.csv      ->  one row for every answered question
"""

import csv
import json
import os

from models import Question, QuestionBank


# ---------- file locations ----------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

QUESTIONS_FILE = os.path.join(DATA_DIR, "questions.json")
RESULTS_FILE = os.path.join(DATA_DIR, "results.csv")
ANSWERS_FILE = os.path.join(DATA_DIR, "answers.csv")


# ---------- column names of the CSV files ----------

RESULT_FIELDS = ["attempt_id", "timestamp", "name", "roll_no", "topic", "total",
                 "correct", "wrong", "skipped", "score_pct", "time_taken_sec"]

ANSWER_FIELDS = ["attempt_id", "question_id", "topic", "qtype", "difficulty",
                 "given", "is_correct"]



# ============================================================
#  JSON  -  question bank
# ============================================================

def load_bank():
    """Read questions.json and return a QuestionBank."""

    with open(QUESTIONS_FILE, encoding="utf-8") as file:
        raw_questions = json.load(file)

    questions = []

    for item in raw_questions:
        questions.append(Question.from_dict(item))

    return QuestionBank(questions)



def save_bank(bank):
    """Write every question back to questions.json, sorted by id."""

    questions = sorted(bank.all(), key=lambda q: q.qid)

    data = []

    for q in questions:
        data.append(q.to_dict())

    with open(QUESTIONS_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)



# ============================================================
#  CSV  -  results
# ============================================================

def append_rows(path, fields, rows):
    """Add rows at the end of a CSV file. Writes the header if the file is new."""

    is_new_file = not os.path.exists(path) or os.path.getsize(path) == 0

    with open(path, "a", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=fields)

        if is_new_file:
            writer.writeheader()

        writer.writerows(rows)



def save_result(result):
    """Save one finished quiz to both CSV files."""

    append_rows(RESULTS_FILE, RESULT_FIELDS, [result.to_row()])
    append_rows(ANSWERS_FILE, ANSWER_FIELDS, result.answer_rows)



def read_csv(path):
    """Read a CSV file as a list of dictionaries."""

    if not os.path.exists(path):
        return []

    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))



def read_results():
    return read_csv(RESULTS_FILE)



def find_attempt(attempt_id):
    """Return (result row, answer rows) of one attempt."""

    result = None

    for row in read_results():
        if row["attempt_id"] == attempt_id:
            result = row

    answers = []

    for row in read_csv(ANSWERS_FILE):
        if row["attempt_id"] == attempt_id:
            answers.append(row)

    return result, answers
