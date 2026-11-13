from custom_errors import KnownError
from tuple_conversions import Event
from discord import Embed, app_commands, Interaction
from discord.ext import commands
from application.decklist_presentation import build_decklist_presentations
from data.event_decklists_data import GetDecks, GetDecklists
from views.pagination_view import PaginationView


async def OneEventDecklists(interaction: Interaction, event: Event) -> None:
    decks = await GetDecks(event)
    if len(decks) == 0:
        raise KnownError("No decks found")

    decklists = await GetDecklists(event)
    presentations = build_decklist_presentations(decks, decklists)
    decklist_output = []
    for presentation in presentations:
        embed = Embed(title=presentation.title, description=presentation.description)
        embed.add_field(
            name="Deck link", value=presentation.link,
            inline=False,
        )
        decklist_output.append(embed)

    if len(decklist_output) < 1:
        raise KnownError("No decklists found for this event")

    view = PaginationView(decklist_output)
    initial_embed = decklist_output[0]
    initial_embed.set_footer(text=f"Page 1 of {len(decklist_output)}")
    await interaction.followup.send(embed=initial_embed, view=view, ephemeral=True)
