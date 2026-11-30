import json
import os
from datetime import datetime
from pathlib import Path
from unittest import mock

from shelf.models import SCHEMA_VERSION
from shelf.store import BookNotFound, ShelfError, Store, UnsupportedVersion, default_path
from tests.support import ShelfTestCase

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Written by `shelf` before the file had a version (version 1): an unwrapped
# list of books, exactly as `Store.save` wrote it then.
VERSION_1_WITHOUT_TAGS = FIXTURES / "shelf-v1-without-tags.json"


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

    def test_a_version_1_file_loads(self):
        records = self.use_fixture(VERSION_1_WITHOUT_TAGS)

        books = self.store.load()

        self.assertEqual([b.to_dict() for b in books], [dict(r, tags=[]) for r in records])

    def test_saving_a_version_1_file_writes_version_2_with_the_same_books(self):
        records = self.use_fixture(VERSION_1_WITHOUT_TAGS)

        self.store.save(self.store.load())

        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))
        self.assertEqual(data, {
            "version": 2,
            "books": [dict(record, tags=[]) for record in records],
        })

    def test_listing_a_version_1_file_does_not_change_a_byte(self):
        self.use_fixture(VERSION_1_WITHOUT_TAGS)
        before = self.shelf_path.read_bytes()

        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Kindred", result.stdout)
        self.assertEqual(self.shelf_path.read_bytes(), before)

    def test_the_next_command_that_saves_writes_version_2(self):
        records = self.use_fixture(VERSION_1_WITHOUT_TAGS)

        result = self.shelf("start", "1")

        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 2)
        self.assertEqual([b["id"] for b in data["books"]], [r["id"] for r in records])
        self.assertEqual(data["books"][0]["status"], "reading")
        self.assertEqual(data["books"][1:], [dict(r, tags=[]) for r in records[1:]])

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
