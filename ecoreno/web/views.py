"""Vues Web (DJANGO Templates) pour EcoRéno."""

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from ecoreno.exceptions import BusinessRuleError
from ecoreno.models import User
from ecoreno.services import create_demande
from ecoreno.web.forms import DemandeCreateForm


def login_view(request: HttpRequest) -> HttpResponse:
    """Affiche et traite le formulaire d'authentification de l'employé."""
    error: str | None = None
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            return redirect("ecoreno_web:demande_list")
        error = "Identifiants invalides."
    return render(request, "ecoreno/login.html", {"error": error})


def logout_view(request: HttpRequest) -> HttpResponse:
    """Déconnecte l'Employé sur POST et redirige vers /login/."""
    if request.method == "POST":
        logout(request)
    return redirect("ecoreno_web:login")


@login_required
def demande_list_placeholder_view(request: HttpRequest) -> HttpResponse:
    """Page temporaire de liste des demandes (remplcacé en Trance 3)."""
    return render(request, "ecoreno/demande_list_placeholder.html")


@login_required
def demande_create_view(request: HttpRequest) -> HttpResponse:
    """Page de formulaire de création d'une nouvelle demande"""
    if request.method == "POST":
        form = DemandeCreateForm(request.POST)

        if form.is_valid():
            assert isinstance(request.user, User)
            try:
                create_demande(
                    client=form.cleaned_data["client"],
                    employe=request.user,
                    description=form.cleaned_data["description"],
                    type_renovation=form.cleaned_data["type_renovation"],
                    montant_estime=form.cleaned_data.get("montant_estime"),
                )
            except BusinessRuleError as exc:
                form.add_error(None, str(exc))
            else:
                return redirect("ecoreno_web:demande_list")
    else:
        form = DemandeCreateForm()
    return render(request, "ecoreno/demande_form.html", {"form": form})
