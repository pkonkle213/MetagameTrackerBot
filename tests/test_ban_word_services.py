import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services.ban_word_services import Offenders


class BanWordServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_offender_headers_match_optional_query_columns(self):
        objects = SimpleNamespace(
            game=None,
            format=None,
            store=SimpleNamespace(discord_id=10),
        )
        with (
            patch(
                "services.ban_word_services.GetOffenders",
                new=AsyncMock(return_value=[]),
            ),
            patch(
                "services.ban_word_services.OutputToBuild",
                side_effect=lambda title, headers, rows: (title, headers, rows),
            ),
        ):
            result = await Offenders(objects)

        self.assertEqual(
            result[1],
            [
                "Date Submitted",
                "Submitter",
                "Submitter ID",
                "Event Date",
                "Game",
                "Format",
                "Player Name",
                "Archetype Played",
            ],
        )


if __name__ == "__main__":
    unittest.main()
