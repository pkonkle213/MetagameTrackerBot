import csv
from io import BytesIO, StringIO
from typing import Any

from discord import File


def ConvertRowsToFile(
    data: list[Any], filename: str, header: list[str]
) -> File:
    """Serialize tabular rows into a downloadable CSV file."""
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(data)
    content = output.getvalue().encode("utf-8")
    return File(BytesIO(content), filename=f"{filename}.csv")
