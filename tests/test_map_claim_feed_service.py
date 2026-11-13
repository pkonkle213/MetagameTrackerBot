import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services.map_claim_feed import MapClaimFeed


class MapClaimFeedServiceTests(unittest.IsolatedAsyncioTestCase):
    def make_inputs(self):
        interaction = SimpleNamespace(
            guild_id=10,
            channel_id=20,
            channel=SimpleNamespace(name="archetypes"),
        )
        objects = SimpleNamespace(
            store=SimpleNamespace(),
            game=SimpleNamespace(id=30, game_name="magic"),
        )
        return interaction, objects

    async def test_missing_insert_result_raises_service_error(self):
        interaction, objects = self.make_inputs()

        with (
            patch(
                "services.map_claim_feed.AddClaimFeedMap",
                new=AsyncMock(return_value=None),
            ),
            self.assertRaisesRegex(
                KnownError, "Unable to map channel to archetype feed"
            ),
        ):
            await MapClaimFeed(interaction, objects)

    async def test_success_returns_confirmation_message(self):
        interaction, objects = self.make_inputs()

        with patch(
            "services.map_claim_feed.AddClaimFeedMap",
            new=AsyncMock(return_value=(10, 20, 30)),
        ) as add_claim_feed:
            result = await MapClaimFeed(interaction, objects)

        add_claim_feed.assert_awaited_once_with(10, 20, 30)
        self.assertEqual(
            result,
            "Archetype submission feed for Magic has been set to this channel (archetypes)",
        )


if __name__ == "__main__":
    unittest.main()
