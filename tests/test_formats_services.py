import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services.formats_services import AddStoreFormatMap


class AddStoreFormatMapTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_repository_write_returns_failure_message(self):
        interaction = SimpleNamespace(
            guild_id=123,
            channel_id=5,
            channel="#formats",
        )
        chosen_format = SimpleNamespace(id=4, format_name="standard")
        with patch(
            "services.formats_services.AddFormatMap",
            new=AsyncMock(return_value=False),
        ):
            result = await AddStoreFormatMap(interaction, chosen_format)

        self.assertEqual(result, "Unable to add format map to database")

    async def test_successful_repository_write_returns_success_message(self):
        interaction = SimpleNamespace(
            guild_id=123,
            channel_id=5,
            channel="#formats",
        )
        chosen_format = SimpleNamespace(id=4, format_name="standard")
        with patch(
            "services.formats_services.AddFormatMap",
            new=AsyncMock(return_value=True),
        ):
            result = await AddStoreFormatMap(interaction, chosen_format)

        self.assertIn("Success!", result)
        self.assertIn("Standard", result)


if __name__ == "__main__":
    unittest.main()
