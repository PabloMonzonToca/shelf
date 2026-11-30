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

from shelf.models import SCHEMA_VERSION, Book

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
    """The shelf file isn't a shelf file of any version."""

    def __init__(self, path: Path) -> None:
        super().__init__(f"{path} is not a valid shelf file")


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
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except ValueError as error:  # invalid JSON, an empty file or not UTF-8
            raise InvalidShelfFile(self.path) from error
        # Loading never writes: a version 1 file stays as it is until the
        # next save.
        return [Book.from_dict(record) for record in book_records(data, self.path)]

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
    if not isinstance(version, int) or isinstance(version, bool):
        raise InvalidShelfFile(path)
    if version != SCHEMA_VERSION:
        raise UnsupportedVersion(version)
    if "books" not in data:
        raise InvalidShelfFile(path)
    return data["books"]


def find(books: list[Book], book_id: int) -> Book:
    for book in books:
        if book.id == book_id:
            return book
    raise BookNotFound(book_id)
