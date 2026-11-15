import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services import store_channel_mapping_service


class StoreCategoryMappingTests(unittest.IsolatedAsyncioTestCase):
    def make_guild(self):
        category = SimpleNamespace(name="Pokemon", id=200, channels=[])
        return SimpleNamespace(id=100, categories=[category])

    async def test_reports_success_only_when_game_map_is_saved(self):
        game = SimpleNamespace(id=1, game_name="pokemon")
        with (
            patch.object(
                store_channel_mapping_service,
                "GetGameOptions",
                new=AsyncMock(return_value=[game]),
            ),
            patch.object(store_channel_mapping_service, "MatchGame", return_value=game),
            patch.object(
                store_channel_mapping_service,
                "AddGameMap",
                new=AsyncMock(return_value=False),
            ),
            patch.object(
                store_channel_mapping_service,
                "GetFormatsByGameId",
                new=AsyncMock(return_value=[]),
            ),
        ):
            output, mapping = await store_channel_mapping_service.MapCategoriesAndChannels(
                self.make_guild()
            )

        self.assertEqual(output, [])
        self.assertFalse(mapping)

    async def test_reports_success_after_game_map_is_saved(self):
        game = SimpleNamespace(id=1, game_name="pokemon")
        with (
            patch.object(
                store_channel_mapping_service,
                "GetGameOptions",
                new=AsyncMock(return_value=[game]),
            ),
            patch.object(store_channel_mapping_service, "MatchGame", return_value=game),
            patch.object(
                store_channel_mapping_service,
                "AddGameMap",
                new=AsyncMock(return_value=True),
            ),
            patch.object(
                store_channel_mapping_service,
                "GetFormatsByGameId",
                new=AsyncMock(return_value=[]),
            ),
        ):
            output, mapping = await store_channel_mapping_service.MapCategoriesAndChannels(
                self.make_guild()
            )

        self.assertEqual(
            output,
            ["Game: Pokemon, Category: Pokemon (200)"],
        )
        self.assertTrue(mapping)

    async def test_maps_matching_format_channels_and_reports_saved_mappings(self):
        game = SimpleNamespace(id=1, game_name="pokemon")
        format = SimpleNamespace(id=2, format_name="standard")
        category = SimpleNamespace(
            name="Pokemon",
            id=200,
            channels=[SimpleNamespace(name="Standard", id=300)],
        )
        guild = SimpleNamespace(id=100, categories=[category])

        with (
            patch.object(
                store_channel_mapping_service,
                "GetGameOptions",
                new=AsyncMock(return_value=[game]),
            ),
            patch.object(store_channel_mapping_service, "MatchGame", return_value=game),
            patch.object(
                store_channel_mapping_service,
                "AddGameMap",
                new=AsyncMock(return_value=True),
            ),
            patch.object(
                store_channel_mapping_service,
                "GetFormatsByGameId",
                new=AsyncMock(return_value=[format]),
            ),
            patch.object(store_channel_mapping_service, "MatchFormat", return_value=format),
            patch.object(
                store_channel_mapping_service,
                "AddFormatMap",
                new=AsyncMock(return_value=True),
            ) as add_format_map,
        ):
            output, mapping = await store_channel_mapping_service.MapCategoriesAndChannels(guild)

        add_format_map.assert_awaited_once_with(100, 2, 300)
        self.assertEqual(
            output,
            [
                "Game: Pokemon, Category: Pokemon (200)",
                "Format: Standard, Channel: Standard (300)",
            ],
        )
        self.assertTrue(mapping)


if __name__ == "__main__":
    unittest.main()
