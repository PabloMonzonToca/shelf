import csv
import io

from shelf.models import Book
from shelf.store import Store
from tests.support import ShelfTestCase

CSV_HEADER = "id,title,author,status,added_at,finished_at\n"
MARKDOWN_HEADER = (
    "| ID | Title | Author | Status |\n"
    "| --- | --- | --- | --- |\n"
)


def book(book_id: int, title: str, author: str, status: str = "to-read",
         finished_at: str | None = None) -> Book:
    return Book(
        id=book_id,
        title=title,
        author=author,
        status=status,
        added_at=f"2000-01-0{book_id}T00:00:00+00:00",
        finished_at=finished_at,
    )


class ExportCommandTest(ShelfTestCase):
    def save(self, books: list[Book]) -> None:
        # Through Store, so the tests don't depend on the file's layout.
        Store(self.shelf_path).save(books)

    def save_unsorted_shelf(self) -> None:
        """Three books stored out of id order."""
        self.save([
            book(3, "Children of Dune", "Frank Herbert", "reading"),
            book(1, "Dune", "Frank Herbert", "done", "2000-02-01T10:00:00+00:00"),
            book(2, "Emma", "Jane Austen"),
        ])

    def export(self, output_format: str) -> str:
        result = self.shelf("export", "--format", output_format)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return result.stdout

    # CSV

    def test_csv_has_a_header_and_one_row_per_book_by_id(self):
        self.save_unsorted_shelf()

        self.assertEqual(self.export("csv"), (
            CSV_HEADER
            + "1,Dune,Frank Herbert,done,2000-01-01T00:00:00+00:00,2000-02-01T10:00:00+00:00\n"
            + "2,Emma,Jane Austen,to-read,2000-01-02T00:00:00+00:00,\n"
            + "3,Children of Dune,Frank Herbert,reading,2000-01-03T00:00:00+00:00,\n"
        ))

    def test_csv_keeps_commas_quotes_and_line_breaks(self):
        title = 'Dune, "the" novel\nwith a second line'
        author = 'Herbert, Frank "F."'
        self.save([book(1, title, author)])

        rows = list(csv.reader(io.StringIO(self.export("csv"), newline="")))

        self.assertEqual(rows, [
            ["id", "title", "author", "status", "added_at", "finished_at"],
            ["1", title, author, "to-read", "2000-01-01T00:00:00+00:00", ""],
        ])

    def test_csv_of_an_empty_shelf_is_only_the_header(self):
        self.assertEqual(self.export("csv"), CSV_HEADER)
        self.assertFalse(self.shelf_path.exists())

    # Markdown

    def test_markdown_is_a_table_by_id(self):
        self.save_unsorted_shelf()

        self.assertEqual(self.export("markdown"), (
            MARKDOWN_HEADER
            + "| 1 | Dune | Frank Herbert | done |\n"
            + "| 2 | Emma | Jane Austen | to-read |\n"
            + "| 3 | Children of Dune | Frank Herbert | reading |\n"
        ))

    def test_markdown_escapes_pipes_in_title_and_author(self):
        self.save([book(1, "Either|Or", "Søren | Kierkegaard")])

        self.assertEqual(self.export("markdown"), (
            MARKDOWN_HEADER
            + "| 1 | Either\\|Or | Søren \\| Kierkegaard | to-read |\n"
        ))

    def test_markdown_of_an_empty_shelf_is_only_the_header_and_separator(self):
        self.assertEqual(self.export("markdown"), MARKDOWN_HEADER)
        self.assertFalse(self.shelf_path.exists())

    # --format

    def test_format_is_required(self):
        result = self.shelf("export")

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf export", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_an_unknown_format_is_a_usage_error(self):
        result = self.shelf("export", "--format", "json")

        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice: 'json'", result.stderr)
        self.assertEqual(result.stdout, "")

    # The shelf file

    def test_export_does_not_modify_the_shelf(self):
        self.save_unsorted_shelf()
        before = self.shelf_path.read_bytes()

        self.export("csv")
        self.export("markdown")

        self.assertEqual(self.shelf_path.read_bytes(), before)
