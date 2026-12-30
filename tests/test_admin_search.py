"""Admin customer-search pattern tests."""

import unittest

from bot.handlers.admin.settings import _escape_like_term


class CustomerSearchPatternTests(unittest.TestCase):
    def test_escapes_sql_like_wildcards_and_escape_character(self):
        self.assertEqual(
            _escape_like_term(r"100%_ready\\"),
            r"100\\%\\_ready\\\\",
        )

    def test_leaves_plain_search_terms_unchanged(self):
        self.assertEqual(_escape_like_term("pumpstream"), "pumpstream")


if __name__ == "__main__":
    unittest.main()
