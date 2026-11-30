"""shelf add TITLE AUTHOR [--status STATUS] [--tag TAG ...]"""

from __future__ import annotations

import argparse

from shelf.models import STATUSES
from shelf.store import Store


def register(subparsers) -> None:
    parser = subparsers.add_parser("add", help="add a book to your shelf")
    parser.add_argument("title")
    parser.add_argument("author")
    parser.add_argument("--status", default="to-read", help="to-read (default), reading or done")
    parser.add_argument(
        "--tag",
        dest="tags",
        action="append",
        default=[],
        metavar="TAG",
        help="label the book with TAG; repeat for more than one tag",
    )
    parser.set_defaults(handler=run, parser=parser)


def normalize_tag(tag: str) -> str:
    """How a tag is stored and compared: lowercase, without surrounding spaces."""
    return tag.strip().lower()


def normalize_tags(tags: list[str]) -> list[str]:
    """Normalized tags without duplicates, in the order they first appear."""
    # dict keeps insertion order, so this drops duplicates and keeps the first.
    return list(dict.fromkeys(normalize_tag(tag) for tag in tags))


def run(args: argparse.Namespace, store: Store) -> int:
    # parser.error prints the usage line and the message, then exits with 2.
    if not args.title.strip():
        args.parser.error("title must not be empty")
    if args.status not in STATUSES:
        args.parser.error(f"unknown status {args.status!r} (use to-read, reading or done)")
    tags = normalize_tags(args.tags)
    if "" in tags:
        args.parser.error("tag must not be empty")
    book = store.add(args.title, args.author, args.status, tags)
    print(f"Added {book}")
    return 0
