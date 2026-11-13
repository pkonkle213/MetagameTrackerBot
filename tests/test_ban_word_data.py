import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data import ban_word_data


class FakeCursor:
    def __init__(self, one=None, rows=None):
        self.one = one
        self.rows = rows or []
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.command = command
        self.parameters = parameters

    async def fetchone(self):
        return self.one

    async def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor
        self.commit_calls = 0

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_calls += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class BanWordRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, function, *args, one=None, rows=None):
        cursor = FakeCursor(one=one, rows=rows)
        connection = FakeConnection(cursor)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await function(*args)

        connect.assert_awaited_once()
        return result, cursor, connection

    async def test_add_word_returns_inserted_word(self):
        word = ban_word_data.Word(1, "Dragon")
        result, cursor, connection = await self.run_query(
            ban_word_data.AddWord, "Dragon", one=word
        )

        self.assertEqual(result, word)
        self.assertEqual(cursor.parameters, ["Dragon"])
        self.assertEqual(connection.commit_calls, 1)

    async def test_get_word_looks_up_without_case_sensitivity(self):
        word = ban_word_data.Word(1, "Dragon")
        result, cursor, _ = await self.run_query(
            ban_word_data.GetWord, "dragon", one=word
        )

        self.assertEqual(result, word)
        self.assertIn("UPPER(banned_word) = UPPER(%s)", cursor.command)
        self.assertEqual(cursor.parameters, ["dragon"])

    async def test_match_disabled_archetypes_uses_store_user_and_window(self):
        result, cursor, _ = await self.run_query(
            ban_word_data.MatchDisabledArchetypes, 10, 20, one=3
        )

        self.assertEqual(result, 3)
        self.assertEqual(cursor.parameters, [10, 20, 30])

    async def test_disable_matching_words_updates_store_submissions(self):
        result, cursor, connection = await self.run_query(
            ban_word_data.DisableMatchingWords, 10, "DRAGON"
        )

        self.assertIsNone(result)
        self.assertEqual(cursor.parameters, [10, "%DRAGON%"])
        self.assertEqual(connection.commit_calls, 1)

    async def test_add_store_word_bridge_reports_insert_result(self):
        result, cursor, _ = await self.run_query(
            ban_word_data.AddBadWordBridge, 10, 20, one=(10, 20)
        )

        self.assertTrue(result)
        self.assertEqual(cursor.parameters, [10, 20])

    async def test_check_store_banned_words_reports_matches(self):
        result, cursor, _ = await self.run_query(
            ban_word_data.CheckStoreBannedWords,
            10,
            "Dragon",
            rows=[("match",)],
        )

        self.assertTrue(result)
        self.assertEqual(cursor.parameters, [10, "Dragon"])

    async def test_offender_query_adds_unselected_game_and_format_columns(self):
        result, cursor, _ = await self.run_query(
            ban_word_data.GetOffenders,
            None,
            None,
            SimpleNamespace(discord_id=10),
        )

        self.assertEqual(result, [])
        self.assertIn("g.game_name", cursor.command)
        self.assertIn("f.format_name", cursor.command)
        self.assertEqual(cursor.parameters, [10])
        self.assertNotIn("{", cursor.command)

    async def test_offender_query_filters_selected_game_and_format(self):
        result, cursor, _ = await self.run_query(
            ban_word_data.GetOffenders,
            SimpleNamespace(id=20),
            SimpleNamespace(id=30),
            SimpleNamespace(discord_id=10),
        )

        self.assertEqual(result, [])
        self.assertIn("e.game_id = %s", cursor.command)
        self.assertIn("e.format_id = %s", cursor.command)
        self.assertEqual(cursor.parameters, [10, 20, 30])


if __name__ == "__main__":
    unittest.main()
