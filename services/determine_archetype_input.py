from input_modals.submit_archetype_general_modal import SubmitArchetypeModal
from input_modals.submit_archetype_magic_limited_modal import (
    MagicLimitedSubmitArchetypeModal,
)
from input_modals.submit_archetype_lorcana_modal import LorcanaSubmitArchetypeModal
from tuple_conversions import Event, Game, Format, Store, GameEnum, Hub
from discord import Interaction
from discord.ext import commands
from discord.ui import Modal


def _build_archetype_modal(
    bot: commands.Bot,
    user_id: int,
    events: list[Event],
    store: Store | None,
    hub: Hub | None,
    game: Game,
    format: Format,
    player_name: str,
    player_archetypes: list[str],
    is_submitter: bool,
) -> Modal:
    if game.id == GameEnum.Magic.value and format.is_limited:
        return MagicLimitedSubmitArchetypeModal(
            bot,
            store,
            hub,
            game,
            format,
            user_id,
            events,
            player_name,
            is_submitter,
        )
    if game.id == GameEnum.Lorcana.value:
        return LorcanaSubmitArchetypeModal(
            bot,
            store,
            hub,
            game,
            format,
            events,
            player_name,
            player_archetypes,
            is_submitter,
        )
    return SubmitArchetypeModal(
        bot,
        store,
        hub,
        game,
        format,
        events,
        player_name,
        player_archetypes,
        is_submitter,
    )


async def GetArchetypeModal(
    bot: commands.Bot,
    user_id: int,
    events: list[Event],
    interaction: Interaction,
    store: Store | None,
    hub: Hub | None,
    game: Game,
    format: Format,
    player_name: str,
    player_archetypes: list[str],
    is_submitter: bool,
) -> None:
    """Determines which modal to use based on the game and format"""
    modal = _build_archetype_modal(
        bot,
        user_id,
        events,
        store,
        hub,
        game,
        format,
        player_name,
        player_archetypes,
        is_submitter,
    )
    await interaction.response.send_modal(modal)
    await modal.wait()
