from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from django.utils import timezone
from .models import Emprunt, ProfilEtudiant, Livre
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

class EmpruntForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Emprunt
        fields = ["date_retrait", "date_retour_prevue"]
        widgets = {
            "date_retrait": forms.DateInput(attrs={"type": "date"}),
            "date_retour_prevue": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, livre, **kwargs):
        super().__init__(*args, **kwargs)
        self.livre = livre

    def clean(self):
        data = super().clean()
        debut = data.get("date_retrait")
        fin = data.get("date_retour_prevue")
        if self.livre.disponibles() <= 0:
            raise forms.ValidationError("Aucun exemplaire disponible.")
        if debut and debut < timezone.localdate():
            self.add_error("date_retrait", "La date de retrait ne peut pas être dans le passé.")
        if debut and fin:
            if fin < debut:
                self.add_error("date_retour_prevue", "Le retour doit suivre le retrait.")
            elif (fin - debut).days > 14:
                self.add_error("date_retour_prevue", "Durée maximale : 14 jours.")
        return data


class LivreForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Livre
        fields = ["titre", "auteur", "isbn", "exemplaires"]

    def clean_exemplaires(self):
        n = self.cleaned_data["exemplaires"]
        if self.instance.pk:
            dehors = self.instance.emprunt_set.filter(date_retour_reelle__isnull=True).count()
            if n < dehors:
                raise forms.ValidationError(f"{dehors} exemplaire(s) sont actuellement empruntés.")
        return n

class ProfilEtudiantForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = ProfilEtudiant
        fields = ["nom", "prenom", "programme"]