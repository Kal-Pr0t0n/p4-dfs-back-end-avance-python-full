"""Routes web (Django Templates) pour EcoRéno."""

from django.urls import path

from ecoreno.web.views import (
    demande_list_placeholder_view,
    login_view,
    logout_view,
)

app_name = "ecoreno_web"

urlpatterns = [
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("demandes/", demande_list_placeholder_view, name="demande_list"),
]
