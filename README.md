# परीक्षा Pariksha — Quiz Engine + Result Analyzer

CSE101 Capstone Mini-Project, idea #5. A quiz app with a web interface and a
console menu. Both use the same Python classes for questions, storage and analysis.

## Run it

```bash
pip install -r requirements.txt

python app.py          # web app  -> open http://127.0.0.1:5000
python main.py         # console menu (option 7 also opens the web app)
python analysis.py     # charts + reports/insights.txt only
python generate_data.py  # rebuild the sample data (130+ attempts)
```

## Files

| File | What it does |
|------|--------------|
| `main.py` | Console menu: while loop, if-elif, break/continue, input validation |
| `app.py` | Flask web app (pages in `templates/`, design in `static/style.css`) |
| `models.py` | Classes: `Question` → `MCQQuestion` / `TrueFalseQuestion`, `QuestionBank`, `Student`, `QuizSession`, `Result` |
| `exceptions.py` | Custom exceptions |
| `utils.py` | Coding patterns, recursion, generator, helpers |
| `storage.py` | JSON question bank, CSV results |
| `analysis.py` | Pandas cleaning, grouping, NumPy stats, 4 charts, insights file |
| `generate_data.py` | Makes sample data, including some duplicates and missing values on purpose |
| `data/questions.json` | 60 questions, 6 topics, MCQ + True/False, with explanations |
| `data/results.csv`, `data/answers.csv` | Saved attempts (one row per attempt / per answer) |
| `docs/flowchart_and_dry_run.md` | Flowchart and dry-run sheets for the report |

## Where each unit appears (for the viva)

### Unit 1 – Python fundamentals
| Requirement | Where |
|---|---|
| Menu-driven loop (`while`, `if-elif`, `break`) | `main.py → main()` |
| `continue` | `main.py → ask_int()`, `take_quiz()` inner loop |
| Input validation with type casting | `main.py → ask_int()` (`int()` inside try/except), `app.py → start()` |
| f-strings | `main.py → show_leaderboard()` (aligned columns), `Question.display()` |
| Flowchart / dry run | `docs/flowchart_and_dry_run.md` |

### Unit 2 – Functions, data structures, patterns
| Requirement | Where |
|---|---|
| Code split into functions | every module |
| **List** | `QuestionBank.all()`, `QuizSession.questions` |
| **Tuple** | `MCQQuestion._options`, `LETTERS`, `grade_for()` returns a tuple |
| **Set** | `find_duplicates()`, `QuestionBank.topics()` |
| **Dictionary** | `QuestionBank.__questions {id: Question}`, `QuizSession.answers`, `frequency_count()` |
| Recursion | `utils.binary_search_recursive()` (used by `QuestionBank.get`), `utils.recursive_total()` |
| List comprehension | `utils.keyword_search()`, `QuestionBank.by_topic()` |
| Frequency count | `utils.frequency_count()` → topic counts on bank page |
| Duplicate detection | `utils.find_duplicates()` → blocks duplicate questions in `QuestionBank.add()` |
| Search / sort | `keyword_search()`, `binary_search_recursive()`, `rank_results()` |

### Unit 3 – OOP and real-world programming:
| Requirement | Where |
|---|---|
| 2–3+ classes with constructors | `models.py`: 7 classes |
| Encapsulation | private `__answer`, `__questions`, `__name`; read-only `@property`; validating setters on `Student` |
| Inheritance + polymorphism | `MCQQuestion` and `TrueFalseQuestion` override `check_answer()` / `parse_answer()` |
| CSV / JSON storage | `storage.py` |
| Custom exceptions | `exceptions.py`: `InvalidInputError`, `InvalidAnswerError`, `EmptyQuestionBankError`, `DuplicateQuestionError` |
| Lambda as sort key | `utils.rank_results()`, `storage.save_bank()`, `app.question_bank()` |
| Generator | `utils.question_stream()` (console quiz) |

### Unit 4 – Data processing
| Requirement | Where |
|---|---|
| Load into Pandas | `analysis.load_data()` |
| Clean: duplicates, missing values | `analysis.clean()`: `drop_duplicates`, fill names by roll number, fill times with the median |
| Filter and group | `topic_accuracy()` (groupby), `pivot_table`, `rank_list()` (sort_values), leaderboard topic filter |
| NumPy statistics | `analysis.numpy_stats()`: mean, median, std, percentiles, pass rate, `corrcoef` |
| 3+ charts | histogram, bar chart, Seaborn heatmap, trend line → `static/charts/` |
| Insights text file | `reports/insights.txt` |

## Grading scheme
A+ ≥ 90 · A ≥ 75 · B ≥ 60 · C ≥ 40 · F below 40

## Contributors
- Nupur Shree
- Mohit Singh
