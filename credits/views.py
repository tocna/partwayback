from rest_framework.response import Response
from rest_framework.views import APIView

from . import services


class BalanceView(APIView):
    """GET /api/credits/balance/  (creates the wallet and grants free credits on first call)."""

    def get(self, request):
        wallet = services.get_or_create_wallet(request.user.id, request.user.email)
        return Response({"balance": wallet.balance})


class TransactionListView(APIView):
    """GET /api/credits/transactions/?limit=50"""

    def get(self, request):
        wallet = services.get_or_create_wallet(request.user.id, request.user.email)
        try:
            limit = min(max(int(request.query_params.get("limit", 50)), 1), 100)
        except ValueError:
            limit = 50

        results = [
            {
                "id": str(t.id),
                "kind": t.kind,
                "amount": t.amount,
                "balance_after": t.balance_after,
                "description": t.description,
                "created_at": t.created_at,
            }
            for t in wallet.transactions.all()[:limit]
        ]
        return Response({"balance": wallet.balance, "results": results})
