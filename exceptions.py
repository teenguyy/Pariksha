"""
exceptions.py
-------------
Custom exceptions of Pariksha.   (Unit 3)

All of them come from ParikshaError, so one
"except ParikshaError" can catch every one of them.
"""


class ParikshaError(Exception):
    """Parent of every Pariksha error."""



class InvalidInputError(ParikshaError):
    """Wrong input, e.g. an empty name or a bad roll number."""



class InvalidAnswerError(ParikshaError):
    """An answer that makes no sense, e.g. 'E' for a 4-option question."""



class EmptyQuestionBankError(ParikshaError):
    """No questions found for the chosen topic."""



class DuplicateQuestionError(ParikshaError):
    """The same question is already in the bank."""
