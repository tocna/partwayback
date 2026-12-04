from django.contrib import admin

from .models import Generation


@admin.register(Generation)
class GenerationAdmin(admin.ModelAdmin):
    list_display = ("id", "user_id", "style", "status", "cost", "created_at")
    list_filter = ("status", "style")
    search_fields = ("id", "user_id", "fal_request_id")
    readonly_fields = [f.name for f in Generation._meta.fields]

    def has_add_permission(self, request):
        return False