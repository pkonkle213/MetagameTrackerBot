from tuple_conversions import Store, Game, Format
from discord import ui, Interaction
from services.input_services import ConvertInput
from services.update_player_names_service import UpdatePlayerNames


class UpdatePlayerNamesModal(ui.Modal, title="Update Player Names"):
    def __init__(self, store: Store, game: Game, format: Format):
        super().__init__()
        self.is_submitted = False
        self.store: Store = store
        self.game: Game = game
        self.format: Format = format

        self.old_name = ui.Label(
            text="Old Name",
            component=ui.TextInput(placeholder="Old Name", required=True),
        )
        self.add_item(self.old_name)

        self.new_name = ui.Label(
            text="New Name",
            component=ui.TextInput(placeholder="New Name", required=True),
        )
        self.add_item(self.new_name)

    async def on_submit(self, interaction: Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        old_name = ConvertInput(self.old_name.component.value)
        new_name = ConvertInput(self.new_name.component.value)
        await UpdatePlayerNames(
            self.store, self.game, self.format, old_name, new_name
        )
        self.is_submitted = True
