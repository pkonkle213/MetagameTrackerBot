import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import input_modals.hub_profile_update as hub_profile_update
import services.store_services as store_services
import services.store_profile_persistence_service as profile_persistence


def make_interaction(db_objects):
    return SimpleNamespace(
        extras={"db_object": db_objects},
        response=SimpleNamespace(send_modal=AsyncMock()),
    )


def make_profile_interaction():
    owner = SimpleNamespace(name="Owner")
    guild = SimpleNamespace(name="Store Guild", owner_id=98, owner=owner)
    return SimpleNamespace(guild=guild)


class ProfileUpdateServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_store_and_hub_profiles_use_a_continuation_step(self):
        store = SimpleNamespace(discord_id=10)
        hub = SimpleNamespace(discord_id=20)
        submitted_interaction = make_profile_interaction()
        modal = SimpleNamespace(
            is_submitted=True,
            new_interaction=submitted_interaction,
            submitted_store_name="Updated store",
            submitted_store_address="Address",
            submitted_melee_id=None,
            submitted_melee_secret=None,
            submitted_hubs=[20],
            wait=AsyncMock(),
        )
        interaction = make_interaction(
            SimpleNamespace(store=store, hub=hub, game=None, format=None)
        )
        store_modal_factory = SimpleNamespace(
            create=AsyncMock(return_value=modal)
        )

        with (
            patch.object(
                store_services, "StoreProfileModal", store_modal_factory
            ),
            patch.object(
                profile_persistence, "UpdateStore", new=AsyncMock(return_value=10)
            ) as update_store,
            patch.object(
                profile_persistence,
                "UpdateApprovedHubs",
                new=AsyncMock(return_value=True),
            ) as update_hubs,
        ):
            result = await store_services.UpdateDetails(Mock(), interaction)

        interaction.response.send_modal.assert_awaited_once_with(modal)
        update_store.assert_awaited_once_with(
            store,
            "Updated store",
            "Address",
            None,
            None,
            "Store Guild",
            98,
            "Owner",
        )
        update_hubs.assert_awaited_once_with(store, None, None, [20])
        self.assertEqual(result.interaction, submitted_interaction)
        self.assertIsInstance(result.view, hub_profile_update.HubProfileContinuationView)
        self.assertIn("Continue", result.message)

    async def test_store_only_context_updates_without_hub_continuation(self):
        store = SimpleNamespace(discord_id=10)
        submitted_interaction = make_profile_interaction()
        modal = SimpleNamespace(
            is_submitted=True,
            new_interaction=submitted_interaction,
            submitted_store_name="Updated store",
            submitted_store_address="Address",
            submitted_melee_id=None,
            submitted_melee_secret=None,
            submitted_hubs=[],
            wait=AsyncMock(),
        )
        interaction = make_interaction(
            SimpleNamespace(store=store, hub=None, game=None, format=None)
        )
        store_modal_factory = SimpleNamespace(create=AsyncMock(return_value=modal))
        bot = Mock()

        with (
            patch.object(store_services, "StoreProfileModal", store_modal_factory),
            patch.object(
                profile_persistence, "UpdateStore", new=AsyncMock(return_value=10)
            ) as update_store,
            patch.object(
                profile_persistence,
                "UpdateApprovedHubs",
                new=AsyncMock(return_value=True),
            ),
        ):
            result = await store_services.UpdateDetails(bot, interaction)

        store_modal_factory.create.assert_awaited_once_with(
            bot, store, None, None
        )
        interaction.response.send_modal.assert_awaited_once_with(modal)
        update_store.assert_awaited_once()
        self.assertEqual(result.interaction, submitted_interaction)
        self.assertIsNone(result.view)
        self.assertEqual(result.message, "Discord profile updated!")

    async def test_hub_only_context_updates_without_a_store_modal(self):
        hub = SimpleNamespace(discord_id=20)
        submitted_interaction = make_profile_interaction()
        modal = SimpleNamespace(
            is_submitted=True,
            new_interaction=submitted_interaction,
            submitted_hub_name="Updated hub",
            submitted_hub_invite=None,
            wait=AsyncMock(),
        )
        interaction = make_interaction(
            SimpleNamespace(store=None, hub=hub, game=None, format=None)
        )

        with (
            patch.object(
                store_services, "HubProfileModal", return_value=modal
            ),
            patch.object(
                profile_persistence, "UpdateHub", new=AsyncMock(return_value=20)
            ) as update_hub,
        ):
            result = await store_services.UpdateDetails(Mock(), interaction)

        interaction.response.send_modal.assert_awaited_once_with(modal)
        update_hub.assert_awaited_once_with(
            20, "Updated hub", None, "Store Guild", 98, "Owner"
        )
        self.assertEqual(result.interaction, submitted_interaction)
        self.assertIsNone(result.view)

    async def test_continuation_button_saves_hub_and_confirms_completion(self):
        hub = SimpleNamespace(discord_id=20)
        submitted_interaction = SimpleNamespace(
            followup=SimpleNamespace(send=AsyncMock())
        )
        modal = SimpleNamespace(
            is_submitted=True,
            new_interaction=submitted_interaction,
            submitted_hub_name="Updated hub",
            submitted_hub_invite="https://discord.gg/example",
            wait=AsyncMock(),
        )
        button_interaction = SimpleNamespace(
            response=SimpleNamespace(send_modal=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
            message=SimpleNamespace(edit=AsyncMock()),
        )
        submit_profile = AsyncMock()
        view = hub_profile_update.HubProfileContinuationView(
            Mock(), hub, submit_profile
        )

        with patch.object(
            hub_profile_update, "HubProfileModal", return_value=modal
        ):
            await view.children[0].callback(button_interaction)

        button_interaction.response.send_modal.assert_awaited_once_with(modal)
        submit_profile.assert_awaited_once_with(
            submitted_interaction,
            hub,
            "Updated hub",
            "https://discord.gg/example",
        )
        submitted_interaction.followup.send.assert_awaited_once_with(
            "Store and hub profiles updated.", ephemeral=True
        )
        button_interaction.message.edit.assert_awaited_once_with(view=None)
        self.assertTrue(view.is_finished())


if __name__ == "__main__":
    unittest.main()
