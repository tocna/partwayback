from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health),
    path("api/credits/", include("credits.urls")),
    path("api/generations/", include("generations.urls")),
    path("api/payments/", include("payments.urls")),
]