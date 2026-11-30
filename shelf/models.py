"""The data model: a book on your reading list."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

STATUSES = ("to-read", "reading", "done")

# The version of the shelf file format that ``Store.save`` writes. Raise it
# whenever the fields of ``Book`` change, and teach ``Store.load`` to read the
# previous version.
SCHEMA_VERSION = 2


def now() -> str:
    """The current time as an ISO 8601 timestamp in UTC, to the second."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Book:
    id: int
    title: str
    author: str
    status: str = "to-read"
    added_at: str = field(default_factory=now)
    finished_at: str | None = None
    # A default keeps shelf files written before tags existed loadable.
    tags: list[str] = field(default_factory=list)

    def move_to(self, status: str) -> None:
        """Change the status and record when the book was finished."""
        self.status = status
        self.finished_at = now() if status == "done" else None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Book:
        return cls(**data)

    def __str__(self) -> str:
        line = f"#{self.id} [{self.status}] {self.title} by {self.author}"
        if self.tags:
            line += f" ({', '.join(self.tags)})"
        return line
