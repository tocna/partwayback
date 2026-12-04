from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("reference", "user_id", "pack_id", "credits", "amount_kobo", "status", "created_at")
    list_filter = ("status", "pack_id")
    search_fields = ("reference", "user_id")
    readonly_fields = [f.name for f in Payment._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
