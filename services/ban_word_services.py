from tuple_conversions import (
    Format,
    Game,
    InteractionObjects,
    OutputToBuild,
    Store,
)
from custom_errors import KnownError
from data.ban_word_data import (
    AddWord,
    GetWord,
    MatchDisabledArchetypes,
    DisableMatchingWords,
    AddBadWordBridge,
    CheckStoreBannedWords,
    GetOffenders,
)


async def AddBadWord(store: Store, bad_word: str) -> None:
    word = await GetWord(bad_word)
    if not word:
        word = await AddWord(bad_word)
    if not word:
        raise KnownError("Unable to add word")

    discord_id = store.discord_id
    if not discord_id:
        raise KnownError("Only able to ban words from stores")

    bridge_check = await AddBadWordBridge(discord_id, word.id)
    if not bridge_check:
        raise KnownError("Unable to ban the word for this store")

    await DisableMatchingWords(discord_id, bad_word.upper())


async def ContainsBadWord(discord_id: int, archetype: str) -> bool:
    return await CheckStoreBannedWords(discord_id, archetype)


async def CanSubmitArchetypes(discord_id: int, user_id: int) -> bool:
    offenses = await MatchDisabledArchetypes(discord_id, user_id)
    return offenses < 3


async def Offenders(
    game: Game | None,
    format: Format | None,
    store: Store,
) -> OutputToBuild:
    offenders = await GetOffenders(game, format, store)
    headers = [
        "Date Submitted",
        "Submitter",
        "Submitter ID",
        "Event Date",
    ]
    if game is None:
        headers.append("Game")
    if format is None:
        headers.append("Format")
    headers.extend(["Player Name", "Archetype Played"])
    title = "Those who have been flagged for bad words/phrases"
    return OutputToBuild(title, headers, offenders)
