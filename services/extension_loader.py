"""Deterministic loading of Discord command extensions."""

from pathlib import Path

from discord.ext import commands


async def load_extensions(bot: commands.Bot, directory: Path) -> None:
    """Load every Python command extension in a stable order."""
    for module_path in sorted(directory.glob("*.py")):
        if module_path.name == "__init__.py":
            continue
        await bot.load_extension(f"commands.{module_path.stem}")
