"""Interface Django Admin pour administrer types, statuts et transitions sans code."""

from django.contrib import admin

from ecoreno.models import (
    Client,
    Demande,
    StatutDemandeRef,
    TransitionStatut,
    TypeRenovationRef,
    User,
)


@admin.register(TypeRenovationRef)
class TypeRenovationRefAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("code", "libelle", "bareme_estimation", "est_actif")
    list_filter = ("est_actif",)


@admin.register(StatutDemandeRef)
class StatutDemandeRefAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = (
        "ordre",
        "code",
        "libelle",
        "icone",
        "est_initial",
        "est_final",
        "applique_bareme",
    )
    list_filter = ("est_initial", "est_final", "est_actif")


@admin.register(TransitionStatut)
class TransitionStatutAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("statut_source", "statut_cible", "est_active")
    list_filter = ("est_active", "statut_source")


admin.site.register(User)
admin.site.register(Client)
admin.site.register(Demande)
