import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services.hub_region_service import AddHubRegionMap


class HubRegionServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_mapping_result_becomes_user_facing_error(self):
        with patch(
            "services.hub_region_service.AddRegionMap",
            new=AsyncMock(return_value=None),
        ):
            with self.assertRaisesRegex(KnownError, "Failed to map region"):
                await AddHubRegionMap(
                    SimpleNamespace(discord_id=10),
                    SimpleNamespace(channel_id=20),
                    SimpleNamespace(id=30, region_name="North"),
                )

    async def test_success_message_follows_saved_mapping(self):
        with patch(
            "services.hub_region_service.AddRegionMap",
            new=AsyncMock(return_value=object()),
        ):
            result = await AddHubRegionMap(
                SimpleNamespace(discord_id=10),
                SimpleNamespace(channel_id=20, channel=SimpleNamespace(name="hub")),
                SimpleNamespace(id=30, region_name="North"),
            )

        self.assertIn("hub", result)
        self.assertIn("North", result)


if __name__ == "__main__":
    unittest.main()
