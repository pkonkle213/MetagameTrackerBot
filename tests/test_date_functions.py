import unittest
from datetime import date
from unittest.mock import patch

from custom_errors import KnownError
from services.date_functions import ConvertToDate, FormatDateRange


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

    def test_current_year_date_range_omits_year(self):
        with patch(
            "services.date_functions.GetToday", return_value=date(2026, 6, 1)
        ):
            result = FormatDateRange(date(2026, 1, 2), date(2026, 3, 4))

        self.assertEqual(result, ("01/02", "03/04"))

    def test_date_range_including_non_current_year_includes_both_years(self):
        with patch(
            "services.date_functions.GetToday", return_value=date(2026, 6, 1)
        ):
            result = FormatDateRange(date(2025, 12, 31), date(2026, 1, 2))

        self.assertEqual(result, ("12/31/2025", "01/02/2026"))


if __name__ == "__main__":
    unittest.main()
