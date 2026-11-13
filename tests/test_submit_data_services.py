import unittest
from unittest.mock import patch

from services import submit_data_services
from tuple_conversions import DataConverted


class BuildReviewOutputTests(unittest.TestCase):
    def test_error_only_data_returns_review_output(self):
        result = submit_data_services.BuildReviewOutput(
            DataConverted(None, None, ["Invalid row"], None, None)
        )

        self.assertEqual(result, ["\n`Invalid row`"])

    def test_review_includes_standings_and_pairings(self):
        data = DataConverted(
            pairings_data=[object()],
            standings_data=[object()],
            errors=None,
            archetypes=None,
            custom_event_id=None,
        )

        with patch.object(
            submit_data_services,
            "BuildTableOutput",
            side_effect=[["Standings table"], ["Pairings table"]],
        ) as build_table:
            result = submit_data_services.BuildReviewOutput(data)

        self.assertEqual(result, ["Standings table", "Pairings table"])
        self.assertEqual(build_table.call_count, 2)


if __name__ == "__main__":
    unittest.main()
