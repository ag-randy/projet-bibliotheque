from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction

from .models import ProfilEtudiant


class BootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            champ.widget.attrs.setdefault("class", "form-control")


class ConnexionForm(BootstrapMixin, AuthenticationForm):
    pass


class InscriptionForm(BootstrapMixin, UserCreationForm):
    nom = forms.CharField(max_length=100)
    prenom = forms.CharField(max_length=100)
    programme = forms.CharField(max_length=150)

    field_order = ["username", "nom", "prenom", "programme", "password1", "password2"]

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            ProfilEtudiant.objects.create(
                user=user,
                nom=self.cleaned_data["nom"],
                prenom=self.cleaned_data["prenom"],
                programme=self.cleaned_data["programme"],
            )
        return user