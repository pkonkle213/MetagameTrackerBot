from datetime import datetime

import pytz

from services.date_functions import GetToday
from tuple_conversions import Format, Game, Store


def BuildFilePath(
    store: Store, game: Game, format: Format, prev_filename: str = ""
) -> str:
    """Build the App Storage path for a submitted source file."""
    timezone = pytz.timezone("US/Eastern")
    timestamp = datetime.now(timezone).strftime("%Y%m%d_%H%M%S")
    file_name = f"{timestamp}_{prev_filename}"

    store_name = store.store_name if store.store_name else store.discord_name
    store_folder = f"{store.discord_id} - {store_name}"

    game_name = game.game_name
    format_name = format.format_name
    today = GetToday()
    year = str(today.year)
    month = f"{today.month:02d}"
    day = f"{today.day:02d}"

    return "/".join(
        [store_folder, game_name, format_name, year, month, day, file_name]
    )
