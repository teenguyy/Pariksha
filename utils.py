"""
utils.py  -  Small reusable helpers and coding patterns  (Unit 2)

Patterns used in this file:
    * frequency count        -> frequency_count()
    * duplicate detection    -> find_duplicates()
    * search                 -> keyword_search(), binary_search_recursive()
    * sort                   -> rank_results() (lambda as sort key, Unit 3)
    * recursion              -> binary_search_recursive(), recursive_total()
    * list comprehension     -> keyword_search(), letters_for()
    * generator              -> question_stream()
"""

import random


# ---------- 1. Frequency count ----------------------------------------------
def frequency_count(items):
    """Count how many times each item appears.
    frequency_count(["OOP", "OOP", "Functions"]) -> {"OOP": 2, "Functions": 1}"""
    counts = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return counts


# ---------- 2. Duplicate detection (uses a set) -----------------------------
def find_duplicates(texts):
    """Return the set of texts that appear more than once (case/space-insensitive)."""
    seen = set()
    duplicates = set()
    for text in texts:
        key = " ".join(text.lower().split())
        if key in seen:
            duplicates.add(key)
        else:
            seen.add(key)
    return duplicates


# ---------- 3. Search -------------------------------------------------------
def keyword_search(questions, keyword):
    """Linear search with a list comprehension: questions whose text,
    code or topic contains the keyword."""
    word = keyword.strip().lower()
    return [q for q in questions
            if word in q.text.lower() or word in q.topic.lower() or word in q.code.lower()]


def binary_search_recursive(sorted_ids, target, low=0, high=None):
    """RECURSIVE binary search. Returns the index of target in sorted_ids, or -1.

    Dry run for sorted_ids = [101, 205, 309, 410, 508], target = 410:
        call 1: low=0 high=4 mid=2 -> 309 < 410 -> search right half
        call 2: low=3 high=4 mid=3 -> 410 == 410 -> return 3
    """
    if high is None:
        high = len(sorted_ids) - 1
    if low > high:                      # base case: not found
        return -1
    mid = (low + high) // 2
    if sorted_ids[mid] == target:       # base case: found
        return mid
    if sorted_ids[mid] < target:
        return binary_search_recursive(sorted_ids, target, mid + 1, high)
    return binary_search_recursive(sorted_ids, target, low, mid - 1)


def recursive_total(data):
    """RECURSIVELY add up every number inside nested lists / tuples / dicts.
    recursive_total({"OOP": [1, 0, 1], "Functions": {"easy": 2, "hard": [1]}}) -> 5"""
    if isinstance(data, (int, float)) and not isinstance(data, bool):
        return data
    if isinstance(data, bool):
        return int(data)
    if isinstance(data, dict):
        return sum(recursive_total(value) for value in data.values())
    if isinstance(data, (list, tuple, set)):
        return sum(recursive_total(item) for item in data)
    return 0


# ---------- 4. Sort (lambda as key) -----------------------------------------
def rank_results(rows):
    """Sort result dicts: highest score first, then fastest time.
    The lambda returns a tuple key, so ties on score are broken by time."""
    return sorted(rows, key=lambda r: (-float(r["score_pct"]), float(r["time_taken_sec"] or 0)))


# ---------- 5. Generator ----------------------------------------------------
def question_stream(questions, shuffle=True):
    """GENERATOR: hand out questions one at a time instead of building a new list."""
    order = list(questions)
    if shuffle:
        random.shuffle(order)
    for number, question in enumerate(order, start=1):
        yield number, question


# ---------- 6. Small formatting helpers -------------------------------------
LETTERS = ("A", "B", "C", "D", "E", "F")          # tuple: fixed, never changes


def letters_for(count):
    return [LETTERS[i] for i in range(count)]


def grade_for(score_pct):
    """Turn a percentage into a grade and a short message (tuple)."""
    if score_pct >= 90:
        return ("A+", "Outstanding!")
    elif score_pct >= 75:
        return ("A", "Excellent work")
    elif score_pct >= 60:
        return ("B", "Good job")
    elif score_pct >= 40:
        return ("C", "Passed - keep practising")
    else:
        return ("F", "Needs more practice")


def format_seconds(seconds):
    seconds = int(round(float(seconds or 0)))
    minutes, secs = divmod(seconds, 60)
    return f"{minutes}m {secs:02d}s" if minutes else f"{secs}s"
