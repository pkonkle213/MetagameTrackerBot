from decimal import Decimal


def BuildPaymentConfirmationMessage(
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


def BuildSubscriberThankYouMessage(
    discord_user_id: str,
    discord_user_name: object,
    tier: str,
    discord_guild_id: object,
) -> str:
    return (
        f"Thank you for subscribing, **{discord_user_name}**!\n\n"
        "Here's your confirmation:\n"
        f"> **Tier:** {tier}\n"
        f"> **Your Discord ID:** `{discord_user_id}`\n"
        f"> **Server ID:** `{discord_guild_id}`\n\n"
        "If you have any questions, please reach out to "
        "metagametrackerbot@gmail.com."
    )
