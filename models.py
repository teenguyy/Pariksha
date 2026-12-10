"""
models.py
---------
All the classes of Pariksha.   (Unit 3: OOP)


Class diagram:

                 Question            (parent class)
                /        \
       MCQQuestion    TrueFalseQuestion      (child classes)

    Both child classes OVERRIDE check_answer()  ->  polymorphism


    QuestionBank  has many  Question
    QuizSession   has one   Student  and many  Question
    QuizSession   creates   Result
"""

import random
import uuid
from datetime import datetime

from exceptions import (
    InvalidInputError,
    InvalidAnswerError,
    EmptyQuestionBankError,
    DuplicateQuestionError,
)

from utils import (
    LETTERS,
    find_duplicates,
    keyword_search,
    frequency_count,
    binary_search_recursive,
    grade_for,
)



# ============================================================
#  Question  (parent class)
# ============================================================

class Question:
    """
    Common things every question has.

    Encapsulation:
        _text, _topic ...   ->  protected, read through @property
        __answer            ->  private, outside code cannot read it
    """

    qtype = "base"


    def __init__(self, qid, text, topic, difficulty, answer, explanation="", code=""):

        if text.strip() == "":
            raise InvalidInputError("Question text cannot be empty.")

        if difficulty not in ("easy", "medium", "hard"):
            raise InvalidInputError("Difficulty must be easy, medium or hard.")

        self._qid = int(qid)
        self._text = text.strip()
        self._topic = topic.strip()
        self._difficulty = difficulty
        self._explanation = explanation
        self._code = code

        self.__answer = answer          # private


    # ---------- read-only properties ----------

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

    @property
    def options(self):
        return ()


    def _correct(self):
        """Child classes read the private answer through this method."""
        return self.__answer


    # ---------- methods the child classes override ----------

    def parse_answer(self, given):
        raise NotImplementedError

    def check_answer(self, given):
        raise NotImplementedError

    def correct_index(self):
        raise NotImplementedError


    # ---------- shared methods ----------

    def correct_text(self):
        return self.options[self.correct_index()]


    def display(self, number=None):
        """Text used to show the question in the console."""

        lines = []

        if number:
            lines.append(f"Q{number}. [{self.topic} | {self.difficulty}]  {self.text}")
        else:
            lines.append(f"[{self.topic} | {self.difficulty}]  {self.text}")

        if self.code:
            for code_line in self.code.splitlines():
                lines.append("      " + code_line)

        for letter, option in zip(LETTERS, self.options):
            lines.append(f"   {letter}) {option}")

        return "\n".join(lines)


    def to_dict(self):
        """Dictionary used to save the question in JSON."""

        data = {
            "id": self.qid,
            "type": self.qtype,
            "topic": self.topic,
            "difficulty": self.difficulty,
            "text": self.text,
            "explanation": self.explanation,
        }

        if self.code:
            data["code"] = self.code

        return data


    def public_dict(self):
        """What the web page is allowed to see. No correct answer here!"""

        return {
            "id": self.qid,
            "type": self.qtype,
            "topic": self.topic,
            "difficulty": self.difficulty,
            "text": self.text,
            "code": self.code,
            "options": list(self.options),
        }


    @staticmethod
    def from_dict(data):
        """Build an MCQQuestion or a TrueFalseQuestion from JSON data."""

        qid = data["id"]
        text = data["text"]
        topic = data["topic"]
        difficulty = data.get("difficulty", "medium")
        explanation = data.get("explanation", "")
        code = data.get("code", "")

        if data["type"] == "mcq":
            return MCQQuestion(qid, text, topic, difficulty,
                               data["options"], data["answer"], explanation, code)

        if data["type"] == "tf":
            return TrueFalseQuestion(qid, text, topic, difficulty,
                                     data["answer"], explanation, code)

        raise InvalidInputError(f"Unknown question type: {data['type']}")



# ============================================================
#  MCQQuestion  (child class)
# ============================================================

class MCQQuestion(Question):
    """A multiple-choice question. The answer is an option number (0, 1, 2 ...)."""

    qtype = "mcq"


    def __init__(self, qid, text, topic, difficulty, options, answer, explanation="", code=""):

        options = tuple(options)        # tuple, so options cannot be changed later

        if len(options) < 2 or len(options) > 6:
            raise InvalidInputError("An MCQ needs between 2 and 6 options.")

        answer = int(answer)

        if answer < 0 or answer >= len(options):
            raise InvalidInputError("Correct answer number is out of range.")

        super().__init__(qid, text, topic, difficulty, answer, explanation, code)

        self._options = options


    @property
    def options(self):
        return self._options


    def parse_answer(self, given):
        """
        Turn the user's reply into an option number.
        Accepts "B", "b", "2" (counting from 1) or the number 1 (counting from 0).
        """

        if isinstance(given, int):
            index = given

        else:
            given = str(given).strip().upper()
            allowed = LETTERS[:len(self.options)]

            if given in allowed:
                index = LETTERS.index(given)
            elif given.isdigit():
                index = int(given) - 1
            else:
                raise InvalidAnswerError(f"'{given}' is not one of {', '.join(allowed)}.")

        if index < 0 or index >= len(self.options):
            raise InvalidAnswerError("That option does not exist.")

        return index


    def check_answer(self, given):          # OVERRIDES the parent method
        return self.parse_answer(given) == self._correct()


    def correct_index(self):
        return self._correct()


    def to_dict(self):
        data = super().to_dict()
        data["options"] = list(self.options)
        data["answer"] = self._correct()
        return data



# ============================================================
#  TrueFalseQuestion  (child class)
# ============================================================

class TrueFalseQuestion(Question):
    """A True / False question. The answer is True or False."""

    qtype = "tf"

    TRUE_WORDS = ("t", "true", "a", "1", "yes", "y")
    FALSE_WORDS = ("f", "false", "b", "2", "no", "n")


    def __init__(self, qid, text, topic, difficulty, answer, explanation="", code=""):
        super().__init__(qid, text, topic, difficulty, bool(answer), explanation, code)


    @property
    def options(self):
        return ("True", "False")


    def parse_answer(self, given):
        """
        Turn the user's reply into True or False.
        Accepts T/F, True/False, yes/no, A/B, or the numbers 0/1.
        """

        if isinstance(given, bool):
            return given

        if given == 0:
            return True

        if given == 1:
            return False

        word = str(given).strip().lower()

        if word in self.TRUE_WORDS:
            return True

        if word in self.FALSE_WORDS:
            return False

        raise InvalidAnswerError(f"'{given}' is not True or False.")


    def check_answer(self, given):          # OVERRIDES the parent method
        return self.parse_answer(given) == self._correct()


    def correct_index(self):
        if self._correct():
            return 0
        else:
            return 1


    def to_dict(self):
        data = super().to_dict()
        data["answer"] = self._correct()
        return data



# ============================================================
#  QuestionBank
# ============================================================

class QuestionBank:
    """Keeps every question in a dictionary:  {question id : Question}"""


    def __init__(self, questions=None):

        self.__questions = {}

        if questions:
            for q in questions:
                self.add(q)


    def add(self, question):
        """Add a question. Refuses duplicates."""

        if question.qid in self.__questions:
            raise DuplicateQuestionError(f"Question id {question.qid} already exists.")

        # text + code together make a question unique
        # (many questions say "What does this code print?" with different code)
        all_texts = []

        for q in self.__questions.values():
            all_texts.append(q.text + q.code)

        all_texts.append(question.text + question.code)

        if find_duplicates(all_texts):
            raise DuplicateQuestionError("This question is already in the bank.")

        self.__questions[question.qid] = question


    def all(self):
        return list(self.__questions.values())


    def __len__(self):
        return len(self.__questions)


    def get(self, qid):
        """Find a question by id, using the recursive binary search."""

        sorted_ids = sorted(self.__questions)
        position = binary_search_recursive(sorted_ids, int(qid))

        if position == -1:
            raise InvalidInputError(f"No question with id {qid}.")

        return self.__questions[sorted_ids[position]]


    def topics(self):
        """List of unique topics. A set removes the repeats."""

        unique_topics = set()

        for q in self.__questions.values():
            unique_topics.add(q.topic)

        return sorted(unique_topics)


    def by_topic(self, topic):
        """All questions of one topic. "Mixed" means every question."""

        if topic in (None, "", "All", "Mixed"):
            return self.all()

        return [q for q in self.__questions.values() if q.topic == topic]


    def search(self, keyword):
        return keyword_search(self.all(), keyword)


    def topic_counts(self):
        return frequency_count([q.topic for q in self.all()])


    def type_counts(self):
        return frequency_count([q.qtype for q in self.all()])


    def next_id(self, topic):
        """Next free id for a topic, e.g. 511 after 510 for OOP."""

        same_topic_ids = [q.qid for q in self.all() if q.topic == topic]

        if same_topic_ids:
            return max(same_topic_ids) + 1

        # a brand new topic starts a new hundred, e.g. 701
        biggest = max(self.__questions, default=0)
        return (biggest // 100 + 1) * 100 + 1


    def pick(self, topic, count):
        """Pick random questions for a quiz."""

        pool = self.by_topic(topic)

        if not pool:
            raise EmptyQuestionBankError(f"No questions found for topic '{topic}'.")

        count = min(count, len(pool))

        return random.sample(pool, count)



# ============================================================
#  Student
# ============================================================

class Student:
    """A student. The setters check the name and roll number."""


    def __init__(self, name, roll_no):
        self.name = name            # this calls the name setter below
        self.roll_no = roll_no      # this calls the roll_no setter below


    @property
    def name(self):
        return self.__name


    @name.setter
    def name(self, value):

        value = " ".join(str(value).split())        # remove extra spaces

        if len(value) < 2:
            raise InvalidInputError("Name must have at least 2 letters.")

        if not value.replace(" ", "").isalpha():
            raise InvalidInputError("Name can only have letters.")

        self.__name = value.title()


    @property
    def roll_no(self):
        return self.__roll_no


    @roll_no.setter
    def roll_no(self, value):

        value = str(value).strip().upper()

        if len(value) < 3 or len(value) > 12 or not value.isalnum():
            raise InvalidInputError("Roll number must be 3-12 letters or digits.")

        self.__roll_no = value



# ============================================================
#  Result
# ============================================================

class Result:
    """Everything about one finished quiz."""


    def __init__(self, attempt_id, student, topic, answer_rows, time_taken_sec):

        self.attempt_id = attempt_id
        self.student = student
        self.topic = topic
        self.answer_rows = answer_rows                  # one dictionary per question
        self.time_taken_sec = round(float(time_taken_sec), 1)
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


    @property
    def total(self):
        return len(self.answer_rows)


    @property
    def correct(self):
        count = 0
        for row in self.answer_rows:
            if row["is_correct"] == 1:
                count = count + 1
        return count


    @property
    def skipped(self):
        count = 0
        for row in self.answer_rows:
            if row["given"] == "":
                count = count + 1
        return count


    @property
    def wrong(self):
        return self.total - self.correct - self.skipped


    @property
    def score_pct(self):
        if self.total == 0:
            return 0.0
        return round(100 * self.correct / self.total, 1)


    @property
    def grade(self):
        return grade_for(self.score_pct)


    def to_row(self):
        """One row for results.csv"""

        return {
            "attempt_id": self.attempt_id,
            "timestamp": self.timestamp,
            "name": self.student.name,
            "roll_no": self.student.roll_no,
            "topic": self.topic,
            "total": self.total,
            "correct": self.correct,
            "wrong": self.wrong,
            "skipped": self.skipped,
            "score_pct": self.score_pct,
            "time_taken_sec": self.time_taken_sec,
        }


    def summary(self):
        letter, message = self.grade
        return (f"{self.student.name} scored {self.correct}/{self.total} "
                f"({self.score_pct:.1f}%) - Grade {letter}: {message}")



# ============================================================
#  QuizSession
# ============================================================

class QuizSession:
    """One student taking one quiz."""


    def __init__(self, student, questions, topic="Mixed"):

        if not questions:
            raise EmptyQuestionBankError("A quiz needs at least one question.")

        self.student = student
        self.questions = list(questions)
        self.topic = topic
        self.started = datetime.now()

        # every question starts with no answer
        self.answers = {}
        for q in self.questions:
            self.answers[q.qid] = None


    def record_answer(self, qid, given):
        """
        Save the student's answer.
        Raises InvalidAnswerError if the answer makes no sense.
        """

        if given is None or given == "":
            self.answers[qid] = None
            return

        for q in self.questions:
            if q.qid == qid:
                q.parse_answer(given)       # raises an error if the answer is bad
                self.answers[qid] = given


    def finish(self, time_taken_sec=None):
        """Check every answer and return a Result."""

        if time_taken_sec is None:
            time_taken_sec = (datetime.now() - self.started).total_seconds()

        attempt_id = "A" + uuid.uuid4().hex[:8].upper()
        rows = []

        for q in self.questions:

            given = self.answers[q.qid]

            if given is None:
                given_index = ""
                is_correct = 0

            else:
                given_index = q.parse_answer(given)

                # True/False is stored as option number: True = 0, False = 1
                if q.qtype == "tf":
                    given_index = 0 if given_index else 1

                is_correct = int(q.check_answer(given))      # polymorphism

            rows.append({
                "attempt_id": attempt_id,
                "question_id": q.qid,
                "topic": q.topic,
                "qtype": q.qtype,
                "difficulty": q.difficulty,
                "given": given_index,
                "is_correct": is_correct,
            })

        return Result(attempt_id, self.student, self.topic, rows, time_taken_sec)
