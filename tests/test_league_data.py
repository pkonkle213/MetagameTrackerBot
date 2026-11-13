import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.league_data import (
    GetActiveLeagues,
    GetFullLeagueLeaderboard,
    GetHubFullLeagueLeaderboard,
    GetHubPlayerStanding,
    GetLeague,
    GetLeaderboardTimeLapse,
    GetLeagues,
    GetPlayerStanding,
    GetStorePlayerStanding,
    InsertLeague,
    UpdateLeague,
)


class FakeCursor:
    def __init__(self, rows=None, one=None):
        self.rows = rows or []
        self.one = one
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

    async def fetchone(self):
        return self.one


class FakeConnection:
    def __init__(self, rows=None, one=None):
        self.fake_cursor = FakeCursor(rows, one)

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class LeagueRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, rows=None, one=None):
        connection = FakeConnection(rows, one)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)
        connect.assert_awaited_once()
        return result, connection.fake_cursor

    async def test_league_lookup_and_active_filter_parameters(self):
        league = SimpleNamespace(id=7)
        result, cursor = await self.run_query(GetLeague, 7, one=league)
        self.assertEqual(result, league)
        self.assertEqual(cursor.parameters, [7])

        rows = [league]
        result, cursor = await self.run_query(
            GetActiveLeagues, 11, 2, 3, rows=rows
        )
        self.assertEqual(result, rows)
        self.assertEqual(cursor.parameters, [11, 2, 3])
        self.assertIn("CURRENT_DATE", cursor.command)

    async def test_missing_league_and_player_standing_return_none(self):
        result, _ = await self.run_query(GetLeague, 7)
        self.assertIsNone(result)

        result, _ = await self.run_query(GetPlayerStanding, "SELECT 1", [], 99)
        self.assertIsNone(result)

    async def test_store_and_hub_standing_build_their_scope_queries(self):
        league = SimpleNamespace(id=7)
        standing = SimpleNamespace(rank=1)
        with patch(
            "data.league_data.GetPlayerStanding",
            new=AsyncMock(return_value=standing),
        ) as get_standing:
            self.assertEqual(await GetHubPlayerStanding(league, 99), standing)
            hub_query = get_standing.await_args.args[0]
            self.assertIn("hub_league_stores", hub_query)
            self.assertIn("hls.league_id = %s", hub_query)
            self.assertEqual(get_standing.await_args.args[1:], ([7], 99))
            get_standing.reset_mock()

            self.assertEqual(await GetStorePlayerStanding(league, 99), standing)
            store_query = get_standing.await_args.args[0]

        self.assertIn("e.league_id = %s", store_query)
        self.assertEqual(get_standing.await_args.args[1:], ([7], 99))

    async def test_player_standing_parameterizes_user_id(self):
        standing = SimpleNamespace(rank=1)
        result, cursor = await self.run_query(
            GetPlayerStanding,
            "SELECT 'Player' AS player_name",
            [],
            99,
            one=standing,
        )

        self.assertEqual(result, standing)
        self.assertIn("SELECT 'Player' AS player_name", cursor.command)
        self.assertIn("= %s::text", cursor.command)
        self.assertEqual(cursor.parameters, [99])

    async def test_leaderboard_reads_keep_league_filters(self):
        league = SimpleNamespace(id=7)
        rows = [object()]

        result, cursor = await self.run_query(
            GetLeaderboardTimeLapse, league, rows=rows
        )
        self.assertEqual(result, rows)
        self.assertEqual(cursor.parameters, [7])

        result, cursor = await self.run_query(
            GetFullLeagueLeaderboard, league, rows=rows
        )
        self.assertEqual(result, rows)
        self.assertEqual(cursor.parameters, [7])

        result, cursor = await self.run_query(
            GetHubFullLeagueLeaderboard, league, rows=rows
        )
        self.assertEqual(result, rows)
        self.assertEqual(cursor.parameters, [7])

    async def test_league_list_filter_and_empty_result(self):
        rows = [SimpleNamespace(id=7)]
        result, cursor = await self.run_query(GetLeagues, 11, 2, 3, rows=rows)
        self.assertEqual(result, rows)
        self.assertEqual(cursor.parameters, [11, 2, 3])

        result, _ = await self.run_query(GetLeagues, 11, 2, 3)
        self.assertEqual(result, [])

    async def test_update_and_insert_keep_values_and_return_ids(self):
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)
        updated_id, cursor = await self.run_query(
            UpdateLeague,
            7,
            "Spring",
            "Description",
            start_date,
            end_date,
            8,
            99,
            one=7,
        )
        self.assertEqual(updated_id, 7)
        self.assertEqual(
            cursor.parameters,
            ["Spring", "Description", start_date, end_date, 8, 99, 7],
        )
        missing_update_id, _ = await self.run_query(
            UpdateLeague,
            7,
            "Spring",
            "Description",
            start_date,
            end_date,
            8,
            99,
        )
        self.assertIsNone(missing_update_id)

        created_id, cursor = await self.run_query(
            InsertLeague,
            "Spring",
            "Description",
            start_date,
            end_date,
            8,
            456,
            2,
            3,
            99,
            one=8,
        )
        self.assertEqual(created_id, 8)
        self.assertEqual(
            cursor.parameters,
            ["Spring", "Description", start_date, end_date, 8, 456, 2, 3, 99],
        )

        missing_id, _ = await self.run_query(
            InsertLeague,
            "Spring",
            "Description",
            start_date,
            end_date,
            8,
            456,
            2,
            3,
            99,
        )
        self.assertIsNone(missing_id)


if __name__ == "__main__":
    unittest.main()
