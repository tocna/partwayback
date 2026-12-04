from django.contrib import admin

from .models import CreditTransaction, Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ("user_id", "email", "balance", "created_at")
    search_fields = ("user_id", "email")
    # Balances change only through credits.services so the ledger stays correct.
    readonly_fields = ("user_id", "email", "balance", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CreditTransaction)
class CreditTransactionAdmin(admin.ModelAdmin):
    list_display = ("created_at", "wallet", "kind", "amount", "balance_after", "reference")
    list_filter = ("kind",)
    search_fields = ("wallet__user_id", "wallet__email", "reference")
    readonly_fields = [f.name for f in CreditTransaction._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
