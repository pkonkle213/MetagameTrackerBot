import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import discord

for key, value in {
    "DATABASE_URL": "postgresql://test:test@localhost/test",
    "DISCORD_TOKEN": "test-token",
    "BOT_GUILD_ID": "1",
    "DATA_GUILD_ID": "2",
    "FIVE6_GUILD_ID": "3",
    "BOT_ERROR_ID": "4",
    "BOT_CLAIMSTREAM_ID": "5",
    "BOT_LOG_CHANNELID": "6",
    "BOT_URL_INSTALL": "https://example.com/install",
    "BOT_URL_SOP": "https://example.com/sop",
    "BOT_URL_FEEDBACK": "https://example.com/feedback",
    "PHIL_USERID": "7",
}.items():
    os.environ.setdefault(key, value)

from bot_runtime import StoreBot
from bot_scheduled_jobs import start_scheduled_jobs
from services.extension_loader import load_extensions
from services.sync_service import sync_commands


class BotLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_initialization_runs_once_after_success(self):
        bot = StoreBot(
            command_directory=Path("."),
            command_prefix="?",
            intents=discord.Intents.none(),
        )

        with (
            patch("bot_runtime.EnsureCommandInvocationsTable", new_callable=AsyncMock) as ensure_table,
            patch("bot_runtime.paid_users.InitializePaidData", new_callable=AsyncMock) as initialize_paid,
            patch("bot_runtime.start_scheduled_jobs") as start_jobs,
        ):
            await bot.initialize_once()
            await bot.initialize_once()

        ensure_table.assert_awaited_once()
        initialize_paid.assert_awaited_once()
        start_jobs.assert_called_once_with(bot)
        await bot.close()

    async def test_scheduled_jobs_only_start_when_stopped(self):
        running = Mock()
        running.is_running.return_value = True
        stopped = Mock()
        stopped.is_running.return_value = False
        bot = Mock()

        start_scheduled_jobs(bot, jobs=(running, stopped))

        running.start.assert_not_called()
        stopped.start.assert_called_once_with(bot)

    async def test_empty_injected_job_list_starts_nothing(self):
        start_scheduled_jobs(Mock(), jobs=())


class ExtensionLoaderTests(unittest.IsolatedAsyncioTestCase):
    async def test_extensions_load_in_sorted_order_and_skip_package_init(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("zeta.py", "alpha.py", "__init__.py"):
                (root / name).touch()
            bot = Mock()
            bot.load_extension = AsyncMock()

            await load_extensions(bot, root)

        self.assertEqual(
            [call.args[0] for call in bot.load_extension.await_args_list],
            ["commands.alpha", "commands.zeta"],
        )


class CommandSyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_global_sync_runs_even_when_guild_sync_fails(self):
        bot = Mock()
        bot.tree.sync = AsyncMock(side_effect=[RuntimeError("guild failure"), ["global"]])

        await sync_commands(bot, development_guild_id=123)

        self.assertEqual(bot.tree.sync.await_count, 2)
        self.assertEqual(bot.tree.sync.await_args_list[0].kwargs["guild"].id, 123)
        self.assertEqual(bot.tree.sync.await_args_list[1].kwargs, {})


if __name__ == "__main__":
    unittest.main()
