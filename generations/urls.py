from django.urls import path

from . import style_views, views

urlpatterns = [
    path("", views.GenerationListCreateView.as_view()),
    path("styles/", style_views.StyleListView.as_view()),
    path("<uuid:pk>/", views.GenerationDetailView.as_view()),
]