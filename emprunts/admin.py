from django.contrib import admin
from .models import Livre, ProfilEtudiant, Emprunt


@admin.register(Livre)
class LivreAdmin(admin.ModelAdmin):
    list_display = ("titre", "auteur", "isbn", "exemplaires")
    search_fields = ("titre", "auteur", "isbn")


@admin.register(ProfilEtudiant)
class ProfilEtudiantAdmin(admin.ModelAdmin):
    list_display = ("nom", "prenom", "programme", "suppression_demandee")
    search_fields = ("nom", "prenom", "programme")
    list_filter = ("programme", "suppression_demandee")


@admin.register(Emprunt)
class EmpruntAdmin(admin.ModelAdmin):
    list_display = ("livre", "etudiant", "date_retrait", "date_retour_prevue", "date_retour_reelle")
    list_filter = (("date_retour_reelle", admin.EmptyFieldListFilter), "date_retour_prevue")
    search_fields = ("livre__titre", "etudiant__nom", "etudiant__prenom")