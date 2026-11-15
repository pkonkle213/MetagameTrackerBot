import csv
import tempfile
import unittest
import zipfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.database_commands_data import (
    DatabaseCommandsDownload,
    _ArchiveBuilder,
    _csv_record,
)


class DatabaseExportArchiveTests(unittest.TestCase):
    def test_splits_large_tables_into_readable_bounded_archives(self):
        with tempfile.TemporaryDirectory() as directory:
            builder = _ArchiveBuilder(directory)
            with patch(
                "infrastructure.database_export_archive.MAX_ARCHIVE_UNCOMPRESSED_BYTES",
                48,
            ):
                builder.start_table(1, "orders", ["id", "description"])
                builder.write_row((1, "a" * 20))
                builder.write_row((2, "b" * 20))
                builder.write_row((3, "c" * 20))
                builder.finish_table()
                archive_paths = builder.finish()

            self.assertGreater(len(archive_paths), 1)
            exported_rows = []
            for archive_path in archive_paths:
                with zipfile.ZipFile(archive_path) as archive:
                    self.assertLessEqual(
                        sum(member.file_size for member in archive.infolist()), 48
                    )
                    self.assertEqual(len(archive.namelist()), 1)
                    with archive.open(archive.namelist()[0]) as csv_file:
                        exported_rows.extend(
                            csv.reader(line.decode("utf-8") for line in csv_file)
                        )

            self.assertEqual(
                exported_rows,
                [
                    ["id", "description"],
                    ["1", "a" * 20],
                    ["id", "description"],
                    ["2", "b" * 20],
                    ["id", "description"],
                    ["3", "c" * 20],
                ],
            )

    def test_csv_values_preserve_json_and_escape_csv_fields(self):
        record = _csv_record(({"active": True}, "line one\nline two", None))
        self.assertEqual(
            list(csv.reader([record.decode("utf-8")])),
            [['{"active": true}', "line one\nline two", ""]],
        )

    def test_oversized_row_fails_instead_of_creating_an_oversized_part(self):
        with tempfile.TemporaryDirectory() as directory:
            builder = _ArchiveBuilder(directory)
            with patch(
                "infrastructure.database_export_archive.MAX_ARCHIVE_UNCOMPRESSED_BYTES",
                24,
            ):
                builder.start_table(1, "orders", ["id", "description"])
                with self.assertRaisesRegex(RuntimeError, "exceeds the export part size"):
                    builder.write_row((1, "x" * 30))
                builder.abort()


class FakeCursor:
    def __init__(self, rows=(), description=()):
        self.rows = rows
        self.description = description
        self.itersize = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.command = command

    async def fetchall(self):
        return self.rows

    def __aiter__(self):
        async def iterate_rows():
            for row in self.rows:
                yield row

        return iterate_rows()


class FakeConnection:
    def __init__(self):
        self.catalog_cursor = FakeCursor(rows=[("orders",)])
        self.table_cursor = FakeCursor(
            rows=[(1, "first"), (2, "second")],
            description=[
                SimpleNamespace(name="id"),
                SimpleNamespace(name="name"),
            ],
        )

    def cursor(self, name=None):
        return self.table_cursor if name else self.catalog_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class DatabaseCommandsDownloadTests(unittest.IsolatedAsyncioTestCase):
    async def test_streams_public_table_into_downloadable_archive(self):
        connection = FakeConnection()
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            export = await DatabaseCommandsDownload()

        connect.assert_awaited_once()
        with export:
            self.assertEqual(len(export.files), 1)
            with zipfile.ZipFile(export.files[0].fp) as archive:
                with archive.open(archive.namelist()[0]) as csv_file:
                    rows = [
                        line.decode("utf-8").strip()
                        for line in csv_file.readlines()
                    ]

        self.assertEqual(rows, ["id,name", "1,first", "2,second"])


if __name__ == "__main__":
    unittest.main()
