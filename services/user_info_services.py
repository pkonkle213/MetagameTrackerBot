from data.player_name_data import GetUserName
from discord import Member
from custom_errors import KnownError
from data.get_user_info_data import (
    GetLastArchetype,
    GetWinPercentage,
    GetMostPlayed,
    GetAttendanceRate,
)
from tuple_conversions import (
    InteractionObjects,
    UserData,
)


async def GetUserData(objects: InteractionObjects, member: Member) -> UserData:
    """Gets the player name, win percent, last played, and top decks for a user"""
    if not objects.store or not objects.game or not objects.format:
        raise KnownError("Unable to get store, game, or format")

    player_name = await GetPlayerName(member.id)

    win_percent = await GetWinPercentage(
        member.id, objects.store, objects.game, objects.format
    )
    if win_percent is None:
        raise KnownError("This person has not played any games in this format")

    attendance_rate = await GetAttendanceRate(
        member.id, objects.store, objects.game, objects.format
    )

    last_played = await GetLastArchetype(
        member.id, objects.store, objects.game, objects.format
    )
    if last_played is None:
        raise KnownError("This person has not played any games in this format")

    top_decks = await GetMostPlayed(
        member.id, objects.store, objects.game, objects.format
    )
    if not top_decks:
        raise KnownError("This person has not played any games in this format")

    data = UserData(player_name, win_percent, attendance_rate, last_played, top_decks)
    return data


async def GetPlayerName(member_id: int) -> str:
    """Gets the player name for the user in this discord"""
    player_name = await GetUserName(member_id)
    if player_name is None:
        raise KnownError("This person has not claimed any data")
    return player_name.title()
