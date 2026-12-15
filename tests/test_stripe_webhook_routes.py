import hashlib
import hmac
import json
import os
import time
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, Mock, patch

from aiohttp.test_utils import TestClient, TestServer

for environment_key, default_value in {
    "DATABASE_URL": "postgresql://test:test@localhost/test",
    "DISCORD_TOKEN": "test-token",
    "BOT_GUILD_ID": "1",
    "DATA_GUILD_ID": "2",
    "FIVE6_GUILD_ID": "3",
    "BOT_ERROR_ID": "4",
    "BOT_CLAIMSTREAM_ID": "5",
    "BOT_LOG_CHANNELID": "6",
    "BOT_URL_INSTALL": "https://example.com/install",
    "BOT_URL_SOP": "https://example.com/sop",
    "BOT_URL_FEEDBACK": "https://example.com/feedback",
    "PHIL_USERID": "7",
}.items():
    os.environ.setdefault(environment_key, default_value)

from services import stripe_webhook_service


class StripeWebhookRouteTests(unittest.IsolatedAsyncioTestCase):
    signing_secret = "whsec_test_signing_secret"
    event_payload = json.dumps(
        {
            "id": "evt_test",
            "object": "event",
            "type": "payment_intent.created",
            "data": {"object": {"id": "pi_test"}},
        },
        separators=(",", ":"),
    )

    async def asyncSetUp(self):
        self.bot = Mock()
        self.client = TestClient(TestServer(stripe_webhook_service.create_web_app(self.bot)))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()

    def make_signature(self, payload: str) -> str:
        timestamp = int(time.time())
        signed_payload = f"{timestamp}.{payload}".encode("utf-8")
        signature = hmac.new(
            self.signing_secret.encode("utf-8"),
            signed_payload,
            hashlib.sha256,
        ).hexdigest()
        return f"t={timestamp},v1={signature}"

    async def test_accepts_valid_signed_test_event(self):
        with patch.object(
            stripe_webhook_service.settings,
            "STRIPE_WEBHOOK_SECRET",
            self.signing_secret,
        ):
            response = await self.client.post(
                "/stripe/webhook",
                data=self.event_payload,
                headers={"Stripe-Signature": self.make_signature(self.event_payload)},
            )

        self.assertEqual(response.status, 200)
        self.assertEqual(await response.text(), "OK")

    async def test_persists_paid_subscription_checkout_details(self):
        event = {
            "id": "evt_checkout",
            "created": int(datetime(2026, 11, 9, 22, 1, tzinfo=timezone.utc).timestamp()),
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_checkout",
                    "mode": "subscription",
                    "payment_status": "paid",
                    "amount_total": 1000,
                    "subscription": "sub_test",
                    "metadata": {
                        "discord_user_id": "123456",
                        "discord_guild_id": "654321",
                        "discord_user_name": "Test User",
                        "tier": "store",
                        "billing_interval": "month",
                    },
                }
            },
        }
        self.bot.fetch_user = AsyncMock()
        self.bot.fetch_user.return_value.send = AsyncMock()
        confirmation_channel = Mock()
        confirmation_channel.send = AsyncMock()
        self.bot.get_channel.return_value = confirmation_channel

        with (
            patch.object(
            stripe_webhook_service.settings,
            "STRIPE_WEBHOOK_SECRET",
            self.signing_secret,
            ),
            patch.object(
                stripe_webhook_service.stripe.Webhook,
                "construct_event",
                return_value=Mock(to_dict=lambda: event),
            ),
            patch.object(
                stripe_webhook_service.payments_data,
                "RecordPayment",
                new_callable=AsyncMock,
                return_value=True,
            ) as record_payment,
            patch.object(
                stripe_webhook_service.apu,
                "UpdatePaidStores",
                new_callable=AsyncMock,
            ) as update_paid_stores,
            patch.object(
                stripe_webhook_service.apu,
                "UpdatePaidUsers",
                new_callable=AsyncMock,
            ) as update_paid_users,
        ):
            response = await self.client.post(
                "/stripe/webhook",
                data="{}",
                headers={"Stripe-Signature": "test-signature"},
            )

        self.assertEqual(response.status, 200)
        record_payment.assert_awaited_once_with(
            discord_id=654321,
            user_id=123456,
            payment_date=datetime(2026, 11, 9, 22, 1),
            amount=Decimal("10.00"),
            checkout_session_id="cs_test_checkout",
            subscription_id="sub_test",
            subscription_level="store",
            billing_interval="month",
            stripe_event_id="evt_checkout",
        )
        update_paid_stores.assert_awaited_once()
        update_paid_users.assert_not_awaited()
        self.bot.fetch_user.assert_awaited_once_with(123456)
        self.bot.fetch_user.return_value.send.assert_awaited_once()
        user_confirmation = self.bot.fetch_user.return_value.send.await_args.args[0]
        self.assertIn(
            "please reach out to metagametrackerbot@gmail.com",
            user_confirmation,
        )
        self.bot.get_channel.assert_called_once_with(
            stripe_webhook_service.settings.BOTLOGCHANNEL
        )
        confirmation_channel.send.assert_awaited_once()
        channel_confirmation = confirmation_channel.send.await_args.args[0]
        self.assertIn("Stripe subscription payment received", channel_confirmation)
        self.assertIn("$10.00 USD", channel_confirmation)
        self.assertIn("Store", channel_confirmation)
        self.assertIn(
            "Paid store access was refreshed successfully",
            channel_confirmation,
        )
        self.assertIn("cs_test_checkout", channel_confirmation)

    async def test_player_checkout_updates_paid_users_after_recording(self):
        event = {
            "id": "evt_player_checkout",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_player_checkout",
                    "mode": "subscription",
                    "payment_status": "paid",
                    "amount_total": 500,
                    "metadata": {
                        "discord_user_id": "123456",
                        "tier": "player",
                        "billing_interval": "month",
                    },
                }
            },
        }
        self.bot.fetch_user = AsyncMock()
        self.bot.fetch_user.return_value.send = AsyncMock()
        confirmation_channel = Mock()
        confirmation_channel.send = AsyncMock()
        self.bot.get_channel.return_value = confirmation_channel

        with (
            patch.object(
                stripe_webhook_service.settings,
                "STRIPE_WEBHOOK_SECRET",
                self.signing_secret,
            ),
            patch.object(
                stripe_webhook_service.stripe.Webhook,
                "construct_event",
                return_value=Mock(to_dict=lambda: event),
            ),
            patch.object(
                stripe_webhook_service.payments_data,
                "RecordPayment",
                new_callable=AsyncMock,
                return_value=True,
            ) as record_payment,
            patch.object(
                stripe_webhook_service.apu,
                "UpdatePaidUsers",
                new_callable=AsyncMock,
            ) as update_paid_users,
            patch.object(
                stripe_webhook_service.apu,
                "UpdatePaidStores",
                new_callable=AsyncMock,
            ) as update_paid_stores,
        ):
            response = await self.client.post(
                "/stripe/webhook",
                data="{}",
                headers={"Stripe-Signature": "test-signature"},
            )

        self.assertEqual(response.status, 200)
        record_payment.assert_awaited_once()
        update_paid_users.assert_awaited_once()
        update_paid_stores.assert_not_awaited()
        self.bot.get_channel.assert_called_once_with(
            stripe_webhook_service.settings.BOTLOGCHANNEL
        )
        confirmation_channel.send.assert_awaited_once()
        channel_confirmation = confirmation_channel.send.await_args.args[0]
        self.assertIn("Stripe subscription payment received", channel_confirmation)
        self.assertIn(
            "Paid player access was refreshed successfully",
            channel_confirmation,
        )

    async def test_records_and_notifies_paid_subscription_renewal(self):
        paid_at = int(datetime(2026, 12, 9, 22, 1, tzinfo=timezone.utc).timestamp())
        period_start = int(
            datetime(2026, 12, 9, tzinfo=timezone.utc).timestamp()
        )
        period_end = int(
            datetime(2027, 1, 9, tzinfo=timezone.utc).timestamp()
        )
        event = {
            "id": "evt_renewal",
            "created": paid_at,
            "type": "invoice.paid",
            "data": {
                "object": {
                    "id": "in_renewal",
                    "subscription": "sub_monthly",
                    "billing_reason": "subscription_cycle",
                    "amount_paid": 500,
                    "currency": "usd",
                    "status_transitions": {"paid_at": paid_at},
                    "lines": {
                        "data": [
                            {
                                "period": {
                                    "start": period_start,
                                    "end": period_end,
                                }
                            }
                        ]
                    },
                }
            },
        }
        context = stripe_webhook_service.payments_data.SubscriptionPaymentContext(
            discord_id=654321,
            user_id=123456,
            subscription_level="player",
            billing_interval="month",
        )
        self.bot.fetch_user = AsyncMock()
        self.bot.fetch_user.return_value.send = AsyncMock()
        confirmation_channel = Mock()
        confirmation_channel.send = AsyncMock()
        self.bot.get_channel.return_value = confirmation_channel

        with (
            patch.object(
                stripe_webhook_service.settings,
                "STRIPE_WEBHOOK_SECRET",
                self.signing_secret,
            ),
            patch.object(
                stripe_webhook_service.stripe.Webhook,
                "construct_event",
                return_value=Mock(to_dict=lambda: event),
            ),
            patch.object(
                stripe_webhook_service.payments_data,
                "GetSubscriptionPaymentContext",
                new_callable=AsyncMock,
                return_value=context,
            ) as get_context,
            patch.object(
                stripe_webhook_service.payments_data,
                "RecordInvoicePayment",
                new_callable=AsyncMock,
                return_value=True,
            ) as record_invoice,
            patch.object(
                stripe_webhook_service.apu,
                "UpdatePaidUsers",
                new_callable=AsyncMock,
            ) as update_paid_users,
        ):
            response = await self.client.post(
                "/stripe/webhook",
                data="{}",
                headers={"Stripe-Signature": "test-signature"},
            )

        self.assertEqual(response.status, 200)
        get_context.assert_awaited_once_with("sub_monthly")
        record_invoice.assert_awaited_once_with(
            discord_id=654321,
            user_id=123456,
            payment_date=datetime(2026, 12, 9, 22, 1),
            amount=Decimal("5.00"),
            invoice_id="in_renewal",
            subscription_id="sub_monthly",
            subscription_level="player",
            billing_interval="month",
            stripe_event_id="evt_renewal",
            period_start=datetime(2026, 12, 9, tzinfo=timezone.utc),
            period_end=datetime(2027, 1, 9, tzinfo=timezone.utc),
        )
        update_paid_users.assert_awaited_once()
        self.bot.fetch_user.assert_awaited_once_with(123456)
        user_message = self.bot.fetch_user.return_value.send.await_args.args[0]
        self.assertIn("monthly subscription renewal was paid", user_message)
        self.assertIn("5.00 USD", user_message)
        confirmation = confirmation_channel.send.await_args.args[0]
        self.assertIn("Stripe subscription renewal paid", confirmation)
        self.assertIn("in_renewal", confirmation)

    async def test_ignores_initial_subscription_invoice(self):
        event = {
            "id": "evt_initial_invoice",
            "type": "invoice.paid",
            "data": {
                "object": {
                    "id": "in_initial",
                    "subscription": "sub_monthly",
                    "billing_reason": "subscription_create",
                    "amount_paid": 500,
                    "currency": "usd",
                }
            },
        }

        with (
            patch.object(
                stripe_webhook_service.settings,
                "STRIPE_WEBHOOK_SECRET",
                self.signing_secret,
            ),
            patch.object(
                stripe_webhook_service.stripe.Webhook,
                "construct_event",
                return_value=Mock(to_dict=lambda: event),
            ),
            patch.object(
                stripe_webhook_service.payments_data,
                "RecordInvoicePayment",
                new_callable=AsyncMock,
            ) as record_invoice,
        ):
            response = await self.client.post(
                "/stripe/webhook",
                data="{}",
                headers={"Stripe-Signature": "test-signature"},
            )

        self.assertEqual(response.status, 200)
        record_invoice.assert_not_awaited()

    async def test_duplicate_checkout_event_is_not_notified_again(self):
        event = {
            "id": "evt_duplicate",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_duplicate",
                    "mode": "subscription",
                    "payment_status": "paid",
                    "amount_total": 500,
                    "subscription": "sub_duplicate",
                    "metadata": {"discord_user_id": "123456"},
                }
            },
        }
        self.bot.fetch_user = AsyncMock()

        with (
            patch.object(
                stripe_webhook_service.settings,
                "STRIPE_WEBHOOK_SECRET",
                self.signing_secret,
            ),
            patch.object(
                stripe_webhook_service.stripe.Webhook,
                "construct_event",
                return_value=Mock(to_dict=lambda: event),
            ),
            patch.object(
                stripe_webhook_service.payments_data,
                "RecordPayment",
                new_callable=AsyncMock,
                return_value=False,
            ) as record_payment,
            patch.object(
                stripe_webhook_service.apu,
                "UpdatePaidUsers",
                new_callable=AsyncMock,
            ) as update_paid_users,
            patch.object(
                stripe_webhook_service.apu,
                "UpdatePaidStores",
                new_callable=AsyncMock,
            ) as update_paid_stores,
        ):
            response = await self.client.post(
                "/stripe/webhook",
                data="{}",
                headers={"Stripe-Signature": "test-signature"},
            )

        self.assertEqual(response.status, 200)
        record_payment.assert_awaited_once()
        update_paid_users.assert_not_awaited()
        update_paid_stores.assert_not_awaited()
        self.bot.fetch_user.assert_not_awaited()

    async def test_skips_unpaid_checkout_without_recording_payment(self):
        event = {
            "id": "evt_unpaid",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_unpaid",
                    "mode": "subscription",
                    "payment_status": "unpaid",
                }
            },
        }

        with (
            patch.object(
                stripe_webhook_service.settings,
                "STRIPE_WEBHOOK_SECRET",
                self.signing_secret,
            ),
            patch.object(
                stripe_webhook_service.stripe.Webhook,
                "construct_event",
                return_value=Mock(to_dict=lambda: event),
            ),
            patch.object(
                stripe_webhook_service.payments_data,
                "RecordPayment",
                new_callable=AsyncMock,
                return_value=True,
            ) as record_payment,
        ):
            response = await self.client.post(
                "/stripe/webhook",
                data="{}",
                headers={"Stripe-Signature": "test-signature"},
            )

        self.assertEqual(response.status, 200)
        record_payment.assert_not_awaited()

    async def test_rejects_invalid_signature(self):
        with patch.object(
            stripe_webhook_service.settings,
            "STRIPE_WEBHOOK_SECRET",
            self.signing_secret,
        ):
            response = await self.client.post(
                "/stripe/webhook",
                data=self.event_payload,
                headers={"Stripe-Signature": "t=1,v1=invalid"},
            )

        self.assertEqual(response.status, 400)
        self.assertEqual(await response.text(), "Invalid signature")

    async def test_serves_homepage_and_legal_get_routes(self):
        health_response = await self.client.get("/")
        privacy_response = await self.client.get("/privacy")
        terms_response = await self.client.get("/terms")

        self.assertEqual(health_response.status, 200)
        homepage = await health_response.text()
        self.assertIn("Metagame Tracker Bot", homepage)
        self.assertIn('href="/privacy"', homepage)
        self.assertIn('href="/terms"', homepage)
        self.assertEqual(privacy_response.status, 200)
        self.assertIn("text/html", privacy_response.headers["Content-Type"])
        self.assertEqual(terms_response.status, 200)
        self.assertIn("text/html", terms_response.headers["Content-Type"])


if __name__ == "__main__":
    unittest.main()
