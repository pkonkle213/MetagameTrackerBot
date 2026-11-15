from io import BytesIO

from discord import File, Interaction

from data.metagame_heatmap_data import MetagameHeatmapRow
from services.metagame_heatmap_renderer import (
    BuildMetagameHeatmapImage,
    SelectTopArchetypes,
)


async def SendMetagameHeatmap(
    interaction: Interaction, title: str, rows: list[MetagameHeatmapRow]
) -> None:
    image_bytes = BuildMetagameHeatmapImage(title, rows)
    await interaction.followup.send(
        file=File(BytesIO(image_bytes), filename="metagame_heatmap.png"),
        ephemeral=False,
    )
