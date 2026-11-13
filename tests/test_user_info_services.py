import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services import user_info_services as service
from tuple_conversions import LastArchetype, TopDeck, UserData


class UserInfoServiceTests(unittest.IsolatedAsyncioTestCase):
    def make_inputs(self):
        objects = SimpleNamespace(store=object(), game=object(), format=object())
        member = SimpleNamespace(id=17)
        return objects, member

    async def test_combines_user_info_data(self):
        objects, member = self.make_inputs()
        last_played = LastArchetype(date(2026, 11, 1), "Control")
        top_decks = [TopDeck("Control", 60.0, 50.0)]

        with (
            patch.object(service, "GetPlayerName", new=AsyncMock(return_value="Player")),
            patch.object(service, "GetWinPercentage", new=AsyncMock(return_value=60.0)),
            patch.object(service, "GetAttendanceRate", new=AsyncMock(return_value=75.0)),
            patch.object(service, "GetLastArchetype", new=AsyncMock(return_value=last_played)),
            patch.object(service, "GetMostPlayed", new=AsyncMock(return_value=top_decks)),
        ):
            result = await service.GetUserData(objects, member)

        self.assertEqual(
            result,
            UserData("Player", 60.0, 75.0, last_played, top_decks),
        )

    async def test_missing_win_percentage_is_reported_by_service(self):
        objects, member = self.make_inputs()

        with (
            patch.object(service, "GetPlayerName", new=AsyncMock(return_value="Player")),
            patch.object(service, "GetWinPercentage", new=AsyncMock(return_value=None)),
            patch.object(service, "GetAttendanceRate", new=AsyncMock(return_value=0.0)),
            self.assertRaisesRegex(
                KnownError, "This person has not played any games in this format"
            ),
        ):
            await service.GetUserData(objects, member)

    async def test_missing_last_archetype_is_reported_by_service(self):
        objects, member = self.make_inputs()

        with (
            patch.object(service, "GetPlayerName", new=AsyncMock(return_value="Player")),
            patch.object(service, "GetWinPercentage", new=AsyncMock(return_value=60.0)),
            patch.object(service, "GetAttendanceRate", new=AsyncMock(return_value=0.0)),
            patch.object(service, "GetLastArchetype", new=AsyncMock(return_value=None)),
            self.assertRaisesRegex(
                KnownError, "This person has not played any games in this format"
            ),
        ):
            await service.GetUserData(objects, member)

    async def test_empty_top_decks_are_reported_by_service(self):
        objects, member = self.make_inputs()

        with (
            patch.object(service, "GetPlayerName", new=AsyncMock(return_value="Player")),
            patch.object(service, "GetWinPercentage", new=AsyncMock(return_value=60.0)),
            patch.object(service, "GetAttendanceRate", new=AsyncMock(return_value=0.0)),
            patch.object(
                service,
                "GetLastArchetype",
                new=AsyncMock(return_value=LastArchetype(date(2026, 11, 1), "Control")),
            ),
            patch.object(service, "GetMostPlayed", new=AsyncMock(return_value=[])),
            self.assertRaisesRegex(
                KnownError, "This person has not played any games in this format"
            ),
        ):
            await service.GetUserData(objects, member)


if __name__ == "__main__":
    unittest.main()
