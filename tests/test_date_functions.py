import unittest
from unittest.mock import patch

from custom_errors import KnownError
from services.date_functions import ConvertToDate


class DateFunctionTests(unittest.TestCase):
    def test_invalid_date_uses_user_facing_error(self):
        with self.assertRaisesRegex(KnownError, "Please use the format"):
            ConvertToDate("02/30/2026")

    def test_unexpected_date_context_failure_is_not_hidden(self):
        with patch(
            "services.date_functions.GetToday",
            side_effect=RuntimeError("clock unavailable"),
        ):
            with self.assertRaisesRegex(RuntimeError, "clock unavailable"):
                ConvertToDate("01/01")


if __name__ == "__main__":
    unittest.main()
