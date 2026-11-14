"""Compatibility exports for the Stripe webhook HTTP adapter."""

from services.stripe_webhook_http import (
    create_web_app,
    handle_health_and_legal,
    handle_stripe_webhook,
    start_webhook_server,
)
