from django.urls import path

from . import views

urlpatterns = [
    path("packs/", views.PackListView.as_view()),
    path("checkout/", views.CheckoutView.as_view()),
    path("verify/<str:reference>/", views.VerifyView.as_view()),
    path("webhook/paystack/", views.PaystackWebhookView.as_view()),
]
