from decimal import Decimal
import logging

import discord

import settings
import timedposts.automated_paid_users as apu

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


async def _update_paid_access(tier: object) -> None:
    if tier == "store":
        await apu.UpdatePaidStores()
    elif tier == "player":
        await apu.UpdatePaidUsers()


async def _send_subscriber_thank_you(
    bot: discord.Client,
    discord_user_id: str,
    discord_user_name: object,
    tier: str,
    discord_guild_id: object,
) -> None:
    try:
        user = await bot.fetch_user(int(discord_user_id))
        await user.send(
            f"Thank you for subscribing, **{discord_user_name}**!\n\n"
            "Here's your confirmation:\n"
            f"> **Tier:** {tier}\n"
            f"> **Your Discord ID:** `{discord_user_id}`\n"
            f"> **Server ID:** `{discord_guild_id}`\n\n"
            "If you have any questions, please reach out to "
            "metagametrackerbot@gmail.com."
        )
        logger.info("Stripe thank-you DM sent to user %s", discord_user_id)
    except Exception:
        logger.exception("Failed to send Stripe confirmation DM")


def _build_payment_confirmation_message(
    session: dict,
    metadata: dict,
    amount: Decimal | None,
    subscription_id: str | None,
) -> str:
    discord_user_id = metadata.get("discord_user_id")
    discord_user_name = metadata.get("discord_user_name", "Unknown")
    tier = metadata.get("tier", "Unknown").title()
    billing_interval = metadata.get("billing_interval")
    amount_label = f"${amount:.2f}" if amount is not None else "Unknown amount"
    interval_label = {
        "month": "Monthly",
        "year": "Yearly",
    }.get(billing_interval, "Unknown billing interval")
    user_label = (
        f"<@{discord_user_id}> (`{discord_user_id}`)"
        if isinstance(discord_user_id, str) and discord_user_id.isdigit()
        else discord_user_name
    )

    return (
        "Stripe subscription payment completed\n"
        f"> **Customer:** {user_label}\n"
        f"> **Tier:** {tier}\n"
        f"> **Billing:** {interval_label} ({amount_label} USD)\n"
        f"> **Discord server ID:** `{metadata.get('discord_guild_id')}`\n"
        f"> **Checkout session:** `{session.get('id')}`\n"
        f"> **Subscription:** `{subscription_id}`"
    )


async def _apply_recorded_checkout_effects(
    bot: discord.Client,
    session: dict,
    metadata: dict,
    amount: Decimal | None,
    tier: str,
    subscription_id: str | None,
) -> None:
    await _update_paid_access(metadata.get("tier"))

    discord_user_id = metadata.get("discord_user_id")
    if isinstance(discord_user_id, str) and discord_user_id.isdigit():
        await _send_subscriber_thank_you(
            bot,
            discord_user_id,
            metadata.get("discord_user_name", "Unknown"),
            tier,
            metadata.get("discord_guild_id"),
        )

    await _send_payment_confirmation_to_channel(
        bot,
        _build_payment_confirmation_message(
            session, metadata, amount, subscription_id
        ),
    )
