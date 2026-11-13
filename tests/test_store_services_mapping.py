import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services import store_services


class StoreCategoryMappingTests(unittest.IsolatedAsyncioTestCase):
    def make_guild(self):
        category = SimpleNamespace(name="Pokemon", id=200, channels=[])
        return SimpleNamespace(id=100, categories=[category])

    async def test_reports_success_only_when_game_map_is_saved(self):
        game = SimpleNamespace(id=1, game_name="pokemon")
        with (
            patch.object(
                store_services,
                "GetGameOptions",
                new=AsyncMock(return_value=[game]),
            ),
            patch.object(store_services, "MatchGame", return_value=game),
            patch.object(
                store_services,
                "AddGameMap",
                new=AsyncMock(return_value=False),
            ),
            patch.object(
                store_services,
                "GetFormatsByGameId",
                new=AsyncMock(return_value=[]),
            ),
        ):
            output, mapping = await store_services.MapCategoriesAndChannels(
                self.make_guild()
            )

        self.assertEqual(output, [])
        self.assertFalse(mapping)

    async def test_reports_success_after_game_map_is_saved(self):
        game = SimpleNamespace(id=1, game_name="pokemon")
        with (
            patch.object(
                store_services,
                "GetGameOptions",
                new=AsyncMock(return_value=[game]),
            ),
            patch.object(store_services, "MatchGame", return_value=game),
            patch.object(
                store_services,
                "AddGameMap",
                new=AsyncMock(return_value=True),
            ),
            patch.object(
                store_services,
                "GetFormatsByGameId",
                new=AsyncMock(return_value=[]),
            ),
        ):
            output, mapping = await store_services.MapCategoriesAndChannels(
                self.make_guild()
            )

        self.assertEqual(
            output,
            ["Game: Pokemon, Category: Pokemon (200)"],
        )
        self.assertTrue(mapping)


if __name__ == "__main__":
    unittest.main()
