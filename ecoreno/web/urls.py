"""Routes web (Django Templates) pour EcoRéno."""

from django.urls import path

from ecoreno.web.views import (
    demande_create_view,
    demande_detail_view,
    demande_list_view,
    login_view,
    logout_view,
)

app_name = "ecoreno_web"

urlpatterns = [
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("demandes/", demande_list_view, name="demande_list"),
    path("demandes/nouvelle/", demande_create_view, name="demande_create"),
    path("demandes/<uuid:demande_id>/", demande_detail_view, name="demande_detail"),
]
