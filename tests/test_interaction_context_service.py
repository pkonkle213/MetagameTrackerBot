import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services.interaction_context_service import GetObjectsFromInteraction


class InteractionContextServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_channel_fails_before_database_lookup(self):
        interaction = SimpleNamespace(guild_id=10, channel=None, channel_id=30)
        with (
            patch(
                "services.interaction_context_service.GetInteractionObjects",
                new=AsyncMock(),
            ) as get_objects,
            self.assertRaisesRegex(KnownError, "No channel found"),
        ):
            await GetObjectsFromInteraction(interaction)

        get_objects.assert_not_awaited()

    async def test_guild_channel_passes_only_ids_to_repository(self):
        interaction = SimpleNamespace(
            guild_id=10,
            channel_id=30,
            channel=SimpleNamespace(category_id=20),
        )
        result = object()
        with patch(
            "services.interaction_context_service.GetInteractionObjects",
            new=AsyncMock(return_value=result),
        ) as get_objects:
            returned = await GetObjectsFromInteraction(interaction)

        self.assertIs(returned, result)
        get_objects.assert_awaited_once_with(10, 20, 30)


if __name__ == "__main__":
    unittest.main()
