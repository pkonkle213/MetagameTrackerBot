from custom_errors import KnownError
from data.hubs_data import UpdateHub
from data.store_data import UpdateApprovedHubs, UpdateStore
from tuple_conversions import Format, Game, Hub, Store


async def SaveStoreProfile(
    store: Store,
    store_name: str,
    store_address: str,
    melee_id: str | None,
    melee_secret: str | None,
    guild_name: str,
    guild_owner_id: int,
    guild_owner_name: str,
    game: Game | None,
    format: Format | None,
    approved_hubs: list[int],
) -> None:
    if (
        await UpdateStore(
            store,
            store_name,
            store_address,
            melee_id,
            melee_secret,
            guild_name,
            guild_owner_id,
            guild_owner_name,
        )
        is None
    ):
        raise KnownError(f"Unable to update store: {store.discord_id}")

    if not await UpdateApprovedHubs(store, game, format, approved_hubs):
        raise KnownError("Unable to update approved hubs")


async def SaveHubProfile(
    hub: Hub,
    hub_name: str,
    hub_invite: str | None,
    guild_name: str,
    guild_owner_id: int,
    guild_owner_name: str,
) -> None:
    if (
        await UpdateHub(
            hub.discord_id,
            hub_name,
            hub_invite,
            guild_name,
            guild_owner_id,
            guild_owner_name,
        )
        is None
    ):
        raise KnownError(f"Unable to update hub: {hub.discord_id}")
