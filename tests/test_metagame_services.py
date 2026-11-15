import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from data.metagame_data import FormatLockedMetagame, RegionLockedMetagame
from services.metagame_services import (
    GetMetagameForContext,
)
from tuple_conversions import MetagameResult


class MetagameServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_context_routes_data_guild_to_global_metagame(self):
        objects = SimpleNamespace(
            game=SimpleNamespace(id=3),
            format=SimpleNamespace(id=4, format_name="standard"),
            store=None,
            hub=None,
            region=None,
        )
        start_date, end_date = date(2026, 1, 1), date(2026, 12, 31)
        expected = [MetagameResult("Control", 50.0, 60.0)]

        with patch(
            "services.metagame_services.GetWholeMetagame",
            new=AsyncMock(return_value=expected),
        ) as get_global:
            result = await GetMetagameForContext(
                objects, True, start_date, end_date
            )

        self.assertEqual(result, (expected, "Standard"))
        get_global.assert_awaited_once_with(3, 4, start_date, end_date)

    async def test_context_routes_store_before_hub(self):
        store = SimpleNamespace(discord_id=11)
        game = SimpleNamespace(id=3)
        game_format = SimpleNamespace(id=4, format_name="standard")
        objects = SimpleNamespace(
            game=game,
            format=game_format,
            store=store,
            hub=SimpleNamespace(region_id=5),
            region=None,
        )
        expected = [MetagameResult("Control", 50.0, 60.0)]

        with patch(
            "services.metagame_services.StoreMetagame",
            new=AsyncMock(return_value=expected),
        ) as get_store:
            result = await GetMetagameForContext(
                objects, False, date(2026, 1, 1), date(2026, 12, 31)
            )

        self.assertEqual(result, (expected, "Standard"))
        get_store.assert_awaited_once_with(
            store, game, game_format, date(2026, 1, 1), date(2026, 12, 31)
        )

    async def test_context_routes_region_locked_hub(self):
        hub = SimpleNamespace(region_id=5)
        game = SimpleNamespace(id=3)
        game_format = SimpleNamespace(id=4, format_name="standard")
        objects = SimpleNamespace(
            game=game, format=game_format, store=None, hub=hub, region=None
        )
        expected = [MetagameResult("Control", 50.0, 60.0)]

        with patch(
            "services.metagame_services.RegionLockedMetagame",
            new=AsyncMock(return_value=expected),
        ) as get_region:
            result = await GetMetagameForContext(
                objects, False, date(2026, 1, 1), date(2026, 12, 31)
            )

        self.assertEqual(result, (expected, "Standard"))
        get_region.assert_awaited_once_with(
            hub, game, game_format, date(2026, 1, 1), date(2026, 12, 31)
        )

    async def test_context_routes_format_locked_hub_and_uses_region_title(self):
        hub = SimpleNamespace(region_id=None)
        region = SimpleNamespace(region_name="west")
        objects = SimpleNamespace(
            game=SimpleNamespace(id=3),
            format=SimpleNamespace(id=4, format_name="standard"),
            store=None,
            hub=hub,
            region=region,
        )
        expected = [MetagameResult("Control", 50.0, 60.0)]

        with patch(
            "services.metagame_services.FormatLockedMetagame",
            new=AsyncMock(return_value=expected),
        ) as get_format_locked:
            result = await GetMetagameForContext(
                objects, False, date(2026, 1, 1), date(2026, 12, 31)
            )

        self.assertEqual(result, (expected, "West"))
        get_format_locked.assert_awaited_once_with(
            hub, region, date(2026, 1, 1), date(2026, 12, 31)
        )

    async def test_context_uses_general_format_title_without_selected_region(self):
        hub = SimpleNamespace(region_id=None)
        objects = SimpleNamespace(
            game=SimpleNamespace(id=3),
            format=SimpleNamespace(id=4, format_name="standard"),
            store=None,
            hub=hub,
            region=None,
        )
        expected = [MetagameResult("Control", 50.0, 60.0)]

        with patch(
            "services.metagame_services.FormatLockedMetagame",
            new=AsyncMock(return_value=expected),
        ):
            result = await GetMetagameForContext(
                objects, False, date(2026, 1, 1), date(2026, 12, 31)
            )

        self.assertEqual(result, (expected, "General Standard"))

    async def test_context_rejects_missing_store_or_hub(self):
        objects = SimpleNamespace(
            game=SimpleNamespace(id=3),
            format=SimpleNamespace(id=4, format_name="standard"),
            store=None,
            hub=None,
            region=None,
        )

        with self.assertRaisesRegex(KnownError, "not set up with a store or hub"):
            await GetMetagameForContext(
                objects, False, date(2026, 1, 1), date(2026, 12, 31)
            )

    async def test_region_locked_metagame_filters_by_selected_game(self):
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)
        expected = [MetagameResult("Control", 50.0, 60.0)]

        with patch(
            "data.metagame_data.GetTheMetagame",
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
            "data.metagame_data.GetTheMetagame",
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
