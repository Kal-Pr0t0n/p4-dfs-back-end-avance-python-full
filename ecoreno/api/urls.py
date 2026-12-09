"""Route de l'API REST EcoRéno."""

from django.urls import path

from ecoreno.api.views import LoginAPIView

urlpatterns = [
    path("auth/login", LoginAPIView.as_view(), name="api-login"),
]
