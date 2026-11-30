"""shelf remove ID [--yes]"""

from __future__ import annotations

import argparse
import sys

from shelf.store import Store, find


def register(subparsers) -> None:
    parser = subparsers.add_parser("remove", help="delete a book from your shelf")
    parser.add_argument("id", type=int, help="the book id shown by 'shelf list'")
    parser.add_argument(
        "--yes", action="store_true", help="really delete it; without this, nothing changes"
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    if not args.yes:
        # Look the book up first, so an unknown id fails the same way with
        # and without --yes. Not a ShelfError: this is a refusal to act, so
        # it gets no "shelf: error:" prefix.
        book = find(store.load(), args.id)
        print(f"Would remove {book}. Run again with --yes to confirm.", file=sys.stderr)
        return 1
    book = store.remove(args.id)
    print(f"Removed {book}")
    return 0
