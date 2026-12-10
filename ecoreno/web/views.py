"""Vues Web (DJANGO Templates) pour EcoRéno."""

import uuid

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from ecoreno.exceptions import BusinessRuleError, ResourceNotFoundError
from ecoreno.models import StatutDemande, TypeRenovation, User
from ecoreno.services import create_demande, get_demande_by_id, list_demandes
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
def demande_list_view(request: HttpRequest) -> HttpResponse:
    """Liste et filtre les demandes en fonction du statut et du type."""
    statut = request.GET.get("statut") or None
    type_renovation = request.GET.get("type") or None
    error: str | None = None
    try:
        demandes = list_demandes(statut=statut, type_renovation=type_renovation)
    except BusinessRuleError as exc:
        error = str(exc)
        demandes = list_demandes()

    context = {
        "demandes": demandes,
        "statuts": StatutDemande.choices,
        "types": TypeRenovation.choices,
        "selected_statut": statut or "",
        "selected_type": type_renovation or "",
        "error": error,
    }
    return render(request, "ecoreno/demande_list.html", context)


@login_required
def demande_detail_view(request: HttpRequest, demande_id: uuid.UUID) -> HttpResponse:
    try:
        demande = get_demande_by_id(demande_id)
    except ResourceNotFoundError as exc:
        raise Http404(str(exc)) from exc

    return render(request, "ecoreno/demande_detail.html", {"demande": demande})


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
