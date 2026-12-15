from datetime import datetime
from decimal import Decimal
from typing import NamedTuple

from psycopg import AsyncConnection
from psycopg.rows import class_row

from settings import DATABASE_URL


class SubscriptionPaymentContext(NamedTuple):
    discord_id: int | None
    user_id: int | None
    subscription_level: str | None
    billing_interval: str | None


async def RecordPayment(
    *,
    discord_id: int | None,
    user_id: int | None,
    payment_date: datetime | None,
    amount: Decimal | None,
    checkout_session_id: str,
    subscription_id: str | None,
    subscription_level: str | None,
    billing_interval: str | None,
    stripe_event_id: str,
) -> bool:
    """Record a paid checkout using the public.payments schema.

    Return False when the Stripe event was already saved.
    """
    async with (
        await AsyncConnection.connect(DATABASE_URL) as conn,
        conn.cursor() as cur,
    ):
        await cur.execute(
            """
            INSERT INTO public.payments (
                discord_id,
                user_id,
                "date",
                amount,
                stripe_checkout_session_id,
                stripe_subscription_id,
                stripe_event_id,
                subscription_level,
                billing_interval
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (stripe_event_id) DO NOTHING
            RETURNING stripe_event_id
            """,
            (
                discord_id,
                user_id,
                payment_date,
                amount,
                checkout_session_id,
                subscription_id,
                stripe_event_id,
                subscription_level,
                billing_interval,
            ),
        )
        return await cur.fetchone() is not None


async def GetSubscriptionPaymentContext(
    subscription_id: str,
) -> SubscriptionPaymentContext | None:
    """Find the Discord account associated with a previously recorded subscription."""
    async with (
        await AsyncConnection.connect(DATABASE_URL) as conn,
        conn.cursor(row_factory=class_row(SubscriptionPaymentContext)) as cur,
    ):
        await cur.execute(
            """
            SELECT discord_id, user_id, subscription_level, billing_interval
            FROM public.payments
            WHERE stripe_subscription_id = %s
              AND (discord_id IS NOT NULL OR user_id IS NOT NULL)
            ORDER BY "date" ASC NULLS LAST, id ASC
            LIMIT 1
            """,
            [subscription_id],
        )
        return await cur.fetchone()


async def RecordInvoicePayment(
    *,
    discord_id: int | None,
    user_id: int | None,
    payment_date: datetime | None,
    amount: Decimal | None,
    invoice_id: str,
    subscription_id: str,
    subscription_level: str | None,
    billing_interval: str | None,
    stripe_event_id: str,
    period_start: datetime | None,
    period_end: datetime | None,
) -> bool:
    """Record a recurring Stripe invoice, ignoring webhook event retries."""
    async with (
        await AsyncConnection.connect(DATABASE_URL) as conn,
        conn.cursor() as cur,
    ):
        await cur.execute(
            """
            INSERT INTO public.payments (
                discord_id,
                user_id,
                "date",
                amount,
                stripe_invoice_id,
                stripe_subscription_id,
                stripe_event_id,
                subscription_level,
                billing_interval,
                period_start,
                period_end
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (stripe_event_id) DO NOTHING
            RETURNING stripe_event_id
            """,
            (
                discord_id,
                user_id,
                payment_date,
                amount,
                invoice_id,
                subscription_id,
                stripe_event_id,
                subscription_level,
                billing_interval,
                period_start,
                period_end,
            ),
        )
        return await cur.fetchone() is not None
