from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import EmpruntForm, InscriptionForm, LivreForm, ProfilEtudiantForm
from .models import Emprunt, Livre, ProfilEtudiant
from .permissions import admin_requis

def liste_livres(request):
    q = request.GET.get("q", "").strip()
    livres = Livre.objects.all().order_by("titre")
    if q:
        livres = livres.filter(
            Q(titre__icontains=q) | Q(auteur__icontains=q) | Q(isbn__icontains=q)
        )
    page_obj = Paginator(livres, 20).get_page(request.GET.get("page"))
    return render(request, "emprunts/livre_list.html", {"page_obj": page_obj, "q": q})


def detail_livre(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    return render(request, "emprunts/livre_detail.html", {"livre": livre})

def inscription(request):
    if request.method == "POST":
        form = InscriptionForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Compte créé. Bienvenue !")
            return redirect("liste_livres")
    else:
        form = InscriptionForm()
    return render(request, "emprunts/inscription.html", {"form": form})

@login_required
def emprunter(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    profil = getattr(request.user, "profiletudiant", None)
    if profil is None:
        messages.error(request, "Seuls les comptes étudiants peuvent emprunter.")
        return redirect("detail_livre", pk=livre.pk)
    if request.method == "POST":
        form = EmpruntForm(request.POST, livre=livre)
        if form.is_valid():
            emprunt = form.save(commit=False)
            emprunt.etudiant = profil
            emprunt.livre = livre
            emprunt.save()
            messages.success(request, f"« {livre.titre} » est réservé à ton nom.")
            return redirect("mes_emprunts")
    else:
        form = EmpruntForm(livre=livre)
    return render(request, "emprunts/emprunt_form.html", {"form": form, "livre": livre})


@login_required
def mes_emprunts(request):
    profil = getattr(request.user, "profiletudiant", None)
    emprunts = []
    if profil is not None:
        emprunts = (
            Emprunt.objects.filter(etudiant=profil)
            .select_related("livre")
            .order_by("-date_retrait")
        )
    return render(request, "emprunts/mes_emprunts.html", {"emprunts": emprunts})

@admin_requis
def livre_creer(request):
    if request.method == "POST":
        form = LivreForm(request.POST)
        if form.is_valid():
            livre = form.save()
            messages.success(request, f"« {livre.titre} » ajouté.")
            return redirect("detail_livre", pk=livre.pk)
    else:
        form = LivreForm()
    return render(request, "emprunts/livre_form.html", {"form": form, "titre_page": "Ajouter un livre"})


@admin_requis
def livre_modifier(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    if request.method == "POST":
        form = LivreForm(request.POST, instance=livre)
        if form.is_valid():
            form.save()
            messages.success(request, "Livre modifié.")
            return redirect("detail_livre", pk=livre.pk)
    else:
        form = LivreForm(instance=livre)
    return render(request, "emprunts/livre_form.html", {"form": form, "titre_page": "Modifier le livre"})


@admin_requis
def livre_supprimer(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    if request.method == "POST":
        try:
            livre.delete()
        except ProtectedError:
            messages.error(request, "Suppression impossible : ce livre a des emprunts.")
            return redirect("detail_livre", pk=livre.pk)
        messages.success(request, "Livre supprimé.")
        return redirect("liste_livres")
    return render(request, "emprunts/livre_confirmer_suppression.html", {"livre": livre})

@admin_requis
def emprunts_liste(request):
    q = request.GET.get("q", "").strip()
    statut = request.GET.get("statut", "")
    emprunts = Emprunt.objects.select_related("livre", "etudiant").order_by("-date_retrait")
    if q:
        emprunts = emprunts.filter(
            Q(livre__titre__icontains=q)
            | Q(etudiant__nom__icontains=q)
            | Q(etudiant__prenom__icontains=q)
        )
    if statut == "en_cours":
        emprunts = emprunts.filter(date_retour_reelle__isnull=True)
    elif statut == "en_retard":
        emprunts = emprunts.filter(
            date_retour_reelle__isnull=True,
            date_retour_prevue__lt=timezone.localdate(),
        )
    elif statut == "rendus":
        emprunts = emprunts.filter(date_retour_reelle__isnull=False)

    params = request.GET.copy()
    params.pop("page", None)
    page_obj = Paginator(emprunts, 10).get_page(request.GET.get("page"))
    return render(request, "emprunts/emprunts_liste.html", {
        "page_obj": page_obj,
        "q": q,
        "statut": statut,
        "querystring": params.urlencode(),
    })


@admin_requis
@require_POST
def emprunt_retour(request, pk):
    emprunt = get_object_or_404(Emprunt, pk=pk)
    if emprunt.date_retour_reelle:
        messages.info(request, "Ce retour est déjà enregistré.")
    else:
        emprunt.date_retour_reelle = timezone.localdate()
        emprunt.save(update_fields=["date_retour_reelle"])
        messages.success(request, f"Retour de « {emprunt.livre.titre} » enregistré.")
    return redirect("emprunts_liste")

@login_required
def mon_compte(request):
    profil = getattr(request.user, "profiletudiant", None)
    if profil is None:
        messages.error(request, "Ce compte n'a pas de fiche étudiant.")
        return redirect("liste_livres")
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "demander":
            profil.suppression_demandee = True
            messages.success(request, "Ta demande a été envoyée à l'administration.")
        elif action == "annuler":
            profil.suppression_demandee = False
            messages.info(request, "Ta demande de suppression est annulée.")
        profil.save(update_fields=["suppression_demandee"])
        return redirect("mon_compte")
    return render(request, "emprunts/mon_compte.html", {"profil": profil})


@admin_requis
def etudiants_liste(request):
    q = request.GET.get("q", "").strip()
    filtre = request.GET.get("filtre", "")
    etudiants = ProfilEtudiant.objects.select_related("user").order_by("nom", "prenom")
    if q:
        etudiants = etudiants.filter(
            Q(nom__icontains=q)
            | Q(prenom__icontains=q)
            | Q(programme__icontains=q)
            | Q(user__username__icontains=q)
        )
    if filtre == "suppression":
        etudiants = etudiants.filter(suppression_demandee=True)
    params = request.GET.copy()
    params.pop("page", None)
    page_obj = Paginator(etudiants, 10).get_page(request.GET.get("page"))
    return render(request, "emprunts/etudiants_liste.html", {
        "page_obj": page_obj,
        "q": q,
        "filtre": filtre,
        "querystring": params.urlencode(),
    })


@admin_requis
def etudiant_creer(request):
    if request.method == "POST":
        form = InscriptionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Compte étudiant créé.")
            return redirect("etudiants_liste")
    else:
        form = InscriptionForm()
    return render(request, "emprunts/formulaire_simple.html", {
        "form": form,
        "titre_page": "Créer un compte étudiant",
        "retour": reverse("etudiants_liste"),
    })


@admin_requis
def etudiant_modifier(request, pk):
    profil = get_object_or_404(ProfilEtudiant, pk=pk)
    if request.method == "POST":
        form = ProfilEtudiantForm(request.POST, instance=profil)
        if form.is_valid():
            form.save()
            messages.success(request, "Fiche étudiant modifiée.")
            return redirect("etudiants_liste")
    else:
        form = ProfilEtudiantForm(instance=profil)
    return render(request, "emprunts/formulaire_simple.html", {
        "form": form,
        "titre_page": f"Modifier {profil}",
        "retour": reverse("etudiants_liste"),
    })


@admin_requis
def etudiant_supprimer(request, pk):
    profil = get_object_or_404(ProfilEtudiant, pk=pk)
    non_rendus = profil.emprunt_set.filter(date_retour_reelle__isnull=True).count()
    if request.method == "POST":
        if profil.user.is_staff:
            messages.error(request, "Un compte administrateur ne se supprime pas ici.")
        elif non_rendus:
            messages.error(request, f"Suppression impossible : {non_rendus} livre(s) non rendu(s).")
        else:
            with transaction.atomic():
                profil.emprunt_set.all().delete()
                profil.user.delete()
            messages.success(request, "Compte étudiant supprimé.")
        return redirect("etudiants_liste")
    return render(request, "emprunts/etudiant_confirmer_suppression.html", {
        "profil": profil,
        "non_rendus": non_rendus,
    })