import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.event_decklists_data import GetDecklists, GetDecks
from tuple_conversions import Card, Deck


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters):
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


class EventDecklistRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, rows):
        connection = FakeConnection(rows)
        event = SimpleNamespace(id=81)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await query(event)
        return result, connection.fake_cursor

    async def test_get_decks_returns_rows_with_saved_links(self):
        deck = Deck(
            15,
            "Control",
            3,
            1,
            0,
            "https://moxfield.com/decks/example",
        )

        result, cursor = await self.run_query(GetDecks, [deck])

        self.assertEqual(result, [deck])
        self.assertEqual(cursor.parameters, [81])
        self.assertIn("d.link", cursor.command)
        self.assertIn("decks_view", cursor.command)

    async def test_get_decklists_returns_card_rows_for_event(self):
        card = Card(15, 2, "Island", True)

        result, cursor = await self.run_query(GetDecklists, [card])

        self.assertEqual(result, [card])
        self.assertEqual(cursor.parameters, [81])
        self.assertIn("FROM\n            decklists", cursor.command)
        self.assertIn("ORDER BY", cursor.command)


if __name__ == "__main__":
    unittest.main()
