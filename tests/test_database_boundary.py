import os
import unittest
from unittest.mock import AsyncMock, patch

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

from infrastructure.database import database_connection


class DatabaseBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_connection_is_opened_and_closed_by_shared_boundary(self):
        connection = AsyncMock()
        connection.__aenter__.return_value = connection

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            async with database_connection() as yielded:
                self.assertIs(yielded, connection)

        connect.assert_awaited_once()
        connection.__aenter__.assert_awaited_once()
        connection.__aexit__.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
