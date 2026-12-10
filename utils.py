"""
utils.py
--------
Small helper functions used by the whole project.   (Unit 2)

    frequency_count()          ->  frequency count pattern
    find_duplicates()          ->  duplicate detection pattern
    keyword_search()           ->  search pattern + list comprehension
    binary_search_recursive()  ->  recursion
    recursive_total()          ->  recursion
    rank_results()             ->  sort with a lambda key
    question_stream()          ->  generator
"""

import random


# Option letters. A tuple, because it never changes.
LETTERS = ("A", "B", "C", "D", "E", "F")



# ------------------------------------------------------------
#  1. Frequency count
# ------------------------------------------------------------

def frequency_count(items):
    """
    Count how many times each item appears.

    Example:
        frequency_count(["OOP", "OOP", "Functions"])
        -> {"OOP": 2, "Functions": 1}
    """

    counts = {}

    for item in items:
        counts[item] = counts.get(item, 0) + 1

    return counts



# ------------------------------------------------------------
#  2. Duplicate detection (uses a set)
# ------------------------------------------------------------

def find_duplicates(texts):
    """
    Return the texts that appear more than once.
    Capital letters and extra spaces are ignored.
    """

    seen = set()
    duplicates = set()

    for text in texts:

        # "What  is   Python" and "what is python" become the same
        clean_text = " ".join(text.lower().split())

        if clean_text in seen:
            duplicates.add(clean_text)
        else:
            seen.add(clean_text)

    return duplicates



# ------------------------------------------------------------
#  3. Search
# ------------------------------------------------------------

def keyword_search(questions, keyword):
    """
    Return the questions whose text, topic or code contains the keyword.
    Uses a list comprehension.
    """

    word = keyword.strip().lower()

    matches = [
        q for q in questions
        if word in q.text.lower()
        or word in q.topic.lower()
        or word in q.code.lower()
    ]

    return matches



def binary_search_recursive(sorted_ids, target, low=0, high=None):
    """
    RECURSIVE binary search.
    Returns the position of target in sorted_ids, or -1 if it is not there.

    Dry run:  sorted_ids = [101, 205, 309, 410, 508],  target = 410
        call 1:  low=0  high=4  mid=2  ->  309 < 410  ->  search right half
        call 2:  low=3  high=4  mid=3  ->  410 found  ->  return 3
    """

    if high is None:
        high = len(sorted_ids) - 1


    # Base case 1: nothing left to search
    if low > high:
        return -1


    mid = (low + high) // 2


    # Base case 2: found it
    if sorted_ids[mid] == target:
        return mid


    # Recursive case: search one half
    if sorted_ids[mid] < target:
        return binary_search_recursive(sorted_ids, target, mid + 1, high)
    else:
        return binary_search_recursive(sorted_ids, target, low, mid - 1)



def recursive_total(data):
    """
    RECURSIVELY add every number inside nested lists and dictionaries.

    Example:
        recursive_total({"OOP": [1, 0, 1], "Functions": {"easy": 2}})  ->  4
    """

    # Base case: a single number
    if isinstance(data, (int, float)):
        return data


    total = 0

    # A dictionary: add up its values
    if isinstance(data, dict):
        for value in data.values():
            total = total + recursive_total(value)

    # A list or tuple: add up its items
    elif isinstance(data, (list, tuple)):
        for item in data:
            total = total + recursive_total(item)

    return total



# ------------------------------------------------------------
#  4. Sorting with a lambda
# ------------------------------------------------------------

def rank_results(rows):
    """
    Sort results: highest score first.
    If two scores are equal, the faster student comes first.
    A missing time counts as very slow (99999 seconds).
    """

    ranked = sorted(
        rows,
        key=lambda row: (-float(row["score_pct"]), float(row["time_taken_sec"] or 99999))
    )

    return ranked



# ------------------------------------------------------------
#  5. Generator
# ------------------------------------------------------------

def question_stream(questions):
    """
    GENERATOR: shuffle the questions and give them out one at a time.
    """

    order = list(questions)
    random.shuffle(order)

    number = 1

    for question in order:
        yield number, question
        number = number + 1



# ------------------------------------------------------------
#  6. Small helpers
# ------------------------------------------------------------

def grade_for(score_pct):
    """
    Turn a percentage into a (grade, message) tuple.
    """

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
    """
    125  ->  "2m 05s"        45  ->  "45s"
    """

    seconds = int(round(float(seconds or 0)))

    minutes = seconds // 60
    secs = seconds % 60

    if minutes > 0:
        return f"{minutes}m {secs:02d}s"
    else:
        return f"{secs}s"
