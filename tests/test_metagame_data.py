import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.metagame_data import (
    GetHubLeagueMetagame,
    GetLeagueMetagame,
    GetStoreLeagueMetagame,
    GetTheMetagame,
    OneEventMetagame,
)
from tuple_conversions import League, MetagameResult


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.command = command
        self.parameters = parameters

    async def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows):
        self.fake_cursor = FakeCursor(rows)

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class MetagameRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_event_metagame_uses_event_id_filter(self):
        expected = [MetagameResult("Control", 50.0, 60.0)]
        connection = FakeConnection(expected)
        event = SimpleNamespace(id=81)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await OneEventMetagame(event)

        self.assertEqual(result, expected)
        self.assertEqual(connection.fake_cursor.parameters, [81])
        self.assertIn("e.id = %s", connection.fake_cursor.command)

    async def test_generic_metagame_query_uses_shared_connection_boundary(self):
        expected = [MetagameResult("Control", 50.0, 60.0)]
        connection = FakeConnection(expected)
        criteria = "SELECT %s AS archetype_played"

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetTheMetagame(criteria, ["Control"])

        self.assertEqual(result, expected)
        self.assertIn(criteria, connection.fake_cursor.command)
        self.assertEqual(connection.fake_cursor.parameters, ["Control"])

    async def test_league_metagame_formats_query_and_uses_shared_connection(self):
        expected = [MetagameResult("Control", 50.0, 60.0)]
        connection = FakeConnection(expected)
        criteria = "SELECT %s AS archetype_played"

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetLeagueMetagame(criteria, ["Control"])

        self.assertEqual(result, expected)
        self.assertIn(criteria, connection.fake_cursor.command)
        self.assertEqual(connection.fake_cursor.parameters, ["Control"])

    async def test_league_scopes_include_the_requested_league_id(self):
        league = League(
            12,
            "Spring",
            "",
            date(2026, 1, 1),
            date(2026, 3, 1),
            8,
            456,
            1,
            2,
            3,
            date(2026, 1, 1),
            date(2026, 1, 1),
            3,
            [],
        )

        with patch(
            "data.metagame_data.GetLeagueMetagame",
            new=AsyncMock(return_value=[]),
        ) as get_metagame:
            await GetHubLeagueMetagame(league)
            hub_query, hub_parameters = get_metagame.await_args.args
            get_metagame.reset_mock()
            await GetStoreLeagueMetagame(league)
            store_query, store_parameters = get_metagame.await_args.args

        self.assertIn("hls.league_id = %s", hub_query)
        self.assertIn("e.league_id = %s", store_query)
        self.assertIn("1.0 * sum(fs.wins)", hub_query)
        self.assertIn("COUNT(*) * 1.0 /", hub_query)
        self.assertIn("1.0 * sum(fp.wins)", store_query)
        self.assertIn("COUNT(*) * 1.0 /", store_query)
        self.assertEqual(hub_parameters, [12])
        self.assertEqual(store_parameters, [12])


if __name__ == "__main__":
    unittest.main()
