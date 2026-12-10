"""Route de l'API REST EcoRéno."""

from django.urls import path

from ecoreno.api.views import (
    ClientListCreateAPIView,
    DemandeDetailAPIView,
    DemandeListCreateAPIView,
    LoginAPIView,
)

urlpatterns = [
    path("auth/login", LoginAPIView.as_view(), name="api-login"),
    path("clients", ClientListCreateAPIView.as_view(), name="api-clients"),
    path("demandes", DemandeListCreateAPIView.as_view(), name="api-demandes"),
    path("demandes/<uuid:demande_id>", DemandeDetailAPIView.as_view(), name="api-demande-detail"),
]
