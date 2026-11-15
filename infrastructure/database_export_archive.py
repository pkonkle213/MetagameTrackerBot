import csv
import io
import json
import re
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from discord import File


# Keep each ZIP comfortably below Discord's standard upload limit, even when
# CSV data does not compress well.
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 8 * 1024 * 1024


def _csv_value(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return f"\\x{value.hex()}"
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, default=str)
    isoformat = getattr(value, "isoformat", None)
    if callable(isoformat):
        return isoformat()
    return str(value)


def csv_record(values: tuple[object, ...] | list[object]) -> bytes:
    output = io.StringIO(newline="")
    csv.writer(output, lineterminator="\n").writerow(
        [_csv_value(value) for value in values]
    )
    return output.getvalue().encode("utf-8")


class ArchiveBuilder:
    """Build small, independent ZIP files without buffering whole tables."""

    def __init__(self, directory: str):
        self.directory = directory
        self.archive_paths: list[str] = []
        self._archive: zipfile.ZipFile | None = None
        self._archive_uncompressed_bytes = 0
        self._member = None
        self._table_index = 0
        self._table_name = ""
        self._header = b""
        self._table_part = 0

    def _start_archive(self) -> None:
        path = (
            Path(self.directory)
            / f"database_export_{len(self.archive_paths) + 1:04}.zip"
        )
        self._archive = zipfile.ZipFile(
            path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        )
        self._archive_uncompressed_bytes = 0

    def _finish_member(self) -> None:
        if self._member is not None:
            self._member.close()
            self._member = None

    def _finish_archive(self) -> None:
        self._finish_member()
        if self._archive is not None:
            path = self._archive.filename
            self._archive.close()
            self._archive = None
            self.archive_paths.append(str(path))

    def _safe_table_name(self) -> str:
        safe_name = re.sub(r"[^\w.-]+", "_", self._table_name, flags=re.UNICODE)
        return safe_name.strip("._")[:80] or f"table_{self._table_index}"

    def _start_table_part(self) -> None:
        if len(self._header) > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
            raise RuntimeError(
                f"Column names for table {self._table_name!r} exceed the export part size limit."
            )
        if (
            self._archive is None
            or self._archive_uncompressed_bytes + len(self._header)
            > MAX_ARCHIVE_UNCOMPRESSED_BYTES
        ):
            self._finish_archive()
            self._start_archive()

        self._table_part += 1
        member_name = (
            f"{self._table_index:04}_{self._safe_table_name()}"
            f"_part_{self._table_part:04}.csv"
        )
        self._member = self._archive.open(member_name, mode="w")
        self._member.write(self._header)
        self._archive_uncompressed_bytes += len(self._header)

    def start_table(self, table_index: int, table_name: str, columns: list[str]) -> None:
        self._finish_member()
        self._table_index = table_index
        self._table_name = table_name
        self._header = csv_record(columns)
        self._table_part = 0
        self._start_table_part()

    def write_row(self, row: tuple[object, ...]) -> None:
        record = csv_record(row)
        if len(record) + len(self._header) > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
            raise RuntimeError(
                f"A row in table {self._table_name!r} exceeds the export part size limit."
            )
        if self._archive_uncompressed_bytes + len(record) > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
            self._finish_member()
            self._finish_archive()
            self._start_table_part()

        self._member.write(record)
        self._archive_uncompressed_bytes += len(record)

    def finish_table(self) -> None:
        self._finish_member()

    def finish(self) -> list[str]:
        self._finish_archive()
        return self.archive_paths

    def abort(self) -> None:
        try:
            self._finish_archive()
        except Exception:
            pass


class DatabaseExport:
    """Own generated temporary files until Discord finishes uploading them."""

    def __init__(self, directory: TemporaryDirectory[str], archive_paths: list[str]):
        self._directory = directory
        self.files: list[File] = []
        try:
            for path in archive_paths:
                self.files.append(File(fp=path, filename=Path(path).name))
        except Exception:
            self.close()
            raise

    def __enter__(self) -> "DatabaseExport":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def close(self) -> None:
        for file in self.files:
            file.close()
        self._directory.cleanup()
