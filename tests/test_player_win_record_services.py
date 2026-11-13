import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services import player_win_record_services as services


class PlayerWinRecordServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_store_or_game_is_a_known_error(self):
        with self.assertRaisesRegex(KnownError, "No store or game found"):
            await services.PlayRecord("", "", None, 1)

    async def test_unmapped_format_adds_format_to_result_header(self):
        objects = SimpleNamespace(
            store=SimpleNamespace(discord_id=10),
            game=SimpleNamespace(id=20),
            format=None,
        )
        date_range = (date(2026, 1, 1), date(2026, 1, 31))

        with (
            patch.object(services, "BuildDateRange", return_value=date_range),
            patch.object(services, "GetStats", new=AsyncMock(return_value=[])),
        ):
            _, _, header = await services.PlayRecord("", "", objects, 123)

        self.assertEqual(header[0], "Format")


if __name__ == "__main__":
    unittest.main()
