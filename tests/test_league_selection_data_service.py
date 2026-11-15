import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services import league_selection_data_service as service


class LeagueSelectionDataServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_loads_leagues_for_store_and_format(self):
        objects = SimpleNamespace(
            store=SimpleNamespace(discord_id=11),
            hub=None,
            game=SimpleNamespace(id=22),
            format=SimpleNamespace(id=33),
        )
        expected = [object()]

        with patch.object(
            service, "GetLeagues", new=AsyncMock(return_value=expected)
        ) as get_leagues:
            result = await service.GetLeaguesForContext(objects)

        self.assertEqual(result, expected)
        get_leagues.assert_awaited_once_with(11, 22, 33)

    async def test_uses_hub_when_no_store_is_mapped(self):
        objects = SimpleNamespace(
            store=None,
            hub=SimpleNamespace(discord_id=44),
            game=SimpleNamespace(id=22),
            format=SimpleNamespace(id=33),
        )

        with patch.object(
            service, "GetLeagues", new=AsyncMock(return_value=[object()])
        ) as get_leagues:
            await service.GetLeaguesForContext(objects)

        get_leagues.assert_awaited_once_with(44, 22, 33)

    async def test_rejects_missing_context_before_querying(self):
        with (
            patch.object(service, "GetLeagues", new=AsyncMock()) as get_leagues,
            self.assertRaisesRegex(KnownError, "format mapped channel"),
        ):
            await service.GetLeaguesForContext(None)

        get_leagues.assert_not_awaited()
