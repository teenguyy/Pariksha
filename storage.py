"""
storage.py  -  Reading and writing files  (Unit 3: CSV / JSON storage)

    data/questions.json   the question bank
    data/results.csv      one row per quiz attempt
    data/answers.csv      one row per answered question (for topic-wise analysis)
"""

import csv
import json
import os

from models import Question, QuestionBank

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
QUESTIONS_FILE = os.path.join(DATA_DIR, "questions.json")
RESULTS_FILE = os.path.join(DATA_DIR, "results.csv")
ANSWERS_FILE = os.path.join(DATA_DIR, "answers.csv")

RESULT_FIELDS = ["attempt_id", "timestamp", "name", "roll_no", "topic", "total",
                 "correct", "wrong", "skipped", "score_pct", "time_taken_sec"]
ANSWER_FIELDS = ["attempt_id", "question_id", "topic", "qtype", "difficulty",
                 "given", "is_correct"]


# ---------------- JSON: question bank ----------------
def load_bank(path=QUESTIONS_FILE):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return QuestionBank(Question.from_dict(item) for item in raw)


def save_bank(bank, path=QUESTIONS_FILE):
    data = [q.to_dict() for q in sorted(bank.all(), key=lambda q: q.qid)]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------- CSV: results ----------------
def _append_rows(path, fields, rows):
    new_file = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)


def save_result(result):
    """Append one attempt to results.csv and its answers to answers.csv."""
    _append_rows(RESULTS_FILE, RESULT_FIELDS, [result.to_row()])
    _append_rows(ANSWERS_FILE, ANSWER_FIELDS, result.answer_rows)


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_results():
    return read_csv(RESULTS_FILE)


def find_attempt(attempt_id):
    """Return (result_row, answer_rows) for one attempt, or (None, [])."""
    result = next((r for r in read_results() if r["attempt_id"] == attempt_id), None)
    answers = [a for a in read_csv(ANSWERS_FILE) if a["attempt_id"] == attempt_id]
    return result, answers
