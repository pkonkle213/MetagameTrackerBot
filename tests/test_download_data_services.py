import csv
import io
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services import download_data_services
from services.download_file_service import ConvertRowsToFile, DownloadReport


class DownloadDataServiceTests(unittest.TestCase):
    def test_csv_export_quotes_delimiters_quotes_and_newlines(self):
        file = ConvertRowsToFile(
            [
                (
                    "Player, One",
                    'Played "Control"',
                    "line one\nline two",
                )
            ],
            DownloadReport(
                "player-data", ("PLAYER_NAME", "ARCHETYPE", "NOTES")
            ),
        )

        with file.fp:
            rows = list(csv.reader(io.StringIO(file.fp.getvalue().decode("utf-8"))))

        self.assertEqual(
            rows,
            [
                ["PLAYER_NAME", "ARCHETYPE", "NOTES"],
                ["Player, One", 'Played "Control"', "line one\nline two"],
            ],
        )
        self.assertEqual(file.filename, "player-data.csv")


class DownloadDataServiceAsyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_player_download_receives_context_and_user_id_explicitly(self):
        store = SimpleNamespace(store_name="Example Store", discord_name="Example")
        game = SimpleNamespace(id=1)
        format = SimpleNamespace(id=2)
        objects = SimpleNamespace(store=store, game=game, format=format)
        start = date(2026, 1, 1)
        end = date(2026, 1, 7)

        with (
            patch.object(
                download_data_services, "BuildDateRange", return_value=(start, end)
            ),
            patch.object(
                download_data_services,
                "GetPlayerStandingData",
                new=AsyncMock(return_value=[]),
            ) as get_standings,
            patch.object(
                download_data_services,
                "GetPlayerPairingData",
                new=AsyncMock(return_value=[]),
            ) as get_pairings,
            patch(
                "services.date_functions.GetToday",
                return_value=date(2026, 6, 1),
            ),
        ):
            message, files = await download_data_services.GetPlayerData(
                objects, 88, "01/01/2026", "01/07/2026"
            )

        get_standings.assert_awaited_once_with(
            store, game, format, start, end, 88
        )
        get_pairings.assert_awaited_once_with(
            store, game, format, start, end, 88
        )
        self.assertIn("Example Store between 01/01 and 01/07", message)
        self.assertEqual(files, [])


if __name__ == "__main__":
    unittest.main()
