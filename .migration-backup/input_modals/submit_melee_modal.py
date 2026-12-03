import discord

from services.convert_and_save_input import (
    BuildDiscordSourceMetadata,
    ConvertAndUploadMeleeTournament,
)
from services.submit_data_errors import EnsureConvertedResults, ReportSubmissionFailure
from tuple_conversions import DataConverted, Event, Store


class SubmitMeleeDataModal(discord.ui.Modal, title="Submit Data"):
    def __init__(self, store: Store, event: Event, file_path: str):
        super().__init__()
        self.file_path = file_path
        self.event = event
        self.store = store
        self.converted_data: DataConverted = DataConverted(None, None, None, None, None)
        self.conversion_failed = False
        self.confirm_response = None

        self.melee_data = discord.ui.Label(
            text="Melee Tournament ID",
            component=discord.ui.TextInput(
                placeholder="Paste your Melee Tournament ID here",
                style=discord.TextStyle.short,
                required=True,
                max_length=100,
                min_length=5
            ),
        )
        self.add_item(self.melee_data)

    async def on_submit(self, interaction: discord.Interaction):
        self.interaction = interaction
        await interaction.response.defer(ephemeral=True)
        try:
            self.converted_data = await ConvertAndUploadMeleeTournament(
                self.event,
                self.melee_data.component.value,
                self.store,
                self.file_path,
                metadata=BuildDiscordSourceMetadata(interaction),
            )
            EnsureConvertedResults(self.converted_data)
        except Exception as error:
            self.conversion_failed = True
            await ReportSubmissionFailure(interaction, error, "Melee")