import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.archetype_data import OpponentArchetype
from input_modals.opponent_archetype_modal import OpponentArchetypeModal
from services import opponent_archetype_workflow as workflow
from tuple_conversions import PlayerArchetype


def make_interaction():
    return SimpleNamespace(
        response=SimpleNamespace(
            send_modal=AsyncMock(),
            defer=AsyncMock(),
        ),
        followup=SimpleNamespace(send=AsyncMock()),
        user=SimpleNamespace(id=123, name="Submitter"),
        guild_id=456,
        guild=SimpleNamespace(name="Example Server"),
    )


class OpponentArchetypeWorkflowTests(unittest.IsolatedAsyncioTestCase):
    def test_modal_lists_rounds_and_defaults_existing_archetypes(self):
        modal = OpponentArchetypeModal(
            [OpponentArchetype(3, "Opponent", "Existing Deck")]
        )

        self.assertEqual(modal.children[0].text, "Round 3 - Opponent")
        self.assertEqual(modal.children[0].component.default, "Existing Deck")

    async def test_modal_only_collects_nonblank_changed_values(self):
        modal = SimpleNamespace(
            opponents=[
                OpponentArchetype(1, "Unchanged", "Existing Deck"),
                OpponentArchetype(2, "Changed", None),
                OpponentArchetype(3, "Cleared", "Existing Deck"),
            ],
            children=[
                SimpleNamespace(component=SimpleNamespace(value="Existing Deck")),
                SimpleNamespace(component=SimpleNamespace(value="new deck")),
                SimpleNamespace(component=SimpleNamespace(value="")),
            ],
            new_archetypes=[],
            interaction=None,
            is_submitted=False,
        )
        submit_interaction = make_interaction()

        await OpponentArchetypeModal.on_submit(modal, submit_interaction)

        self.assertEqual(
            modal.new_archetypes, [PlayerArchetype("Changed", "New Deck")]
        )
        self.assertIs(modal.interaction, submit_interaction)
        submit_interaction.response.defer.assert_awaited_once_with(ephemeral=True)

    async def test_changed_archetypes_are_saved_without_batch_summary_output(self):
        interaction = make_interaction()
        modal_interaction = make_interaction()
        modal = SimpleNamespace(
            is_submitted=True,
            interaction=modal_interaction,
            new_archetypes=[PlayerArchetype("Opponent", "Deck Name")],
            wait=AsyncMock(),
        )
        event = SimpleNamespace(id=10)
        all_changed = []

        with (
            patch.object(
                workflow, "OpponentArchetypeModal", return_value=modal
            ),
            patch.object(
                workflow, "BulkAddArchetypes", new_callable=AsyncMock
            ) as save,
        ):
            result = await workflow.SubmitOpponentArchetypeBatch(
                interaction,
                make_interaction(),
                event,
                [OpponentArchetype(1, "Opponent", None)],
                all_changed,
                True,
            )

        self.assertIs(result, modal_interaction)
        self.assertEqual(all_changed, [PlayerArchetype("Opponent", "Deck Name")])
        save.assert_awaited_once_with(
            event,
            [PlayerArchetype("Opponent", "Deck Name")],
            123,
            "Submitter",
            456,
            "Example Server",
            is_submitter=True,
            submitted_as_opponent=True,
        )
        modal_interaction.followup.send.assert_not_awaited()

    async def test_command_notifies_once_with_all_saved_changes(self):
        bot = object()
        interaction = make_interaction()
        event = SimpleNamespace(id=10)
        active_interaction = make_interaction()
        store, game, format = object(), object(), object()
        changed = [
            PlayerArchetype("Opponent One", "Deck One"),
            PlayerArchetype("Opponent Two", "Deck Two"),
        ]
        final_interaction = make_interaction()

        async def submit_batches(
            command_interaction,
            selected_interaction,
            selected_event,
            opponents,
            changed_output,
            is_submitter,
        ):
            self.assertTrue(is_submitter)
            changed_output.extend(changed)
            return final_interaction

        with (
            patch.object(
                workflow,
                "SelectEvent",
                new=AsyncMock(return_value=(event, active_interaction)),
            ),
            patch.object(
                workflow,
                "GetOpponentArchetypes",
                new=AsyncMock(
                    return_value=[OpponentArchetype(1, "Opponent One", None)]
                ),
            ),
            patch.object(
                workflow,
                "SubmitOpponentArchetypeBatch",
                new=AsyncMock(side_effect=submit_batches),
            ),
            patch.object(
                workflow,
                "NotifyArchetypeSubmission",
                new=AsyncMock(return_value=event),
            ) as notify,
            patch.object(workflow, "isMTSubmitter", return_value=True) as is_submitter,
        ):
            await workflow.SubmitOpponentArchetypes(
                bot, interaction, store, game, format
            )

        notify.assert_awaited_once_with(
            bot, interaction, event, changed, store, ""
        )
        is_submitter.assert_called_once_with(interaction.guild, interaction.user)
        interaction.followup.send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
