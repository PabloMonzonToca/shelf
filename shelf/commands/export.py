"""shelf export --format csv|markdown"""

from __future__ import annotations

import argparse
import csv
import sys

from shelf.models import Book
from shelf.store import Store

# Written out by hand rather than taken from Book's fields, so a new field on
# Book does not silently become a new export column.
CSV_COLUMNS = ("id", "title", "author", "status", "added_at", "finished_at")
MARKDOWN_COLUMNS = ("ID", "Title", "Author", "Status")


def register(subparsers) -> None:
    parser = subparsers.add_parser(
        "export", help="print the shelf as CSV or as a Markdown table"
    )
    parser.add_argument(
        "--format",
        required=True,
        choices=("csv", "markdown"),
        help="the output format",
    )
    parser.set_defaults(handler=run)


def write_csv(books: list[Book]) -> None:
    # "\n" like every other line shelf prints. csv still quotes any field that
    # contains a comma, a quote or a line break.
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for book in books:
        writer.writerow([
            book.id,
            book.title,
            book.author,
            book.status,
            book.added_at,
            book.finished_at or "",
        ])


def markdown_cell(text: str) -> str:
    """Escape ``|`` so it does not end the cell."""
    return text.replace("|", "\\|")


def markdown_row(cells) -> str:
    return "| " + " | ".join(cells) + " |"


def write_markdown(books: list[Book]) -> None:
    print(markdown_row(MARKDOWN_COLUMNS))
    print(markdown_row("---" for _ in MARKDOWN_COLUMNS))
    for book in books:
        print(markdown_row([
            str(book.id),
            markdown_cell(book.title),
            markdown_cell(book.author),
            book.status,
        ]))


WRITERS = {"csv": write_csv, "markdown": write_markdown}


def run(args: argparse.Namespace, store: Store) -> int:
    books = sorted(store.load(), key=lambda book: book.id)
    WRITERS[args.format](books)
    return 0
