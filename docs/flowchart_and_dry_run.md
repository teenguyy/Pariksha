# Pariksha – Flowchart and Dry-Run Sheet (Unit 1)

## 1. Flowchart: the main menu loop (`main.py → main()`)

```
            ┌───────────┐
            │   START   │
            └─────┬─────┘
                  ▼
      ┌───────────────────────┐
      │ Load questions.json   │
      │ into a QuestionBank   │
      └───────────┬───────────┘
                  ▼
      ┌───────────────────────┐◄──────────────────────────┐
      │      Show MENU        │                           │
      └───────────┬───────────┘                           │
                  ▼                                       │
      ┌───────────────────────┐   not a number /          │
      │ choice = ask_int(0-8) │── out of range ──┐        │
      └───────────┬───────────┘  (print error,   │        │
                  │               ask again)  ◄──┘        │
                  ▼                                       │
          ◇ choice == 0 ? ◇── yes ──► Print goodbye ──► break ──► END
                  │ no
                  ▼
      if-elif chain: 1 Quiz | 2 Browse | 3 Search | 4 Add
                     5 Leaderboard | 6 Analysis | 7 Web | 8 Data
                  │
                  ▼
      ◇ ParikshaError raised? ◇── yes ──► print message ──┐
                  │ no                                     │
                  └────────────────────────────────────────┴──► (loop again)
```

### Flowchart: answering one question in the console quiz (`take_quiz`)

```
  Show question ──► read reply
        │
        ├─ reply == "S" ──► break (skipped, next question)
        ├─ reply == "Q" ──► break inner loop, then break outer loop (finish early)
        └─ else ──► record_answer()
                      ├─ OK ──────────────────► break (next question)
                      └─ InvalidAnswerError ──► print error, continue (ask again)
```

## 2. Dry-run sheet: `ask_int("Enter choice: ", 0, 8)`

User types `abc`, then `12`, then `3`.

| Step | raw   | int(raw)    | low ≤ value ≤ high? | Action                       |
|------|-------|-------------|---------------------|------------------------------|
| 1    | "abc" | ValueError  | –                   | print "not a number", continue |
| 2    | "12"  | 12          | 0 ≤ 12 ≤ 8 → False  | print "enter 0 to 8"         |
| 3    | "3"   | 3           | 0 ≤ 3 ≤ 8 → True    | **return 3**                 |

## 3. Dry-run sheet: `binary_search_recursive([101, 205, 309, 410, 508], 410)`

| Call | low | high | mid | sorted_ids[mid] | Compare     | Next call / result        |
|------|-----|------|-----|-----------------|-------------|---------------------------|
| 1    | 0   | 4    | 2   | 309             | 309 < 410   | search right: low = 3     |
| 2    | 3   | 4    | 3   | 410             | 410 == 410  | **return 3** (found)      |

Searching for 999 would continue to `low = 5 > high = 4`, which hits the base case and returns **-1**.

## 4. Dry-run sheet: `MCQQuestion.check_answer("b")` for Q405 (answer index 1)

| Step | Value                         |
|------|-------------------------------|
| given | "b" → strip/upper → "B"      |
| "B" in ("A","B","C","D")? | Yes → index = 1 |
| 0 ≤ 1 < 4? | Yes                     |
| index == correct (1)? | **True**     |
