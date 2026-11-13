import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services.metagame_services import FormatLockedMetagame, RegionLockedMetagame
from tuple_conversions import MetagameResult


class MetagameServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_region_locked_metagame_filters_by_selected_game(self):
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)
        expected = [MetagameResult("Control", 50.0, 60.0)]

        with patch(
            "services.metagame_services.GetTheMetagame",
            new=AsyncMock(return_value=expected),
        ) as get_metagame:
            result = await RegionLockedMetagame(
                SimpleNamespace(discord_id=789),
                SimpleNamespace(id=3),
                SimpleNamespace(id=4),
                start_date,
                end_date,
            )

        self.assertEqual(result, expected)
        criteria, parameters = get_metagame.await_args.args
        self.assertIn("AND e.game_id = %s", criteria)
        self.assertEqual(parameters, [start_date, end_date, 789, 3, 4])

    async def test_format_locked_metagame_only_takes_used_scope_inputs(self):
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)
        expected = [MetagameResult("Control", 50.0, 60.0)]

        with patch(
            "services.metagame_services.GetTheMetagame",
            new=AsyncMock(return_value=expected),
        ) as get_metagame:
            result = await FormatLockedMetagame(
                SimpleNamespace(discord_id=789),
                SimpleNamespace(id=5),
                start_date,
                end_date,
            )

        self.assertEqual(result, expected)
        criteria, parameters = get_metagame.await_args.args
        self.assertIn("AND hv.discord_id = %s", criteria)
        self.assertIn("AND rcm.region_id = %s", criteria)
        self.assertEqual(parameters, [start_date, end_date, 789, 5])


if __name__ == "__main__":
    unittest.main()
