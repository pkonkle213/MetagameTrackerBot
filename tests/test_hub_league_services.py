import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services.league_input_modal_services import (
    GetAllowedStoresForLeague,
    SaveAssociatedStores,
)


class HubLeagueServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_empty_store_list_becomes_user_facing_error(self):
        with patch(
            "services.league_input_modal_services.GetAllowedStores",
            new=AsyncMock(return_value=[]),
        ):
            with self.assertRaisesRegex(KnownError, "No supported stores found"):
                await GetAllowedStoresForLeague(
                    SimpleNamespace(discord_id=1),
                    SimpleNamespace(id=2),
                    SimpleNamespace(id=3),
                )

    async def test_failed_association_update_becomes_user_facing_error(self):
        with patch(
            "services.league_input_modal_services.UpdateAssociatedStores",
            new=AsyncMock(return_value=False),
        ):
            with self.assertRaisesRegex(KnownError, "Unable to update associated stores"):
                await SaveAssociatedStores(4, [5])


if __name__ == "__main__":
    unittest.main()
