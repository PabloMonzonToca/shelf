import json

from tests.support import ShelfTestCase


class AddCommandTest(ShelfTestCase):
    def test_add_prints_the_new_book(self):
        result = self.shelf("add", "Dune", "Frank Herbert")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Added #1 [to-read] Dune by Frank Herbert\n")

    def test_add_writes_to_shelf_path_and_not_to_home(self):
        self.shelf("add", "Dune", "Frank Herbert")

        self.assertTrue(self.shelf_path.exists())
        self.assertFalse((self.home / ".shelf.json").exists())

    def test_add_with_repeated_tags_prints_them_after_the_author(self):
        result = self.shelf(
            "add", "Dune", "Frank Herbert", "--tag", "sci-fi", "--tag", "classics"
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout, "Added #1 [to-read] Dune by Frank Herbert (sci-fi, classics)\n"
        )

    def test_tags_are_lowercased_trimmed_and_deduplicated_in_first_seen_order(self):
        self.shelf(
            "add", "Dune", "Frank Herbert",
            "--tag", "Sci-Fi", "--tag", " CLASSICS ", "--tag", " sci-fi ", "--tag", "classics",
        )

        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))

        self.assertEqual(data["books"][0]["tags"], ["sci-fi", "classics"])

    def test_without_tag_the_book_is_saved_with_no_tags(self):
        self.shelf("add", "Dune", "Frank Herbert")

        data = json.loads(self.shelf_path.read_text(encoding="utf-8"))

        self.assertEqual(data["books"][0]["tags"], [])

    def assertAddIsRejected(self, result, error_line):
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("usage: shelf add", result.stderr)
        self.assertTrue(
            result.stderr.endswith(error_line + "\n"),
            f"stderr does not end with {error_line!r}:\n{result.stderr}",
        )
        self.assertFalse(self.shelf_path.exists())

    def test_an_empty_title_is_a_usage_error(self):
        result = self.shelf("add", "", "Frank Herbert")

        self.assertAddIsRejected(result, "shelf add: error: title must not be empty")

    def test_a_title_of_only_spaces_is_a_usage_error(self):
        result = self.shelf("add", "   ", "Frank Herbert")

        self.assertAddIsRejected(result, "shelf add: error: title must not be empty")

    def test_a_tag_of_only_spaces_is_a_usage_error(self):
        result = self.shelf("add", "Dune", "Frank Herbert", "--tag", "sci-fi", "--tag", "  ")

        self.assertAddIsRejected(result, "shelf add: error: tag must not be empty")

    def test_an_unknown_status_is_a_usage_error_naming_the_valid_ones(self):
        result = self.shelf("add", "Dune", "Frank Herbert", "--status", "finished")

        self.assertAddIsRejected(
            result,
            "shelf add: error: unknown status 'finished' (use to-read, reading or done)",
        )


class ListCommandTest(ShelfTestCase):
    def test_an_empty_shelf_explains_how_to_add_a_book(self):
        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Your shelf is empty", result.stdout)

    def test_list_shows_every_book_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")

        result = self.shelf("list")

        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [reading] Kindred by Octavia E. Butler",
        ])

    def test_status_shows_only_matching_books_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")
        self.shelf("add", "Beloved", "Toni Morrison", "--status", "reading")

        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "#2 [reading] Kindred by Octavia E. Butler",
            "#3 [reading] Beloved by Toni Morrison",
        ])

    def test_status_with_no_matches_says_so(self):
        self.shelf("add", "Dune", "Frank Herbert")

        result = self.shelf("list", "--status", "done")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status done.\n")

    def test_status_on_an_empty_shelf_says_no_books_match(self):
        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status reading.\n")

    def add_tagged_books(self):
        self.shelf("add", "Dune", "Frank Herbert", "--tag", "sci-fi", "--tag", "classics")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading", "--tag", "sci-fi")
        self.shelf("add", "Beloved", "Toni Morrison", "--status", "reading")
        self.shelf("add", "Emma", "Jane Austen", "--tag", "classics")

    def test_list_shows_tags_and_untagged_books_as_before(self):
        self.add_tagged_books()

        result = self.shelf("list")

        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert (sci-fi, classics)",
            "#2 [reading] Kindred by Octavia E. Butler (sci-fi)",
            "#3 [reading] Beloved by Toni Morrison",
            "#4 [to-read] Emma by Jane Austen (classics)",
        ])

    def test_tag_shows_only_matching_books_ignoring_case(self):
        self.add_tagged_books()

        result = self.shelf("list", "--tag", "SCI-FI")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert (sci-fi, classics)",
            "#2 [reading] Kindred by Octavia E. Butler (sci-fi)",
        ])

    def test_tag_and_status_together_show_books_matching_both(self):
        self.add_tagged_books()

        result = self.shelf("list", "--tag", "sci-fi", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "#2 [reading] Kindred by Octavia E. Butler (sci-fi)",
        ])

    def test_tag_with_no_matches_says_so(self):
        self.add_tagged_books()

        result = self.shelf("list", "--tag", " Horror ")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with tag horror.\n")

    def test_tag_on_an_empty_shelf_says_no_books_match(self):
        result = self.shelf("list", "--tag", "sci-fi")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with tag sci-fi.\n")

    def test_tag_and_status_with_no_matches_name_both_filters(self):
        self.add_tagged_books()

        result = self.shelf("list", "--status", "reading", "--tag", "classics")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status reading and tag classics.\n")

    def test_tag_with_a_status_nobody_has_keeps_the_status_message(self):
        self.add_tagged_books()

        result = self.shelf("list", "--status", "done", "--tag", "sci-fi")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status done.\n")

    def test_a_list_tag_of_only_spaces_is_a_usage_error(self):
        result = self.shelf("list", "--tag", "  ")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("usage: shelf list", result.stderr)
        self.assertTrue(result.stderr.endswith("shelf list: error: tag must not be empty\n"))

    def test_an_invalid_status_is_a_usage_error_naming_the_valid_ones(self):
        result = self.shelf("list", "--status", "banana")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("invalid choice", result.stderr)
        for status in ("to-read", "reading", "done"):
            self.assertIn(status, result.stderr)


class StartAndFinishCommandTest(ShelfTestCase):
    def test_start_then_finish_a_book(self):
        self.shelf("add", "Dune", "Frank Herbert")

        started = self.shelf("start", "1")
        finished = self.shelf("finish", "1")

        self.assertEqual(started.stdout, "Started #1 [reading] Dune by Frank Herbert\n")
        self.assertEqual(finished.stdout, "Finished #1 [done] Dune by Frank Herbert\n")

    def test_an_unknown_id_is_an_error(self):
        result = self.shelf("finish", "42")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "shelf: error: no book with id 42\n")


class UsageTest(ShelfTestCase):
    def test_a_missing_command_is_a_usage_error(self):
        result = self.shelf()

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf", result.stderr)
