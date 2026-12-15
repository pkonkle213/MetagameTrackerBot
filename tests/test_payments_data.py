import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from data import payments_data


class FakeCursor:
    def __init__(self, returned_row):
        self.returned_row = returned_row
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def execute(self, command, parameters):
        self.command = command
        self.parameters = parameters

    async def fetchone(self):
        return self.returned_row


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    def cursor(self, **_kwargs):
        return self.fake_cursor


class PaymentsDataTests(unittest.IsolatedAsyncioTestCase):
    async def test_insert_uses_event_id_conflict_guard(self):
        cursor = FakeCursor(("evt_123",))
        connection = FakeConnection(cursor)

        with patch.object(
            payments_data.AsyncConnection,
            "connect",
            new_callable=AsyncMock,
            return_value=connection,
        ):
            inserted = await payments_data.RecordPayment(
                discord_id=456,
                user_id=123,
                payment_date=datetime(2026, 11, 9, 22, 1),
                amount=Decimal("10.00"),
                checkout_session_id="cs_123",
                subscription_id="sub_123",
                subscription_level="store",
                billing_interval="month",
                stripe_event_id="evt_123",
            )

        self.assertTrue(inserted)
        self.assertIn("ON CONFLICT (stripe_event_id) DO NOTHING", cursor.command)
        self.assertIn("stripe_checkout_session_id", cursor.command)
        self.assertIn("stripe_subscription_id", cursor.command)
        self.assertEqual(
            cursor.parameters,
            (
                456,
                123,
                datetime(2026, 11, 9, 22, 1),
                Decimal("10.00"),
                "cs_123",
                "sub_123",
                "evt_123",
                "store",
                "month",
            ),
        )

    async def test_duplicate_event_returns_false(self):
        cursor = FakeCursor(None)
        connection = FakeConnection(cursor)

        with patch.object(
            payments_data.AsyncConnection,
            "connect",
            new_callable=AsyncMock,
            return_value=connection,
        ):
            inserted = await payments_data.RecordPayment(
                discord_id=456,
                user_id=123,
                payment_date=None,
                amount=Decimal("10.00"),
                checkout_session_id="cs_123",
                subscription_id="sub_123",
                subscription_level="store",
                billing_interval="month",
                stripe_event_id="evt_123",
            )

        self.assertFalse(inserted)

    async def test_finds_account_from_subscription_id(self):
        context = payments_data.SubscriptionPaymentContext(
            discord_id=456,
            user_id=123,
            subscription_level="player",
            billing_interval="month",
        )
        cursor = FakeCursor(context)
        connection = FakeConnection(cursor)

        with patch.object(
            payments_data.AsyncConnection,
            "connect",
            new_callable=AsyncMock,
            return_value=connection,
        ):
            result = await payments_data.GetSubscriptionPaymentContext("sub_123")

        self.assertEqual(result, context)
        self.assertIn("stripe_subscription_id = %s", cursor.command)
        self.assertEqual(cursor.parameters, ["sub_123"])

    async def test_records_invoice_payment_and_period(self):
        cursor = FakeCursor(("evt_invoice",))
        connection = FakeConnection(cursor)
        period_start = datetime(2026, 12, 1, tzinfo=timezone.utc)
        period_end = datetime(2027, 1, 1, tzinfo=timezone.utc)

        with patch.object(
            payments_data.AsyncConnection,
            "connect",
            new_callable=AsyncMock,
            return_value=connection,
        ):
            inserted = await payments_data.RecordInvoicePayment(
                discord_id=456,
                user_id=123,
                payment_date=datetime(2026, 12, 1, 12),
                amount=Decimal("5.00"),
                invoice_id="in_123",
                subscription_id="sub_123",
                subscription_level="player",
                billing_interval="month",
                stripe_event_id="evt_invoice",
                period_start=period_start,
                period_end=period_end,
            )

        self.assertTrue(inserted)
        self.assertIn("stripe_invoice_id", cursor.command)
        self.assertIn("ON CONFLICT (stripe_event_id) DO NOTHING", cursor.command)
        self.assertEqual(
            cursor.parameters,
            (
                456,
                123,
                datetime(2026, 12, 1, 12),
                Decimal("5.00"),
                "in_123",
                "sub_123",
                "evt_invoice",
                "player",
                "month",
                period_start,
                period_end,
            ),
        )


if __name__ == "__main__":
    unittest.main()
