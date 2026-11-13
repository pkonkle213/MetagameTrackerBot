import json
import subprocess
import sys
import unittest


class CommandRegistrationContractTests(unittest.IsolatedAsyncioTestCase):
    async def test_extensions_register_the_existing_command_surface(self):
        script = """
import asyncio
import json
from bot_runtime import create_bot
from services.extension_loader import load_extensions

async def main():
    bot = create_bot()
    try:
        await load_extensions(bot, bot.command_directory)
        registered = {
            command.name: sorted(
                child.name for child in getattr(command, "commands", ())
            )
            for command in bot.tree.get_commands()
        }
        print(json.dumps(registered, sort_keys=True))
    finally:
        await bot.close()

asyncio.run(main())
"""
        completed = subprocess.run(
            [sys.executable, "-c", script],
            check=True,
            capture_output=True,
            text=True,
        )
        registered = {
            name: tuple(children)
            for name, children in json.loads(completed.stdout).items()
        }

        self.assertEqual(
            registered,
            {
                "attendance": ("graph", "table"),
                "banned_words": ("add", "offenders"),
                "commands": ("all", "for_me"),
                "download": ("player", "store"),
                "elimination_rounds": ("view",),
                "events_statistics": (),
                "leaderboard": (),
                "league": (
                    "create",
                    "edit",
                    "full_leaderboard",
                    "information",
                    "leaderboard",
                    "leaderboard_race",
                    "metagame",
                    "my_status",
                ),
                "view_connections": (),
                "feedback": (),
                "map": ("archetype_feed", "format", "game", "region"),
                "metagame": (),
                "metagame_heatmap": (),
                "one_event": ("decklists", "metagame", "top_results"),
                "history": ("pairings", "standings"),
                "personal_stats": ("matchups", "wlrecord"),
                "pay": ("player", "store"),
                "submit": (
                    "archetype",
                    "check",
                    "data",
                    "mass_archetype",
                    "opponent_archetypes",
                ),
                "test": (),
                "unknown": (),
                "update": ("archetypes", "player_names", "profile"),
                "view_submissions": (),
                "Get User Info": (),
            },
        )


if __name__ == "__main__":
    unittest.main()
