from shelf.store import BookNotFound, Store
from tests.support import ShelfTestCase


class StoreRemoveTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.store = Store(self.shelf_path)
        self.store.add("Emma", "Jane Austen")
        self.store.add("Neuromancer", "William Gibson")
        self.store.add("Dune", "Frank Herbert")

    def test_returns_the_removed_book_and_deletes_it(self):
        removed = self.store.remove(2)

        self.assertEqual((removed.id, removed.title), (2, "Neuromancer"))
        self.assertEqual(
            [(book.id, book.title) for book in self.store.load()],
            [(1, "Emma"), (3, "Dune")],
        )

    def test_an_unknown_id_raises_and_leaves_the_file_alone(self):
        before = self.shelf_path.read_bytes()

        with self.assertRaises(BookNotFound):
            self.store.remove(42)

        self.assertEqual(self.shelf_path.read_bytes(), before)


class RemoveCommandTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.shelf("add", "Emma", "Jane Austen")
        self.shelf("add", "Neuromancer", "William Gibson")
        self.shelf("add", "Dune", "Frank Herbert")

    def listed(self) -> list[str]:
        return self.shelf("list").stdout.splitlines()

    def test_with_yes_removes_the_book_and_says_so(self):
        result = self.shelf("remove", "3", "--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Removed #3 [to-read] Dune by Frank Herbert\n")
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.listed(), [
            "#1 [to-read] Emma by Jane Austen",
            "#2 [to-read] Neuromancer by William Gibson",
        ])

    def test_the_other_books_keep_their_ids(self):
        result = self.shelf("remove", "2", "--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.listed(), [
            "#1 [to-read] Emma by Jane Austen",
            "#3 [to-read] Dune by Frank Herbert",
        ])

    def test_without_yes_the_book_is_still_there(self):
        before = self.shelf_path.read_bytes()

        result = self.shelf("remove", "3")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, (
            "Would remove #3 [to-read] Dune by Frank Herbert. "
            "Run again with --yes to confirm.\n"
        ))
        self.assertEqual(self.shelf_path.read_bytes(), before)
        self.assertIn("#3 [to-read] Dune by Frank Herbert", self.listed())

    def test_an_unknown_id_is_an_error_with_and_without_yes(self):
        before = self.shelf_path.read_bytes()

        for args in (("remove", "42"), ("remove", "42", "--yes")):
            with self.subTest(args=args):
                result = self.shelf(*args)

                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "shelf: error: no book with id 42\n")
                self.assertEqual(self.shelf_path.read_bytes(), before)

    def test_an_id_that_is_not_a_number_is_a_usage_error(self):
        result = self.shelf("remove", "three", "--yes")

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf remove", result.stderr)
