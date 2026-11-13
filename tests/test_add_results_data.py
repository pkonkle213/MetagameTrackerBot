import unittest
from unittest.mock import AsyncMock, patch

from data.add_results_data import (
    CheckPairings,
    InsertPairing,
    InsertStanding,
    ReplaceEventPairings,
)
from psycopg.errors import UniqueViolation


class FakeCursor:
    def __init__(self, one=None, fail_execute=None):
        self.one = one
        self.fail_execute = fail_execute
        self.commands = []
        self.parameters = []
        self.executemany_command = None
        self.executemany_values = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.commands.append(command)
        self.parameters.append(parameters)
        if self.fail_execute:
            raise self.fail_execute

    async def executemany(self, command, values):
        self.executemany_command = command
        self.executemany_values = values

    async def fetchone(self):
        return self.one


class FakeConnection:
    def __init__(self, one=None, fail_execute=None):
        self.fake_cursor = FakeCursor(one, fail_execute)
        self.commit_count = 0

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class AddResultsRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, one=None, fail_execute=None):
        connection = FakeConnection(one, fail_execute)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)
        connect.assert_awaited_once()
        return result, connection

    def pairing(self):
        return type(
            "PairingRef",
            (),
            {
                "round_number": 2,
                "player1_game_wins": 2,
                "player2_game_wins": 1,
                "player1_name": "Alice",
                "player2_name": "Bob",
            },
        )()

    async def test_insert_pairing_keeps_values_and_duplicate_result(self):
        result, connection = await self.run_query(
            InsertPairing, 81, self.pairing(), 99, one=81
        )
        self.assertEqual(result, 81)
        self.assertEqual(
            connection.fake_cursor.parameters[0],
            [81, 2, 2, 1, "Alice", "Bob", 99],
        )

        result, _ = await self.run_query(
            InsertPairing,
            81,
            self.pairing(),
            99,
            fail_execute=UniqueViolation("duplicate pairing"),
        )
        self.assertIsNone(result)

    async def test_replace_pairings_deletes_old_data_inserts_new_and_commits(self):
        result, connection = await self.run_query(
            ReplaceEventPairings, 81, [self.pairing()], 99
        )

        self.assertIsNone(result)
        self.assertIn("DELETE FROM pairings", connection.fake_cursor.commands[0])
        self.assertIn("DELETE FROM standings", connection.fake_cursor.commands[1])
        self.assertEqual(
            connection.fake_cursor.executemany_values,
            [(81, 2, 2, 1, "Alice", "Bob", 99)],
        )
        self.assertEqual(connection.commit_count, 1)

    async def test_check_pairings_uses_symmetric_name_match(self):
        result, connection = await self.run_query(
            CheckPairings, 81, 2, "Alice", "Bob", one=None
        )
        self.assertTrue(result)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [[81, 2, "Alice", "Bob", "Bob", "Alice"]],
        )

        result, _ = await self.run_query(
            CheckPairings, 81, 2, "Alice", "Bob", one=(81,)
        )
        self.assertFalse(result)

    async def test_insert_standing_commits_and_returns_none_on_duplicate(self):
        player = type(
            "StandingRef",
            (),
            {"player_name": "Alice", "wins": 2, "losses": 1, "draws": 0},
        )()
        result, connection = await self.run_query(
            InsertStanding, 81, player, 99, one=81
        )
        self.assertEqual(result, 81)
        self.assertEqual(connection.commit_count, 1)

        result, _ = await self.run_query(
            InsertStanding,
            81,
            player,
            99,
            fail_execute=UniqueViolation("duplicate standing"),
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
