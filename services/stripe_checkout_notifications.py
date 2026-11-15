import logging
from decimal import Decimal

import discord

import settings

logger = logging.getLogger(__name__)


async def _send_payment_confirmation_to_channel(
    bot: discord.Client, message: str
) -> None:
    try:
        channel = bot.get_channel(settings.PAYMENT_CONFIRMATION_CHANNEL_ID)
        if channel is None:
            channel = await bot.fetch_channel(settings.PAYMENT_CONFIRMATION_CHANNEL_ID)

        channel_guild_id = getattr(getattr(channel, "guild", None), "id", None)
        if channel_guild_id != settings.PAYMENT_CONFIRMATION_GUILD_ID:
            logger.error("Stripe confirmation channel is not in the configured guild")
            return

        await channel.send(message)
        logger.info("Stripe payment confirmation sent to configured channel")
    except Exception:
        logger.exception(
            "Failed to send Stripe payment confirmation to configured channel"
        )


async def _send_subscriber_thank_you(
    bot: discord.Client,
    discord_user_id: str,
    message: str,
) -> None:
    try:
        user = await bot.fetch_user(int(discord_user_id))
        await user.send(message)
        logger.info("Stripe thank-you DM sent to user %s", discord_user_id)
    except Exception:
        logger.exception("Failed to send Stripe confirmation DM")


async def _apply_recorded_checkout_effects(
    bot: discord.Client,
    session: dict,
    metadata: dict,
    amount: Decimal | None,
    tier: str,
    subscription_id: str | None,
) -> None:
    """Compatibility wrapper for older checkout-effect imports."""
    from services.stripe_checkout_effects_service import ApplyRecordedCheckoutEffects

    await ApplyRecordedCheckoutEffects(
        bot, session, metadata, amount, tier, subscription_id
    )
