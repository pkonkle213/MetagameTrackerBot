"""HTTP adapter for Stripe webhooks and public legal pages."""

import logging
from functools import partial

import discord
import stripe
from aiohttp import web

import settings
from application.stripe_checkout_completion import (
    InvalidCheckoutEvent,
    process_checkout_session_completed,
)
from legal_pages import get_legal_page
from services.stripe_checkout_notifications import (
    _apply_recorded_checkout_effects,
)

logger = logging.getLogger(__name__)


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
        try:
            await process_checkout_session_completed(
                event, partial(_apply_recorded_checkout_effects, bot)
            )
        except InvalidCheckoutEvent:
            return web.Response(status=400, text="Invalid checkout event")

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
