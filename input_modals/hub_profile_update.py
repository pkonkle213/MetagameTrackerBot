import logging
from collections.abc import Awaitable, Callable

from discord import ButtonStyle, Interaction, SelectOption, ui
from discord.ext import commands
from custom_errors import KnownError
from services.command_error_service import Error
from tuple_conversions import Hub

logger = logging.getLogger(__name__)

HubProfileSubmitter = Callable[[Interaction, Hub, str, str | None], Awaitable[None]]


class HubProfileModal(ui.Modal, title="Update Hub Profile"):
    is_submitted = False

    def __init__(self, bot: commands.Bot, hub: Hub) -> None:
        super().__init__()
        self.bot = bot

        self.hub_name = ui.Label(
            text="Hub Name",
            component=ui.TextInput(
                placeholder="Hub name",
                default=hub.hub_name if hub else "",
                required=True,
            ),
        )
        self.add_item(self.hub_name)

        self.hub_invite = ui.Label(
            text="Hub Invite",
            component=ui.TextInput(
                placeholder="https://discord.gg/...", default="", required=False
            ),
        )
        self.add_item(self.hub_invite)

    async def on_submit(self, interaction: Interaction) -> None:
        self.submitted_hub_name = self.hub_name.component.value
        self.submitted_hub_invite = CleanUrl(self.hub_invite.component.value)
        self.is_submitted = True
        self.new_interaction = interaction
        await interaction.response.defer(thinking=False)

    async def on_error(self, interaction: Interaction, error: Exception) -> None:
        await Error(self.bot, interaction, error)

    async def on_timeout(self) -> None:
        self.is_submitted = False


class HubProfileContinuationView(ui.View):
    def __init__(
        self,
        bot: commands.Bot,
        hub: Hub,
        submit_profile: HubProfileSubmitter,
    ) -> None:
        super().__init__(timeout=300)
        self.bot = bot
        self.hub = hub
        self.submit_profile = submit_profile

    @ui.button(
        label="Continue with hub profile",
        style=ButtonStyle.primary,
    )
    async def continue_with_hub_profile(
        self, interaction: Interaction, button: ui.Button
    ) -> None:
        modal = HubProfileModal(self.bot, self.hub)
        await interaction.response.send_modal(modal)
        await modal.wait()

        if not modal.is_submitted:
            await interaction.followup.send(
                "Hub profile update was cancelled.", ephemeral=True
            )
            return

        try:
            await self.submit_profile(
                modal.new_interaction,
                self.hub,
                modal.submitted_hub_name,
                modal.submitted_hub_invite,
            )
        except Exception as error:
            if isinstance(error, KnownError):
                message = str(error)
            else:
                logger.exception("Unable to update hub profile")
                message = "Unable to update the hub profile. Please try again."
            await modal.new_interaction.followup.send(message, ephemeral=True)
            return

        await modal.new_interaction.followup.send(
            "Store and hub profiles updated.", ephemeral=True
        )
        self.stop()
        if interaction.message is not None:
            try:
                await interaction.message.edit(view=None)
            except Exception:
                logger.exception("Unable to remove completed hub profile button")


def CleanUrl(url: str) -> str | None:
    if len(url) == 0:
        return None
    slash = url.rfind("/")
    invite = "https://discord.gg/" + url[slash + 1 :]
    return invite
