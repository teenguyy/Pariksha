"""
models.py  -  The classes of Pariksha  (Unit 3: OOP)

Class diagram (inheritance and "has-a" links):

            Question  (base class)
            /       \
    MCQQuestion   TrueFalseQuestion      <- both OVERRIDE check_answer()  (polymorphism)

    QuestionBank  has many  Question
    QuizSession   has one   Student  and many Question  ->  produces a Result
"""

import random
import uuid
from datetime import datetime

from exceptions import (InvalidAnswerError, InvalidInputError,
                        EmptyQuestionBankError, DuplicateQuestionError)
from utils import (LETTERS, find_duplicates, keyword_search, frequency_count,
                   binary_search_recursive, grade_for)


# =============================================================================
#  Question hierarchy
# =============================================================================
class Question:
    """Base class. Attributes are 'protected' (_name) and the correct answer
    is 'private' (__answer) so outside code cannot read or change it by accident."""

    qtype = "base"

    def __init__(self, qid, text, topic, difficulty, answer, explanation="", code=""):
        if not str(text).strip():
            raise InvalidInputError("Question text cannot be empty.")
        if difficulty not in ("easy", "medium", "hard"):
            raise InvalidInputError("Difficulty must be easy, medium or hard.")
        self._qid = int(qid)
        self._text = text.strip()
        self._topic = topic.strip()
        self._difficulty = difficulty
        self._explanation = explanation
        self._code = code
        self.__answer = answer            # private (name-mangled)

    # ---- read-only properties (encapsulation) ----
    @property
    def qid(self):
        return self._qid

    @property
    def text(self):
        return self._text

    @property
    def topic(self):
        return self._topic

    @property
    def difficulty(self):
        return self._difficulty

    @property
    def explanation(self):
        return self._explanation

    @property
    def code(self):
        return self._code

    def _correct(self):
        """Child classes reach the private answer only through this method."""
        return self.__answer

    # ---- methods that child classes override ----
    @property
    def options(self):
        return ()

    def parse_answer(self, given):
        raise NotImplementedError

    def check_answer(self, given):
        """Return True / False. Child classes MUST override this."""
        raise NotImplementedError

    def correct_index(self):
        raise NotImplementedError

    def correct_text(self):
        return self.options[self.correct_index()]

    def display(self, number=None):
        """Formatted text for the console (f-strings)."""
        head = f"Q{number}. " if number else ""
        lines = [f"{head}[{self.topic} | {self.difficulty}]  {self.text}"]
        if self.code:
            lines += [f"      {line}" for line in self.code.splitlines()]
        for letter, option in zip(LETTERS, self.options):
            lines.append(f"   {letter}) {option}")
        return "\n".join(lines)

    def to_dict(self):
        data = {"id": self.qid, "type": self.qtype, "topic": self.topic,
                "difficulty": self.difficulty, "text": self.text,
                "explanation": self.explanation}
        if self.code:
            data["code"] = self.code
        return data

    def public_dict(self):
        """What the browser is allowed to see - no correct answer!"""
        return {"id": self.qid, "type": self.qtype, "topic": self.topic,
                "difficulty": self.difficulty, "text": self.text,
                "code": self.code, "options": list(self.options)}

    @staticmethod
    def from_dict(data):
        """Factory: build the right child class from a JSON dictionary."""
        common = dict(qid=data["id"], text=data["text"], topic=data["topic"],
                      difficulty=data.get("difficulty", "medium"),
                      explanation=data.get("explanation", ""), code=data.get("code", ""))
        if data["type"] == "mcq":
            return MCQQuestion(options=data["options"], answer=data["answer"], **common)
        if data["type"] == "tf":
            return TrueFalseQuestion(answer=data["answer"], **common)
        raise InvalidInputError(f"Unknown question type: {data['type']}")

    def __repr__(self):
        return f"{self.__class__.__name__}(id={self.qid}, topic={self.topic!r})"


class MCQQuestion(Question):
    """Multiple-choice question with 2-6 options and one correct index."""

    qtype = "mcq"

    def __init__(self, qid, text, topic, difficulty, options, answer, explanation="", code=""):
        options = tuple(str(o) for o in options)              # tuple = cannot be changed
        if not 2 <= len(options) <= len(LETTERS):
            raise InvalidInputError("An MCQ needs between 2 and 6 options.")
        if not 0 <= int(answer) < len(options):
            raise InvalidInputError("Correct answer index is out of range.")
        super().__init__(qid, text, topic, difficulty, int(answer), explanation, code)
        self._options = options

    @property
    def options(self):
        return self._options

    def parse_answer(self, given):
        """Accept 'B', 'b', '2' (1-based) or the int 1 (0-based index)."""
        if isinstance(given, int):
            index = given
        else:
            given = str(given).strip().upper()
            if given in LETTERS[:len(self.options)]:
                index = LETTERS.index(given)
            elif given.isdigit():
                index = int(given) - 1
            else:
                raise InvalidAnswerError(f"'{given}' is not one of {', '.join(LETTERS[:len(self.options)])}.")
        if not 0 <= index < len(self.options):
            raise InvalidAnswerError("That option does not exist.")
        return index

    def check_answer(self, given):                         # OVERRIDE
        return self.parse_answer(given) == self._correct()

    def correct_index(self):
        return self._correct()

    def to_dict(self):
        data = super().to_dict()
        data.update(options=list(self.options), answer=self._correct())
        return data


class TrueFalseQuestion(Question):
    """True / False question. The correct answer is stored as a bool."""

    qtype = "tf"
    OPTIONS = ("True", "False")

    def __init__(self, qid, text, topic, difficulty, answer, explanation="", code=""):
        super().__init__(qid, text, topic, difficulty, bool(answer), explanation, code)

    @property
    def options(self):
        return self.OPTIONS

    def parse_answer(self, given):
        """Accept True/False, T/F, A/B, 1/2, yes/no, or index 0/1."""
        if isinstance(given, bool):
            return given
        if isinstance(given, int):
            if given in (0, 1):
                return given == 0
            raise InvalidAnswerError("Choose True or False.")
        word = str(given).strip().lower()
        if word in ("t", "true", "a", "1", "yes", "y"):
            return True
        if word in ("f", "false", "b", "2", "no", "n"):
            return False
        raise InvalidAnswerError(f"'{given}' is not True or False.")

    def check_answer(self, given):                         # OVERRIDE
        return self.parse_answer(given) == self._correct()

    def correct_index(self):
        return 0 if self._correct() else 1

    def to_dict(self):
        data = super().to_dict()
        data["answer"] = self._correct()
        return data


# =============================================================================
#  QuestionBank
# =============================================================================
class QuestionBank:
    """Holds every question in a dictionary {id: Question}."""

    def __init__(self, questions=None):
        self.__questions = {}
        for q in questions or []:
            self.add(q)

    def add(self, question):
        if question.qid in self.__questions:
            raise DuplicateQuestionError(f"Question id {question.qid} already exists.")
        # text + code together identify a question ("What does this code print?" repeats)
        texts = [q.text + q.code for q in self.__questions.values()]
        texts.append(question.text + question.code)
        if find_duplicates(texts):
            raise DuplicateQuestionError("The same question text is already in the bank.")
        self.__questions[question.qid] = question

    def all(self):
        return list(self.__questions.values())

    def __len__(self):
        return len(self.__questions)

    def get(self, qid):
        """Find a question by id using the RECURSIVE binary search."""
        ids = sorted(self.__questions)
        position = binary_search_recursive(ids, int(qid))
        if position == -1:
            raise InvalidInputError(f"No question with id {qid}.")
        return self.__questions[ids[position]]

    def topics(self):
        """Sorted list of the unique topics (built from a set)."""
        return sorted({q.topic for q in self.__questions.values()})

    def by_topic(self, topic):
        if topic in (None, "", "All", "Mixed"):
            return self.all()
        return [q for q in self.__questions.values() if q.topic == topic]

    def search(self, keyword):
        return keyword_search(self.all(), keyword)

    def topic_counts(self):
        return frequency_count(q.topic for q in self.__questions.values())

    def type_counts(self):
        return frequency_count(q.qtype for q in self.__questions.values())

    def next_id(self, topic):
        """New id in the same hundred-block as the topic (e.g. 511 for OOP)."""
        same = [q.qid for q in self.__questions.values() if q.topic == topic]
        if same:
            return max(same) + 1
        return (max(self.__questions, default=0) // 100 + 1) * 100 + 1

    def pick(self, topic, count):
        pool = self.by_topic(topic)
        if not pool:
            raise EmptyQuestionBankError(f"No questions found for topic '{topic}'.")
        return random.sample(pool, min(count, len(pool)))


# =============================================================================
#  Student, QuizSession, Result
# =============================================================================
class Student:
    def __init__(self, name, roll_no):
        self.name = name            # goes through the property setter below
        self.roll_no = roll_no

    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, value):
        value = " ".join(str(value).split())
        if len(value) < 2 or not all(part.isalpha() for part in value.split()):
            raise InvalidInputError("Name must have at least 2 letters and only alphabets.")
        self.__name = value.title()

    @property
    def roll_no(self):
        return self.__roll_no

    @roll_no.setter
    def roll_no(self, value):
        value = str(value).strip().upper()
        if not (3 <= len(value) <= 12 and value.isalnum()):
            raise InvalidInputError("Roll number must be 3-12 letters/digits, e.g. 12345678.")
        self.__roll_no = value


class Result:
    """Everything about one finished attempt."""

    def __init__(self, attempt_id, student, topic, answer_rows, time_taken_sec, timestamp=None):
        self.attempt_id = attempt_id
        self.student = student
        self.topic = topic
        self.answer_rows = answer_rows                         # list of dicts
        self.time_taken_sec = round(float(time_taken_sec), 1)
        self.timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @property
    def total(self):
        return len(self.answer_rows)

    @property
    def correct(self):
        return sum(1 for r in self.answer_rows if r["is_correct"] == 1)

    @property
    def skipped(self):
        return sum(1 for r in self.answer_rows if r["given"] == "")

    @property
    def wrong(self):
        return self.total - self.correct - self.skipped

    @property
    def score_pct(self):
        return round(100 * self.correct / self.total, 1) if self.total else 0.0

    @property
    def grade(self):
        return grade_for(self.score_pct)

    def to_row(self):
        return {"attempt_id": self.attempt_id, "timestamp": self.timestamp,
                "name": self.student.name, "roll_no": self.student.roll_no,
                "topic": self.topic, "total": self.total, "correct": self.correct,
                "wrong": self.wrong, "skipped": self.skipped,
                "score_pct": self.score_pct, "time_taken_sec": self.time_taken_sec}

    def summary(self):
        letter, message = self.grade
        return (f"{self.student.name} scored {self.correct}/{self.total} "
                f"({self.score_pct:.1f}%) - Grade {letter}: {message}")


class QuizSession:
    """One student taking one quiz."""

    def __init__(self, student, questions, topic="Mixed"):
        if not questions:
            raise EmptyQuestionBankError("A quiz needs at least one question.")
        self.student = student
        self.questions = list(questions)
        self.topic = topic
        self.answers = {q.qid: None for q in self.questions}   # dict: id -> answer
        self.started = datetime.now()

    def record_answer(self, qid, given):
        """Store an answer after checking that it is understandable.
        Raises InvalidAnswerError for nonsense input."""
        question = next(q for q in self.questions if q.qid == qid)
        if given in (None, ""):
            self.answers[qid] = None
            return
        question.parse_answer(given)            # raises InvalidAnswerError if bad
        self.answers[qid] = given

    def finish(self, time_taken_sec=None):
        if time_taken_sec is None:
            time_taken_sec = (datetime.now() - self.started).total_seconds()
        attempt_id = "A" + uuid.uuid4().hex[:8].upper()
        rows = []
        for q in self.questions:
            given = self.answers[q.qid]
            if given is None:
                given_index, ok = "", 0
            else:
                parsed = q.parse_answer(given)
                given_index = parsed if q.qtype == "mcq" else (0 if parsed else 1)
                ok = int(q.check_answer(given))                # polymorphic call
            rows.append({"attempt_id": attempt_id, "question_id": q.qid,
                         "topic": q.topic, "qtype": q.qtype, "difficulty": q.difficulty,
                         "given": given_index, "is_correct": ok})
        return Result(attempt_id, self.student, self.topic, rows, time_taken_sec)
