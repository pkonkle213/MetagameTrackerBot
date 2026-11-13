from output_builder import BuildTableOutput
from tuple_conversions import InteractionObjects
from checks import isMTStore, isMTSubmitter
from discord import Interaction, Member, Guild
from data.commands_data import (
    CommandAccessContext,
    GetHereCommands,
    GetUserCommands,
)
from services.command_error_service import KnownError
import timedposts.automated_paid_users as apu


async def GetCommandsHere(
    objects: InteractionObjects, guild: Guild, user: Member
) -> list[str]:
    context = CommandAccessContext(
        is_store=bool(objects.store),
        is_hub=bool(objects.hub),
        has_game=bool(objects.game),
        has_format=bool(objects.format),
        user_is_submitter=isMTSubmitter(guild, user),
        user_is_store=isMTStore(guild, user),
        user_is_paid=apu.IsPaidUser(user.id),
        store_is_paid=apu.IsPaidStore(guild.id),
        hub_is_paid=apu.IsPaidHub(guild.id),
    )
    commands = await GetHereCommands(context)
    if not commands:
        raise KnownError("No commands found for this channel")
    output = BuildTableOutput(
        "Commands in this channel", ["Name", "Requirement"], commands
    )
    return output


async def GetCommandsUser(
    objects: InteractionObjects, discord: Guild, user: Member
) -> list[str]:
    context = CommandAccessContext(
        is_store=bool(objects.store),
        is_hub=bool(objects.hub),
        has_game=bool(objects.game),
        has_format=bool(objects.format),
        user_is_submitter=isMTSubmitter(discord, user),
        user_is_store=isMTStore(discord, user),
        user_is_paid=apu.IsPaidUser(user.id),
        store_is_paid=apu.IsPaidStore(discord.id),
        hub_is_paid=apu.IsPaidHub(discord.id),
    )
    commands = await GetUserCommands(context)
    if not commands:
        raise KnownError("No commands found for this channel")
    display_commands = [
        (name, description or "No description") for name, description in commands
    ]
    return BuildTableOutput(
        "Commands available to you",
        ["Name", "Description"],
        display_commands,
    )
