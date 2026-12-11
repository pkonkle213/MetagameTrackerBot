from data.player_name_data import GetUserName
from discord import Interaction, Member
from custom_errors import KnownError
from data.get_user_info_data import (
    GetLastArchetype,
    GetWinPercentage,
    GetMostPlayed,
    GetAttendanceRate,
)
from tuple_conversions import (
    Format,
    Game,
    Store,
    UserData,
    LastArchetype,
    TopDeck,
    InteractionObjects,
    Hub,
)


async def GetUserData(objects: InteractionObjects, member: Member) -> UserData:
    """Gets the player name, win percent, last played, and top decks for a user"""

    if not objects.store or not objects.hub:
        raise KnownError("Unable to find a matching store or hub")

    if objects.store:
        discord_id = objects.store.discord_id
    if objects.hub:
        discord_id = objects.hub.discord_id
    player_name = await GetUserName(member.id)
    player_name = player_name.title()

    win_percent = await GetWinPercentage(
        member.id, discord_id, objects.game, objects.format
    )

    attendance_rate = await GetAttendanceRate(member.id, discord_id, objects.game, objects.format)

    last_played = await GetLastArchetype(member.id, discord_id, objects.game, objects.format)

    top_decks = await GetMostPlayed(member.id, discord_id, objects.game, objects.format)

    data = UserData(player_name, win_percent, attendance_rate, last_played, top_decks)
    return data
