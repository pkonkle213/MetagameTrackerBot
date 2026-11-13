from input_modals.league_input_modal import LeagueInputModal
from input_modals.hub_league_input_modal import HubLeagueInputModal
from discord.ext import commands
from discord import ui, SelectOption, Interaction, ButtonStyle
from data.league_data import GetActiveLeagues
from custom_errors import KnownError
from tuple_conversions import Event, Format, Game, Store, League, Hub, Region


class ConfirmView(ui.View):
    def __init__(
        self,
        bot: commands.Bot,
        store: Store | None,
        hub: Hub | None,
        game: Game,
        format: Format,
        league: League,
    ):
        super().__init__()
        self.league = league
        self.bot = bot
        self.store = store
        self.hub = hub
        self.game = game
        self.format = format

    @ui.button(label="Continue To Edit", style=ButtonStyle.green)
    async def ConfirmLeague(self, interaction: Interaction, button: ui.Button):
        modal = LeagueInputModal(
            self.bot, self.store, self.game, self.format, league=self.league
        )
        await interaction.response.send_modal(modal)
        await modal.wait()


class LeagueSelector(ui.Modal, title="Select League"):
    def __init__(
        self,
        bot: commands.Bot,
        store: Store | None,
        hub: Hub | None,
        game: Game,
        format: Format,
        leagues: list[League],
        isEdit: bool = False,
    ):
        super().__init__()
        self.isEdit = isEdit
        self.bot = bot
        self.store = store
        self.hub = hub
        self.leagues = leagues
        self.game = game
        self.format = format
        self.is_submitted = False
        self.league: League | None = None

        if len(self.leagues) == 0:
            raise KnownError("No leagues found for this store, game, and format")

        current_leagues = [
            SelectOption(label=league.name, value=str(league.id))
            for league in self.leagues
        ]

        self.selected_league = ui.Label(
            text="Select a League",
            component=ui.Select(
                placeholder="Select a league",
                required=True,
                options=current_leagues,
                max_values=1,
                min_values=1,
            ),
        )
        self.add_item(self.selected_league)

    async def on_submit(self, interaction: Interaction):
        league = GetLeague(
            int(self.selected_league.component.values[0]), self.leagues
        )
        self.league = league
        self.is_submitted = True
        if not self.isEdit:
            await interaction.response.defer()
        else:
            await interaction.response.send_message(
                content=f"You selected {league.name}. Please fill out the form to edit the league.",
                view=ConfirmView(
                    self.bot, self.store, self.hub, self.game, self.format, league
                ),
                ephemeral=True,
            )


def GetLeague(league_id: int, all_leagues: list[League]) -> League:
    for league in all_leagues:
        if league.id == league_id:
            return league
    raise KnownError("No league found.")
