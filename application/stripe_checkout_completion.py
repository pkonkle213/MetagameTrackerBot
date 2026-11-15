"""Application flow for processing completed Stripe subscription checkouts."""

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from decimal import Decimal

from data import payments_data

CheckoutEffects = Callable[
    [dict, dict, Decimal | None, str, str | None],
    Awaitable[None],
]


class InvalidCheckoutEvent(ValueError):
    """Raised when a completed checkout event lacks required identifiers."""


def _optional_discord_id(value: object) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _stripe_object_id(value: object) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        object_id = value.get("id")
        return object_id if isinstance(object_id, str) else None
    return None


def _usd_amount_from_minor_units(value: object) -> Decimal | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return Decimal(value) / Decimal(100)
    return None


def _stripe_event_datetime(value: object) -> datetime | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return datetime.fromtimestamp(value, tz=timezone.utc).replace(tzinfo=None)
    return None


async def process_checkout_session_completed(
    event: dict, apply_checkout_effects: CheckoutEffects
) -> None:
    """Record a paid checkout, then delegate its one-time effects."""
    session = event.get("data", {}).get("object", {})
    if (
        session.get("mode") != "subscription"
        or session.get("payment_status") != "paid"
    ):
        return

    metadata = session.get("metadata") or {}
    discord_user_id = metadata.get("discord_user_id")
    discord_guild_id = metadata.get("discord_guild_id")
    tier = metadata.get("tier", "Unknown").title()
    billing_interval = metadata.get("billing_interval")

    event_id = event.get("id")
    session_id = session.get("id")
    if not isinstance(event_id, str) or not isinstance(session_id, str):
        raise InvalidCheckoutEvent

    amount = _usd_amount_from_minor_units(session.get("amount_total"))
    subscription_id = _stripe_object_id(session.get("subscription"))
    inserted = await payments_data.RecordPayment(
        discord_id=_optional_discord_id(discord_guild_id),
        user_id=_optional_discord_id(discord_user_id),
        payment_date=_stripe_event_datetime(event.get("created")),
        amount=amount,
        checkout_session_id=session_id,
        subscription_id=subscription_id,
        subscription_level=metadata.get("tier"),
        billing_interval=billing_interval,
        stripe_event_id=event_id,
    )

    if inserted:
        await apply_checkout_effects(
            session,
            metadata,
            amount,
            tier,
            subscription_id,
        )
