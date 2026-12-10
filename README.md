# परीक्षा Pariksha

**A quiz engine and result analyzer built in Python.**

Students take multiple-choice and True/False tests in the browser or the terminal, get instant results with an explanation for every answer, and the whole class's results are analysed with Pandas and NumPy to find weak topics.

CSE101 (Programming for Problem Solving Using Python) capstone mini-project, idea #5.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Flask](https://img.shields.io/badge/Flask-web%20app-black)
![Pandas](https://img.shields.io/badge/Pandas-analysis-150458)

---

## Screenshots

| Home | Quiz |
|---|---|
| ![Home page](docs/screenshots/home.png) | ![Quiz page](docs/screenshots/quiz.png) |

| Result | Analytics |
|---|---|
| ![Result page](docs/screenshots/result.png) | ![Analytics page](docs/screenshots/analytics.png) |

---

## Features

- **60 questions** in 6 topics: Python Basics, Control Flow, Functions, Data Structures, OOP & Exceptions, Pandas & NumPy
- **Two question types:** multiple choice and True/False, each with easy, medium and hard levels
- **Web app** with a timer, progress bar and keyboard shortcuts (A–D to answer, arrow keys to move)
- **Instant result** with grade, topic-wise marks and an explanation for every question
- **Leaderboard** of each student's best attempt, filterable by topic
- **Question bank** page to search questions and add new ones
- **Class analytics:** data cleaning, statistics, 4 charts and a written insights summary
- **Console menu** version of the whole app for the terminal

---

## How to run

```bash
# 1. Install the libraries
pip install -r requirements.txt

# 2. Start the web app, then open http://127.0.0.1:5000
python app.py

# Or use the console menu
python main.py
```

Other commands:

```bash
python analysis.py        # make the charts and reports/insights.txt
python generate_data.py   # make fresh sample data (about 130 attempts)
```

---

## How it works

```
questions.json  ->  Quiz (web or console)  ->  check_answer()  ->  results.csv + answers.csv
                                                                         |
                                     charts + insights.txt  <-  Pandas / NumPy analysis
```

1. Questions are loaded from `data/questions.json`. Each becomes an `MCQQuestion` or a `TrueFalseQuestion` object.
2. The student enters a name and roll number, picks a topic, and gets random questions.
3. Each question checks its own answer with `check_answer()` (polymorphism).
4. The result is saved: one row per attempt in `results.csv`, one row per answer in `answers.csv`.
5. `analysis.py` cleans the data, computes statistics, draws 4 charts and writes `reports/insights.txt`.

---

## Project structure

```
Pariksha/
├── main.py              Console menu (while loop, if-elif, input checks)
├── app.py               Flask web app
├── models.py            Classes: Question, MCQQuestion, TrueFalseQuestion,
│                        QuestionBank, Student, QuizSession, Result
├── storage.py           Reads and writes the JSON and CSV files
├── utils.py             Helpers: frequency count, duplicate check,
│                        recursive binary search, ranking, generator
├── exceptions.py        Custom exceptions
├── analysis.py          Pandas cleaning, NumPy stats, charts, insights
├── generate_data.py     Makes sample data
├── data/                questions.json, results.csv, answers.csv
├── templates/           HTML pages
├── static/              style.css and the chart images
├── reports/             insights.txt
└── docs/                flowchart, dry-run sheets, screenshots
```

---

## CSE101 concepts used

| Unit | Concepts | Where |
|---|---|---|
| **1. Python fundamentals** | Menu loop with `while`, `if-elif`, `break`, `continue`; input validation with type casting; f-strings; flowchart and dry run | `main.py`, `docs/` |
| **2. Functions and data structures** | Functions; list, tuple, set, dictionary; recursion; list comprehension; frequency count, duplicate detection, search and sort | `utils.py`, `models.py` |
| **3. OOP** | 7 classes; encapsulation; inheritance and polymorphism; CSV and JSON storage; custom exceptions; lambda sort key; generator | `models.py`, `storage.py`, `exceptions.py` |
| **4. Data processing** | Pandas loading, cleaning, filtering and grouping; NumPy statistics; 4 Matplotlib/Seaborn charts; insights text file | `analysis.py` |

---

## Sample insights

From 131 cleaned attempts:

- Average score **64.2%**, pass rate **86.3%**
- Weakest topic: **OOP & Exceptions** (50.7% correct)
- Strongest topic: **Python Basics** (79.7% correct)
- The hardest questions were about Pandas `groupby()`, filtering and `sort_values()`

Grading: A+ ≥ 90 · A ≥ 75 · B ≥ 60 · C ≥ 40 · F below 40

---

## Team

| Name | Roll number |
|---|---|
| Tanishk Choudhary | 2601730254 |
| Nupur Shree | 2601730280 |
| Devanshu Bhargava | 2601730273 |
| Ashutosh Yadav | 2601730233 |
| Mohit Singh | 2601730169 |
