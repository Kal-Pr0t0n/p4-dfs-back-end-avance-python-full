"""Vues Web (DJANGO Templates) pour EcoRéno."""

import uuid
from decimal import Decimal, InvalidOperation

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import (
    Http404,
    HttpRequest,
    HttpResponse,
    HttpResponseForbidden,
)
from django.shortcuts import redirect, render

from ecoreno.exceptions import BusinessRuleError, PermissionDeniedError, ResourceNotFoundError
from ecoreno.models import StatutDemandeRef, TypeRenovationRef, User
from ecoreno.services import (
    create_demande,
    get_allowed_next_statuts,
    get_demande_by_id,
    list_demandes,
    update_demande,
)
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
        "statuts": StatutDemandeRef.objects.filter(est_actif=True),
        "types": TypeRenovationRef.objects.filter(est_actif=True),
        "selected_statut": statut or "",
        "selected_type": type_renovation or "",
        "error": error,
    }
    return render(request, "ecoreno/demande_list.html", context)


@login_required
def demande_detail_view(request: HttpRequest, demande_id: uuid.UUID) -> HttpResponse:
    """Affiche et met à jour une demande (US4, US5, US6, RG2-RG4)."""
    try:
        demande = get_demande_by_id(demande_id)
    except ResourceNotFoundError as exc:
        raise Http404(str(exc)) from exc

    assert isinstance(request.user, User)
    can_edit = request.user.is_admin or demande.employe_id == request.user.id
    error: str | None = None

    if request.method == "POST":
        montant_raw = request.POST.get("montant_estime", "").strip()
        montant_val: Decimal | None = None
        if montant_raw:
            try:
                montant_val = Decimal(montant_raw)
            except InvalidOperation:
                error = "Montant estimé invalide."

        nouvel_employe: User | None = None
        employe_id_raw = request.POST.get("employe", "").strip()
        if employe_id_raw:
            nouvel_employe = User.objects.filter(id=employe_id_raw).first()

        nouveau_statut: StatutDemandeRef | None = None
        statut_code_raw = request.POST.get("statut", "").strip()
        if statut_code_raw:
            nouveau_statut = StatutDemandeRef.objects.filter(code=statut_code_raw).first()
            if nouveau_statut is None:
                error = f"Statut invalide : {statut_code_raw}"

        if error is None:
            try:
                update_demande(
                    user=request.user,
                    demande=demande,
                    description=request.POST.get("description"),
                    nouveau_statut=nouveau_statut,
                    montant_estime=montant_val,
                    nouvel_employe=nouvel_employe,
                )
            except PermissionDeniedError as exc:
                return HttpResponseForbidden(str(exc))
            except BusinessRuleError as exc:
                error = str(exc)
            else:
                return redirect("ecoreno_web:demande_detail", demande_id=demande.id)

    statut_choices = [demande.statut, *get_allowed_next_statuts(demande.statut)]
    context = {
        "demande": demande,
        "can_edit": can_edit,
        "statut_choices": statut_choices,
        "employes": User.objects.all().order_by("nom") if request.user.is_admin else [],
        "error": error,
    }
    return render(request, "ecoreno/demande_detail.html", context)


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
