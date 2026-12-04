# Face Styles Backend (Django)

Step 1: credits. Supabase handles login, Railway Postgres stores wallets, Replicate comes next.

## Credit rules

| Rule | Behaviour |
|---|---|
| Signup bonus | 2 free credits, granted once, the first time a user hits the API |
| Cost | 1 credit per generation (per style overrides in `credits/pricing.py`) |
| Flow | spend first, call Replicate, refund automatically if it fails |
| Safety | atomic conditional update, balance can never go below 0 |
| Retries | every spend, refund, bonus and payment is idempotent by `reference` |
| Audit | every change is a row in `CreditTransaction`, balance always equals the ledger sum |
| Anonymous users | rejected, so they cannot farm free credits |

Change the numbers with env vars `FREE_SIGNUP_CREDITS` and `DEFAULT_GENERATION_COST`.

## Using it from other code

```python
from credits import services
from credits.pricing import cost_for_style
from credits.exceptions import InsufficientCredits

cost = cost_for_style("anime")
try:
    services.spend_credits(user.id, cost, reference=str(generation.id), description="anime")
except InsufficientCredits:
    ...  # return HTTP 402 and show the buy credits screen

# if Replicate fails:
services.refund_spend(user.id, reference=str(generation.id), reason="Replicate failed")

# later, from the payment webhook:
services.grant_purchased_credits(user_id, 10, reference=payment_reference)
```

## API

All requests need `Authorization: Bearer <Supabase access token>`.

* `GET /api/credits/balance/` returns `{"balance": 2}`
* `GET /api/credits/transactions/?limit=50` returns the balance and recent ledger rows
* `GET /health/` for Railway health checks

## Run locally

```bash
pip install -r requirements.txt
cp .env.example .env        # fill in SUPABASE_URL
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
python manage.py test credits
```

Give a user credits by hand: `python manage.py grant_credits <supabase-user-uuid> 5 --reason "promo"`

## Deploy on Railway

1. Push this folder to GitHub, create a Railway service from the repo.
2. Add a Postgres service. In the Django service add variable `DATABASE_URL` referencing the Postgres service's `DATABASE_URL`.
3. Set variables: `SECRET_KEY`, `SUPABASE_URL`, `CORS_ALLOWED_ORIGINS`. Add `SUPABASE_JWT_SECRET` only if your Supabase project still uses the legacy HS256 secret.
4. Deploy. The `Procfile` runs collectstatic, migrations, then gunicorn. Set the health check path to `/health/`.

## Next steps

Replicate generation endpoint, image storage in Supabase Storage, Paystack or Flutterwave credit packs.
