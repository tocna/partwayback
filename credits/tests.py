import threading
import time
import unittest
import uuid

import jwt
from django.db import connection
from django.test import TestCase, TransactionTestCase, override_settings
from rest_framework.test import APIClient

from . import services
from .exceptions import InsufficientCredits, TransactionNotFound
from .models import CreditTransaction, Wallet

SECRET = "test-secret-test-secret-test-secret-test-secret-123"
SUPABASE_URL = "https://test.supabase.co"


def make_token(user_id, **extra):
    claims = {
        "sub": str(user_id),
        "aud": "authenticated",
        "iss": f"{SUPABASE_URL}/auth/v1",
        "exp": int(time.time()) + 3600,
        "email": "user@example.com",
        "role": "authenticated",
    }
    claims.update(extra)
    return jwt.encode(claims, SECRET, algorithm="HS256")


class CreditServiceTests(TestCase):
    def setUp(self):
        self.user = uuid.uuid4()

    def test_new_wallet_gets_two_free_credits_once(self):
        w1 = services.get_or_create_wallet(self.user, "a@b.com")
        w2 = services.get_or_create_wallet(self.user, "a@b.com")
        self.assertEqual(w1.balance, 2)
        self.assertEqual(w2.balance, 2)
        self.assertEqual(Wallet.objects.count(), 1)
        self.assertEqual(CreditTransaction.objects.filter(kind="signup_bonus").count(), 1)

    def test_spend_reduces_balance_and_writes_ledger(self):
        txn = services.spend_credits(self.user, 1, "gen-1", "Style: anime")
        self.assertEqual(txn.amount, -1)
        self.assertEqual(txn.balance_after, 1)
        self.assertEqual(Wallet.objects.get(user_id=self.user).balance, 1)

    def test_cannot_overspend(self):
        services.spend_credits(self.user, 1, "gen-1")
        services.spend_credits(self.user, 1, "gen-2")
        with self.assertRaises(InsufficientCredits):
            services.spend_credits(self.user, 1, "gen-3")
        self.assertEqual(Wallet.objects.get(user_id=self.user).balance, 0)
        self.assertEqual(CreditTransaction.objects.filter(kind="spend").count(), 2)

    def test_cannot_spend_more_than_balance_in_one_go(self):
        with self.assertRaises(InsufficientCredits):
            services.spend_credits(self.user, 3, "gen-big")
        self.assertEqual(Wallet.objects.get(user_id=self.user).balance, 2)

    def test_spend_is_idempotent(self):
        services.spend_credits(self.user, 1, "gen-1")
        services.spend_credits(self.user, 1, "gen-1")
        self.assertEqual(Wallet.objects.get(user_id=self.user).balance, 1)
        self.assertEqual(CreditTransaction.objects.filter(kind="spend").count(), 1)

    def test_refund_restores_credit_once(self):
        services.spend_credits(self.user, 1, "gen-1")
        services.refund_spend(self.user, "gen-1", "Replicate failed")
        services.refund_spend(self.user, "gen-1", "Replicate failed")
        self.assertEqual(Wallet.objects.get(user_id=self.user).balance, 2)
        self.assertEqual(CreditTransaction.objects.filter(kind="refund").count(), 1)

    def test_refund_unknown_spend_fails(self):
        services.get_or_create_wallet(self.user)
        with self.assertRaises(TransactionNotFound):
            services.refund_spend(self.user, "nope")

    def test_purchase_webhook_is_idempotent(self):
        services.grant_purchased_credits(self.user, 10, "paystack-abc")
        services.grant_purchased_credits(self.user, 10, "paystack-abc")
        self.assertEqual(Wallet.objects.get(user_id=self.user).balance, 12)

    def test_ledger_always_matches_balance(self):
        services.spend_credits(self.user, 1, "g1")
        services.grant_purchased_credits(self.user, 5, "p1")
        services.spend_credits(self.user, 2, "g2")
        services.refund_spend(self.user, "g1")
        wallet = Wallet.objects.get(user_id=self.user)
        total = sum(t.amount for t in wallet.transactions.all())
        self.assertEqual(total, wallet.balance)

    def test_adjustment(self):
        services.adjust_credits(self.user, 3, "promo")
        self.assertEqual(Wallet.objects.get(user_id=self.user).balance, 5)
        with self.assertRaises(InsufficientCredits):
            services.adjust_credits(self.user, -100)


@unittest.skipUnless(connection.vendor == "postgresql", "Needs PostgreSQL for real concurrency")
class ConcurrencyTests(TransactionTestCase):
    def test_parallel_spends_never_overdraw(self):
        user = uuid.uuid4()
        services.get_or_create_wallet(user)  # balance 2
        results = []

        def worker(i):
            try:
                services.spend_credits(user, 1, f"gen-{i}")
                results.append("ok")
            except InsufficientCredits:
                results.append("insufficient")
            finally:
                connection.close()

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        [t.start() for t in threads]
        [t.join() for t in threads]

        self.assertEqual(results.count("ok"), 2)
        self.assertEqual(Wallet.objects.get(user_id=user).balance, 0)


@override_settings(SUPABASE_URL=SUPABASE_URL, SUPABASE_JWT_SECRET=SECRET)
class CreditApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = uuid.uuid4()

    def auth(self, **extra):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {make_token(self.user, **extra)}")

    def test_requires_auth(self):
        self.assertEqual(self.client.get("/api/credits/balance/").status_code, 401)

    def test_bad_token_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
        self.assertEqual(self.client.get("/api/credits/balance/").status_code, 401)

    def test_wrong_audience_rejected(self):
        self.auth(aud="something-else")
        self.assertEqual(self.client.get("/api/credits/balance/").status_code, 401)

    def test_expired_token_rejected(self):
        self.auth(exp=int(time.time()) - 120)
        self.assertEqual(self.client.get("/api/credits/balance/").status_code, 401)

    def test_anonymous_users_rejected(self):
        self.auth(is_anonymous=True)
        self.assertEqual(self.client.get("/api/credits/balance/").status_code, 401)
        self.assertEqual(Wallet.objects.count(), 0)

    @override_settings(REQUIRE_VERIFIED_EMAIL=True)
    def test_unverified_email_rejected_when_required(self):
        self.auth(user_metadata={"email_verified": False})
        self.assertEqual(self.client.get("/api/credits/balance/").status_code, 401)
        self.assertEqual(Wallet.objects.count(), 0)

    @override_settings(REQUIRE_VERIFIED_EMAIL=True)
    def test_verified_email_accepted_when_required(self):
        self.auth(user_metadata={"email_verified": True})
        self.assertEqual(self.client.get("/api/credits/balance/").status_code, 200)

    def test_first_call_grants_free_credits(self):
        self.auth()
        res = self.client.get("/api/credits/balance/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"balance": 2})
        self.assertEqual(self.client.get("/api/credits/balance/").json(), {"balance": 2})

    def test_transactions_endpoint(self):
        self.auth()
        data = self.client.get("/api/credits/transactions/").json()
        self.assertEqual(data["balance"], 2)
        self.assertEqual(data["results"][0]["kind"], "signup_bonus")

    def test_health(self):
        self.assertEqual(self.client.get("/health/").status_code, 200)