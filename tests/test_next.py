"""CLI tests for shelf next."""

import json
import shutil

from tests.support import PROJECT_ROOT, ShelfTestCase


class NextTests(ShelfTestCase):
    def assert_next(self, expected):
        before = self.shelf_path.read_bytes() if self.shelf_path.exists() else None
        result = self.shelf("next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, expected + "\n")
        self.assertEqual(result.stderr, "")
        if before is None:
            self.assertFalse(self.shelf_path.exists())
        else:
            self.assertEqual(self.shelf_path.read_bytes(), before)

    def test_reader_sequence(self):
        shutil.copyfile(
            PROJECT_ROOT / "issues/next-book/reader-shelf.json", self.shelf_path
        )
        self.assert_next("#6 [to-read] I, Robot by Isaac Asimov")
        self.assertEqual(self.shelf("finish", "6").returncode, 0)
        self.assert_next("#7 [to-read] A Psalm for the Wild-Built by Becky Chambers")
        self.assertEqual(self.shelf("finish", "7").returncode, 0)
        self.assert_next("#9 [to-read] The Fifth Season by N. K. Jemisin")

    def test_date_then_id_even_when_file_is_out_of_order(self):
        books = [
            dict(id=i, title="Book", author=str(i), status="to-read",
                 added_at=f"2026-03-0{day}T00:00:00+00:00")
            for i, day in [(1, 2), (3, 1), (2, 1)]
        ]
        self.shelf_path.write_text(json.dumps(books))
        self.assert_next("#2 [to-read] Book by 2")

    def test_reading_excludes_only_matching_title_and_author(self):
        self.shelf("add", "Home", "A")
        self.shelf("start", "1")
        self.shelf("add", "Home", "A")
        self.assert_next("No new books to read.")
        self.shelf("add", "Home", "B")
        self.assert_next("#3 [to-read] Home by B")

    def test_empty_shelf(self):
        self.assert_next("No new books to read.")
