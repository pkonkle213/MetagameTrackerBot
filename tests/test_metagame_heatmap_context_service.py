import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services import metagame_heatmap_context_service as service


class MetagameHeatmapContextServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_data_guild_uses_global_scope(self):
        objects = SimpleNamespace(
            game=SimpleNamespace(id=1),
            format=SimpleNamespace(id=2),
            store=None,
            hub=None,
        )
        expected_rows = [object()]

        with patch.object(
            service,
            "GetMetagameHeatmap",
            new=AsyncMock(return_value=expected_rows),
        ) as get_heatmap:
            rows = await service.GetMetagameHeatmapForContext(
                objects, True, date(2026, 1, 1), date(2026, 1, 31)
            )

        self.assertEqual(rows, expected_rows)
        get_heatmap.assert_awaited_once_with(
            1, 2, date(2026, 1, 1), date(2026, 1, 31), "data", None
        )

    async def test_store_and_hub_contexts_use_their_own_scope(self):
        for store, hub, expected_scope, expected_id in [
            (SimpleNamespace(discord_id=30), None, "store", 30),
            (None, SimpleNamespace(discord_id=40), "hub", 40),
        ]:
            with self.subTest(scope=expected_scope):
                objects = SimpleNamespace(
                    game=SimpleNamespace(id=1),
                    format=SimpleNamespace(id=2),
                    store=store,
                    hub=hub,
                )
                with patch.object(
                    service, "GetMetagameHeatmap", new=AsyncMock(return_value=[])
                ) as get_heatmap:
                    await service.GetMetagameHeatmapForContext(
                        objects, False, date(2026, 1, 1), date(2026, 1, 31)
                    )

                self.assertEqual(
                    get_heatmap.await_args.args[-2:],
                    (expected_scope, expected_id),
                )

    async def test_rejects_context_without_store_or_hub(self):
        objects = SimpleNamespace(
            game=SimpleNamespace(id=1),
            format=SimpleNamespace(id=2),
            store=None,
            hub=None,
        )

        with (
            patch.object(service, "GetMetagameHeatmap", new=AsyncMock()) as get_heatmap,
            self.assertRaisesRegex(KnownError, "store or hub"),
        ):
            await service.GetMetagameHeatmapForContext(
                objects, False, date(2026, 1, 1), date(2026, 1, 31)
            )

        get_heatmap.assert_not_awaited()
