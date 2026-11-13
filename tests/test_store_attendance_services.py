import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services import store_attendance_services as service


class StoreAttendanceServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.date_start = date(2026, 1, 1)
        self.date_end = date(2026, 1, 7)
        self.rows = [(self.date_start, "Weekly Event", 12)]

    async def test_store_context_builds_store_report(self):
        store = SimpleNamespace(store_name="Example Store")
        game = SimpleNamespace(game_name="Magic")
        format = SimpleNamespace(format_name="standard")
        objects = SimpleNamespace(
            store=store, hub=None, region=None, game=game, format=format
        )

        with (
            patch.object(
                service,
                "BuildDateRange",
                return_value=(self.date_start, self.date_end),
            ),
            patch.object(
                service,
                "FormatDateRange",
                return_value=("01/01", "01/07"),
            ),
            patch.object(
                service, "GetStoreAttendance", new=AsyncMock(return_value=self.rows)
            ) as get_attendance,
        ):
            report = await service.GetAttendance(objects, "", "")

        get_attendance.assert_awaited_once_with(
            store, game, format, self.date_start, self.date_end
        )
        self.assertEqual(
            report.title, "Standard attendance from 01/01 to 01/07"
        )
        self.assertEqual(report.headers, ["Date", "Event Name", "Players"])
        self.assertEqual(report.data, self.rows)

    async def test_hub_context_includes_store_and_format_columns(self):
        hub = SimpleNamespace(discord_id=20)
        region = SimpleNamespace(id=3)
        game = SimpleNamespace(id=1)
        objects = SimpleNamespace(
            store=None, hub=hub, region=region, game=game, format=None
        )

        with (
            patch.object(
                service,
                "BuildDateRange",
                return_value=(self.date_start, self.date_end),
            ),
            patch.object(
                service,
                "FormatDateRange",
                return_value=("01/01", "01/07"),
            ),
            patch.object(
                service, "GetHubAttendance", new=AsyncMock(return_value=self.rows)
            ) as get_attendance,
        ):
            report = await service.GetAttendance(objects, "", "")

        get_attendance.assert_awaited_once_with(
            hub, region, game, None, self.date_start, self.date_end
        )
        self.assertEqual(report.title, "Attendance from 01/01 to 01/07")
        self.assertEqual(
            report.headers, ["Date", "Store", "Format", "Event Name", "Players"]
        )
        self.assertEqual(report.data, self.rows)

    async def test_missing_scope_is_rejected(self):
        with self.assertRaisesRegex(KnownError, "No store, hub, game, or region"):
            await service.GetAttendance(None, "", "")


if __name__ == "__main__":
    unittest.main()
