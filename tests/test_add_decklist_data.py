import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from data.add_decklist_data import (
    AddCards,
    AddDeck,
    ConvertInputToPostgresArray,
    SelectArchetype,
)


class FakeCursor:
    def __init__(self, one=None):
        self.one = one
        self.command = None
        self.parameters = None
        self.executemany_rows = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.command = command
        self.parameters = parameters

    async def executemany(self, command, rows):
        self.command = command
        self.executemany_rows = rows

    async def fetchone(self):
        return self.one


class FakeConnection:
    def __init__(self, one=None):
        self.fake_cursor = FakeCursor(one)
        self.commit_count = 0

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class AddDecklistRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, one=None):
        connection = FakeConnection(one)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)
        connect.assert_awaited_once()
        return result, connection

    async def test_add_deck_keeps_parameterized_insert_and_missing_row_error(self):
        result, connection = await self.run_query(
            AddDeck, "Player", 81, "https://moxfield.com/decks/example", one=12
        )
        self.assertEqual(result, 12)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [81, "Player", "https://moxfield.com/decks/example"],
        )

        with self.assertRaisesRegex(KnownError, "Unable to add new deck"):
            await self.run_query(AddDeck, "Player", 81)

    async def test_add_cards_bulk_inserts_and_commits(self):
        cards = [
            SimpleNamespace(quantity=4, card_name="Forest", is_mainboard=True),
            SimpleNamespace(quantity=2, card_name="Sideboard Card", is_mainboard=False),
        ]
        result, connection = await self.run_query(AddCards, 12, cards)

        self.assertEqual(result, 2)
        self.assertEqual(connection.commit_count, 1)
        self.assertEqual(
            connection.fake_cursor.executemany_rows,
            [
                (12, 4, "Forest", True),
                (12, 2, "Sideboard Card", False),
            ],
        )

    async def test_array_conversion_keeps_only_mainboard_cards_and_escapes_quotes(self):
        cards = [
            SimpleNamespace(card_name="Forest", is_mainboard=True),
            SimpleNamespace(card_name="Bob's Spell", is_mainboard=True),
            SimpleNamespace(card_name="Sideboard Card", is_mainboard=False),
        ]

        self.assertEqual(
            ConvertInputToPostgresArray(cards),
            "'Forest',\n'Bob''s Spell'",
        )

    async def test_select_archetype_passes_format_and_deck_array(self):
        cards = [SimpleNamespace(card_name="Forest", is_mainboard=True)]
        result, connection = await self.run_query(
            SelectArchetype,
            cards,
            SimpleNamespace(id=4),
            one=("Midrange",),
        )

        self.assertEqual(result, "Midrange")
        self.assertEqual(connection.fake_cursor.parameters, [4, "'Forest'"])

        result, _ = await self.run_query(
            SelectArchetype,
            cards,
            SimpleNamespace(id=4),
        )
        self.assertEqual(result, "Other")


if __name__ == "__main__":
    unittest.main()
