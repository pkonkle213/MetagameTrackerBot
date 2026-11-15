from decimal import Decimal

import discord

from services.stripe_checkout_access_service import UpdatePaidAccess
from services.stripe_checkout_notifications import (
    _send_payment_confirmation_to_channel,
    _send_subscriber_thank_you,
)
from services.stripe_checkout_presentation_service import (
    BuildPaymentConfirmationMessage,
    BuildSubscriberThankYouMessage,
)


async def ApplyRecordedCheckoutEffects(
    bot: discord.Client,
    session: dict,
    metadata: dict,
    amount: Decimal | None,
    tier: str,
    subscription_id: str | None,
) -> None:
    """Refresh paid access and send checkout notifications."""
    await UpdatePaidAccess(metadata.get("tier"))

    discord_user_id = metadata.get("discord_user_id")
    if isinstance(discord_user_id, str) and discord_user_id.isdigit():
        await _send_subscriber_thank_you(
            bot,
            discord_user_id,
            BuildSubscriberThankYouMessage(
                discord_user_id,
                metadata.get("discord_user_name", "Unknown"),
                tier,
                metadata.get("discord_guild_id"),
            ),
        )

    await _send_payment_confirmation_to_channel(
        bot,
        BuildPaymentConfirmationMessage(
            session, metadata, amount, subscription_id
        ),
    )


async def _apply_recorded_checkout_effects(
    bot: discord.Client,
    session: dict,
    metadata: dict,
    amount: Decimal | None,
    tier: str,
    subscription_id: str | None,
) -> None:
    """Compatibility alias for older checkout-effect imports."""
    await ApplyRecordedCheckoutEffects(
        bot, session, metadata, amount, tier, subscription_id
    )
