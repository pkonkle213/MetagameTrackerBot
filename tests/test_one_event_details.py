import unittest
from datetime import date
from unittest.mock import AsyncMock, patch

from services.one_event_details import OneEventDetails
from tuple_conversions import Event, OutputToBuild
from data.event_data import EventResult


class OneEventDetailsTests(unittest.IsolatedAsyncioTestCase):
    async def test_builds_results_table_from_repository_rows(self):
        event = Event(
            81,
            None,
            None,
            123,
            date(2026, 11, 13),
            1,
            2,
            0,
            1,
            "Friday Weekly",
            1,
            7,
            None,
            False,
        )
        rows = [EventResult("Control", 3, 1, 0)]

        with patch(
            "services.one_event_details.GetEventDetails",
            new=AsyncMock(return_value=rows),
        ) as get_details:
            result = await OneEventDetails(event)

        get_details.assert_awaited_once_with(81)
        self.assertEqual(
            result,
            OutputToBuild(
                "Friday Weekly Results (1 attended)",
                ["Archetype", "Wins", "Losses", "Draws"],
                rows,
            ),
        )


if __name__ == "__main__":
    unittest.main()
