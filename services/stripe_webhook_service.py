from datetime import datetime, timezone
from decimal import Decimal
import logging

import stripe
import discord
from aiohttp import web

import settings
from data import payments_data
from legal_pages import get_legal_page
from services.stripe_checkout_notifications import (
    _apply_recorded_checkout_effects,
)

logger = logging.getLogger(__name__)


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


async def _handle_checkout_session_completed(
    event: dict,
    bot: discord.Client,
) -> web.Response:
    session = event.get("data", {}).get("object", {})
    if (
        session.get("mode") != "subscription"
        or session.get("payment_status") != "paid"
    ):
        return web.Response(status=200, text="OK")

    metadata = session.get("metadata") or {}
    discord_user_id = metadata.get("discord_user_id")
    discord_guild_id = metadata.get("discord_guild_id")
    tier = metadata.get("tier", "Unknown").title()
    billing_interval = metadata.get("billing_interval")

    event_id = event.get("id")
    session_id = session.get("id")
    if not isinstance(event_id, str) or not isinstance(session_id, str):
        return web.Response(status=400, text="Invalid checkout event")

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
        await _apply_recorded_checkout_effects(
            bot,
            session,
            metadata,
            amount,
            tier,
            subscription_id,
        )

    return web.Response(status=200, text="OK")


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
        logger.warning("Invalid Stripe webhook signature")
        return web.Response(status=400, text="Invalid signature")
    except stripe.StripeError:
        logger.exception("Unable to validate Stripe webhook")
        return web.Response(status=400, text="Invalid webhook")

    if event.get("type") == "checkout.session.completed":
        return await _handle_checkout_session_completed(event, bot)

    return web.Response(status=200, text="OK")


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
    logger.info("Health and Stripe webhook server listening on port %s", port)
    return runner
