"""shelf next"""

import argparse

from shelf.store import Store


def register(subparsers) -> None:
    parser = subparsers.add_parser("next", help="suggest the oldest unread book")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    books = store.load()
    started = {
        (book.title, book.author)
        for book in books
        if book.status in ("reading", "done")
    }
    candidates = (
        book for book in books
        if book.status == "to-read" and (book.title, book.author) not in started
    )
    choice = min(candidates, key=lambda book: (book.added_at, book.id), default=None)
    print(choice if choice is not None else "No new books to read.")
    return 0
