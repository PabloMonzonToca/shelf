import dataclasses
import json
import os
from datetime import datetime
from pathlib import Path
from unittest import mock

from shelf.models import SCHEMA_VERSION, Book
from shelf.store import (
    BookNotFound,
    InvalidShelfFile,
    ShelfError,
    Store,
    UnsupportedVersion,
    default_path,
)
from tests.support import ShelfTestCase

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Written by `shelf` before the file had a version (version 1): an unwrapped
# list of books, exactly as `Store.save` wrote it then. Version 1 files come
# from before tags existed (#10) and from after.
VERSION_1_WITHOUT_TAGS = FIXTURES / "shelf-v1-without-tags.json"
VERSION_1_WITH_TAGS = FIXTURES / "shelf-v1-with-tags.json"

# Each version 1 fixture, with the tags its books have once loaded.
VERSION_1_FIXTURES = {
    VERSION_1_WITHOUT_TAGS: [[], [], []],
    VERSION_1_WITH_TAGS: [["sci-fi", "classics"], ["book club"], []],
}

# The fields of a stored book in each version of the shelf file. When the
# fields of Book change, raise SCHEMA_VERSION and add the new version here.
STORED_FIELDS = {
    1: [
        {"id", "title", "author", "status", "added_at", "finished_at"},
        {"id", "title", "author", "status", "added_at", "finished_at", "tags"},
    ],
    2: [
        {"id", "title", "author", "status", "added_at", "finished_at", "tags"},
    ],
}


class StoreTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.store = Store(self.shelf_path)

    def test_a_missing_file_is_an_empty_shelf(self):
        self.assertEqual(self.store.load(), [])

    def test_add_assigns_increasing_ids_and_persists(self):
        self.store.add("Dune", "Frank Herbert")
        self.store.add("Kindred", "Octavia E. Butler", "reading")

        books = Store(self.shelf_path).load()

        self.assertEqual([(b.id, b.title, b.status) for b in books], [
            (1, "Dune", "to-read"),
            (2, "Kindred", "reading"),
        ])

    def test_the_file_is_a_versioned_object_of_books(self):
        self.store.add("Dune", "Frank Herbert")

        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))

        self.assertIsInstance(data, dict)
        self.assertEqual(set(data), {"version", "books"})
        self.assertEqual(data["version"], 2)
        self.assertEqual(data["version"], SCHEMA_VERSION)
        self.assertEqual(
            set(data["books"][0]),
            {"id", "title", "author", "status", "added_at", "finished_at", "tags"},
        )

    def test_tags_are_saved_as_a_list_of_strings(self):
        self.store.add("Dune", "Frank Herbert", tags=["sci-fi", "classics"])
        self.store.add("Kindred", "Octavia E. Butler")

        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))

        self.assertEqual(
            [record["tags"] for record in data["books"]], [["sci-fi", "classics"], []]
        )

    def test_a_file_written_before_tags_still_loads_without_tags(self):
        self.shelf_path.write_text(json.dumps([{
            "id": 1,
            "title": "Dune",
            "author": "Frank Herbert",
            "status": "to-read",
            "added_at": "2000-01-01T00:00:00+00:00",
            "finished_at": None,
        }]) + "\n", encoding="utf-8")

        books = self.store.load()

        self.assertEqual([(b.id, b.title, b.tags) for b in books], [(1, "Dune", [])])
        self.assertEqual(str(books[0]), "#1 [to-read] Dune by Frank Herbert")

    def test_finishing_a_book_records_when(self):
        book = self.store.add("Dune", "Frank Herbert")
        self.assertIsNone(book.finished_at)

        finished = self.store.move(book.id, "done")

        self.assertEqual(finished.status, "done")
        datetime.fromisoformat(finished.finished_at)  # raises if not a timestamp

    def test_moving_an_unknown_book_fails(self):
        with self.assertRaises(BookNotFound):
            self.store.move(42, "reading")

    def test_path_comes_from_shelf_path_or_defaults_to_home(self):
        with mock.patch.dict(os.environ, {"SHELF_PATH": str(self.shelf_path)}):
            self.assertEqual(default_path(), self.shelf_path)
        with mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)}):
            os.environ.pop("SHELF_PATH", None)
            self.assertEqual(default_path(), self.home / ".shelf.json")


class VersionedFileTest(ShelfTestCase):
    """Reading files of every known version, and refusing unknown ones."""

    def setUp(self) -> None:
        super().setUp()
        self.store = Store(self.shelf_path)

    def use_fixture(self, fixture: Path) -> list[dict]:
        """Copy a fixture to the shelf path and return its book records."""
        self.shelf_path.write_bytes(fixture.read_bytes())
        return json.loads(fixture.read_text(encoding="utf-8"))

    def loaded_records(self, fixture: Path) -> list[dict]:
        """The fixture's books as version 2 records: with tags, empty if missing."""
        records = json.loads(fixture.read_text(encoding="utf-8"))
        tags = VERSION_1_FIXTURES[fixture]
        return [dict(record, tags=book_tags) for record, book_tags in zip(records, tags)]

    def test_a_version_1_file_loads_with_or_without_tags(self):
        for fixture in VERSION_1_FIXTURES:
            with self.subTest(fixture=fixture.name):
                self.use_fixture(fixture)

                books = self.store.load()

                self.assertEqual([b.to_dict() for b in books], self.loaded_records(fixture))

    def test_saving_a_version_1_file_writes_version_2_with_the_same_books(self):
        for fixture in VERSION_1_FIXTURES:
            with self.subTest(fixture=fixture.name):
                self.use_fixture(fixture)

                self.store.save(self.store.load())

                data = json.loads(self.shelf_path.read_text(encoding="utf-8"))
                self.assertEqual(data, {"version": 2, "books": self.loaded_records(fixture)})
                self.assertTrue(all("tags" in book for book in data["books"]))

    def test_listing_a_version_1_file_does_not_change_a_byte(self):
        for fixture in VERSION_1_FIXTURES:
            with self.subTest(fixture=fixture.name):
                self.use_fixture(fixture)
                before = self.shelf_path.read_bytes()

                result = self.shelf("list")

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Kindred", result.stdout)
                self.assertEqual(self.shelf_path.read_bytes(), before)

    def test_the_next_command_that_saves_writes_version_2(self):
        for fixture in VERSION_1_FIXTURES:
            with self.subTest(fixture=fixture.name):
                self.use_fixture(fixture)
                expected = self.loaded_records(fixture)

                result = self.shelf("start", "1")

                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(self.shelf_path.read_text(encoding="utf-8"))
                self.assertEqual(data["version"], 2)
                self.assertEqual([b["id"] for b in data["books"]], [r["id"] for r in expected])
                self.assertEqual(data["books"][0]["status"], "reading")
                self.assertEqual(data["books"][0]["tags"], expected[0]["tags"])
                self.assertEqual(data["books"][1:], expected[1:])

    def test_the_current_version_stores_exactly_the_fields_of_book(self):
        # Fails when a field of Book is added or removed without raising
        # SCHEMA_VERSION and adding the new version to STORED_FIELDS.
        self.assertEqual(SCHEMA_VERSION, max(STORED_FIELDS))
        (current,) = STORED_FIELDS[SCHEMA_VERSION]
        self.assertEqual({field.name for field in dataclasses.fields(Book)}, current)

        self.store.add("Dune", "Frank Herbert", tags=["sci-fi"])
        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))
        self.assertEqual(set(data["books"][0]), current)

    def test_the_version_1_fixtures_cover_every_version_1_field_set(self):
        seen = []
        for fixture in VERSION_1_FIXTURES:
            for record in json.loads(fixture.read_text(encoding="utf-8")):
                self.assertIn(set(record), STORED_FIELDS[1], fixture.name)
                if set(record) not in seen:
                    seen.append(set(record))

        self.assertCountEqual(seen, STORED_FIELDS[1])

    def test_a_saved_file_loads_back_unchanged(self):
        self.store.add("Dune", "Frank Herbert")
        self.store.add("Kindred", "Octavia E. Butler", "reading")
        before = self.store.load()

        self.store.save(before)

        self.assertEqual(self.store.load(), before)

    def test_an_unknown_version_is_an_error(self):
        self.shelf_path.write_text('{"version": 99, "books": []}', encoding="utf-8")

        with self.assertRaises(UnsupportedVersion) as raised:
            self.store.load()

        self.assertIsInstance(raised.exception, ShelfError)
        self.assertEqual(str(raised.exception), "unsupported shelf file version 99")

    def test_every_command_refuses_an_unknown_version_and_leaves_the_file_alone(self):
        self.shelf_path.write_text('{"version": 99, "books": []}\n', encoding="utf-8")
        before = self.shelf_path.read_bytes()

        for command in (
            ["list"],
            ["add", "Dune", "Frank Herbert"],
            ["start", "1"],
            ["finish", "1"],
            ["search", "dune"],
            ["stats"],
        ):
            with self.subTest(command=command):
                result = self.shelf(*command)

                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, "shelf: error: unsupported shelf file version 99\n")
                self.assertEqual(result.stdout, "")
                self.assertEqual(self.shelf_path.read_bytes(), before)


# Files that aren't a shelf file of any version (decided on 2026-11-30).
NOT_SHELF_FILES = {
    "invalid JSON": b"not json",
    "truncated JSON": b'{"version": 2, "books": [',
    "an empty file": b"",
    "not UTF-8": b"\xff\xfe[]",
    "a string at the top": b'"a shelf"',
    "a number at the top": b"42",
    "null at the top": b"null",
    "an object without version": b'{"books": []}',
    "version as a string": b'{"version": "2", "books": []}',
    "version as a float": b'{"version": 2.0, "books": []}',
    "version as a boolean": b'{"version": true, "books": []}',
    "version null": b'{"version": null, "books": []}',
    "version 2 without books": b'{"version": 2}',
}

# Integer versions this program doesn't know, with the number in the error.
UNSUPPORTED_VERSIONS = {
    "a wrapped version 1": (b'{"version": 1, "books": []}', 1),
    "version 99": (b'{"version": 99, "books": []}', 99),
    "version 99 without books": (b'{"version": 99}', 99),
    "version 0": (b'{"version": 0, "books": []}', 0),
}


class MalformedFileTest(ShelfTestCase):
    """Files that aren't valid shelf files stop every command, untouched."""

    def setUp(self) -> None:
        super().setUp()
        self.store = Store(self.shelf_path)

    def test_a_file_that_is_not_a_shelf_file_is_an_error(self):
        for case, content in NOT_SHELF_FILES.items():
            with self.subTest(case):
                self.shelf_path.write_bytes(content)

                with self.assertRaises(InvalidShelfFile) as raised:
                    self.store.load()

                self.assertIsInstance(raised.exception, ShelfError)
                self.assertEqual(
                    str(raised.exception), f"{self.shelf_path} is not a valid shelf file"
                )
                self.assertEqual(self.shelf_path.read_bytes(), content)

    def test_an_integer_version_this_program_does_not_know_is_unsupported(self):
        for case, (content, version) in UNSUPPORTED_VERSIONS.items():
            with self.subTest(case):
                self.shelf_path.write_bytes(content)

                with self.assertRaises(UnsupportedVersion) as raised:
                    self.store.load()

                self.assertEqual(
                    str(raised.exception), f"unsupported shelf file version {version}"
                )
                self.assertEqual(self.shelf_path.read_bytes(), content)

    def test_commands_refuse_a_file_that_is_not_a_shelf_file_and_leave_it_alone(self):
        for case, content in NOT_SHELF_FILES.items():
            for command in (["list"], ["add", "Dune", "Frank Herbert"]):
                with self.subTest(case, command=command[0]):
                    self.shelf_path.write_bytes(content)

                    result = self.shelf(*command)

                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(
                        result.stderr,
                        f"shelf: error: {self.shelf_path} is not a valid shelf file\n",
                    )
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(self.shelf_path.read_bytes(), content)

    def test_commands_refuse_an_unknown_integer_version_and_leave_the_file_alone(self):
        for case, (content, version) in UNSUPPORTED_VERSIONS.items():
            for command in (["list"], ["add", "Dune", "Frank Herbert"]):
                with self.subTest(case, command=command[0]):
                    self.shelf_path.write_bytes(content)

                    result = self.shelf(*command)

                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(
                        result.stderr, f"shelf: error: unsupported shelf file version {version}\n"
                    )
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(self.shelf_path.read_bytes(), content)
