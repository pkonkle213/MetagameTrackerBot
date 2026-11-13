"""Shared PostgreSQL connection boundary."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from psycopg import AsyncConnection

from settings import DATABASE_URL


@asynccontextmanager
async def database_connection() -> AsyncIterator[AsyncConnection]:
    """Open and close one PostgreSQL connection using the configured URL."""
    async with await AsyncConnection.connect(DATABASE_URL) as connection:
        yield connection
