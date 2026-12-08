"""
exceptions.py  -  Custom exceptions for Pariksha  (Unit 3)

Every exception inherits from one base class, ParikshaError, so the
menu loop and the web app can catch *all* Pariksha problems in one place.
"""


class ParikshaError(Exception):
    """Base class for every error raised by Pariksha."""


class InvalidInputError(ParikshaError):
    """Raised when the user types something that is not allowed
    (empty name, bad roll number, number out of range ...)."""


class InvalidAnswerError(ParikshaError):
    """Raised when an answer cannot be understood,
    e.g. 'E' for a 4-option MCQ or 'maybe' for a True/False question."""


class EmptyQuestionBankError(ParikshaError):
    """Raised when a quiz is requested but no questions match."""


class DuplicateQuestionError(ParikshaError):
    """Raised when someone tries to add a question that already exists."""
