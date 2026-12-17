"""Formulaires Django pour l'interface web EcoRéno."""

from django import forms

from ecoreno.models import Client, TypeRenovationRef


class DemandeCreateForm(forms.Form):
    """Formulaire de création d'une demande de rénovation."""

    client = forms.ModelChoiceField(queryset=Client.objects.all(), label="Client")
    type_renovation = forms.ModelChoiceField(
        queryset=TypeRenovationRef.objects.filter(est_actif=True),
        label="Type de rénovation",
    )
    description = forms.CharField(widget=forms.Textarea(attrs={"rows": 4}), label="Description")
    montant_estime = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        min_value=0,
        label="Montant estimé (€, optionnel)",
    )
