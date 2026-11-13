import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from psycopg.errors import UniqueViolation
from services.update_player_names_service import UpdatePlayerNames


class UpdatePlayerNamesServiceTests(unittest.IsolatedAsyncioTestCase):
    def arguments(self):
        return (
            SimpleNamespace(discord_id=10),
            SimpleNamespace(id=20),
            SimpleNamespace(id=30),
            "Old Name",
            "New Name",
        )

    async def test_updates_all_three_tables_in_order(self):
        calls = []

        async def update_standings(*args):
            calls.append("standings")
            return 1

        async def update_pairings(*args):
            calls.append("pairings")
            return 2

        async def update_archetypes(*args):
            calls.append("archetypes")
            return 3

        with (
            patch(
                "services.update_player_names_service.UpdatePlayerNamesInStandings",
                new=AsyncMock(side_effect=update_standings),
            ),
            patch(
                "services.update_player_names_service.UpdatePlayerNamesInPairings",
                new=AsyncMock(side_effect=update_pairings),
            ),
            patch(
                "services.update_player_names_service.UpdatePlayerNameInArchetypes",
                new=AsyncMock(side_effect=update_archetypes),
            ),
        ):
            await UpdatePlayerNames(*self.arguments())

        self.assertEqual(calls, ["standings", "pairings", "archetypes"])

    async def test_no_matching_standings_or_pairings_stops_before_archetypes(self):
        with (
            patch(
                "services.update_player_names_service.UpdatePlayerNamesInStandings",
                new=AsyncMock(return_value=0),
            ),
            patch(
                "services.update_player_names_service.UpdatePlayerNamesInPairings",
                new=AsyncMock(return_value=0),
            ),
            patch(
                "services.update_player_names_service.UpdatePlayerNameInArchetypes",
                new=AsyncMock(),
            ) as update_archetypes,
        ):
            with self.assertRaises(KnownError):
                await UpdatePlayerNames(*self.arguments())

        update_archetypes.assert_not_awaited()

    async def test_unique_pairings_conflict_becomes_user_facing_error(self):
        with (
            patch(
                "services.update_player_names_service.UpdatePlayerNamesInStandings",
                new=AsyncMock(return_value=1),
            ),
            patch(
                "services.update_player_names_service.UpdatePlayerNamesInPairings",
                new=AsyncMock(side_effect=UniqueViolation("duplicate player")),
            ),
            patch(
                "services.update_player_names_service.UpdatePlayerNameInArchetypes",
                new=AsyncMock(),
            ) as update_archetypes,
        ):
            with self.assertRaisesRegex(KnownError, "in pairings"):
                await UpdatePlayerNames(*self.arguments())

        update_archetypes.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
