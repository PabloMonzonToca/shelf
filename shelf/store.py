"""Reading and writing the shelf file.

The shelf is one JSON file: ``~/.shelf.json``, or the file named by the
``SHELF_PATH`` environment variable. The file is a JSON object,
``{"version": SCHEMA_VERSION, "books": [...]}``, with one object per book (see
``Book.to_dict``). Version 1 files, an unwrapped JSON list of books, still
load; the next save writes the current version.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from shelf.models import SCHEMA_VERSION, STATUSES, Book

PATH_VARIABLE = "SHELF_PATH"


class ShelfError(Exception):
    """A problem the command line reports to the user without a traceback."""


class BookNotFound(ShelfError):
    def __init__(self, book_id: int) -> None:
        super().__init__(f"no book with id {book_id}")


class UnsupportedVersion(ShelfError):
    """The shelf file has a version this program can't read."""

    def __init__(self, version: int) -> None:
        super().__init__(f"unsupported shelf file version {version}")


class InvalidShelfFile(ShelfError):
    """The shelf file isn't a shelf file of any version, or holds an invalid book."""

    def __init__(self, path: Path, problem: str | None = None) -> None:
        message = f"{path} is not a valid shelf file"
        if problem:
            message += f": {problem}"
        super().__init__(message)


def default_path() -> Path:
    """``$SHELF_PATH`` if it is set, otherwise ``~/.shelf.json``."""
    configured = os.environ.get(PATH_VARIABLE)
    return Path(configured).expanduser() if configured else Path.home() / ".shelf.json"


class Store:
    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else default_path()

    def load(self) -> list[Book]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(
                self.path.read_text(encoding="utf-8"), object_pairs_hook=without_repeated_keys
            )
        except RepeatedKey as error:
            raise InvalidShelfFile(
                self.path, f'"{error.key}" appears twice in the same object'
            ) from error
        except ValueError as error:  # invalid JSON, an empty file or not UTF-8
            raise InvalidShelfFile(self.path) from error
        # Loading never writes: a version 1 file stays as it is until the
        # next save.
        return [
            book_from_record(record, position, self.path)
            for position, record in enumerate(book_records(data, self.path), start=1)
        ]

    def save(self, books: list[Book]) -> None:
        data = {"version": SCHEMA_VERSION, "books": [book.to_dict() for book in books]}
        # Write a temporary file and swap it in, so an interrupted save
        # never leaves a half-written shelf behind.
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    def add(
        self, title: str, author: str, status: str = "to-read", tags: list[str] | None = None
    ) -> Book:
        books = self.load()
        next_id = max((book.id for book in books), default=0) + 1
        book = Book(id=next_id, title=title, author=author, tags=list(tags or []))
        book.move_to(status)
        books.append(book)
        self.save(books)
        return book

    def move(self, book_id: int, status: str) -> Book:
        books = self.load()
        book = find(books, book_id)
        book.move_to(status)
        self.save(books)
        return book

    def remove(self, book_id: int) -> Book:
        """Delete a book and return it. The other books keep their ids."""
        books = self.load()
        book = find(books, book_id)
        self.save([other for other in books if other is not book])
        return book


class RepeatedKey(ValueError):
    """A JSON object in the shelf file has the same key twice."""

    def __init__(self, key: str) -> None:
        super().__init__(key)
        self.key = key


def without_repeated_keys(pairs: list[tuple[str, object]]) -> dict:
    """Build a JSON object, refusing a repeated key.

    ``json`` would keep only the last value, so the next save would drop the
    others without a word.
    """
    data: dict = {}
    for key, value in pairs:
        if key in data:
            raise RepeatedKey(key)
        data[key] = value
    return data


def book_records(data: object, path: Path) -> list:
    """The book records in a parsed shelf file, whatever its version.

    Version 1 is an unwrapped list. Every later version is an object whose
    ``version`` is an integer (not a boolean); an integer this program doesn't
    know is an unsupported version, even 1. Anything else isn't a shelf file.
    """
    if isinstance(data, list):
        return data  # version 1: an unwrapped list of books
    if not isinstance(data, dict):
        raise InvalidShelfFile(path)
    version = data.get("version")
    if not is_integer(version):
        raise InvalidShelfFile(path)
    if version != SCHEMA_VERSION:
        raise UnsupportedVersion(version)
    if "books" not in data:
        raise InvalidShelfFile(path)
    if not isinstance(data["books"], list):
        raise InvalidShelfFile(path, '"books" is not a list')
    return data["books"]


def is_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_text(value: object) -> bool:
    return isinstance(value, str)


# What each stored field of a book must hold, and how the error describes it.
# Every field of Book has an entry; a test fails when one is missing.
FIELD_RULES = {
    "id": (is_integer, "an integer"),
    "title": (is_text, "a string"),
    "author": (is_text, "a string"),
    "status": (
        lambda value: is_text(value) and value in STATUSES,
        f"one of {', '.join(STATUSES)}",
    ),
    "added_at": (is_text, "a string"),
    "finished_at": (lambda value: value is None or is_text(value), "a string or null"),
    "tags": (
        lambda value: isinstance(value, list) and all(is_text(tag) for tag in value),
        "a list of strings",
    ),
}

# The fields every stored book has, in every version. The others have a
# default in Book, so files written before them (version 1 without tags)
# still load.
REQUIRED_FIELDS = ("id", "title", "author")


def book_from_record(record: object, position: int, path: Path) -> Book:
    """The book stored in ``record``, the ``position``-th book of the file (from 1).

    Raises InvalidShelfFile naming the book and the problem when the record
    isn't an object, misses a required field, has a field Book doesn't know or
    a field of the wrong type.
    """
    if not isinstance(record, dict):
        raise InvalidShelfFile(path, f"book {position} is not an object")
    for name in record:
        if name not in FIELD_RULES:
            raise InvalidShelfFile(path, f'book {position} has an unknown field "{name}"')
    for name in REQUIRED_FIELDS:
        if name not in record:
            raise InvalidShelfFile(path, f'book {position} has no "{name}"')
    for name, value in record.items():
        is_valid, expected = FIELD_RULES[name]
        if not is_valid(value):
            raise InvalidShelfFile(path, f'book {position}: "{name}" must be {expected}')
    return Book.from_dict(record)


def find(books: list[Book], book_id: int) -> Book:
    for book in books:
        if book.id == book_id:
            return book
    raise BookNotFound(book_id)
