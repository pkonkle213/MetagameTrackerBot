from datetime import datetime, timezone
from decimal import Decimal

import stripe
import discord
from aiohttp import web

import settings
from data import payments_data
from legal_pages import get_legal_page
import timedposts.automated_paid_users as apu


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


def _stripe_period_datetime(value: object) -> datetime | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    return None


def _invoice_subscription_id(invoice: dict) -> str | None:
    subscription = invoice.get("subscription")
    if subscription is None:
        parent = invoice.get("parent") or {}
        subscription_details = parent.get("subscription_details") or {}
        subscription = subscription_details.get("subscription")
    return _stripe_object_id(subscription)


def _invoice_period_datetime(invoice: dict, boundary: str) -> datetime | None:
    direct_period = _stripe_period_datetime(invoice.get(f"period_{boundary}"))
    if direct_period is not None:
        return direct_period

    period_values = []
    lines = invoice.get("lines") or {}
    for line in lines.get("data") or []:
        period = line.get("period") or {}
        value = _stripe_period_datetime(period.get(boundary))
        if value is not None:
            period_values.append(value)

    if not period_values:
        return None
    return min(period_values) if boundary == "start" else max(period_values)


async def _send_payment_confirmation_to_channel(
    bot: discord.Client, message: str
) -> None:
    try:
        channel = bot.get_channel(settings.BOTLOGCHANNEL)
        if channel is None:
            channel = await bot.fetch_channel(settings.BOTLOGCHANNEL)

        await channel.send(message)
        print("Stripe payment confirmation sent to the bot log channel")
    except Exception as error:
        print(
            "Failed to send Stripe payment confirmation to configured channel: "
            f"{type(error).__name__}"
        )


async def handle_stripe_webhook(
    request: web.Request, bot: discord.Client
) -> web.Response:
    payload = await request.read()
    sig_header = request.headers.get("Stripe-Signature", "")

    if not settings.STRIPE_WEBHOOK_SECRET:
        return web.Response(status=503, text="Webhook is not configured")
    if not sig_header:
        return web.Response(status=400, text="Missing Stripe signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        ).to_dict()
    except (stripe.SignatureVerificationError, ValueError):
        print("Invalid Stripe webhook signature")
        return web.Response(status=400, text="Invalid signature")
    except stripe.StripeError:
        print("Unable to validate Stripe webhook")
        return web.Response(status=400, text="Invalid webhook")

    if event.get("type") == "checkout.session.completed":
        session = event.get("data", {}).get("object", {})
        if (
            session.get("mode") != "subscription"
            or session.get("payment_status") != "paid"
        ):
            return web.Response(status=200, text="OK")

        metadata = session.get("metadata") or {}
        discord_user_id = metadata.get("discord_user_id")
        discord_guild_id = metadata.get("discord_guild_id")
        discord_user_name = metadata.get("discord_user_name", "Unknown")
        tier = metadata.get("tier", "Unknown").title()
        billing_interval = metadata.get("billing_interval")

        event_id = event.get("id")
        session_id = session.get("id")
        if not isinstance(event_id, str) or not isinstance(session_id, str):
            return web.Response(status=400, text="Invalid checkout event")

        amount = _usd_amount_from_minor_units(session.get("amount_total"))
        inserted = await payments_data.RecordPayment(
            discord_id=_optional_discord_id(discord_guild_id),
            user_id=_optional_discord_id(discord_user_id),
            payment_date=_stripe_event_datetime(event.get("created")),
            amount=amount,
            checkout_session_id=session_id,
            subscription_id=_stripe_object_id(session.get("subscription")),
            subscription_level=metadata.get("tier"),
            billing_interval=billing_interval,
            stripe_event_id=event_id,
        )

        if inserted:
            access_update_status = "No player/store access update ran (unknown tier)."
            if metadata.get("tier") == "store":
                await apu.UpdatePaidStores()
                access_update_status = "Paid store access was refreshed successfully."
            elif metadata.get("tier") == "player":
                await apu.UpdatePaidUsers()
                access_update_status = "Paid player access was refreshed successfully."

            if isinstance(discord_user_id, str) and discord_user_id.isdigit():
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
                    print(f"Thank-you DM sent to user {discord_user_id}")
                except Exception as error:
                    print(
                        "Failed to send Stripe confirmation DM: "
                        f"{type(error).__name__}"
                    )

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
            await _send_payment_confirmation_to_channel(
                bot,
                "Stripe subscription payment received\n"
                f"> **Customer:** {user_label}\n"
                f"> **Tier:** {tier}\n"
                f"> **Billing:** {interval_label} ({amount_label} USD)\n"
                f"> **Access update:** {access_update_status}\n"
                f"> **Discord server ID:** `{discord_guild_id}`\n"
                f"> **Checkout session:** `{session_id}`\n"
                f"> **Subscription:** "
                f"`{_stripe_object_id(session.get('subscription'))}`",
            )
    elif event.get("type") == "invoice.paid":
        await _handle_recurring_invoice_paid(event, bot)

    return web.Response(status=200, text="OK")


async def _handle_recurring_invoice_paid(
    event: dict, bot: discord.Client
) -> None:
    invoice = event.get("data", {}).get("object", {})
    if invoice.get("billing_reason") != "subscription_cycle":
        return

    event_id = event.get("id")
    invoice_id = invoice.get("id")
    subscription_id = _invoice_subscription_id(invoice)
    if not all(
        isinstance(value, str) and value
        for value in (event_id, invoice_id, subscription_id)
    ):
        print("Ignoring Stripe invoice event with incomplete identifiers")
        return

    context = await payments_data.GetSubscriptionPaymentContext(subscription_id)
    currency = invoice.get("currency", "usd").upper()
    amount = _usd_amount_from_minor_units(invoice.get("amount_paid"))
    status_transitions = invoice.get("status_transitions") or {}
    payment_date = _stripe_event_datetime(
        status_transitions.get("paid_at") or event.get("created")
    )
    inserted = await payments_data.RecordInvoicePayment(
        discord_id=context.discord_id if context else None,
        user_id=context.user_id if context else None,
        payment_date=payment_date,
        amount=amount,
        invoice_id=invoice_id,
        subscription_id=subscription_id,
        subscription_level=context.subscription_level if context else None,
        billing_interval=context.billing_interval if context else None,
        stripe_event_id=event_id,
        period_start=_invoice_period_datetime(invoice, "start"),
        period_end=_invoice_period_datetime(invoice, "end"),
    )
    if not inserted:
        return

    access_update_status = (
        "No access update ran (subscription is not linked to a bot account)."
    )
    if context and context.subscription_level == "store":
        await apu.UpdatePaidStores()
        access_update_status = "Paid store access was refreshed successfully."
    elif context and context.subscription_level == "player":
        await apu.UpdatePaidUsers()
        access_update_status = "Paid player access was refreshed successfully."

    user_label = (
        f"<@{context.user_id}> (`{context.user_id}`)"
        if context and context.user_id
        else f"unlinked subscription `{subscription_id}`"
    )
    amount_label = (
        f"{amount:.2f} {currency}" if amount is not None else "Unknown amount"
    )
    interval_label = {
        "month": "monthly",
        "year": "yearly",
    }.get(context.billing_interval if context else None, "recurring")

    if context and context.user_id:
        try:
            user = await bot.fetch_user(context.user_id)
            await user.send(
                f"Your {interval_label} subscription renewal was paid successfully.\n"
                f"> **Tier:** {(context.subscription_level or 'subscription').title()}\n"
                f"> **Amount:** {amount_label}\n"
                f"> **Invoice:** `{invoice_id}`"
            )
            print(f"Stripe renewal DM sent to user {context.user_id}")
        except Exception as error:
            print(f"Failed to send Stripe renewal DM: {type(error).__name__}")

    tier_label = (
        (context.subscription_level or "Unknown").title() if context else "Unknown"
    )
    await _send_payment_confirmation_to_channel(
        bot,
        "Stripe subscription renewal paid\n"
        f"> **Customer:** {user_label}\n"
        f"> **Tier:** {tier_label}\n"
        f"> **Billing:** {interval_label.title()} ({amount_label})\n"
        f"> **Access update:** {access_update_status}\n"
        f"> **Invoice:** `{invoice_id}`\n"
        f"> **Subscription:** `{subscription_id}`",
    )


async def handle_health_and_legal(request: web.Request) -> web.Response:
    legal_page = get_legal_page(request.path)
    if legal_page is None:
        raise web.HTTPNotFound()

    content_type, page_content = legal_page
    return web.Response(
        status=200,
        body=page_content,
        headers={
            "Content-Type": content_type,
            "X-Content-Type-Options": "nosniff",
        },
    )


def create_web_app(bot: discord.Client) -> web.Application:
    app = web.Application()

    async def stripe_webhook_route(request: web.Request) -> web.Response:
        return await handle_stripe_webhook(request, bot)

    app.router.add_post("/stripe/webhook", stripe_webhook_route)
    app.router.add_get("/{path:.*}", handle_health_and_legal)
    return app


async def start_webhook_server(
    bot: discord.Client, port: int = settings.HTTP_SERVER_PORT
) -> web.AppRunner:
    app = create_web_app(bot)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"Health and Stripe webhook server listening on port {port}")
    return runner
