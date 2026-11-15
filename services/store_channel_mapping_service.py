import logging

from discord import CategoryChannel, Guild

from custom_errors import KnownError
from data.formats_data import AddFormatMap, GetFormatsByGameId
from data.games_data import AddGameMap
from services.game_mapper_services import GetGameOptions
from tuple_conversions import Format, Game

logger = logging.getLogger(__name__)


def MatchGame(category_name: str, games: list[Game]) -> Game | None:
    """Match a category name to a game."""
    for game in games:
        if game.game_name.lower() in category_name.lower():
            return game
    return None


def MatchFormat(channel_name: str, formats: list[Format]) -> Format | None:
    """Match a channel name to a format."""
    for format in formats:
        logger.debug(
            "Checking format %s against channel %s",
            format.format_name.lower(),
            channel_name.lower(),
        )
        if format.format_name.lower() in channel_name.lower():
            return format
    return None


async def _map_category_and_channels(
    guild_id: int,
    category: CategoryChannel,
    games: list[Game],
) -> tuple[list[str], bool]:
    output: list[str] = []
    mapping = False
    game = MatchGame(category.name, games)
    if game is None:
        return output, mapping

    if await AddGameMap(guild_id, game.id, category.id):
        mapping = True
        output.append(
            f"Game: {game.game_name.title()}, Category: {category.name} ({category.id})"
        )

    formats = await GetFormatsByGameId(game)
    if formats:
        for channel in category.channels:
            format = MatchFormat(channel.name, formats)
            if format is None:
                continue

            if await AddFormatMap(guild_id, format.id, channel.id):
                mapping = True
                output.append(
                    f"Format: {format.format_name.title()}, "
                    f"Channel: {channel.name} ({channel.id})"
                )

    return output, mapping


async def MapCategoriesAndChannels(guild: Guild) -> tuple[list[str], bool]:
    """Automatically map matching Discord categories and channels."""
    try:
        output: list[str] = []
        mapping = False
        games = await GetGameOptions()
        if games is None:
            raise KnownError("No games found to automap")

        for category in guild.categories:
            category_output, category_mapped = await _map_category_and_channels(
                guild.id, category, games
            )
            output.extend(category_output)
            mapping = mapping or category_mapped

        return output, mapping
    except Exception:
        logger.exception(
            "Unable to automap categories and channels for guild %s", guild.id
        )
        return [
            "Automapping failed; please map categories and channels manually."
        ], False
