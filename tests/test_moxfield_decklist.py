import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from api_calls import moxfield_decklist
from custom_errors import KnownError


class MoxfieldDeckIdTests(unittest.TestCase):
    def test_accepts_bare_deck_id(self):
        deck_id = moxfield_decklist.GetMoxfieldDeckId(
            "5KcCmfk36EmNMH2KXRxnSw"
        )

        self.assertEqual(deck_id, "5KcCmfk36EmNMH2KXRxnSw")

    def test_extracts_id_from_www_url_with_query_and_trailing_slash(self):
        deck_id = moxfield_decklist.GetMoxfieldDeckId(
            "https://www.moxfield.com/decks/abc_123-X/?utm_source=test"
        )

        self.assertEqual(deck_id, "abc_123-X")

    def test_rejects_non_moxfield_urls(self):
        with self.assertRaises(KnownError):
            moxfield_decklist.GetMoxfieldDeckId(
                "https://example.com/decks/abc123"
            )


class GetMoxfieldArchetypeTests(unittest.IsolatedAsyncioTestCase):
    async def test_http_error_message_does_not_expose_upstream_details(self):
        response = SimpleNamespace(
            raise_for_status=Mock(
                side_effect=moxfield_decklist.requests.exceptions.HTTPError(
                    "private upstream response"
                )
            )
        )

        with patch.object(
            moxfield_decklist.requests, "get", return_value=response
        ):
            with self.assertRaisesRegex(
                KnownError, "Unable to fetch the decklist"
            ) as raised:
                await moxfield_decklist.GetMoxfieldArchetype(
                    "abc123",
                    SimpleNamespace(id=5),
                    SimpleNamespace(format_name="Standard"),
                    "Player One",
                )

        self.assertNotIn("private upstream response", str(raised.exception))

    async def test_bare_deck_id_creates_canonical_link(self):
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"mainboard": {}, "sideboard": {}},
        )
        with (
            patch.object(moxfield_decklist.requests, "get", return_value=response) as get,
            patch.object(
                moxfield_decklist, "AddDeck", new=AsyncMock(return_value=10)
            ) as add_deck,
            patch.object(moxfield_decklist, "AddCards", new=AsyncMock()),
            patch.object(
                moxfield_decklist,
                "SelectArchetype",
                new=AsyncMock(return_value="Control"),
            ),
        ):
            await moxfield_decklist.GetMoxfieldArchetype(
                "5KcCmfk36EmNMH2KXRxnSw",
                SimpleNamespace(id=5),
                SimpleNamespace(format_name="Standard"),
                "Player One",
            )

        get.assert_called_once()
        self.assertEqual(
            get.call_args.args[0],
            "https://api2.moxfield.com/v2/decks/all/5KcCmfk36EmNMH2KXRxnSw",
        )
        add_deck.assert_awaited_once_with(
            "Player One",
            5,
            "https://moxfield.com/decks/5KcCmfk36EmNMH2KXRxnSw",
        )

    async def test_saves_canonical_deck_link_with_imported_deck(self):
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"mainboard": {}, "sideboard": {}},
        )
        with (
            patch.object(moxfield_decklist.requests, "get", return_value=response),
            patch.object(
                moxfield_decklist, "AddDeck", new=AsyncMock(return_value=10)
            ) as add_deck,
            patch.object(moxfield_decklist, "AddCards", new=AsyncMock()),
            patch.object(
                moxfield_decklist,
                "SelectArchetype",
                new=AsyncMock(return_value="Control"),
            ),
        ):
            result = await moxfield_decklist.GetMoxfieldArchetype(
                "https://www.moxfield.com/decks/abc123?source=discord",
                SimpleNamespace(id=5),
                SimpleNamespace(format_name="Standard"),
                "Player One",
            )

        self.assertEqual(result, "Control")
        add_deck.assert_awaited_once_with(
            "Player One", 5, "https://moxfield.com/decks/abc123"
        )

    async def test_missing_deck_row_becomes_user_facing_error(self):
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"mainboard": {}, "sideboard": {}},
        )
        with (
            patch.object(moxfield_decklist.requests, "get", return_value=response),
            patch.object(
                moxfield_decklist, "AddDeck", new=AsyncMock(return_value=None)
            ),
            patch.object(moxfield_decklist, "AddCards", new=AsyncMock()) as add_cards,
        ):
            with self.assertRaisesRegex(KnownError, "Unable to add new deck"):
                await moxfield_decklist.GetMoxfieldArchetype(
                    "abc123",
                    SimpleNamespace(id=5),
                    SimpleNamespace(format_name="Standard"),
                    "Player One",
                )

        add_cards.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
