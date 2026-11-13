import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services.game_mapper_services import AddStoreGameMap


class GameMapperServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_success_message_follows_a_saved_game_map(self):
        store = SimpleNamespace(discord_id=10)
        category = SimpleNamespace(id=20, name="Pokemon")
        game = ("pokemon", "Pokemon")

        with patch(
            "services.game_mapper_services.AddGameMap",
            new=AsyncMock(return_value=True),
        ):
            result = await AddStoreGameMap(store, category, game)

        self.assertEqual(
            result,
            "Success! This category (Pokemon) is now mapped to Pokemon",
        )

    async def test_missing_saved_row_becomes_user_facing_error(self):
        with patch(
            "services.game_mapper_services.AddGameMap",
            new=AsyncMock(return_value=False),
        ):
            with self.assertRaisesRegex(KnownError, "Unable to add game map"):
                await AddStoreGameMap(
                    SimpleNamespace(discord_id=10),
                    SimpleNamespace(id=20, name="Pokemon"),
                    ("pokemon", "Pokemon"),
                )


if __name__ == "__main__":
    unittest.main()
