import csv
import io
import unittest

from services.download_data_services import ConvertRowsToFile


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
            "player-data",
            ["PLAYER_NAME", "ARCHETYPE", "NOTES"],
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


if __name__ == "__main__":
    unittest.main()
