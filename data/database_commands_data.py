from tempfile import TemporaryDirectory

from psycopg import sql

from infrastructure.database_export_archive import (
    ArchiveBuilder as _ArchiveBuilder,
    DatabaseExport,
    csv_record as _csv_record,
)
from infrastructure.database import database_connection


DATABASE_FETCH_BATCH_SIZE = 1_000


async def DatabaseCommandsDownload() -> DatabaseExport:
    temporary_directory = TemporaryDirectory(prefix="database-export-")
    builder = _ArchiveBuilder(temporary_directory.name)
    try:
        async with database_connection() as conn:
            async with conn.cursor() as catalog_cursor:
                await catalog_cursor.execute(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = %s
                    ORDER BY table_name
                    """,
                    ("public",),
                )
                tables = [row[0] for row in await catalog_cursor.fetchall()]

            if not tables:
                raise RuntimeError("No tables or views were found in the public schema.")

            for table_index, table in enumerate(tables, start=1):
                query = sql.SQL("SELECT * FROM {}.{}").format(
                    sql.Identifier("public"), sql.Identifier(table)
                )
                async with conn.cursor(
                    name=f"database_export_{table_index}"
                ) as table_cursor:
                    table_cursor.itersize = DATABASE_FETCH_BATCH_SIZE
                    await table_cursor.execute(query)
                    columns = [column.name for column in table_cursor.description]
                    builder.start_table(table_index, table, columns)
                    async for row in table_cursor:
                        builder.write_row(row)
                    builder.finish_table()

        archive_paths = builder.finish()
        return DatabaseExport(temporary_directory, archive_paths)
    except Exception:
        builder.abort()
        temporary_directory.cleanup()
        raise
